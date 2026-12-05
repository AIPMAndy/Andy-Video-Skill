"""Measured narration, cut points and subtitles for local Studio projects."""
from __future__ import annotations

import wave
from pathlib import Path

import studio

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def project_asset(root: Path, value, field: str, suffixes):
    try:
        path = studio.private_asset(root, value)
    except (ValueError, OSError, RuntimeError) as exc:
        raise ValueError(f"{field}: {exc if isinstance(exc, ValueError) else 'unreadable local asset'}") from None
    if path.suffix.lower() not in suffixes:
        raise ValueError(f"{field}: expected {' or '.join(suffixes)}")
    return path


def narration_length(path: Path):
    try:
        with wave.open(str(path), "rb") as audio:
            rate, frames = audio.getframerate(), audio.getnframes()
            channels, width = audio.getnchannels(), audio.getsampwidth()
            if rate < 16000 or width != 2 or channels not in (1, 2):
                raise ValueError("narration must be 16-bit PCM WAV, >=16 kHz, mono or stereo")
            if not rate <= frames <= 60 * rate:
                raise ValueError("narration must contain 1–60 seconds of audio")
            remaining = frames
            while remaining:
                count = min(remaining, 65536)
                if len(audio.readframes(count)) != count * channels * width:
                    raise ValueError("narration PCM is truncated")
                remaining -= count
    except (wave.Error, EOFError):
        raise ValueError("narration must be a readable PCM WAV") from None
    return frames * 1000 // rate, (frames * FPS + rate - 1) // rate


def milliseconds(entry, key, label):
    value = entry.get(key)
    if type(value) is not int or value < 0:
        raise ValueError(f"{label}.{key} must be a nonnegative integer in milliseconds")
    return value


def cut_list(entries, root: Path, duration_ms: int, total_frames: int):
    if not isinstance(entries, list) or not entries:
        raise ValueError("cuts must contain at least one video cut")
    cuts = []
    last_frame = -1
    for index, entry in enumerate(entries, 1):
        label = f"cuts[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be an object")
        at_ms = milliseconds(entry, "at_ms", label)
        source_ms = milliseconds(entry, "source_ms", label)
        frame = (at_ms * FPS + 500) // 1000
        if (index == 1 and at_ms != 0) or frame <= last_frame or at_ms >= duration_ms or frame >= total_frames:
            raise ValueError(f"{label}.at_ms must start at zero and increase by output frame within narration")
        video = project_asset(root, entry.get("video"), label + ".video", (".mp4", ".mov"))
        cuts.append({
            "video": video.relative_to(root).as_posix(), "source_ms": source_ms,
            "start_frame": frame,
        })
        last_frame = frame
    for cut, following in zip(cuts, cuts[1:] + [{"start_frame": total_frames}]):
        cut["frames"] = following["start_frame"] - cut["start_frame"]
    return cuts


def caption_list(entries, duration_ms: int):
    if not isinstance(entries, list) or not entries:
        raise ValueError("captions must contain at least one measured cue")
    captions = []
    previous_end = 0
    for index, entry in enumerate(entries, 1):
        label = f"captions[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be an object")
        start = milliseconds(entry, "start_ms", label)
        end = milliseconds(entry, "end_ms", label)
        text = entry.get("text")
        if not previous_end <= start < end <= duration_ms:
            raise ValueError(f"{label} times must be ordered, nonoverlapping and within narration")
        if (
            not isinstance(text, str) or "\r" in text or "\x00" in text
            or any(not line.strip() for line in text.split("\n"))
        ):
            raise ValueError(f"{label}.text must contain subtitle text without blank lines or control characters")
        captions.append({"start_ms": start, "end_ms": end, "text": text})
        previous_end = end
    return captions


def timecode(ms: int):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"


def srt(captions):
    return "".join(
        f"{index}\n{timecode(cue['start_ms'])} --> {timecode(cue['end_ms'])}\n{cue['text']}\n\n"
        for index, cue in enumerate(captions, 1)
    )


def timeline(brief_path: Path, edit_path: Path):
    brief_path = brief_path.expanduser().resolve(strict=True)
    root = brief_path.parent
    report = studio.preflight(studio.load(brief_path), root)
    if not report["inputs_ready"]:
        return report
    manifest = project_asset(root, edit_path.as_posix(), "edit", (".json",))
    edit = studio.load(manifest)
    narration = project_asset(root, edit.get("narration"), "narration", (".wav",))
    duration_ms, frames = narration_length(narration)
    return {
        "status": "timeline-ready", "generation_ready": False, "rendered": False,
        "width": WIDTH, "height": HEIGHT, "fps": FPS, "frames": frames,
        "duration_ms": duration_ms, "narration": narration.relative_to(root).as_posix(),
        "cuts": cut_list(edit.get("cuts"), root, duration_ms, frames),
        "captions": caption_list(edit.get("captions"), duration_ms),
        "network_requests": 0, "paid_calls": 0,
    }
