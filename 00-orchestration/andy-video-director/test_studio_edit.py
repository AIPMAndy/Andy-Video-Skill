import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import studio
import studio_edit


def wav(path, frames, rate=16000):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(b"\x00\x00" * frames)


def fixture(root: Path):
    """Only non-personal fixture bytes; portrait and voice are gate test inputs."""
    studio.init(root)
    brief = studio.template()
    brief.update(script="合成素材测试。", consent=dict.fromkeys(studio.CONSENTS, True))
    (root / "brief.json").write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    (root / "assets/portrait.jpg").write_bytes(b"\xff\xd8\xff fixture")
    wav(root / "assets/voice.wav", 80000)
    wav(root / "assets/narration.wav", 32001)
    (root / "assets/fixture.mp4").write_bytes(b"timeline fixture")
    manifest = {
        "narration": "assets/narration.wav",
        "cuts": [
            {"at_ms": 0, "source_ms": 125, "video": "assets/fixture.mp4"},
            {"at_ms": 750, "source_ms": 0, "video": "assets/fixture.mp4"},
        ],
        "captions": [
            {"start_ms": 80, "end_ms": 680, "text": "非个人夹具"},
            {"start_ms": 760, "end_ms": 2000, "text": "本地测试\n用于质检"},
        ],
    }
    return manifest


def write_edit(root, manifest, filename="edit.json"):
    (root / filename).write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return Path(filename)


class TimelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.manifest = fixture(self.root)

    def timeline(self):
        edit = write_edit(self.root, self.manifest)
        return studio_edit.timeline(self.root / "brief.json", edit)

    def test_narration_drives_cut_lengths_and_srt(self):
        report = self.timeline()
        self.assertEqual(report["status"], "timeline-ready")
        self.assertEqual(report["duration_ms"], 2000)
        self.assertEqual(report["frames"], 61)
        self.assertEqual([c["frames"] for c in report["cuts"]], [23, 38])
        self.assertIn("00:00:00,760 --> 00:00:02,000\n本地测试\n用于质检", studio_edit.srt(report["captions"]))
        self.assertFalse(report["rendered"])

    def test_same_output_frame_rejected(self):
        self.manifest["cuts"][1]["at_ms"] = 1
        with self.assertRaisesRegex(ValueError, "increase by output frame"):
            self.timeline()

    def test_overlapping_or_out_of_bounds_caption_rejected(self):
        for change in ({"start_ms": 679}, {"end_ms": 2001}, {"text": "ex\n\ntra"}):
            with self.subTest(change=change):
                original = self.manifest["captions"][1]
                self.manifest["captions"][1] = {**original, **change}
                with self.assertRaises(ValueError):
                    self.timeline()
                self.manifest["captions"][1] = original

    def test_clips_must_stay_local(self):
        self.manifest["cuts"][0]["video"] = "../elsewhere.mp4"
        with self.assertRaisesRegex(ValueError, "inside project"):
            self.timeline()

    def test_disabled_consent_stops_before_edit_access(self):
        brief = studio.template()
        brief["script"] = "合成素材测试"
        (self.root / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
        with patch.object(studio_edit, "project_asset") as access:
            self.assertEqual(self.timeline()["status"], "blocked")
            access.assert_not_called()

    def test_truncated_narration_rejected(self):
        narration = self.root / self.manifest["narration"]
        narration.write_bytes(narration.read_bytes()[:-2])
        with self.assertRaisesRegex(ValueError, "truncated"):
            self.timeline()
