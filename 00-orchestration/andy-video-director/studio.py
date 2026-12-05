#!/usr/bin/env python3
"""Andy Digital Human Studio: private planning and local video composition."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import wave
from pathlib import Path

VERSION = "0.1.0"
CONSENTS = ("self_portrait", "self_voice", "local_processing", "ai_disclosure")
MAX_CHARS = 48  # conservative estimate, not measured speech timing


def template():
    return {
        "identity": "self", "voice_mode": "authorized_self_clone", "aspect": "9:16",
        "target_seconds": 30, "script": "", "portrait": "assets/portrait.jpg",
        "voice": "assets/voice.wav", "consent": {key: False for key in CONSENTS},
        "network_allowed": False, "budget_cents": 0,
    }


def init(project: Path):
    project = project.expanduser()
    project.mkdir(mode=0o700, parents=True, exist_ok=False)
    (project / "assets").mkdir(mode=0o700)
    (project / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
    (project / "brief.json").write_text(json.dumps(template(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"status": "initialized", "project": str(project), "generation_ready": False}


def load(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Brief must be a JSON object")
    return data


def config_errors(brief):
    errors = []
    for key, expected in (("identity", "self"), ("voice_mode", "authorized_self_clone"), ("aspect", "9:16")):
        if brief.get(key) != expected:
            errors.append(key + ": unsupported v0.1 configuration")
    if brief.get("network_allowed") is not False or type(brief.get("budget_cents")) is not int or brief["budget_cents"] != 0:
        errors.append("v0.1 requires network_allowed=false and integer budget_cents=0")
    seconds = brief.get("target_seconds")
    if type(seconds) is not int or not 15 <= seconds <= 60:
        errors.append("target_seconds must be an integer from 15 to 60")
    script = brief.get("script")
    if not isinstance(script, str) or not script.strip() or len(script) > 1000:
        errors.append("script must contain 1–1000 characters")
    return errors


def private_asset(root: Path, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing relative asset path")
    relative = Path(value)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("asset must stay inside project")
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError("asset must stay inside project (symlink escape)")
    if not candidate.is_file() or not candidate.stat().st_size:
        raise ValueError("missing or empty asset")
    return candidate


def check_portrait(path: Path):
    with path.open("rb") as stream:
        header = stream.read(8)
    if not (header.startswith(b"\xff\xd8\xff") or header == b"\x89PNG\r\n\x1a\n"):
        raise ValueError("portrait must have JPEG or PNG header")
    return {"check": "header_only; full decoding and identity review still required"}


def check_voice(path: Path):
    try:
        with wave.open(str(path), "rb") as audio:
            rate = audio.getframerate()
            duration = audio.getnframes() / rate
            if rate < 16000 or duration < 5 or audio.getsampwidth() != 2 or audio.getnchannels() not in (1, 2):
                raise ValueError("voice must be 16-bit PCM WAV, >=16 kHz and >=5 seconds, mono or stereo")
            # Ensure the declared PCM frames actually exist without loading the entire recording.
            frames_left = audio.getnframes()
            frame_size = audio.getnchannels() * audio.getsampwidth()
            while frames_left:
                batch = min(frames_left, 65536)
                if len(audio.readframes(batch)) != batch * frame_size:
                    raise ValueError("truncated PCM voice recording")
                frames_left -= batch
    except (wave.Error, EOFError, ZeroDivisionError):
        raise ValueError("voice must be a readable PCM WAV") from None
    return {"duration_seconds": round(duration, 2), "sample_rate": rate, "check": "PCM structure only; listen before cloning"}


def preflight(brief, root: Path):
    errors = config_errors(brief)
    consent = brief.get("consent")
    consent = consent if isinstance(consent, dict) else {}
    missing = [key for key in CONSENTS if consent.get(key) is not True]
    if missing:
        errors.append("explicit consent missing: " + ", ".join(missing))
    assets = {}
    # No biometric file is opened before all consent flags and zero-network policy pass.
    if not errors:
        for key, checker in (("portrait", check_portrait), ("voice", check_voice)):
            try:
                assets[key] = checker(private_asset(root, brief.get(key)))
            except (ValueError, OSError, RuntimeError) as exc:
                errors.append(key + ": " + (str(exc) if isinstance(exc, ValueError) else "unreadable local asset"))
    return {
        "version": VERSION, "status": "blocked" if errors else "inputs-ready",
        "inputs_ready": not errors, "generation_ready": False, "rendered": False,
        "errors": errors, "assets": assets,
        "tools_present": {name: bool(shutil.which(name)) for name in ("ffmpeg", "ffprobe", "node")},
        "generation_blockers": ["No voice-cloning or audio-driven avatar adapter implemented", "No renderer invoked or visually verified"],
        "network_requests": 0, "paid_calls": 0, "estimated_external_cost_cents": 0,
    }


def chunks(script):
    # Retain punctuation and all non-whitespace text. Split oversized sentences conservatively.
    pieces = re.findall(r"[^。！？!?；;\n]+[。！？!?；;]*|[。！？!?；;]+", script)
    result = []
    for piece in pieces:
        piece = piece.strip()
        while piece:
            result.append(piece[:MAX_CHARS])
            piece = piece[MAX_CHARS:]
    return result


def plan(brief, root: Path):
    report = preflight(brief, root)
    errors = config_errors(brief)
    if errors:
        return {**report, "storyboard": None}
    parts = chunks(brief["script"])
    scenes = []
    elapsed = 0.0
    for index, part in enumerate(parts, 1):
        seconds = max(1.0, round(len(part) / 4, 2))
        scenes.append({"id": index, "text": part, "estimated_start": round(elapsed, 2),
                       "estimated_seconds": seconds, "visual": "presenter_full" if index % 2 else "presenter_pip_optional_verified_evidence",
                       "evidence": [], "caption_timing": "pending_measured_audio"})
        elapsed += seconds
    target = brief["target_seconds"]
    return {**report, "storyboard": {"width": 1080, "height": 1920, "fps": 30,
            "target_seconds": target, "estimated_seconds": round(elapsed, 2),
            "timing": "estimate only; re-time using actual authorized voice audio",
            "duration_warning": abs(elapsed - target) > 5,
            "safe_area_px": {"top": 160, "bottom": 300, "left": 72, "right": 120},
            "disclosure": "AI 数字人演绎", "scenes": scenes,
            "deliverables_pending": ["MP4", "SRT", "cover", "editable_timeline", "QA report"]}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    p.add_argument("--project", type=Path, required=True)
    for command in ("preflight", "plan"):
        p = sub.add_parser(command)
        p.add_argument("--brief", type=Path, required=True)
    sub.add_parser("doctor", help="check installed local tool capabilities")
    p = sub.add_parser("batch", help="compose local jobs from a private queue")
    p.add_argument("--manifest", type=Path, required=True)
    for command, help_text in (
        ("timeline", "validate a local edit against measured narration"),
        ("render", "compose a private candidate from prepared local media"),
    ):
        p = sub.add_parser(command, help=help_text)
        p.add_argument("--brief", type=Path, required=True)
        p.add_argument("--edit", type=Path, required=True, help="edit JSON relative to the brief directory")
        if command == "render":
            p.add_argument("--out", required=True, help="new directory name under the private project")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            result = init(args.project)
        elif args.command == "batch":
            from studio_batch import batch
            result = batch(args.manifest)
        elif args.command == "doctor":
            from studio_render import doctor
            result = doctor()
        elif args.command == "timeline":
            from studio_edit import timeline
            result = timeline(args.brief, args.edit)
        elif args.command == "render":
            from studio_render import render
            result = render(args.brief, args.edit, args.out)
        else:
            brief = load(args.brief)
            result = (preflight if args.command == "preflight" else plan)(brief, args.brief.resolve().parent)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result["status"] in ("blocked", "batch-partial") else 0
    except (ValueError, OSError, RuntimeError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        print(json.dumps({"status": "error", "error": detail, "generation_ready": False},
                         ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
