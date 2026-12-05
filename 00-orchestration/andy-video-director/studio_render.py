"""Compose a private vertical candidate from prepared local media."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile

from studio_edit import FPS, HEIGHT, WIDTH, srt, timeline

FFMPEG_FLAGS = ["-hide_banner", "-loglevel", "error", "-nostdin", "-xerror"]
MOV_INPUT = ["-protocol_whitelist", "file", "-f", "mov", "-enable_drefs", "0"]
WAV_INPUT = ["-protocol_whitelist", "file", "-f", "wav"]
SRT_INPUT = ["-protocol_whitelist", "file", "-f", "srt"]
SCALE = (
    f"fps={FPS},scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease:"
    "force_divisible_by=2:reset_sar=1,"
    f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2:black"
)


def local_tools():
    tools = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe")}
    missing = [name for name, path in tools.items() if path is None]
    if missing:
        raise ValueError("Missing installed tools: " + ", ".join(missing))
    return tools


def tool_result(argv, step, *, cwd=None, timeout=120):
    try:
        return subprocess.run(
            argv, check=True, cwd=cwd, timeout=timeout, capture_output=True, text=True,
            stdin=subprocess.DEVNULL,
        ).stdout
    except subprocess.TimeoutExpired:
        raise ValueError(f"{step} timed out") from None
    except (OSError, subprocess.CalledProcessError):
        raise ValueError(f"{step} failed") from None


def doctor():
    """Inspect installed encoders and options without reading project files."""
    paths = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe")}
    versions = {}
    blockers = []
    for name, path in paths.items():
        if path is None:
            blockers.append(f"{name} is missing from PATH")
            continue
        try:
            versions[name] = tool_result([path, "-version"], name + " version", timeout=10).splitlines()[0]
        except (ValueError, IndexError):
            blockers.append(f"{name} did not report a usable version")
    if "ffmpeg" in versions:
        checks = (
            (["-encoders"], ("libx264", "aac", "mov_text")),
            (["-h", "filter=scale"], ("force_divisible_by", "reset_sar")),
            (["-h", "demuxer=mov"], ("enable_drefs",)),
        )
        for args, required in checks:
            try:
                info = tool_result([paths["ffmpeg"], "-hide_banner", *args], "FFmpeg capability probe", timeout=10)
            except ValueError as exc:
                blockers.append(str(exc))
                continue
            available = set(re.findall(r"\b\w+\b", info))
            blockers.extend(f"FFmpeg lacks {option}" for option in required if option not in available)
    return {
        "status": "tools-ready" if not blockers else "blocked",
        "platform": platform.system(), "architecture": platform.machine(),
        "versions": versions, "blockers": blockers, "local_composition_ready": not blockers,
        "voice_clone_backend": "not-configured-by-studio",
        "lip_sync_backend": "not-configured-by-studio",
        "generation_ready": False, "rendered": False, "network_requests": 0, "paid_calls": 0,
    }


def ffmpeg(path, args, step, *, cwd=None):
    return tool_result([path, *FFMPEG_FLAGS, *args], step, cwd=cwd)


def probe(path, video: Path):
    output = tool_result([
        path, "-v", "error", *MOV_INPUT, "-show_streams", "-show_format",
        "-of", "json", str(video),
    ], "MP4 stream inspection")
    return json.loads(output)


def encode_cut(tools, source, start_ms, frames, target, label):
    seek = f"{start_ms // 1000}.{start_ms % 1000:03d}"
    ffmpeg(tools["ffmpeg"], [
        "-ss", seek, *MOV_INPUT, "-i", str(source),
        "-map", "0:V:0", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", SCALE, "-frames:v", str(frames),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-video_track_timescale", str(FPS * 1000), str(target),
    ], f"cut {label} normalization")
    streams = probe(tools["ffprobe"], target).get("streams", [])
    if len(streams) != 1 or streams[0].get("nb_frames") != str(frames):
        raise ValueError(f"cut {label} has insufficient source frames at the selected offset")


def validate_output_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name):
        raise ValueError("output name must be 1–64 ASCII letters, digits, '_' or '-' and start alphanumeric")
    return name


def output_directory(root, name):
    target = root / validate_output_name(name)
    if target.exists() or target.is_symlink():
        raise ValueError("output directory already exists")
    return target


def publish(output, files):
    try:
        output.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError("output directory already exists") from None
    published = []
    try:
        for file in files:
            destination = output / file.name
            file.rename(destination)
            published.append(destination)
    except OSError:
        for file in published:
            file.unlink()
        output.rmdir()
        raise


def compose(tools, root, edit, stage):
    manifest = []
    for index, cut in enumerate(edit["cuts"], 1):
        filename = f"cut-{index:04d}.mp4"
        encode_cut(tools, root / cut["video"], cut["source_ms"], cut["frames"], stage / filename, index)
        # Use frame durations, avoiding accumulated millisecond rounding in the MP4 containers.
        manifest.append(f"file {filename}\nduration {cut['frames'] / FPS:.6f}\n")
    (stage / "cuts.txt").write_text("".join(manifest), encoding="ascii")
    captions = stage / "captions.srt"
    captions.write_text(srt(edit["captions"]), encoding="utf-8")
    video = stage / "candidate.mp4"
    ffmpeg(tools["ffmpeg"], [
        "-protocol_whitelist", "file", "-f", "concat", "-safe", "1", "-i", "cuts.txt",
        *WAV_INPUT, "-i", str(root / edit["narration"]),
        *SRT_INPUT, "-i", captions.name,
        "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
        "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "copy",
        "-c:a", "aac", "-ar", "48000", "-c:s", "mov_text",
        "-movflags", "+faststart", video.name,
    ], "candidate assembly", cwd=stage)
    return video, captions


def verify_streams(streams, edit):
    kinds = [stream.get("codec_type") for stream in streams]
    if kinds != ["video", "audio", "subtitle"]:
        raise ValueError("candidate must contain one video, audio and subtitle stream")
    video, audio, captions = streams
    if [stream.get("codec_name") for stream in streams] != ["h264", "aac", "mov_text"]:
        raise ValueError("candidate codecs must be H.264, AAC and mov_text")
    try:
        frame_count = int(video["nb_frames"])
        rate = Fraction(video["avg_frame_rate"])
        video_seconds = Fraction(video["duration"])
        audio_seconds = Fraction(audio["duration"])
        starts = [Fraction(stream["start_time"]) for stream in (video, audio)]
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        raise ValueError("candidate lacks readable timing metadata") from None
    if (
        (video.get("width"), video.get("height")) != (WIDTH, HEIGHT)
        or video.get("sample_aspect_ratio") != "1:1" or video.get("pix_fmt") != "yuv420p"
        or rate != FPS or frame_count != edit["frames"]
    ):
        raise ValueError("candidate video geometry, frame count or frame rate does not match the timeline")
    if (
        any(abs(start) > Fraction(1, 1000) for start in starts)
        or abs(video_seconds - Fraction(frame_count, FPS)) > Fraction(1, 1000)
        or abs(audio_seconds - Fraction(edit["duration_ms"], 1000)) > Fraction(25, 1000)
    ):
        raise ValueError("candidate audio or video duration does not match the timeline")
    return captions["index"]


def verify_caption_packets(packets, cues):
    # MOV stores gaps as empty two-byte subtitle packets.
    try:
        visible = [packet for packet in packets if int(packet["size"]) > 2]
        bounds = [
            (Fraction(packet["pts_time"]), Fraction(packet["pts_time"]) + Fraction(packet["duration_time"]))
            for packet in visible
        ]
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        raise ValueError("candidate subtitles lack readable packet timing") from None
    if len(bounds) != len(cues):
        raise ValueError("candidate subtitle count does not match the timeline")
    for (start, end), cue in zip(bounds, cues):
        if (
            abs(start - Fraction(cue["start_ms"], 1000)) > Fraction(1, 1000)
            or abs(end - Fraction(cue["end_ms"], 1000)) > Fraction(1, 1000)
        ):
            raise ValueError("candidate subtitle timing does not match the timeline")


def verify_candidate(tools, video, edit):
    stream_index = verify_streams(probe(tools["ffprobe"], video).get("streams", []), edit)
    packets = tool_result([
        tools["ffprobe"], "-v", "error", *MOV_INPUT, "-select_streams", str(stream_index),
        "-show_packets", "-show_entries", "packet=pts_time,duration_time,size",
        "-of", "json", str(video),
    ], "embedded subtitle inspection")
    verify_caption_packets(json.loads(packets).get("packets", []), edit["captions"])
    ffmpeg(tools["ffmpeg"], [
        "-err_detect", "explode", *MOV_INPUT, "-i", str(video),
        "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-",
    ], "full video and audio decode")
    return {
        "status": "passed", "width": WIDTH, "height": HEIGHT, "fps": FPS,
        "frames": edit["frames"], "narration_ms": edit["duration_ms"],
        "subtitle_cues": len(edit["captions"]), "audio_video_decoded": True,
    }


def render(brief_path: Path, edit_path: Path, name: str):
    edit = timeline(brief_path, edit_path)
    if edit["status"] == "blocked":
        return edit
    root = brief_path.expanduser().resolve(strict=True).parent
    output = output_directory(root, name)
    tools = local_tools()
    with tempfile.TemporaryDirectory(prefix=".studio-", dir=root) as working:
        stage = Path(working)
        video, captions = compose(tools, root, edit, stage)
        qa = verify_candidate(tools, video, edit)
        report = {
            "status": "candidate-rendered", "rendered": True, "generation_ready": False,
            "release_ready": False, "identity_voice_lip_sync": "manual-review-required",
            "output": name, "files": ["candidate.mp4", "captions.srt", "timeline.json", "result.json"],
            "qa": qa, "network_requests": 0, "paid_calls": 0,
        }
        timeline_file = stage / "timeline.json"
        timeline_file.write_text(json.dumps(edit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result_file = stage / "result.json"
        result_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        publish(output, (video, captions, timeline_file, result_file))
    return report
