import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
workflow, director = load("cinematic_workflow"), load("director")

class CinematicTests(unittest.TestCase):
    def fixture(self):
        shot = dict(id="a", start_frame=0, end_frame=48, kind="code",
                    asset="fixture.txt", evidence="fixture.txt", source="synthetic test",
                    license="test-owned", rights_confirmed=True, human_selected=True,
                    anchor_y=.5, match_next=False)
        return dict(version="test", reference_provenance="synthetic", fps=24, total_frames=48,
                    aspect="9:16", anchor_target=.5, anchor_tolerance=.02,
                    cut_gap_tolerance=.03, shots=[shot],
                    quote=dict(id="q", currency="CNY", lines=[], worst_case_minor=0))

    def check(self, manifest):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/"fixture.txt").write_text("synthetic fixture")
            return workflow.audit(manifest, tmp)

    def test_route_preserves_existing_product_gate(self):
        result = director.route("电影感产品宣传片，匹配剪辑")
        stages = {s["stage"] for s in result["stages"]}
        self.assertTrue({"cinematic-reference", "cinematic-audit", "real-ui", "promo-audit"}.issubset(stages))
        self.assertEqual(result["selected"], "bb-video")

    def test_normal_route_not_forced(self):
        self.assertIsNone(director.route("数学公式推导")["cinematic"])

    def test_valid_synthetic_fixture(self):
        result = self.check(self.fixture())
        self.assertEqual(result["status"], "manifest-check-passed")
        self.assertFalse(result["rendered"])

    def test_bad_timeline_anchor_and_path(self):
        x = self.fixture()
        x["shots"][0].update(start_frame=1, anchor_y=.8, asset="../outside")
        result = self.check(x)
        self.assertEqual(result["status"], "blocked")
        self.assertGreaterEqual(len(result["errors"]), 3)

    def test_bad_match_gap(self):
        x = self.fixture()
        x["shots"][0].update(match_next=True, exit_line=[.5,.5,.5])
        x["shots"].append(dict(x["shots"][0], id="b", start_frame=48, end_frame=96,
                               match_next=False, entry_line=[.8,.8,.8]))
        x["total_frames"] = 96
        self.assertTrue(any("match-cut" in e for e in self.check(x)["errors"]))

    def test_cadence(self):
        self.assertAlmostEqual(workflow.cadence_ratio([1]*16), 1)
        self.assertGreater(workflow.cadence_ratio([1,1,1,2]*4), 1.35)
        self.assertIsNone(workflow.cadence_ratio([1,1]))
        x = self.fixture()
        x["shots"][0].update(kind="generated-video", motion_steps_px=[1,1,1,2]*4)
        self.assertTrue(any("cadence" in e for e in self.check(x)["errors"]))

    def test_paid_quote_approval_and_retry_cap(self):
        x = self.fixture()
        x["quote"].update(lines=[dict(provider="test", model="test", output="720p", unit="second",
                                    unit_price_minor=10, units=4, max_retry_units=4)], worst_case_minor=80)
        self.assertEqual(self.check(x)["status"], "blocked")
        x["quote"]["approval"] = dict(quote_id="q", amount_minor=80, human_reference="synthetic test approval")
        self.assertEqual(self.check(x)["status"], "manifest-check-passed")
        x["quote"]["worst_case_minor"] = 40
        self.assertEqual(self.check(x)["status"], "blocked")
