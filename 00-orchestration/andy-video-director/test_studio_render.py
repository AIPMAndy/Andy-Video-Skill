import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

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
