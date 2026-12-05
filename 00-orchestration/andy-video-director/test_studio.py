import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import studio


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "private"
        studio.init(self.root)
        self.brief = studio.load(self.root / "brief.json")
        self.brief["script"] = "今天分享一个真实案例。先打开官网，然后展示结果！" * 4

    def consent(self):
        self.brief["consent"] = {key: True for key in studio.CONSENTS}

    def assets(self):
        (self.root / "assets/portrait.jpg").write_bytes(b"\xff\xd8\xfffixture")
        with wave.open(str(self.root / "assets/voice.wav"), "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            audio.writeframes(b"\x00\x00" * 80000)

    def test_defaults_and_no_overwrite(self):
        self.assertEqual(self.brief["aspect"], "9:16")
        self.assertEqual(self.brief["voice_mode"], "authorized_self_clone")
        self.assertFalse(any(self.brief["consent"].values()))
        self.assertTrue((self.root / ".gitignore").is_file())
        with self.assertRaises(FileExistsError):
            studio.init(self.root)

    def test_consent_gate_does_not_read_assets(self):
        with patch.object(studio, "private_asset", side_effect=AssertionError("must not read")):
            result = studio.preflight(self.brief, self.root)
        self.assertFalse(result["inputs_ready"])
        self.assertEqual(result["assets"], {})

    def test_missing_assets(self):
        self.consent()
        result = studio.preflight(self.brief, self.root)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["errors"]), 2)

    def test_valid_synthetic_inputs_not_generation(self):
        self.consent()
        self.assets()
        result = studio.preflight(self.brief, self.root)
        self.assertTrue(result["inputs_ready"])
        self.assertFalse(result["generation_ready"])
        self.assertFalse(result["rendered"])
        self.assertEqual(result["paid_calls"], 0)
        self.assertEqual(result["network_requests"], 0)

    def test_budget_and_network_fail_closed(self):
        self.consent()
        for key, value in (("budget_cents", 1), ("budget_cents", False), ("network_allowed", True)):
            brief = {**self.brief, key: value}
            with patch.object(studio, "private_asset", side_effect=AssertionError("must not read")):
                self.assertFalse(studio.preflight(brief, self.root)["inputs_ready"])

    def test_path_escape_and_symlink(self):
        outside = self.root.parent / "outside.jpg"
        outside.write_bytes(b"\xff\xd8\xfffixture")
        (self.root / "assets/link.jpg").symlink_to(outside)
        for path in (str(outside), "../outside.jpg", "assets/link.jpg"):
            with self.assertRaises(ValueError):
                studio.private_asset(self.root, path)

    def test_wrong_media(self):
        self.consent()
        for name in ("portrait.jpg", "voice.wav"):
            (self.root / "assets" / name).write_text("invalid")
        self.assertFalse(studio.preflight(self.brief, self.root)["inputs_ready"])

    def test_truncated_voice(self):
        self.consent()
        self.assets()
        path = self.root / "assets/voice.wav"
        path.write_bytes(path.read_bytes()[:100])
        self.assertFalse(studio.preflight(self.brief, self.root)["inputs_ready"])

    def test_storyboard_continuous_estimates(self):
        result = studio.plan(self.brief, self.root)
        board = result["storyboard"]
        self.assertEqual((board["width"], board["height"]), (1080, 1920))
        self.assertEqual("".join(s["text"] for s in board["scenes"]), self.brief["script"])
        end = 0
        for scene in board["scenes"]:
            self.assertAlmostEqual(scene["estimated_start"], end)
            self.assertLessEqual(scene["estimated_seconds"], 12)
            self.assertEqual(scene["caption_timing"], "pending_measured_audio")
            end += scene["estimated_seconds"]
        self.assertAlmostEqual(board["estimated_seconds"], end)
        self.assertFalse(result["rendered"])

    def test_invalid_config_no_storyboard(self):
        for key, value in (("aspect", "16:9"), ("identity", "celebrity"), ("target_seconds", True), ("script", "")):
            with patch.object(studio, "private_asset", side_effect=AssertionError("must not read")):
                self.assertIsNone(studio.plan({**self.brief, key: value}, self.root)["storyboard"])

    def test_long_chunk_and_punctuation(self):
        script = "字" * 130 + "！？？"
        parts = studio.chunks(script)
        self.assertTrue(all(0 < len(x) <= 48 for x in parts))
        self.assertEqual("".join(parts), script)


if __name__ == "__main__":
    unittest.main()
