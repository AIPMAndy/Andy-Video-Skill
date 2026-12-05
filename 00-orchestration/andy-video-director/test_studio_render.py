import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import studio_render
from test_studio_edit import fixture, write_edit


def color_clip(target: Path, color, shape, seconds=2):
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-f", "lavfi", "-i", f"color=c={color}:s={shape}:r=30:d={seconds}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(target),
    ], check=True, capture_output=True)


class RenderPathTests(unittest.TestCase):
    def test_output_may_not_escape_or_reuse_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "reviewed").mkdir()
            (root / "dangling").symlink_to(root / "missing")
            for name in ("../other", "/tmp", "reviewed", "dangling", ""):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    studio_render.output_directory(root, name)


class LocalToolTests(unittest.TestCase):
    def test_absent_tools_do_not_start_processes(self):
        with patch.object(studio_render.shutil, "which", return_value=None):
            with patch.object(studio_render, "tool_result") as run:
                report = studio_render.doctor()
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(len(report["blockers"]), 2)
        run.assert_not_called()

    def test_version_is_not_enough_without_required_encoder(self):
        replies = [
            "ffmpeg version fixture", "ffprobe version fixture", "libx264 aac",
            "force_divisible_by reset_sar", "-enable_drefs",
        ]
        with patch.object(studio_render.shutil, "which", side_effect=lambda name: name):
            with patch.object(studio_render, "tool_result", side_effect=replies):
                report = studio_render.doctor()
        self.assertEqual(report["blockers"], ["FFmpeg lacks mov_text"])
        self.assertFalse(report["local_composition_ready"])
        self.assertFalse(report["generation_ready"])


class CandidateVerificationTests(unittest.TestCase):
    def test_caption_gaps_have_no_visible_packet(self):
        packets = [
            {"size": "2", "pts_time": "0", "duration_time": "0.080"},
            {"size": "16", "pts_time": "0.080", "duration_time": "0.600"},
        ]
        cue = {"start_ms": 80, "end_ms": 680}
        studio_render.verify_caption_packets(packets, [cue])
        with self.assertRaisesRegex(ValueError, "subtitle timing"):
            studio_render.verify_caption_packets(packets, [{**cue, "end_ms": 690}])

    def test_video_drift_is_blocking(self):
        streams = [
            {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920,
             "sample_aspect_ratio": "1:1", "pix_fmt": "yuv420p", "nb_frames": "60",
             "avg_frame_rate": "30/1", "duration": "2.000", "start_time": "0"},
            {"codec_type": "audio", "codec_name": "aac", "duration": "2.000", "start_time": "0"},
            {"index": 2, "codec_type": "subtitle", "codec_name": "mov_text"},
        ]
        edit = {"frames": 60, "duration_ms": 2000}
        self.assertEqual(studio_render.verify_streams(streams, edit), 2)
        streams[1]["start_time"] = "0.1"
        with self.assertRaisesRegex(ValueError, "duration"):
            studio_render.verify_streams(streams, edit)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires already-installed FFmpeg and FFprobe")
class OfflineRenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "synthetic"
        self.manifest = fixture(self.root)
        self.brief = self.root / "brief.json"
        (self.root / "assets/fixture.mp4").unlink()
        color_clip(self.root / "assets/fixture.mp4", "red", "320x180")
        color_clip(self.root / "assets/blue.mp4", "blue", "180x320")
        self.manifest["cuts"][1]["video"] = "assets/blue.mp4"

    def test_real_vertical_media_and_selected_subtitles_from_nonpersonal_fixtures(self):
        edit = write_edit(self.root, self.manifest)
        result = studio_render.render(self.brief, edit, "synthetic-candidate")
        path = self.root / result["output"]
        self.assertTrue(result["rendered"])
        self.assertFalse(result["release_ready"])
        self.assertTrue(result["qa"]["audio_video_decoded"])
        self.assertEqual(result["qa"]["subtitle_cues"], 2)
        self.assertEqual(json.loads((path / "result.json").read_text()), result)
        streams = studio_render.probe(shutil.which("ffprobe"), path / "candidate.mp4")["streams"]
        self.assertEqual([s["codec_type"] for s in streams], ["video", "audio", "subtitle"])
        self.assertEqual([s["codec_name"] for s in streams], ["h264", "aac", "mov_text"])
        self.assertEqual((streams[0]["width"], streams[0]["height"], streams[0]["nb_frames"]), (1080, 1920, "61"))
        self.assertIn("非个人夹具", (path / "captions.srt").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((path / "timeline.json").read_text())["frames"], 61)
        with self.assertRaisesRegex(ValueError, "already exists"):
            studio_render.render(self.brief, edit, "synthetic-candidate")

    def test_insufficient_source_fails_without_final_or_staging_directory(self):
        self.manifest["cuts"][1]["source_ms"] = 1700
        edit = write_edit(self.root, self.manifest)
        with self.assertRaisesRegex(ValueError, "insufficient source frames"):
            studio_render.render(self.brief, edit, "too-short")
        self.assertFalse((self.root / "too-short").exists())
        self.assertFalse(list(self.root.glob(".studio-*")))

    def test_failed_output_qa_is_never_published(self):
        edit = write_edit(self.root, self.manifest)
        with patch.object(studio_render, "verify_candidate", side_effect=ValueError("QA blocked")):
            with self.assertRaisesRegex(ValueError, "QA blocked"):
                studio_render.render(self.brief, edit, "bad-qa")
        self.assertFalse((self.root / "bad-qa").exists())
        self.assertFalse(list(self.root.glob(".studio-*")))
