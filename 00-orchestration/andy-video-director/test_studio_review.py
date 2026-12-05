import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import studio_review as review


def sample():
    return {"status": "blocked", "inputs_ready": False, "errors": ["缺少本人授权素材"],
            "storyboard": {"target_seconds": 30, "estimated_seconds": 28.5,
            "scenes": [{"id": i+1, "text": text, "estimated_start": i*7.125,
                        "estimated_seconds": 7.125} for i, text in enumerate([
                "AI 会员不是用来消耗 Token 的，而是用来提高生产力的。",
                "先用真实项目展示一个具体工作流，不用假截图证明效果。",
                "把重复工作交给 AI，把关键判断留给自己。",
                "从一个任务开始，验证节省了多少时间，再决定是否扩大规模。"])]}}


class ReviewTests(unittest.TestCase):
    def test_brand_and_truth(self):
        page = review.review_html(sample())
        for phrase in ("星觉 AI", "¥0", "输入未就绪", "非成片", "待人工核实", "9:16", "行动入口"):
            self.assertIn(phrase, page)
        self.assertNotIn("<script", page)
        self.assertIn("default-src 'none'", page)

    def test_escaping_and_role_override(self):
        report = sample()
        report["storyboard"]["scenes"][0]["text"] = '<img src=x onerror=alert(1)>'
        page = review.review_html(report, {"1": {"role": "核心机制", "source": "<script>alert(1)</script>", "headline": "<b>标题</b>"}})
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("01 / 核心机制", page)
        self.assertIn("&lt;b&gt;标题&lt;/b&gt;", page)

    def test_no_storyboard(self):
        self.assertIn("等待有效文案", review.review_html({"errors": ["invalid"], "storyboard": None}))

    def test_ready_still_not_rendered(self):
        report = {**sample(), "status": "inputs-ready", "inputs_ready": True, "errors": []}
        self.assertIn("素材预检通过，生成未实现", review.review_html(report))

    def test_export_no_overwrite_or_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / ".gitignore").write_text("*\n")
            brief = root / "brief.json"
            brief.write_text("{}")
            fake = SimpleNamespace(load=lambda p: {}, plan=lambda b, r: sample())
            with patch.dict("sys.modules", {"studio": fake}):
                result = review.export(brief)
                self.assertEqual(result["network_requests"], 0)
                self.assertEqual(result["paid_calls"], 0)
                self.assertFalse(result["rendered"])
                with self.assertRaises(FileExistsError):
                    review.export(brief)
                (root / "review.html").unlink()
                other = root / "other.html"
                other.write_text("protected")
                (root / "review.html").symlink_to(other)
                with self.assertRaises(FileExistsError):
                    review.export(brief)
                self.assertEqual(other.read_text(), "protected")


if __name__ == "__main__":
    unittest.main()
