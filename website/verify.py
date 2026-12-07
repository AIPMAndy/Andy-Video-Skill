#!/usr/bin/env python3
"""Verify generated pages and optionally compare the anonymous public responses."""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from catalog import BLOB, CASES, CATEGORIES, PROMPTS, SKILLS

REPO_ROOT = Path(__file__).resolve().parents[1]
DIST = REPO_ROOT / "website" / "dist"
XML_NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.ids = set()
        self.headings = 0
        self.description = ""
        self.canonical = ""
        self.links = []
        self.in_title = False
        self.title = ""
        self.in_main = False
        self.main_text = ""
        self.in_ld = False
        self.ld = ""
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        el_id = attrs.get("id")
        if el_id:
            require(el_id not in self.ids, f"duplicate ID: {el_id}")
            self.ids.add(el_id)
        if tag == "h1":
            self.headings += 1
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.in_main = True
        if tag == "meta" and attrs.get("name") == "description":
            if self.description:
                raise ValueError("duplicate meta description")
            self.description = attrs.get("content", "")
        if tag == "link" and attrs.get("rel") == "canonical":
            require(not self.canonical, "duplicate canonical")
            self.canonical = attrs.get("href", "")
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_ld = True
        if tag in ("a", "img", "script", "link"):
            url = attrs.get("href") or attrs.get("src")
            if url:
                self.links.append(url)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script":
            self.in_ld = False
        elif tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_ld:
            self.ld += data
        if self.in_main:
            self.main_text += data.strip()


def dist_path(route):
    return DIST / (route.lstrip("/") + "index.html" if route.endswith("/") else route.lstrip("/"))


def local_checks():
    urls = [x.text for x in ET.parse(DIST / "sitemap.xml").findall("s:url/s:loc", XML_NS)]
    routes = {urlsplit(url).path: url for url in urls}
    require(len(routes) == len(urls) == 8 + len(CASES), "invalid or duplicate sitemap routes")
    origin = routes["/"].rstrip("/")
    robots = (DIST / "robots.txt").read_text(encoding="utf-8")
    require(robots == f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n", "robots.txt directives")
    titles, descriptions, pages = set(), set(), {}
    for route, url in routes.items():
        page = Page(dist_path(route).read_text(encoding="utf-8"))
        require(page.headings == 1 and len(page.title) > 8 and len(page.description) > 12, f"missing title, h1 or summary: {route}")
        require(page.title not in titles and page.description not in descriptions, f"repeated page title or summary: {route}")
        require(page.canonical == url, f"wrong canonical: {route}")
        require(len(page.main_text) >= 90, f"no readable HTML copy: {route}")
        data = json.loads(page.ld)
        require(data["@context"] == "https://schema.org" and data["@graph"][-1]["url"] == url, f"invalid JSON-LD URL: {route}")
        titles.add(page.title)
        descriptions.add(page.description)
        pages[route] = page
    for route, page in pages.items():
        for url in page.links:
            parts = urlsplit(url)
            if url.startswith(BLOB):
                local_source = REPO_ROOT / unquote(parts.path.split(BLOB.split("github.com", 1)[1], 1)[1])
                require(local_source.is_file(), f"missing pinned repository file in {route}: {url}")
            if parts.scheme or parts.netloc:
                continue
            path = parts.path or route
            require(path.startswith("/") and dist_path(path).is_file(), f"broken file link in {route}: {url}")
            if parts.fragment:
                require(path in pages and unquote(parts.fragment) in pages[path].ids, f"broken section link in {route}: {url}")
    require({key for key, _ in CATEGORIES} == {category for category, *_ in SKILLS}, "category coverage")
    require(len(SKILLS) == 13 and all(slug in pages["/tools/"].ids for _, slug, *_ in SKILLS), "Skill coverage")
    for slug, _, _, _, text in PROMPTS:
        require((DIST / "downloads" / f"{slug}.txt").read_text(encoding="utf-8") == text + "\n", f"wrong download: {slug}")
    require("AIPMAndy" in pages["/contact/"].main_text, "WeChat contact")
    print(f"Local PASS: {len(pages)} pages, {len(SKILLS)} Skills, {len(PROMPTS)} prompt downloads, linked assets and anchors")
    return origin, sorted(routes)


def sites_edge_only(origin, expected, body):
    """Match the Sites CDN's trailing detection script without ignoring page changes."""
    if not urlsplit(origin).hostname.endswith(".chatgpt.site"):
        return False
    ending = b"</body>\n</html>\n"
    if not expected.endswith(ending) or not body.endswith(ending):
        return False
    offset = len(expected) - len(ending)
    if body[:offset] != expected[:offset]:
        return False
    script = body[offset:-len(ending)]
    return (
        0 < len(script) <= 4096
        and script.startswith(b"<script>(function(){")
        and script.endswith(b"})();</script>")
        and b"<" not in script[len(b"<script>"):-len(b"</script>")]
        and b"window.__CF$cv$params=" in script
        and b"/cdn-cgi/challenge-platform/scripts/jsd/main.js" in script
    )


def public_check(origin, path):
    location = origin + path
    result = subprocess.run(
        ["curl", "--disable", "--silent", "--show-error", "--location", "--max-time", "25",
         "--write-out", "\n%{response_code}\t%{content_type}\t%{url_effective}\t%header{x-robots-tag}", location],
        check=True, capture_output=True,
    )
    body, details = result.stdout.rsplit(b"\n", 1)
    status, content_type, effective, robots = details.decode().split("\t")
    expected = dist_path(path).read_bytes()
    require(status == "200" and effective == location, f"{path}: HTTP {status}, effective URL {effective}")
    require("noindex" not in robots.lower() and "none" not in robots.lower(), f"{path}: X-Robots-Tag {robots}")
    if path in ("/robots.txt", "/llms.txt") or path.endswith(".txt"):
        require(content_type.startswith("text/plain"), f"{path}: wrong content type {content_type}")
    if path == "/sitemap.xml":
        require("xml" in content_type, f"{path}: wrong content type {content_type}")
    if path.endswith("/"):
        require(content_type.startswith("text/html"), f"{path}: wrong content type {content_type}")
    difference = ""
    if body != expected:
        require(path.endswith("/") and sites_edge_only(origin, expected, body),
                f"{path}: distinct bytes ({len(body)} public vs {len(expected)} local)")
        difference = f" (+{len(body) - len(expected)} B Sites CDN script)"
    return f"200 {len(body):>7} B {hashlib.sha256(body).hexdigest()[:16]} {path}{difference}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", action="store_true", help="Verify the canonical origin anonymously with curl")
    args = parser.parse_args()
    origin, routes = local_checks()
    if args.public:
        paths = routes + ["/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/site.css", "/assets/site.js",
                           "/assets/ai-redemption.png", "/downloads/product.txt"]
        results = []
        with ThreadPoolExecutor(max_workers=5) as workers:
            for path, future in zip(paths, [workers.submit(public_check, origin, path) for path in paths]):
                try:
                    print(future.result())
                except (ValueError, OSError, subprocess.SubprocessError) as error:
                    results.append(path)
                    print(f"FAIL {path}: {error}")
        if results:
            raise SystemExit(f"{len(results)} public checks failed")
        print(f"Public PASS: {len(paths)} HTTP and author-byte checks")


if __name__ == "__main__":
    main()
