"""Build one connected, handwritten RouterGuard whiteboard (not a slide deck).

    python3 tools/build_excalidraw_sketch.py

Uses the already-recorded presentation/facts.json, Pillow, and Excalidraw's
Virgil font. Downloads the font/license only if they are absent. Optional
RoughJS rendering uses tools/render_excalidraw_sketch.cjs.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import zipfile
from pathlib import Path
from urllib.request import urlopen

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "sketch"
W, H = 5000, 3700
INK, MUTED = "#342e2a", "#70665e"
RED, GREEN, GOLD = "#9b3635", "#436b45", "#8b641e"
PINK, MINT, YELLOW = "#f8dddd", "#def0d8", "#fff1b8"
FONT_URL = "https://raw.githubusercontent.com/excalidraw/excalidraw/master/packages/excalidraw/fonts/Virgil/Virgil-Regular.woff2"
LICENSE_URL = "https://raw.githubusercontent.com/excalidraw/virgil/main/LICENSE.md"
FONT = OUT / "assets" / "Virgil-Regular.woff2"
PREVIEW_FONT = OUT / "assets" / "preview-font" / "Virgil-Regular.ttf"


def assets():
    FONT.parent.mkdir(parents=True, exist_ok=True)
    for path, url in ((FONT, FONT_URL), (FONT.parent / "Virgil-LICENSE.md", LICENSE_URL)):
        if not path.exists():
            path.write_bytes(urlopen(url, timeout=30).read())
    # Pango/librsvg may match a WOFF2 font but still silently render sans-serif.
    # The native Excalidraw file uses built-in Virgil regardless of this preview.
    if not PREVIEW_FONT.exists():
        try:
            from fontTools.ttLib import TTFont

            font = TTFont(FONT)
            font.flavor = None
            PREVIEW_FONT.parent.mkdir(parents=True, exist_ok=True)
            font.save(PREVIEW_FONT)
        except ImportError:
            print("For handwritten PNG/PDF previews, install fontTools[woff]; native scene is unaffected.")


def wrap(text, size, width):
    font = ImageFont.truetype(str(FONT), size)
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = (line + " " + word).strip()
            if line and font.getlength(candidate) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return "\n".join(lines)


class Board:
    def __init__(self):
        self.elements = []
        self.region = "title"

    def add(self, kind, x, y, width, height, **extra):
        eid = f"sketch-{len(self.elements):04d}"
        seed = int(hashlib.sha256(eid.encode()).hexdigest()[:7], 16)
        e = {
            "id": eid, "type": kind, "x": x, "y": y, "width": width, "height": height,
            "angle": 0, "strokeColor": INK, "backgroundColor": "transparent",
            "fillStyle": "hachure", "strokeWidth": 2.6, "strokeStyle": "solid",
            "roughness": 2, "opacity": 100, "groupIds": [], "frameId": None,
            "roundness": None, "seed": seed, "version": 1, "versionNonce": seed + 1,
            "isDeleted": False, "boundElements": None, "updated": 1,
            "link": None, "locked": False, "customData": {"region": self.region}, **extra,
        }
        self.elements.append(e)
        return e

    def text(self, x, y, text, size=38, width=1100, color=INK, angle=0):
        text = wrap(text, size, width)
        font = ImageFont.truetype(str(FONT), size)
        width = max(font.getlength(line) for line in text.split("\n")) + 8
        return self.add(
            "text", x, y, width, len(text.split("\n")) * size * 1.25,
            text=text, originalText=text, fontFamily=1, fontSize=size,
            textAlign="left", verticalAlign="top", lineHeight=1.25,
            autoResize=True, containerId=None, strokeColor=color, angle=angle,
        )

    def rect(self, x, y, w, h, color=INK, fill="transparent", **extra):
        return self.add("rectangle", x, y, w, h, strokeColor=color, backgroundColor=fill, **extra)

    def ellipse(self, x, y, w, h, color=INK, fill="transparent", **extra):
        return self.add("ellipse", x, y, w, h, strokeColor=color, backgroundColor=fill, **extra)

    def path(self, points, color=INK, arrow=False, dashed=False, width=2.8, smooth=False):
        x, y = points[0]
        dx = [p[0] - x for p in points]
        dy = [p[1] - y for p in points]
        return self.add(
            "arrow" if arrow else "line", x, y, max(dx) - min(dx), max(dy) - min(dy),
            points=list(map(list, zip(dx, dy))), strokeColor=color, strokeWidth=width,
            strokeStyle="dashed" if dashed else "solid",
            startArrowhead=None, endArrowhead="arrow" if arrow else None,
            startBinding=None, endBinding=None, lastCommittedPoint=None,
            roundness={"type": 2} if smooth else None,
        )

    def arrow(self, points, color=INK, dashed=False):
        return self.path(points, color, arrow=True, dashed=dashed, smooth=len(points) > 2)

    def free(self, points, color=INK, width=2.8):
        x, y = points[0]
        e = self.add("freedraw", x, y,
                     max(p[0] for p in points) - min(p[0] for p in points),
                     max(p[1] for p in points) - min(p[1] for p in points),
                     points=[[px - x, py - y] for px, py in points],
                     pressures=[], simulatePressure=True, lastCommittedPoint=None,
                     strokeColor=color, strokeWidth=width)
        return e

    def underline(self, x, y, length, color=INK):
        rng = random.Random(f"{x}-{y}")
        return self.free([(x + length * i / 24, y + math.sin(i / 6) * 3 + rng.uniform(-2, 2))
                          for i in range(25)], color, 3.5)

    def ring(self, x, y, w, h, color=INK):
        rng = random.Random(f"{x}-{y}-ring")
        points = []
        for i in range(90):
            a = 2 * math.pi * i / 88
            points.append((x + w / 2 + math.cos(a) * (w / 2 + rng.uniform(-4, 4)),
                           y + h / 2 + math.sin(a) * (h / 2 + rng.uniform(-4, 4))))
        return self.free(points, color)

    def label(self, x, y, w, h, text, size=38, color=INK, fill="transparent", kind="rectangle"):
        shape = self.ellipse(x, y, w, h, color, fill) if kind == "ellipse" else self.rect(x, y, w, h, color, fill)
        content = wrap(text, size, w - 40)
        font = ImageFont.truetype(str(FONT), size)
        tw = max(font.getlength(line) for line in content.split("\n"))
        th = len(content.split("\n")) * size * 1.25
        if th > h - 18:
            raise ValueError(f"Label overflow: {text}")
        t = self.text(x + (w - tw) / 2, y + (h - th) / 2, content, size, w - 40, color)
        t.update(containerId=shape["id"], verticalAlign="middle")
        shape["boundElements"] = [{"id": t["id"], "type": "text"}]
        return shape

    def paper(self, x, y, w, h, color=GOLD):
        self.path([(x, y), (x + w - 50, y), (x + w, y + 50), (x + w, y + h),
                   (x, y + h), (x, y)], color)
        self.path([(x + w - 50, y), (x + w - 50, y + 50), (x + w, y + 50)], color)
        for i in range(4):
            self.path([(x + 28, y + 80 + 35 * i), (x + w - 35, y + 80 + 35 * i)], color, width=1.8)

    def bank(self, x, y, kept=64, cell=38, pitch=55, active=8):
        for i in range(64):
            xx, yy = x + i % 8 * pitch, y + i // 8 * pitch
            exists = i < kept
            self.rect(xx, yy, cell, cell, GREEN if i < active else GOLD if exists else "#c6bcb4",
                      MINT if i < active else YELLOW if exists else "transparent",
                      strokeWidth=2, roughness=1.8,
                      customData={"region": self.region, "expert_bank": True,
                                  "kept": exists, "active_example": i < active})
            if not exists:
                self.path([(xx - 2, yy + 2), (xx + cell + 2, yy + cell - 2)], "#b8aaa2", width=1.8)


def draw(f):
    b = Board()
    b.text(130, 70, "RouterGuard", 112, 1400)
    b.underline(140, 205, 730, RED)
    b.text(150, 240, "Can we remove experts without retraining?", 53, 1600)
    b.text(2110, 90, "Post-hoc research, not a new LLM.\nOLMoE • 8-bit weights • one Kaggle T4", 40, 1500)
    b.text(3920, 85, "A chalk-talk map\nFollow arrows, then zoom in.", 38, 950, MUTED, -0.02)
    b.path([(3920, 220), (4010, 220)], GREEN, width=5)
    b.text(4030, 190, "what worked", 32, 700, GREEN)
    b.path([(3920, 280), (4010, 280)], RED, width=5)
    b.text(4030, 250, "quality cost / failure", 32, 800, RED)

    b.region = "architecture"
    b.text(120, 410, "Start here →", 48, 650, RED, -0.04)
    b.paper(150, 620, 205, 255)
    b.text(155, 925, '"the cat …"', 39, 420)
    for i, token in enumerate(("the", "cat", "…")):
        b.label(420 + 110 * i, 690, 94, 82, token, 31, GOLD, YELLOW)
    b.text(426, 810, "tokens", 38, 340)
    b.arrow([(365, 730), (405, 730)], GOLD)
    b.arrow([(755, 730), (810, 730)], GOLD)
    b.text(790, 350, "16 layers (0–15)", 54, 900)
    b.underline(800, 430, 480, RED)
    b.text(815, 1280, "Layers ≠ experts!", 43, 760, RED, -0.03)
    b.rect(820, 500, 450, 740, INK)
    for yy, layer in ((540, "0"), (695, "1"), (925, "14"), (1080, "15")):
        b.label(850, yy, 390, 110, f"Layer {layer}\nattention + MoE", 34, RED if layer == "1" else INK,
                PINK if layer == "1" else "transparent")
    b.text(1008, 834, "⋮", 61, 100)
    b.arrow([(1045, 1345), (1045, 1400)], GOLD)
    b.label(865, 1410, 360, 110, "output head", 41, GOLD, YELLOW)
    b.arrow([(1045, 1530), (1045, 1580)], GOLD)
    b.label(875, 1595, 340, 105, '"sat" ?', 45, GOLD, kind="ellipse")
    b.text(150, 1160, "~6.9B stored\n~1.3B active / token", 45, 620)
    b.text(145, 1360, "Unused this token\n≠ absent from memory", 41, 600, RED)
    b.arrow([(1275, 750), (1400, 760), (1460, 900)], RED, dashed=True)
    b.text(1280, 600, "zoom into ANY\nMoE block", 39, 650, RED, -0.04)

    b.region = "calibration"
    b.text(1600, 350, "First, calibrate a tiny bias", 56, 1500, GREEN)
    b.underline(1605, 435, 1100, GREEN)
    b.paper(1610, 485, 285, 245, GREEN)
    b.text(1602, 760, "WikiText train\n200 × 1,024 tokens", 35, 650, GREEN)
    b.arrow([(1910, 600), (1990, 600)], GREEN)
    for i, value in enumerate((115, 45, 150, 70, 120)):
        b.rect(2010 + i * 54, 700 - value, 29, value, GREEN, MINT)
    b.text(1990, 750, "count assignments", 35, 520, GREEN)
    b.arrow([(2295, 600), (2390, 600)], GREEN)
    b.label(2405, 505, 500, 200, "underused? boost\nbusy? penalize\nfreeze b afterwards", 40, GREEN, MINT)
    b.text(3030, 350, "No backward pass.\nNo expert-weight training.", 40, 1000, GREEN, 0.02)
    b.text(3040, 490, "sign: fixed direction step\nproportional: scale by load gap", 34, 1000, GREEN)
    b.text(3035, 620, "b += u · sign(mean − count)\nor u · (mean − count)/(mean + ε)", 32, 1050)
    b.text(3035, 730, "u = 0.001 • proportional is not clipped", 29, 1100, MUTED)
    b.arrow([(2550, 715), (2545, 790), (2370, 860), (2320, 910)], GREEN)

    b.region = "routing"
    b.text(1510, 890, "inside the model", 53, 1100)
    b.label(1495, 1030, 110, 110, "h", 46, INK, kind="ellipse")
    b.arrow([(1615, 1085), (1705, 1085)])
    b.label(1720, 1010, 280, 150, "router\nscores s", 41, INK, YELLOW)
    b.arrow([(2008, 1075), (2088, 1030)])
    b.label(2100, 930, 410, 170, "pick top-8\nusing s + b", 43, GREEN, MINT)
    b.arrow([(2518, 1020), (2608, 1020)], GREEN)
    b.text(2640, 900, "64 experts / layer", 43, 700)
    b.bank(2650, 990, 64, 37, 55)
    b.text(3100, 1050, "8 run for this token", 38, 620, GREEN)
    b.text(3100, 1160, "56 still take storage", 36, 650, RED)
    b.text(2645, 1460, "example IDs, not measured token routes", 28, 940, MUTED)
    b.arrow([(1930, 1170), (1935, 1370), (2090, 1370)], GOLD)
    b.label(2100, 1290, 410, 150, "mixing scores:\nORIGINAL s", 41, GOLD, YELLOW)
    b.arrow([(2845, 1430), (2845, 1530)])
    b.label(2660, 1545, 450, 125, "weighted sum", 42, INK, kind="ellipse")
    b.arrow([(2518, 1370), (2575, 1440), (2635, 1575)], GOLD)
    b.arrow([(2295, 1110), (2310, 1180), (2400, 1270)], GREEN, dashed=True)
    b.text(2090, 1500, "bias chooses WHO,\nnot their mixing scores", 35, 600, RED, -0.025)
    b.text(2670, 1730, "h_next → remaining layers\nnot the final word yet", 33, 850)
    b.arrow([(2925, 1680), (2925, 1720)])

    b.region = "pruning"
    b.text(3670, 865, "Then: remove redundant experts?", 50, 1250, RED)
    b.underline(3675, 945, 1120, RED)
    b.arrow([(3450, 1230), (3550, 1260), (3640, 1210)], RED)
    b.bank(3680, 1040, 64, 30, 43)
    b.bank(4320, 1040, 32, 30, 43)
    b.text(3675, 1425, "64 stored / top-8", 35, 560)
    b.text(4300, 1425, "32 stored / top-8", 35, 620)
    b.arrow([(4040, 1190), (4270, 1190)], RED)
    b.text(4060, 1270, "remove 50%", 32, 450, RED)
    # Scissors doodle; no bitmap illustration.
    b.ellipse(4080, 1030, 50, 60, RED)
    b.ellipse(4140, 1030, 50, 60, RED)
    b.path([(4110, 1085), (4200, 1140)], RED)
    b.path([(4165, 1085), (4090, 1145)], RED)
    b.text(3680, 1535, "25% removal → 48 experts per layer\n50% uniform → 32 per layer\nDepth stays 16; attention is unchanged.", 37, 1180)
    b.text(3700, 1750, "Delete expert modules + matching gate rows.\nRe-index b; optionally recalibrate it.", 34, 1180, RED)

    b.region = "similarity"
    b.text(150, 1910, "How do we decide what to remove?", 53, 1700)
    b.underline(160, 1995, 1310, INK)
    b.label(160, 2080, 270, 105, "same h", 43, GOLD, YELLOW, kind="ellipse")
    for y, label in ((2070, "Expert A"), (2250, "Expert B")):
        b.label(560, y, 340, 105, label, 40)
        b.arrow([(440, 2140), (550, y + 50)], GOLD)
        b.path([(930, y + 45), (960, y + 20), (990, y + 70), (1020, y + 30),
                (1050, y + 65), (1080, y + 45)], GOLD, smooth=True)
    b.text(1165, 2100, "mean-center outputs\n+ cosine similarity", 40, 790)
    b.text(1175, 2250, "similar ≠ safely removable!", 37, 900, RED, -0.025)
    b.arrow([(1100, 2140), (1150, 2140)])
    b.arrow([(1100, 2300), (1150, 2210)])
    b.text(170, 2430, "Greedy: low uniqueness + utilization → remove → recompute", 38, 1740)
    b.text(170, 2530, "Compare original vs biased routing;\nrandom (seeds 42, 123), frequency, redundancy;\n25% and 50% removed.", 38, 1450)
    b.paper(1670, 2400, 275, 240, GOLD)
    b.text(1590, 2700, "held-out test\n100 × 1,024 inputs\n102,300 prediction targets", 32, 700)
    b.arrow([(1980, 2530), (2190, 2420)], GOLD)

    b.region = "balance-result"
    b.text(2200, 1970, "What actually happened?", 57, 1450)
    b.underline(2205, 2055, 1200, INK)
    sb, pb = f["sign"]["balance"], f["prop"]["balance"]
    b.ring(2180, 2140, 1080, 500, GREEN)
    b.text(2380, 2220, "Balance transfers!", 56, 1000, GREEN)
    b.text(2330, 2310, f"Gini {sb['gini_eval']['before']:.4f}\n→ {sb['gini_eval']['after']:.4f} sign\n→ {pb['gini_eval']['after']:.4f} proportional", 47, 1000, GREEN)
    b.text(2315, 2515, "lower = more even expert usage", 32, 1000, GREEN)
    b.arrow([(2730, 1875), (2730, 1940)], GREEN)
    b.text(2200, 2710, f"mean KL: {sb['kl_mean_nats']:.5f} / {pb['kl_mean_nats']:.5f}\nThe 0.05 guard checks the MEAN,\nnot every individual layer.", 35, 1120, MUTED)

    b.region = "quality-result"
    sign, prop, lb = (f[k] for k in ("sign", "prop", "lb"))
    b.text(3530, 2050, "Smaller… but much worse predictions", 48, 1370, RED)
    b.underline(3540, 2130, 1200, RED)
    for y, label, ppl, color in (
        (2280, "unpruned", sign["summary"]["baseline_ppl"], INK),
        (2440, "sign + bias", sign["summary"]["pruned_ppl_balanced"], RED),
        (2600, "prop. + bias", prop["summary"]["pruned_ppl_balanced"], GOLD),
    ):
        b.text(3540, y - 55, label, 35, 550, color)
        b.rect(3880, y - 45, ppl * 9, 54, color, PINK if color == RED else YELLOW)
        b.text(3885 + ppl * 9, y - 55, f" {ppl:.2f}", 36, 300, color)
    b.text(3540, 2695, "PPL ↑ = worse. Physical 50% redundancy arms.\nRefit only nudged them to 69.57 / 60.00.", 33, 1280)
    b.arrow([(4410, 1855), (4540, 1960), (4400, 2015)], RED)

    b.region = "storage-result"
    saved = sign["summary"]["checkpoint_bytes_saved"]
    after = sign["pruned_eval"]["params"]["checkpoint_bytes"]
    before = saved + after
    b.text(170, 2820, "Frequency beat our redundancy ranking.", 45, 1750, RED)
    b.text(170, 2915, "50% sign / mask PPL:\nfrequency 46.14 < redundancy 70.17\ngain = −24.03 (needed at least +1.00)", 38, 1630)
    b.underline(180, 3100, 1000, RED)
    b.text(2220, 3000, f"{100*saved/before:.2f}% fewer tensor bytes", 52, 1250, GREEN)
    for x, count, label in ((2260, 6, f"{before/2**30:.3f} GiB"), (2760, 3, f"{after/2**30:.3f} GiB")):
        for i in range(count):
            b.rect(x + i * 5, 3310 - i * 32, 240, 32, GOLD, YELLOW)
        b.text(x, 3370, label, 39, 450)
    b.arrow([(2550, 3240), (2705, 3270)], GREEN)
    b.text(2180, 3485, "state_dict tensor-byte proxy,\nnot checkpoint-file size or peak VRAM", 32, 1250, MUTED)

    b.region = "failure"
    b.ring(3540, 2870, 1290, 610, RED)
    b.text(3890, 2960, "Layer-budget failure", 52, 1100, RED)
    b.text(3680, 3035, "layers 1, 2, 15 → 1 expert each\n(top-8 clamped to top-1!)", 38, 1100, RED)
    b.text(3680, 3170, f"PPL ≈ {lb['summary']['pruned_ppl_balanced']:,.1f}\nRefit failed: unequal count-vector shapes.", 36, 1100, RED)
    b.text(3670, 3320, "Next: capacity floors + stable budgets.", 34, 1150)
    b.arrow([(4460, 2780), (4470, 2850)], RED)

    b.region = "conclusion"
    b.text(170, 3220, "The honest answer:", 50, 1700)
    b.text(170, 3320, "Balancing works.\nOur pruning heuristic does NOT\nyet preserve model quality.", 49, 1720, RED)
    b.underline(190, 3550, 1330, RED)
    b.text(3540, 3580, "No matched unpruned MMLU/throughput baseline:\nno accuracy-retention or generation-speedup claim.", 29, 1360, MUTED)
    return b


def notes(f):
    return """# RouterGuard — sketch whiteboard

This is **one connected chalk-talk canvas**, not a set of slides. No frames,
page numbers, tables or slide backgrounds. Text uses Excalidraw's handwritten
Virgil font; diagrams use rough strokes, hachure fills and editable freehand marks.

## Open it
At https://excalidraw.com choose Menu → Open → `RouterGuard_Sketch.excalidraw`.
Start at “Start here” on the left. Pan and zoom instead of advancing slides.
The full-map PNG/SVG/PDF are reference previews, not the editable original.

## Talk through it (about 5–7 minutes)
1. **Left, model tower:** explain total vs active parameters. All 16 layers
   remain. We touch each layer's MoE router/expert bank, not attention or depth.
2. **Upper green branch:** calibrate biases using train tokens and assignment
   counts, without gradients. Freeze them for held-out evaluation.
3. **Middle, routing:** selection uses `s+b`, while mixing draws scores from the
   original `s` under native normalization. The bank sketches show 64 stored
   experts with eight active for an illustrative token; expert IDs are schematic.
4. **Right, scissors:** physically remove expert modules and corresponding gate
   rows. Uniform 25% pruning keeps 48; uniform 50% keeps 32. Top-8 is unchanged
   for those uniform models. Bias vectors must be re-indexed; refit is optional.
5. **Lower left, expert comparison:** compare outputs on shared inputs, mean-center,
   compute cosine, and greedily remove/recompute with utilization as a secondary
   signal. All experts run for this calibration analysis, unlike sparse inference.
6. **Lower middle/right, evidence:** Gini improves, but frequency beats redundancy.
   Uniform arms save 45.23% counted tensor bytes and suffer poor perplexity.
   The uneven layer-budget variant collapses three layers and its refit fails.
7. **Bottom-left, conclusion:** useful controlled research, not a deployment-ready
   compressor. Propose capacity floors, stronger importance signals and broader
   held-out validation as new experiments.

## Important qualifications
- Calibration: WikiText train, 200 × 1,024 inputs. Test: 100 × 1,024 inputs,
  giving 102,300 next-token prediction targets. Smoke data is not evidence.
- The tiny expert cells and token paths are illustrations, not observed routes.
- The proportional update is `u*(mean-count)/(mean+epsilon)`, without clipping.
- Sign mean layer KL is 0.04464, but its max is 0.06937; the implemented 0.05
  gate checks the mean. Proportional mean/max are 0.01735/0.03889.
- The frequency 46.14 vs redundancy 70.17 comparison is **mask simulation**.
  Physical-model bars instead show 15.27 baseline, 70.17 sign + bias and 60.30
  proportional + bias. The unrounded mask/physical numbers differ slightly.
- Sign and proportional physical refit PPL are 69.5742 and 59.9987. Layer-budget
  PPL is 73,744.8 under the sliced selection bias; no refit PPL was produced.
- 45.23% is relative to the same 8-bit baseline and counts state-dict tensor bytes,
  not a measured saved checkpoint file or allocator/peak VRAM.
- MMLU/forward throughput were measured on pruned models without selection bias,
  before refit, with no matched unpruned baseline. No speedup or retention claim.
- Merging and Qwen were not executed in these three selected configurations.
- `../Presenter_Notes.md` supplies detailed viva questions; `../facts.json`
  preserves exact metrics, selected run IDs and archive names.

## Rebuild
From the repository root: `python3 tools/build_excalidraw_sketch.py`.
Pillow is required. The first build downloads Virgil and its SIL Open Font License
if absent. Native `.excalidraw` creation does not need Node or RoughJS.

For optional rough-stroke previews, install RoughJS outside the project:
`npm install --prefix /tmp/opencode/routerguard-sketch-tools roughjs@4.6.6`
and rebuild. `rsvg-convert` creates PNG/PDF if available. A TTF copy of Virgil
is bundled for Pango; recreating it requires `fontTools[woff]`. The preview renderer
uses a process-local font configuration, not a global font installation.

The older slide deck is left untouched.
"""


def validate(b):
    ids = {e["id"] for e in b.elements}
    assert len(ids) == len(b.elements)
    assert not any(e["type"] in ("frame", "image") for e in b.elements)
    for e in b.elements:
        if e["type"] == "text":
            assert e["fontFamily"] == 1 and e["fontSize"] >= 28
            assert e["x"] >= 0 and e["y"] >= 0, e["id"]
            assert e["x"] + e["width"] <= W and e["y"] + e["height"] <= H, e["text"]
        if e.get("containerId"):
            assert e["containerId"] in ids


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assets()
    f = json.loads((ROOT / "presentation" / "facts.json").read_text())
    b = draw(f)
    validate(b)
    scene = {
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
        "elements": b.elements, "files": {},
        "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None,
                     "scrollX": 60, "scrollY": 60, "zoom": {"value": 0.22},
                     "currentItemFontFamily": 1, "currentItemRoughness": 2},
    }
    target = OUT / "RouterGuard_Sketch.excalidraw"
    target.write_text(json.dumps(scene, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "Sketch_Walkthrough.md").write_text(notes(f), encoding="utf-8")
    tool_dir = Path(os.environ.get("ROUTERGUARD_SKETCH_TOOLS", "/tmp/opencode/routerguard-sketch-tools"))
    if (tool_dir / "node_modules/roughjs").exists() and shutil.which("node"):
        subprocess.run(["node", str(ROOT / "tools/render_excalidraw_sketch.cjs"),
                        str(target), str(OUT / "RouterGuard_Sketch.svg"), str(tool_dir)], check=True)
        if shutil.which("rsvg-convert"):
            # Font lookup affects only these renderer child processes.
            config = tool_dir / "fontconfig-sketch.xml"
            config.write_text(
                '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                f'<dir>{PREVIEW_FONT.parent if PREVIEW_FONT.exists() else FONT.parent}</dir>'
                '<include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
                f'<cachedir>{tool_dir / "font-cache"}</cachedir></fontconfig>')
            env = {**os.environ, "FONTCONFIG_FILE": str(config)}
            for ext, flags in (("png", ["-w", "3500"]), ("pdf", ["-f", "pdf"])):
                subprocess.run(["rsvg-convert", *flags, "-o", str(OUT / f"RouterGuard_Sketch.{ext}"),
                                str(OUT / "RouterGuard_Sketch.svg")], check=True, env=env)
    archive = OUT / "RouterGuard_Sketch_Pack.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(OUT.rglob("*")):
            if path.is_file() and path != archive:
                z.write(path, path.relative_to(OUT))
    print(f"One editable whiteboard: {len(b.elements)} elements, no frames or raster images.")
    print(target)
    print(archive)


if __name__ == "__main__":
    main()
