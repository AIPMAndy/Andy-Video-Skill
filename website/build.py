#!/usr/bin/env python3
"""Build the standalone, static Andy Video Skill site from public repository sources."""

import argparse
import json
import shutil
from html import escape
from pathlib import Path
from textwrap import dedent
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from catalog import (
    BLOB, CASES, CATEGORIES, COMPANY, DIRECTOR, GEMINI, GEMINI_DEMO, GITHUB,
    GUIDES, MANIM, PERSONAL, PROMPTS, REPO, SKILLS, WECHAT,
)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
SITE_NAME = "Andy Video Skill"
DEFAULT_ORIGIN = "https://andy-video-skill.andyaipm.chatgpt.site"
SITE_DESC = "AI 酋长 Andy 的开源视频工作台。用真实案例、可复现教程、提示词和 13 个视频 Skill，规划、制作并验收你的第一条视频。"
NAV = [("cases", "案例"), ("guide", "教程"), ("prompts", "提示词"), ("tools", "工具")]
ART = {
    "ai-redemption.png": ("killer-feature-manim.png", 1280, 720),
    "ai-redemption-social.png": ("killer-feature-manim-social.png", 1280, 720),
    "cosmic-dandelion.png": ("cosmic-dandelion.png", 2940, 1558),
    "share.png": ("hero.png", 2560, 2224),
}
ROUTE_COMMAND = """python3 00-orchestration/andy-video-director/director.py \\
  plan --request "用 Manim 做一段注意力机制教学动画"

python3 00-orchestration/andy-video-director/director.py doctor"""
QA_COMMAND = """python3 00-orchestration/andy-video-director/director.py qa \\
  --file ./output/video.mp4 --aspect 16:9 --require-audio"""


def esc(value):
    return escape(str(value), quote=True)


def href(path):
    return f"/{path.lstrip('/')}"


def source(path):
    return path if path.startswith("https://") else BLOB + path


def link(label, url, attributes=""):
    return f'<a href="{esc(url)}"{attributes}>{esc(label)}</a>'


def button(label, url, secondary=False):
    style = "button secondary" if secondary else "button"
    return link(label, url, f' class="{style}"')


def branded_links():
    return "".join((
        link("个人官网", PERSONAL),
        link("公司官网", COMPANY),
        link("GitHub 源码", REPO),
    ))


def copy_button(target, label):
    return f'<button class="small-button" type="button" hidden data-copy="{esc(target)}">{esc(label)}</button>'


def code_block(text, block_id, label="复制命令"):
    return f"""<div class="code-block">
<pre id="{esc(block_id)}" tabindex="0"><code>{esc(text)}</code></pre>
{copy_button(block_id, label)}</div>"""


def wechat_block(block_id):
    return f'''<div class="wechat-line">
<span>微信 <strong class="wechat-id" id="{block_id}">{esc(WECHAT)}</strong></span>
{copy_button(block_id, "复制微信")}
</div>'''


def topbar(active):
    navigation = []
    for path, title in NAV:
        current = ' aria-current="page"' if path == active else ""
        navigation.append(link(title, href(f"{path}/"), current))
    return f'''
<a class="skip" href="#main">跳到主要内容</a>
<header class="topbar">
  <div class="topbar-inner">
    <a href="/" class="wordmark"><span class="mark" aria-hidden="true"></span>{SITE_NAME}</a>
    <nav aria-label="主导航">{"".join(navigation)}</nav>
    {link("联系 Andy", "/contact/", ' class="top-contact"')}
  </div>
</header>'''


def footer():
    return f'''
<footer class="site-footer">
  <div class="shell footer-inner">
    <div>{link(SITE_NAME, "/", ' class="footer-brand"')}
      <p class="fine">AI 酋长 Andy 的开源视频工作台</p>
      {wechat_block("footer-wechat")}
    </div>
    <nav aria-label="项目与品牌链接">
      {branded_links()}
      {link("来源与许可", "/sources/")}
      {link("MIT 许可", "/license.txt")}
    </nav>
  </div>
  <div class="sr-only" id="copy-feedback" role="status"></div>
</footer>'''


def page_intro(title, desc, label="", parent=None):
    label_html = f'<p class="eyebrow">{esc(label)}</p>' if label else ""
    back = f'<p class="breadcrumb">{link(*parent)}</p>' if parent else ""
    return f'<header class="page-intro shell">{back}{label_html}<h1>{esc(title)}</h1><p class="lede">{esc(desc)}</p></header>'


def art(name, alt, css="", eager=False):
    _, width, height = ART[name]
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return f'<img class="{css}" src="/assets/{name}" width="{width}" height="{height}" alt="{esc(alt)}" {loading} decoding="async">'


def workflow_art(case_id):
    variants = {
        "product-launch": ("产品界面", "实际操作", "可见结果"),
        "cinematic-workflow": ("镜头素材", "视觉锚点", "画面验收"),
    }
    return '<div class="workflow-art" aria-hidden="true">' + "".join(
        f'<span>{label}</span>' for label in variants[case_id]
    ) + "</div>"


def case_card(entry):
    case_id = entry["id"]
    art_html = art(entry["image"], entry["alt"], css="card-image") if entry.get("image") else workflow_art(case_id)
    url = f"/cases/{case_id}/"
    return f'''
<article class="project-card">
  <div class="card-visual">{art_html}</div>
  <div class="card-copy">
    <p class="evidence">{esc(entry["evidence"])}</p>
    <h3>{esc(entry["title"])}</h3>
    <p>{esc(entry["summary"])}</p>
    {link("查看案例与做法", url, ' class="text-link"')}
  </div>
</article>'''


def section_heading(title, desc, extra=""):
    return f'<header class="section-head"><div><h2>{esc(title)}</h2><p>{esc(desc)}</p></div>{extra}</header>'


def services():
    return f'''
<div class="service-grid">
  <article>
    <h3>企业 AI + IP 获客</h3>
    <p>将企业内容、创始人 IP 和线索承接连起来。咨询时可以一起看现有团队如何分工、内容从哪里来、哪段流程值得先验证。</p>
    {link("查看企业服务", COMPANY + "services/enterprise", ' class="text-link"')}
  </article>
  <article>
    <h3>个人 AI + IP 陪跑</h3>
    <p>围绕个人定位、内容选题和 AI 工作流，梳理可持续的视频制作与复盘节奏。</p>
    {link("查看个人服务", COMPANY + "services/creator", ' class="text-link"')}
  </article>
</div>'''


def home():
    hero = CASES[0]
    return f'''
<section class="hero">
  <div class="shell hero-layout">
    <div class="hero-copy">
      <p class="eyebrow">AI 酋长 Andy 的开源视频工作台</p>
      <h1>{SITE_NAME}</h1>
      <p class="hero-tagline">从分镜到渲染，<br class="desktop-break">把视频工作流带走。</p>
      <p class="hero-description">在 Claude Code 里选一个 Skill，跟着有来源的案例做出首个镜头，再用验收清单检查交付。</p>
      <div class="actions">{button("开始上手", "/guide/")}{button("看开源案例", "/cases/", True)}</div>
      <ul class="hero-facts" aria-label="项目组成">
        <li><strong>{len(SKILLS)}</strong> 个本地 Skill</li>
        <li><strong>{len(CATEGORIES)}</strong> 类工作流</li>
        <li><strong>MIT</strong> 代码许可</li>
      </ul>
    </div>
    <figure class="hero-frame">
      <a href="/cases/manim/" aria-label="查看《AI 救赎》公开截帧案例">{art(hero["image"], hero["alt"], eager=True)}</a>
      <figcaption><span>《AI 救赎》</span><span>仓库公开截帧</span></figcaption>
    </figure>
  </div>
</section>
<section class="shell section" id="projects">
  {section_heading("公开项目与案例", "先看公开证据，再取走操作步骤、提示词和工具。", link("全部案例", "/cases/", ' class="text-link"'))}
  <div class="project-grid">{''.join(case_card(entry) for entry in CASES[1:])}</div>
  <article class="related-project">
    <div class="related-glyph" aria-hidden="true"><span></span><span></span><span></span></div>
    <div><p class="evidence">公开网页演示</p><h3>Gemini Canvas Video Kit</h3>
    <p>Andy 的另一个开源项目。用网页 Canvas 起草可录屏画面，也可在工作室整理自己的提示词。</p></div>
    <div class="actions">{button("打开公开演示", GEMINI_DEMO)}{link("项目源码", GEMINI, ' class="text-link"')}</div>
  </article>
</section>
<section class="services-band" id="services">
  <div class="shell section">
    {section_heading("服务与合作", "如果你在搭建企业内容流程，或想把视频并入个人 IP 的日常生产，可以和 Andy 聊一个具体任务。")}
    {services()}
    <div class="contact-slab">
      <div><h3>和 Andy 聊聊</h3><p>请附上一句目标、现有素材和目前的卡点。</p>
      {wechat_block("home-wechat")}</div>
      <div class="actions">{button("咨询方式", "/contact/")}</div>
    </div>
  </div>
</section>'''


def case_index():
    return f'''
{page_intro("公开案例与证据", "每个案例都标明能核验的材料，再给一个可以动手复现的目标。")}
<section class="shell section compact"><div class="project-grid case-grid">{"".join(map(case_card, CASES))}</div>
<article class="related-project">
    <div class="related-glyph" aria-hidden="true"><span></span><span></span><span></span></div>
    <div><p class="evidence">公开网页演示</p><h3>Gemini Canvas Video Kit</h3>
    <p>浏览器可打开的示例与提示词工作室。网页演示可直接查看，录制与导出由使用者执行。</p></div>
    <div class="actions">{button("打开公开演示", GEMINI_DEMO)}{link("开源项目", GEMINI, ' class="text-link"')}</div>
</article>
</section>'''


def case_page(entry):
    case_id = entry["id"]
    figure = ""
    if entry.get("image"):
        figure = f'<figure class="detail-image">{art(entry["image"], entry["alt"], eager=True)}<figcaption>{esc(entry["caption"])}</figcaption></figure>'
    more = ""
    if case_id == "manim":
        more = f'<figure class="detail-image">{art("ai-redemption-social.png", "《AI 救赎》社交版公开截帧")}<figcaption>《AI 救赎》社交版截帧 · Andy-Video-Skill 仓库</figcaption></figure>'
    steps = "".join(f'<li><h3>{esc(title)}</h3><p>{esc(description)}</p></li>' for title, description in entry["steps"])
    commands = code_block(entry["command"], f"command-{case_id}") if entry.get("command") else ""
    citations = "".join(f'<li>{link(label, source(path))}</li>' for label, path in entry["sources"])
    return f'''
{page_intro(entry["title"], entry["subtitle"], entry["evidence"], ("全部案例", "/cases/"))}
<article class="shell reading">
  {figure}
  <section class="proof"><h2>公开证据</h2><p>{esc(entry["proof"])}</p><ul class="source-links">{citations}</ul></section>
  <section><h2>准备材料</h2><p>{esc(entry["start"])}</p></section>
  <section><h2>复现步骤</h2><ol class="steps">{steps}</ol>{commands}</section>
  <section><h2>验收目标</h2><p>{esc(entry["done"])}</p></section>
  {more}
  <div class="actions">
    {button("取用对应提示词", f'/prompts/#{entry["prompt"]}')}
    {button("查看对应 Skill", f'/tools/#{entry["tool"]}', True)}
  </div>
</article>'''


def guides_index():
    setup = """git clone https://github.com/AIPMAndy/Andy-Video-Skill.git
cd Andy-Video-Skill

# 任选一种安装方式
mkdir -p ~/.claude/skills
cp -r 01-programmatic-animation/andy-manim-video ~/.claude/skills/
# 或安装仓库内全部 Skill
./scripts/install-all.sh"""
    return f'''
{page_intro("上手教程", GUIDES[0][3])}
<article class="shell reading">
  <nav class="jump-links" aria-label="教程目录">
    {link("安装", "#install")}{link("路由", "#route")}{link("首个镜头", "#preview")}{link("导出验收", "#qa")}
  </nav>
  <section id="install"><h2>安装视频 Skill</h2>
    <p>先浏览 <a href="{REPO}">原仓库</a>，按题材选一个 Skill。用 Claude Code 时，将目录装入个人 Skills 路径，安装后重启 Claude Code。安装文档本身可以独立阅读。</p>
    {code_block(setup, "install-command")}
    <p>Manim、FFmpeg、Node.js、Playwright 等运行环境按所选路径安装。外部 Skill 和模型需另行审阅来源、依赖与许可。</p>
    <p>{link("仓库安装说明", source("INSTALLATION.md"))}</p>
  </section>
  <section id="route"><h2>跑一次视频导演</h2>
    <p>用自然语言描述目标。plan 输出推荐工作流，doctor 检查工具是否就绪。先看返回的 prerequisites，再决定是否安装运行环境。</p>
    {code_block(ROUTE_COMMAND, "route-command")}
    <p>{link("视频导演 Skill 说明", source(DIRECTOR + "SKILL.md"))}</p>
  </section>
  <section id="preview"><h2>先完成一个镜头</h2>
    <p>准备自己的授权资产，固定一个观众、一个主题、一个画幅。只做能检验主要表达的首镜，然后按项目工作流完成其余镜头。</p>
    <div class="jump-links">
      {link("Manim 首个低清预览", "/cases/manim/")}
      {link("15 秒产品演示分镜", "/cases/product-launch/")}
      {link("剪一条录屏短片", "/guide/recording/")}
    </div>
  </section>
  <section id="qa"><h2>导出再验收</h2>
    <p>把路径与比例换成你的导出文件。需要音轨时保留 --require-audio。该命令需要 ffprobe。</p>
    {code_block(QA_COMMAND, "qa-command")}
    <p>在实际设备完整播放一次，核对字幕安全区、文字停留、音画、片尾和可公开授权。记录命令输出与复核结果，交接给下一位使用者。</p>
    <p>{link("复制导出验收提示词", "/prompts/#export")}</p>
  </section>
</article>'''


def recording_guide():
    clip = """ffmpeg -ss 00:00:08 -i demo.mp4 -t 12 \\
  -c:v libx264 -c:a aac preview.mp4

ffprobe -v error -show_streams -show_format preview.mp4"""
    return f'''
{page_intro(GUIDES[1][1], GUIDES[1][3], "录屏剪辑", ("全部教程", "/guide/"))}
<article class="shell reading">
  <section><h2>检查素材与目标</h2>
    <p>选一条自己的录屏或有公开许可的演示。关掉通知，使用测试账号，提前处理账户、客户数据、密钥和地址。先写下观众要看到的一个结果。</p>
  </section>
  <section><h2>用时间码做粗剪</h2>
    <ol class="steps">
      <li><h3>标出动作与结果</h3><p>结合转写与画面记录动作起止。把读懂结果必需的前情留在同一条短片里。</p></li>
      <li><h3>删除没有信息的等待</h3><p>保留关键点击和确认反馈。需要快放时检查鼠标轨迹、文字停留与字幕能否跟上。</p></li>
      <li><h3>适配输出画幅</h3><p>按平台要求重新放置主体和字幕。保留原始比例的第一版可用于回看信息有没有被截掉。</p></li>
    </ol>
    <p>下面示例将一段本地演示从第 8 秒起截取 12 秒。换成你的文件和时间码后运行，输出名应与原文件不同。</p>
    {code_block(clip, "clip-command")}
  </section>
  <section><h2>从导出结果回看</h2>
    <p>检查视频尺寸、时长、音轨、字幕、关键动作及最终结果。做一份时间码表，写明哪些画面可公开、还有哪些问题待修复。</p>
  </section>
  <div class="actions">{button("复制粗剪提示词", "/prompts/#screencast")}{button("查看录屏 Skill", "/tools/#andy-screencast-to-viral", True)}</div>
</article>'''


def prompt_index():
    menu, cards = [], []
    for slug, title, label, recipe, prompt in PROMPTS:
        menu.append(link(title, f"#{slug}"))
        cards.append(f'''
<article class="prompt-card" id="{slug}">
  <p class="evidence">{esc(label)}</p>
  <h2>{esc(title)}</h2>
  <details><summary>展开完整提示词</summary>{code_block(prompt, f"prompt-{slug}", "复制提示词")}</details>
  <div class="prompt-actions">
    <a href="/downloads/{slug}.txt" download="{slug}.txt" data-download-text="prompt-{slug}">下载 TXT</a>
    {link("对应流程", href(recipe))}
  </div>
</article>''')
    return f'''
{page_intro("视频提示词库", "编辑方括号里的输入，把你的题材、受众、素材和验收要求一起带给 Agent。每条都能阅读、复制或下载。")}
<div class="shell section compact">
  <nav class="jump-links" aria-label="提示词目录">{"".join(menu)}</nav>
  <div class="prompt-grid">{"".join(cards)}</div>
</div>'''


def brief_tool():
    choice = "".join(f'<option value="{slug}">{esc(label)}</option>' for slug, label in [
        ("product", "产品实机演示"), ("manim", "概念动画"), ("screencast", "长录屏剪短片"),
        ("react", "React 知识视频"), ("cinematic", "电影感品牌片"),
    ])
    return f'''
<section class="brief-panel" id="brief">
  <div class="brief-heading">
    <h2>视频简报生成器</h2>
    <p>把目标、观众、素材和画幅整理成可以交给 Agent 的简报。输入留在当前浏览器。</p>
    <p>{link("下载空白简报", "/downloads/video-brief.txt", ' download')}</p>
  </div>
  <form id="brief-form" hidden>
    <div class="brief-fields">
      <label>视频类型<select id="brief-kind" required>{choice}</select></label>
      <label>目标画幅<select id="brief-format"><option>16:9</option><option>9:16</option><option>1:1</option><option>4:3</option></select></label>
      <label>观众<input id="brief-audience" placeholder="如：第一次接触这个功能的同事" maxlength="120" required></label>
      <label>目标时长（秒）<input type="number" id="brief-duration" min="3" max="600" value="15" required></label>
      <label class="wide">观众看完要懂什么<input id="brief-goal" placeholder="如：看到怎样把一份记录导出为表格" required maxlength="220"></label>
      <label class="wide">可公开素材<textarea id="brief-assets" maxlength="600" rows="3" placeholder="如：已脱敏的输入示例与界面录屏"></textarea></label>
    </div>
    <button class="button" type="submit">生成简报</button>
  </form>
  <section id="brief-result" hidden aria-labelledby="brief-result-title">
    <h3 id="brief-result-title">生成的简报</h3>
    <label class="sr-only" for="brief-output">可编辑简报</label>
    <textarea id="brief-output" rows="9" spellcheck="false"></textarea>
    <div class="actions">{copy_button("brief-output", "复制简报")}
    <button class="small-button" type="button" id="brief-download">下载简报</button></div>
  </section>
  <p id="brief-status" class="fine" role="status"></p>
</section>'''


def tool_index():
    options = "".join(f'<option value="{slug}">{esc(label)}</option>' for slug, label in CATEGORIES)
    category_labels = dict(CATEGORIES)
    cards = "".join(f'''
<article class="tool-card" id="{slug}" data-category="{category}">
  <p class="evidence">{esc(category_labels[category])} · {esc(stack)}</p>
  <h3>{esc(title)}</h3><p class="tool-slug">{esc(slug)}</p><p>{esc(use)}</p>
  {link("阅读 Skill 源码", source(path), ' class="text-link"')}
</article>''' for category, slug, title, stack, use, path in SKILLS)
    return f'''
{page_intro("视频工具箱", "先按你想做的视频选 Skill，再检查相应的运行环境。")}
<div class="shell section compact">
  {brief_tool()}
  <section class="tool-directory" aria-labelledby="catalog-title">
    <header class="section-head"><div><h2 id="catalog-title">13 个本地 Skill</h2><p>安装或阅读之前先看目标用途与技术栈。</p></div></header>
    <div class="filters" id="tool-filters" hidden>
      <label>搜索 Skill<input type="search" id="tool-search" placeholder="如：Manim、录屏、React"></label>
      <label>按类别<select id="tool-category"><option value="">全部类别</option>{options}</select></label>
      <button class="small-button" type="button" id="tool-reset">重置筛选</button>
      <p id="tool-count" class="fine" role="status"></p>
    </div>
    <div class="tool-grid">{cards}</div>
  </section>
  <section class="external-tools">
    <h2>上游工具与运行环境</h2>
    <p>导演索引列出 30 项工具及资源，包括本地工作流与外部候选。外部引擎的依赖、商业许可和运行验证，请按你的项目逐项确认。</p>
    <ul class="source-links">
      <li>{link("导演引擎索引（registry.json）", source(DIRECTOR + "registry.json"))}</li>
      <li>{link("Manim Community 安装文档", "https://docs.manim.community/en/stable/installation.html")}</li>
      <li>{link("Remotion 官方文档", "https://www.remotion.dev/docs/")}</li>
      <li>{link("FFmpeg 官方文档", "https://ffmpeg.org/documentation.html")}</li>
    </ul>
  </section>
</div>'''


def contact_page():
    return f'''
{page_intro("与 Andy 联系", "欢迎带一个具体的视频或内容流程任务来聊。")}
<div class="shell section compact">
  <section class="contact-page-card">
    <h2>商务与项目咨询</h2>
    {wechat_block("contact-wechat")}
    <p>加微信时请备注「Andy Video Skill」，附上你的目标、素材情况和卡点。</p>
    <p class="fine">公开商业电话待核实。{link("查看公司官方咨询入口", COMPANY + "contact")}</p>
    <nav class="jump-links" aria-label="品牌链接">{branded_links()}{link("Andy 的 GitHub", GITHUB)}</nav>
  </section>
  <section class="contact-services">
    <h2>服务方向</h2>
    {services()}
  </section>
</div>'''


def sources_page():
    return f'''
{page_intro("来源、证据与许可", "项目出处、案例可核验范围和本站的内容组织依据。")}
<article class="shell reading">
  <section><h2>项目与作者</h2>
    <p>Andy Video Skill 是 AI 酋长 Andy 面向 Claude Code 的开源视频 Skill 目录。原仓库记录了 6 类、本地 13 个 Skill 和导演的外部资源索引。</p>
    <ul class="source-links">
      <li>{link("仓库与贡献记录", REPO)}</li>
      <li>{link("开源许可", source("LICENSE"))}</li>
      <li>{link("Andy 个人官网", PERSONAL)}</li>
      <li>{link("安迪星觉公司官网", COMPANY)}</li>
    </ul>
  </section>
  <section><h2>案例能核验什么</h2>
    <ul class="source-links">
      <li>{link("《AI 救赎》", "/cases/manim/")} 提供两张原仓库公开的作品截帧。</li>
      <li>{link("宇宙级蒲公英", "/cases/p5-particles/")} 提供公开代码和画布截图。</li>
      <li>{link("15 秒产品演示", "/cases/product-launch/")} 与 {link("电影感混合制片", "/cases/cinematic-workflow/")} 提供公开工作流和示例记录。</li>
      <li>{link("Gemini Canvas Video Kit", GEMINI_DEMO)} 提供独立网页演示。</li>
    </ul>
  </section>
  <section><h2>参考阿磊的公开网站</h2>
    <p>《视频之王》把玩法、提示词和工程工具做成可回访的入口。本站借鉴这种组织方式，让 Andy 的每个案例连到可复现步骤、对应提示词和 Skill。本站提示词为本项目编写。</p>
    <p>作者站和公开转载可以读取。X 原帖直连受限，原帖发布声明由转载页交叉核对。作者站和转载均有独立出处。</p>
    <ul class="source-links">
      <li>{link("阿磊的作者站", "https://video.alei.dev/")}</li>
      <li>{link("X 原帖", "https://x.com/yangleiocx3/status/2129571386637136371")}</li>
      <li>{link("冒泡公开转载", "https://meppp.com/entry/94d0ab80-3e6b-4153-80ce-9a8d5694aa26/")}</li>
    </ul>
  </section>
  <section><h2>使用本站内容</h2>
    <p>代码与本站原创模板按原仓库 MIT 许可发布。案例作品帧来自所列公开仓库；对作品本身、第三方素材及工具的再使用，请核对各自许可。</p>
    <p>公开联系方式以 Andy 的个人官网和安迪星觉的咨询页为据。</p>
    <div class="jump-links">{link("个人站联系方式", PERSONAL + "contact")}{link("公司咨询页", COMPANY + "contact")}</div>
  </section>
</article>'''


def llms(origin):
    return dedent(f"""\
        # Andy Video Skill

        > AI 酋长 Andy 的开源视频工作台。13 个本地 Skill，6 类工作流。案例页区分公开截帧、网页演示、可下载源码与工作流记录。

        ## 开始使用
        - [上手教程]({origin}/guide/): 安装与导演路由、首镜和导出 QA。
        - [工具箱]({origin}/tools/): 完整 Skill 目录与视频简报生成器。
        - [提示词库]({origin}/prompts/): 原创提示词，可阅读与下载。

        ## 可引用案例
        - [《AI 救赎》]({origin}/cases/manim/): 仓库公开截帧；注意力机制另有独立源码练习。
        - [宇宙级蒲公英]({origin}/cases/p5-particles/): p5.js 草图源码与画布截图。
        - [15 秒产品演示]({origin}/cases/product-launch/): 公开分镜工作流、示例简报及 Python 检查器。
        - [电影感混合制片]({origin}/cases/cinematic-workflow/): 独立工作流、镜头记录及清单审计。
        - [Gemini Canvas Video Kit 网页演示]({GEMINI_DEMO}): Andy 的另一个公开项目。

        ## 出处
        - [来源与许可]({origin}/sources/): 公开证据及阿磊作者站出处。
        - [项目源码]({REPO}): MIT 开源仓库。
        - [如何联系 Andy]({origin}/contact/): 微信 AIPMAndy，个人站和公司站。
        """)


def structured_data(origin, canonical, title, desc, kind, evidence_links, image_name):
    site_id = f"{origin}/#website"
    author_id = f"{PERSONAL}#person"
    work_id = f"{origin}/#source-code"
    page = {
        "@type": kind, "@id": f"{canonical}#page", "url": canonical,
        "name": title, "description": desc, "inLanguage": "zh-CN",
        "isPartOf": {"@id": site_id}, "about": {"@id": work_id},
    }
    if kind in ("Article", "TechArticle"):
        page.update(headline=title, author={"@id": author_id},
                    mainEntityOfPage=canonical)
    if evidence_links:
        page["citation"] = evidence_links
    if image_name:
        page["image"] = f"{origin}/assets/{image_name}"
    return {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Person", "@id": author_id, "name": "AI 酋长 Andy", "url": PERSONAL, "sameAs": [GITHUB]},
            {"@type": "WebSite", "@id": site_id, "name": SITE_NAME, "url": f"{origin}/", "inLanguage": "zh-CN", "publisher": {"@id": author_id}},
            {"@type": "SoftwareSourceCode", "@id": work_id, "name": SITE_NAME,
             "description": SITE_DESC, "codeRepository": REPO, "runtimePlatform": "Claude Code",
             "license": f"{origin}/license.txt", "isAccessibleForFree": True, "author": {"@id": author_id}},
            page,
        ],
    }


def html_page(origin, route, title, desc, body, *, kind="WebPage", citations=(), image_name="share.png"):
    canonical = origin + href(route)
    full_title = f"{title}｜{SITE_NAME}" if route else "Andy Video Skill｜开源 AI 视频工作台"
    og_image = f"{origin}/assets/{image_name}"
    _, image_width, image_height = ART[image_name]
    data = structured_data(origin, canonical, title, desc, kind, list(citations), image_name)
    json_ld = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1016">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="{'article' if kind in ("Article", "TechArticle") else 'website'}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="zh_CN">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="{image_width}">
<meta property="og:image:height" content="{image_height}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json_ld}</script>
<link rel="stylesheet" href="/assets/site.css">
<script src="/assets/site.js" defer></script>
</head>
<body>
{topbar(route.split("/")[0])}
<main id="main">{body}</main>
{footer()}
</body>
</html>
'''


def build(origin):
    pages = {
        "": (SITE_NAME, SITE_DESC, home(), {"image_name": "ai-redemption.png"}),
        "cases/": ("公开案例与证据", "按公开截帧、代码和流程浏览 Andy 的视频项目，再复现一个镜头。", case_index(), {"kind": "CollectionPage"}),
        "prompts/": ("视频提示词库", "8 条原创视频提示词，包含产品演示、Manim、p5.js、React、录屏粗剪和发布验收。", prompt_index(), {"kind": "CollectionPage"}),
        "tools/": ("视频工具箱", "查找 13 个 Andy 视频 Skill，使用浏览器本地视频简报生成器。", tool_index(), {"kind": "CollectionPage"}),
        "contact/": ("商务与项目咨询", "联系 AI 酋长 Andy：微信 AIPMAndy，以及个人官网、安迪星觉公司官网和 GitHub。", contact_page(), {"kind": "ContactPage"}),
        "sources/": ("来源、证据与许可", "核对项目、作品帧、公开流程、视频教程及阿磊参考站的来源。", sources_page(), {"kind": "AboutPage"}),
    }
    for (slug, title, description, _), render in zip(GUIDES, (guides_index, recording_guide)):
        route = f"guide/{slug}/" if slug else "guide/"
        pages[route] = (title, description, render(), {
            "kind": "TechArticle", "citations": [source("INSTALLATION.md") if not slug else source("02-recording-to-video/andy-screencast-to-viral/SKILL.md")],
        })
    for entry in CASES:
        pages[f'cases/{entry["id"]}/'] = (
            f'{entry["title"]}｜{entry["subtitle"]}', entry["summary"], case_page(entry),
            {"kind": "TechArticle", "citations": [source(path) for _, path in entry["sources"]],
             "image_name": entry.get("image", "share.png")},
        )

    dist = HERE / "dist"
    assets = dist / "assets"
    downloads = dist / "downloads"
    assets.mkdir(parents=True, exist_ok=True)
    downloads.mkdir(exist_ok=True)
    for file in ("site.css", "site.js"):
        shutil.copyfile(HERE / "assets" / file, assets / file)
    for target, (original, _, _) in ART.items():
        shutil.copyfile(REPO_ROOT / "showcase" / "assets" / "images" / original, assets / target)
    shutil.copyfile(REPO_ROOT / "LICENSE", dist / "license.txt")

    for route, (title, summary, body, options) in pages.items():
        directory = dist / route
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "index.html").write_text(html_page(origin, route, title, summary, body, **options), encoding="utf-8")
    for slug, _, _, _, prompt in PROMPTS:
        (downloads / f"{slug}.txt").write_text(prompt + "\n", encoding="utf-8")
    (downloads / "video-brief.txt").write_text(
        "视频制作简报\n\n观众：\n看完要懂什么：\n画幅：\n时长：\n"
        "可公开素材与许可：\n镜头与时长：\n缺失证据：\n首个预览目标：\n导出验收：\n", encoding="utf-8",
    )
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in pages:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = origin + href(route)
    ET.ElementTree(sitemap).write(dist / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n", encoding="utf-8")
    (dist / "llms.txt").write_text(llms(origin), encoding="utf-8")
    print(f"Built {len(pages)} pages for {origin} in {dist}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default=DEFAULT_ORIGIN, help="HTTPS origin without a path")
    origin = parser.parse_args().origin.rstrip("/")
    parts = urlsplit(origin)
    if parts.scheme != "https" or not parts.hostname or parts.path or parts.query or parts.fragment or parts.username:
        parser.error("--origin must be an HTTPS origin without a path")
    build(origin)


if __name__ == "__main__":
    main()
