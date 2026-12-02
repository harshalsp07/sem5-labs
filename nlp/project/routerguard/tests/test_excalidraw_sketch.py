"""Checks for the continuous, handwritten sketch rather than a slide deck."""

import json
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "sketch"


class SketchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = json.loads((OUT / "RouterGuard_Sketch.excalidraw").read_text())
        cls.elements = cls.scene["elements"]
        cls.texts = [e for e in cls.elements if e["type"] == "text"]
        cls.content = "\n".join(e["text"] for e in cls.texts)
        cls.facts = json.loads((ROOT / "presentation/facts.json").read_text())

    def test_one_native_canvas_without_slide_frames_or_images(self):
        self.assertEqual(self.scene["type"], "excalidraw")
        self.assertFalse(any(e["type"] in ("frame", "image") for e in self.elements))
        self.assertTrue(all(e["frameId"] is None for e in self.elements))
        self.assertGreater(sum(e["type"] == "freedraw" for e in self.elements), 5)
        self.assertGreater(sum(e["type"] == "arrow" for e in self.elements), 20)

    def test_actual_handwritten_font_and_rough_hachure_shapes(self):
        self.assertTrue(all(e["fontFamily"] == 1 for e in self.texts))
        self.assertTrue(all(e["fontSize"] >= 28 for e in self.texts))
        shapes = [e for e in self.elements if e["type"] in ("rectangle", "ellipse")]
        self.assertTrue(all(e["roughness"] >= 1.8 for e in shapes))
        self.assertTrue(all(e["fillStyle"] == "hachure" for e in shapes))

    def test_unique_ids_and_valid_bound_text(self):
        ids = {e["id"] for e in self.elements}
        self.assertEqual(len(ids), len(self.elements))
        for e in self.texts:
            if e.get("containerId"):
                self.assertIn(e["containerId"], ids)
        for e in self.elements:
            for bound in e.get("boundElements") or []:
                self.assertIn(bound["id"], ids)

    def test_three_expert_banks_have_correct_capacity_and_activation(self):
        banks = [e for e in self.elements if e.get("customData", {}).get("expert_bank")]
        self.assertEqual(len(banks), 3 * 64)
        for offset, retained in ((0, 64), (64, 64), (128, 32)):
            bank = banks[offset:offset + 64]
            self.assertEqual(sum(e["customData"]["kept"] for e in bank), retained)
            self.assertEqual(sum(e["customData"]["active_example"] for e in bank), 8)

    def test_no_text_overlaps_or_leaves_canvas(self):
        for i, a in enumerate(self.texts):
            self.assertGreaterEqual(a["x"], 0)
            self.assertGreaterEqual(a["y"], 0)
            self.assertLessEqual(a["x"] + a["width"], 5000)
            self.assertLessEqual(a["y"] + a["height"], 3700)
            for b in self.texts[i + 1:]:
                width = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
                height = min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"])
                self.assertFalse(width > 8 and height > 8, (a["text"], b["text"]))

    def test_results_and_caveats_are_kept(self):
        for key in ("sign", "prop"):
            after = self.facts[key]["balance"]["gini_eval"]["after"]
            self.assertIn(f"{after:.4f}", self.content)
        ppl = self.facts["lb"]["summary"]["pruned_ppl_balanced"]
        self.assertIn(f"{ppl:,.1f}", self.content)
        for phrase in ("45.23%", "ORIGINAL s", "Layers ≠ experts", "not clipped",
                       "Refit failed", "guard checks the MEAN", "no accuracy-retention"):
            self.assertIn(phrase, self.content)

    def test_pack_and_walkthrough(self):
        with zipfile.ZipFile(OUT / "RouterGuard_Sketch_Pack.zip") as z:
            self.assertIsNone(z.testzip())
            for filename in ("RouterGuard_Sketch.excalidraw", "Sketch_Walkthrough.md",
                             "assets/Virgil-LICENSE.md"):
                self.assertIn(filename, z.namelist())
        self.assertIn("one connected chalk-talk canvas", (OUT / "Sketch_Walkthrough.md").read_text())


if __name__ == "__main__":
    unittest.main()
