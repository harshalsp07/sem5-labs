"""Offline artifact checks; do not need a GPU or a live Excalidraw connection."""

import json
import unittest
from pathlib import Path


OUT = Path(__file__).resolve().parents[1] / "presentation"


class PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = json.loads((OUT / "RouterGuard_Professor.excalidraw").read_text())
        cls.manifest = json.loads((OUT / "manifest.json").read_text())
        cls.facts = json.loads((OUT / "facts.json").read_text())

    def test_native_editable_scene_has_unique_elements_and_21_frames(self):
        self.assertEqual(self.scene["type"], "excalidraw")
        elements = self.scene["elements"]
        ids = {e["id"] for e in elements}
        self.assertEqual(len(ids), len(elements))
        self.assertEqual(sum(e["type"] == "frame" for e in elements), 21)
        self.assertFalse(any(e["type"] == "image" for e in elements))
        for e in elements:
            if e.get("containerId"):
                self.assertIn(e["containerId"], ids)
            if e.get("frameId"):
                self.assertIn(e["frameId"], ids)

    def test_individual_slides_and_previews_exist(self):
        self.assertEqual(self.manifest["frame_count"], 21)
        for slide in self.manifest["slides"]:
            path = OUT / slide["file"]
            self.assertTrue(path.is_file())
            scene = json.loads(path.read_text())
            self.assertEqual(sum(e["type"] == "frame" for e in scene["elements"]), 1)
            self.assertTrue((OUT / slide["preview"]).is_file())

    def test_text_stays_inside_its_frame_and_is_not_tiny(self):
        for slide in self.manifest["slides"]:
            elements = json.loads((OUT / slide["file"]).read_text())["elements"]
            for e in elements:
                if e["type"] == "text":
                    self.assertGreaterEqual(e["fontSize"], 19)
                    self.assertGreaterEqual(e["x"], 0)
                    self.assertGreaterEqual(e["y"], 0)
                    self.assertLessEqual(e["x"] + e["width"], 1442)
                    self.assertLessEqual(e["y"] + e["height"], 960)

    def test_no_smoke_records_are_selected_as_results(self):
        self.assertEqual(set(self.facts), {"sign", "prop", "lb"})
        for record in self.facts.values():
            self.assertNotIn("smoke", record["run_id"].lower())
            self.assertFalse(record["manifest"]["smoke_only"])
            self.assertEqual(record["pruned_eval"]["perplexity"]["tokens"], 102300)

    def test_metrics_support_the_displayed_claims(self):
        sign, prop, lb = (self.facts[k] for k in ("sign", "prop", "lb"))
        saved = sign["summary"]["checkpoint_bytes_saved"]
        after = sign["pruned_eval"]["params"]["checkpoint_bytes"]
        self.assertAlmostEqual(100 * saved / (after + saved), 45.23, places=2)
        self.assertAlmostEqual(prop["summary"]["pruned_ppl_balanced"], 60.2962, places=4)
        for record in (sign, prop):
            self.assertLess(record["balance"]["gini_eval"]["after"], record["balance"]["gini_eval"]["before"])
            self.assertEqual(record["gates"]["gates"]["min_gain_over_frequency_pts"]["status"], "fail")
        self.assertEqual(
            [int(k) for k, v in lb["pruned_removal"]["kept_per_layer"].items() if v == 1],
            [1, 2, 15],
        )
        self.assertIsNone(lb["summary"]["refit_ppl"])
        self.assertTrue(any("refit arm failed" in n for n in lb["summary"]["notes"]))

    def test_presentation_routes_reference_the_right_frames(self):
        titles = {s["number"]: s["title"] for s in self.manifest["slides"]}
        self.assertIn("balance", titles[12])
        self.assertIn("frequency", titles[13])
        self.assertIn("storage", titles[14])
        self.assertIn("layer budgets", titles[15])
        self.assertIn("conclusion", titles[18])
        self.assertIn("Viva", titles[19])
        notes = (OUT / "Presenter_Notes.md").read_text()
        self.assertIn("Frame 19 is the viva appendix", notes)


if __name__ == "__main__":
    unittest.main()
