"""Build a second, figure-rich RouterGuard whiteboard: the complete pipeline.

    python3 tools/build_excalidraw_pipeline_sketch.py

Unlike tools/build_excalidraw_sketch.py (pure vector, no raster), this board
embeds the nine data figures from the LaTeX report (report/figures_full/*.png)
as real Excalidraw image elements, laid out as one end-to-end pipeline:
setup -> calibration -> guardrail -> ablation -> routing -> materialization,
then the evidence wall, the arm-C post-mortem, the registered gates and the
verdict. The original sketch and its builder are left untouched.

Outputs (in presentation/sketch/):
  RouterGuard_Pipeline_Sketch.excalidraw   editable board (Virgil, images embedded)
  RouterGuard_Pipeline_Sketch.svg/.png     flat preview renders (librsvg)
  Pipeline_Sketch_Walkthrough.md           talking notes
  RouterGuard_Pipeline_Sketch_Pack.zip     the new files bundled
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from PIL import Image, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "sketch"
FIGS = ROOT / "report" / "figures_full"
INK, MUTED = "#342e2a", "#70665e"
RED, GREEN, GOLD = "#9b3635", "#436b45", "#8b641e"
PINK, MINT, YELLOW = "#f8dddd", "#def0d8", "#fff1b8"
WHITE, TAN, GRAYCELL = "#ffffff", "#b8aaa2", "#c6bcb4"
FONT_CANDIDATES = [OUT / "assets" / "preview-font" / "Virgil-Regular.ttf",
                   OUT / "assets" / "Virgil-Regular.woff2"]
W = 7000  # height is decided by the content


def font_path() -> Path:
    for p in FONT_CANDIDATES:
        if p.exists():
            return p
    raise SystemExit("Virgil font asset missing - run tools/build_excalidraw_sketch.py once first.")


FONT_FILE = font_path()
_font_cache: dict[int, ImageFont.FreeTypeFont] = {}


def measure(text: str, size: int) -> float:
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(str(FONT_FILE), size)
    return _font_cache[size].getlength(text)


def wrap(text: str, size: int, width: float) -> str:
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if line and measure(candidate, size) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return "\n".join(lines)


def img_size(png_name, disp_w) -> int:
    with Image.open(FIGS / png_name) as im:
        nat_w, nat_h = im.size
    return round(disp_w * nat_h / nat_w)


class Board:
    def __init__(self):
        self.elements: list[dict] = []
        self.files: dict[str, dict] = {}
        self.region = "header"
        self.layout_rects: list[tuple[str, float, float, float, float]] = []

    def add(self, kind, x, y, width, height, **extra):
        eid = f"pipe-{len(self.elements):04d}"
        seed = int(hashlib.sha256(eid.encode()).hexdigest()[:7], 16)
        e = {
            "id": eid, "type": kind, "x": x, "y": y, "width": width, "height": height,
            "angle": 0, "strokeColor": INK, "backgroundColor": "transparent",
            "fillStyle": "hachure", "strokeWidth": 2.4, "strokeStyle": "solid",
            "roughness": 2, "opacity": 100, "groupIds": [], "frameId": None,
            "roundness": None, "seed": seed, "version": 1, "versionNonce": seed + 1,
            "isDeleted": False, "boundElements": None, "updated": 1,
            "link": None, "locked": False, "customData": {"region": self.region}, **extra,
        }
        self.elements.append(e)
        return e

    def keep(self, name, x, y, w, h):
        self.layout_rects.append((name, x, y, w, h))

    def text(self, x, y, text, size=34, width=1200, color=INK, angle=0):
        text = wrap(text, size, width)
        width = max(measure(line, size) for line in text.split("\n")) + 8
        return self.add("text", x, y, width, len(text.split("\n")) * size * 1.25,
                        text=text, originalText=text, fontFamily=1, fontSize=size,
                        textAlign="left", verticalAlign="top", lineHeight=1.25,
                        autoResize=True, containerId=None, strokeColor=color, angle=angle)

    def text_width(self, text, size, width):
        return len(wrap(text, size, width).split("\n")) * size * 1.25

    def rect(self, x, y, w, h, color=INK, fill="transparent", **extra):
        return self.add("rectangle", x, y, w, h, strokeColor=color, backgroundColor=fill, **extra)

    def card(self, x, y, w, h, color=INK, fill=WHITE):
        return self.add("rectangle", x, y, w, h, strokeColor=color, backgroundColor=fill,
                        strokeWidth=2.4, roundness={"type": 3})

    def ellipse(self, x, y, w, h, color=INK, fill="transparent", **extra):
        return self.add("ellipse", x, y, w, h, strokeColor=color, backgroundColor=fill, **extra)

    def path(self, points, color=INK, arrow=False, dashed=False, width=2.6, smooth=False):
        ox = min(p[0] for p in points)
        oy = min(p[1] for p in points)
        dx = [p[0] - ox for p in points]
        dy = [p[1] - oy for p in points]
        return self.add("arrow" if arrow else "line", ox, oy, max(dx) - min(dx), max(dy) - min(dy),
                        points=list(map(list, zip(dx, dy))), strokeColor=color, strokeWidth=width,
                        strokeStyle="dashed" if dashed else "solid",
                        startArrowhead=None, endArrowhead="arrow" if arrow else None,
                        startBinding=None, endBinding=None, lastCommittedPoint=None,
                        roundness={"type": 2} if smooth else None)

    def arrow(self, points, color=INK, dashed=False, width=2.6):
        return self.path(points, color, arrow=True, dashed=dashed, width=width,
                         smooth=len(points) > 2)

    def free(self, points, color=INK, width=2.6):
        ox = min(p[0] for p in points)
        oy = min(p[1] for p in points)
        return self.add("freedraw", ox, oy,
                        max(p[0] for p in points) - ox,
                        max(p[1] for p in points) - oy,
                        points=[[px - ox, py - oy] for px, py in points],
                        pressures=[], simulatePressure=True, lastCommittedPoint=None,
                        strokeColor=color, strokeWidth=width)

    def underline(self, x, y, length, color=INK):
        import random as _r
        rng = _r.Random(f"{x}-{y}-{length}")
        return self.free([(x + length * i / 24, y + math.sin(i / 5) * 3 + rng.uniform(-2, 2))
                          for i in range(25)], color, 3.4)

    def ring(self, x, y, w, h, color=INK):
        import random as _r
        rng = _r.Random(f"{x}-{y}-ring")
        points = []
        for i in range(96):
            a = 2 * math.pi * i / 94
            points.append((x + w / 2 + math.cos(a) * (w / 2 + rng.uniform(-4, 4)),
                           y + h / 2 + math.sin(a) * (h / 2 + rng.uniform(-4, 4))))
        return self.free(points, color)

    def label(self, x, y, w, h, text, size=32, color=INK, fill="transparent", kind="rectangle"):
        shape = (self.ellipse(x, y, w, h, color, fill) if kind == "ellipse"
                 else self.rect(x, y, w, h, color, fill))
        content = wrap(text, size, w - 36)
        tw = max(measure(line, size) for line in content.split("\n"))
        th = len(content.split("\n")) * size * 1.25
        if th > h - 14 or tw > w - 20:
            raise ValueError(f"label overflow: {text!r} (needs {tw:.0f}x{th:.0f} in {w}x{h})")
        t = self.text(x + (w - tw) / 2, y + (h - th) / 2, content, size, w - 36, color)
        t.update(containerId=shape["id"], verticalAlign="middle")
        shape["boundElements"] = [{"id": t["id"], "type": "text"}]
        return shape

    def tape(self, x, y, angle=0.07):
        return self.add("rectangle", x, y, 170, 46, strokeColor=GOLD, backgroundColor=YELLOW,
                        strokeWidth=1.6, opacity=85, angle=angle)

    def bank(self, x, y, kept=64, cell=27, pitch=36, active=8):
        for i in range(kept):
            xx, yy = x + i % 8 * pitch, y + i // 8 * pitch
            on = i < active
            self.rect(xx, yy, cell, cell, GREEN if on else GOLD,
                      MINT if on else YELLOW, strokeWidth=1.8, roughness=1.8)
        for i in range(kept, 64):
            xx, yy = x + i % 8 * pitch, y + i // 8 * pitch
            self.rect(xx, yy, cell, cell, GRAYCELL, "transparent", strokeWidth=1.4, roughness=1.8)
            self.path([(xx - 1, yy + 1), (xx + cell + 1, yy + cell - 1)], TAN, width=1.4)

    def image(self, x, y, disp_w, png_name):
        """Embed a report figure as a native Excalidraw image element."""
        path = FIGS / png_name
        with Image.open(path) as im:
            nat_w, nat_h = im.size
        disp_h = round(disp_w * nat_h / nat_w)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        fid = f"fig-{png_name.replace('.png', '')}"
        self.files[fid] = {
            "id": fid, "dataURL": f"data:image/png;base64,{data}",
            "mimeType": "image/png", "created": 1731990000000, "lastRetrieved": 1731990000000,
        }
        self.add("image", x, y, disp_w, disp_h, fileId=fid, status="saved", scale=[1, 1],
                 crop=None, strokeColor="transparent", strokeWidth=None)
        return disp_h


# ----------------------------------------------------------------- stations --
def station(b: Board, x, y, w, h, number, title, accent):
    b.card(x, y, w, h, INK, WHITE)
    b.label(x + 18, y - 34, 68, 68, number, 38, GOLD, YELLOW, kind="ellipse")
    b.text(x + 104, y + 8, title, 40, w - 130, accent)
    b.underline(x + 106, y + 66, min(measure(title, 40), w - 140), accent)


def figcard(b: Board, x, y, w, title, accent, png, disp_w, caption, numbers, fig_no):
    b.region = "evidence"
    b.keep(f"card {title[:24]}", x, y, w, 0)  # height patched below
    b.card(x, y, w, 10, INK, WHITE)
    b.tape(x + 34, y - 20, 0.07)
    b.tape(x + w - 204, y - 20, -0.07)
    b.text(x + 40, y + 24, title, 38, w - 330, accent)
    b.underline(x + 42, y + 80, min(measure(title, 38), w - 340), accent)
    b.text(x + w - 262, y + 34, f"report fig. {fig_no}", 26, 220, MUTED)
    img_h = img_size(png, disp_w)
    b.rect(x + 42, y + 104, disp_w + 24, img_h + 24, MUTED, WHITE, strokeWidth=1.8)
    b.image(x + 54, y + 116, disp_w, png)
    cy = y + 116 + img_h + 48
    ch = b.text_width(caption, 28, w - 100)
    b.text(x + 40, cy, caption, 28, w - 100, MUTED)
    ny = cy + ch + 12
    nh = 0
    for text, size, color in numbers:
        nh += b.text_width(text, size, w - 100)
        b.text(x + 40, ny, text, size, w - 100, color)
        ny += nh
        nh = ny - (cy + ch + 12)
    h = ny - y + 30
    card = b.elements[-len(numbers) - 10]  # placeholder; fix rect directly
    for e in b.elements:
        if e["type"] == "rectangle" and abs(e["x"] - x) < 1 and abs(e["y"] - y) < 1 and e["width"] == w:
            e["height"] = h
            break
    b.layout_rects[-1] = (b.layout_rects[-1][0], x, y, w, h)
    return h


# -------------------------------------------------------------------- draw --
def draw(f):
    s, p, l = f["sign"], f["prop"], f["lb"]
    b = Board()

    # ---------------- header ----------------
    b.region = "header"
    b.text(140, 56, "RouterGuard", 96, 1500)
    b.underline(150, 178, 780, RED)
    b.text(150, 208, "the complete pipeline - three arms, nine report figures, one verdict", 44, 2400)
    b.text(150, 292, "start at (1) and follow the numbers - every pinned figure is the real report artefact",
           30, 2400, MUTED)
    b.text(4460, 66, "OLMoE-1B-7B - 8-bit - one Kaggle T4\nruns 15-16 Nov 2026 - code 69c6ddcf6d13", 30, 1000, MUTED)
    for i, (color, fill, word) in enumerate(((GREEN, MINT, "worked"),
                                             (RED, PINK, "cost / failed"),
                                             (GOLD, YELLOW, "data & neutral"))):
        yy = 70 + i * 62
        b.rect(5980, yy, 46, 46, color, fill, strokeWidth=2)
        b.text(6046, yy - 2, word, 30, 500, color)
    b.path([(5980, 260), (6540, 260)], MUTED, width=1.4)
    b.text(5980, 274, "colours = verdict of the evidence", 26, 700, MUTED)

    # ---------------- row A: the pipeline spine ----------------
    y0, H1 = 430, 1010
    xs = [140, 1170, 2260, 3500, 4780, 5990]
    ws = [940, 1000, 1150, 1190, 1120, 880]

    b.region = "s1"
    station(b, xs[0], y0, ws[0], H1, "1", "model + data", INK)
    b.text(180, 530, "OLMoE-1B-7B - 8-bit", 32, 400)
    b.rect(180, 600, 280, 400, INK)
    for yy, lab, col, fill in ((625, "layer 0", INK, "transparent"), (705, "layer 1", RED, PINK),
                               (835, "layer 14", INK, "transparent"), (915, "layer 15", INK, "transparent")):
        b.label(205, yy, 230, 70, f"{lab}\nattention + MoE", 22, col, fill)
    b.text(180, 1008, "16 layers - depth unchanged", 26, 460, MUTED)
    b.text(570, 530, "64 experts / layer", 30, 400)
    b.bank(570, 575, cell=27, pitch=36, active=8)
    b.text(570, 906, "top-8 run per token", 28, 400, GREEN)
    b.text(570, 952, "56 idle but stored", 26, 400, RED)
    b.label(180, 1070, 380, 96, "train 200 x 1,024\ncount assignments", 26, GREEN, MINT)
    b.label(580, 1070, 380, 96, "held-out 100 x 1,024\n102,300 targets", 26, GOLD, YELLOW)
    b.text(180, 1196, "smoke runs exist - NOT evidence", 26, 620, MUTED)

    b.region = "s2"
    station(b, xs[1], y0, ws[1], H1, "2", "calibrate bias b", GREEN)
    b.text(1220, 530, "no gradients - one forward pass", 30, 620, GREEN)
    for i, v in enumerate((70, 26, 96, 46, 82)):
        b.rect(1230 + i * 52, 900 - v, 30, v, GREEN, MINT)
    b.text(1216, 916, "count which expert each token picks", 26, 700, MUTED)
    b.text(1220, 986, "sign:  b += u . sign(mean - count)\nproportional:  u . (mean - count)/mean", 30, 900)
    b.label(1220, 1096, 560, 78, "u = 0.001 - freeze b afterwards", 28, GREEN, MINT)
    b.text(1220, 1210, "bias picks WHO runs;\nmixing scores stay original", 28, 700, RED)
    b.text(1220, 1318, "sign saturates at +/-0.2 - proportional reaches max|b| = 0.50", 26, 900, MUTED)

    b.region = "s3"
    station(b, xs[2], y0, ws[2], H1, "3", "guardrail: router shift", RED)
    img_h = img_size("kl_per_layer.png", 1046)
    b.rect(2300, 548, 1070, img_h + 24, MUTED, WHITE, strokeWidth=1.8)
    b.image(2312, 560, 1046, "kl_per_layer.png")
    b.text(2300, 560 + img_h + 48, "report fig. 6 - KL per layer, biased vs original router", 28, 1100, MUTED)
    b.text(2300, 560 + img_h + 100, "gate = mean KL <= 0.05 nats:  sign 0.04464 pass - prop 0.01735 pass",
           28, 1100, GREEN)
    b.text(2300, 560 + img_h + 152, "sign max layer 0.06937 - the gate checks the mean, not every layer",
           26, 1100, MUTED)

    b.region = "s4"
    station(b, xs[3], y0, ws[3], H1, "4", "mask ablation first", INK)
    img_h = img_size("ablation_grid.png", 1086)
    b.rect(3540, 548, 1110, img_h + 24, MUTED, WHITE, strokeWidth=1.8)
    b.image(3552, 560, 1086, "ablation_grid.png")
    b.text(3540, 560 + img_h + 48, "report fig. 7 - {original router, biased} x {random 42/123, frequency, redundancy} x {25%, 50%}",
           28, 1120, MUTED)
    b.label(3540, 560 + img_h + 118, 1110, 86,
            "best cell: frequency @25% with the ORIGINAL router = PPL 13.00", 28, GREEN, MINT)
    b.text(3540, 560 + img_h + 226, "simulation: no weights touched yet", 26, 800, MUTED)

    b.region = "s5"
    station(b, xs[4], y0, 1120, H1, "5", "inside one MoE block", INK)
    b.label(4830, 640, 96, 96, "h", 40, INK, kind="ellipse")
    b.arrow([(4936, 688), (4960, 688)])
    b.label(4970, 628, 280, 120, "router\nscores s + b", 30, GOLD, YELLOW)
    b.arrow([(5258, 688), (5282, 688)])
    b.label(5292, 628, 170, 120, "top-8", 34, GREEN, MINT)
    b.arrow([(5470, 688), (5494, 688)])
    b.bank(5506, 596, kept=32, cell=18, pitch=24, active=8)
    b.text(5440, 800, "64 stored", 24, 200, MUTED)
    b.arrow([(5580, 800), (5580, 876), (5552, 876)])
    b.label(5090, 818, 460, 116, "weighted sum - ORIGINAL s", 30, GOLD, YELLOW)
    b.label(4916, 822, 150, 110, "h'", 34, GREEN, MINT, kind="ellipse")
    b.arrow([(5082, 876), (5074, 877)])
    b.text(4890, 946, "next layer", 24, 220, MUTED)
    b.text(4830, 1030, "the bias enters ONLY the top-8 comparison:\nmixing scores stay the original s", 28, 990, RED)
    b.text(4830, 1126, "selection-only: attention, depth, expert weights untouched", 26, 990, MUTED)

    b.region = "s6"
    station(b, xs[5], y0, ws[5], H1, "6", "materialize + evaluate", INK)
    b.text(6040, 530, "delete expert modules + gate rows\nre-index b - optional refit pass", 30, 800)
    b.label(6040, 656, 780, 106, "A - sign rule - uniform 50%", 30, GREEN, MINT)
    b.label(6040, 786, 780, 106, "B - proportional - uniform 50%", 30, GOLD, YELLOW)
    b.label(6040, 916, 780, 106, "C - layer budget - per-layer allocator", 26, RED, PINK)
    b.text(6040, 1076, "measure: held-out PPL - MMLU 500 -\nthroughput - tensor bytes - gates", 28, 800)
    b.text(6040, 1180, "one shared pipeline, three changed dials", 26, 800, MUTED)

    for ax in (1080, 2170, 3410, 4690, 5900):
        b.arrow([(ax, y0 + H1 / 2), (ax + 90, y0 + H1 / 2)], INK, width=3.4)
    b.arrow([(6430, y0 + H1 + 8), (6430, 1636)], INK, width=4)
    b.text(6480, 1466, "three arms ->", 30, 500, INK)

    # ---------------- lane labels ----------------
    b.text(140, 1560, "what the arms produced - every figure from the report, pinned", 34, 2400, GOLD)
    b.text(3540, 1560, "arm C post-mortem - gates - verdict", 34, 1600, RED)

    # ---------------- evidence wall (left columns) ----------------
    gap = 96
    colL, colR, colF = 140, 1780, 3540
    y = 1650

    y = 1650
    h = figcard(
        b, colL, y, 1560, "result 1 - balance transfers", GREEN, "gini_balance.png", 1450,
        "report fig. 5 - mean layer Gini before/after, calibration + held-out",
        [("gini 0.2833 -> 0.1793 (sign)  -  -> 0.2084 (proportional)", 30, GREEN),
         ("transfer 0.9074 / 0.9417  -  lower = fairer routing", 30, GREEN)], 5)
    yL = y + h + gap
    h = figcard(
        b, colL, yL, 1560, "result 3 - storage saved is real", GREEN, "storage.png", 1000,
        "report fig. 9 - counted state-dict tensors, 50% uniform arm",
        [("6.654 -> 3.644 GiB  -  saved 3,231,712,768 B = 3.010 GiB = 45.23%", 30, GREEN),
         ("tensor-byte proxy - not a file size, not peak VRAM", 26, MUTED)], 9)
    b.region = "evidence"
    for i in range(6):  # six stacked slabs -> three, same width
        b.rect(1250, yL + 300 + i * 40, 190, 30, GOLD, YELLOW, strokeWidth=2)
    b.arrow([(1450, yL + 470), (1470, yL + 470)], GREEN, width=3)
    for i in range(3):
        b.rect(1480, yL + 420 + i * 40, 170, 30, GREEN, MINT, strokeWidth=2)
    b.text(1250, yL + 570, "same model,\n45% fewer tensors", 26, 400, GREEN)
    yL += h + gap
    h = figcard(
        b, colL, yL, 1560, "the signal we bet on - too weak", RED, "similarity_heatmap.png", 1360,
        "report fig. 11 - layer-1 centered cosine, diagonal masked",
        [("mass sits just below zero - only 2 pairs above 0.1", 30, RED),
         ("greedy on this = rearranging noise (range 0.0077)", 30, RED)], 11)
    yL += h

    y = 1650
    h = figcard(
        b, colR, y, 1560, "result 2 - smaller but much worse", RED, "headline_ppl.png", 1450,
        "report fig. 8 - every materialized condition, log scale",
        [("unpruned 15.27 -> sign 70.17 - prop 60.30 (sliced biases)", 30, RED),
         ("refit recovers 69.57 / 60.00 - still 4-9x worse", 30, RED)], 8)
    yR = y + h + gap
    e4y = yR
    h = figcard(
        b, colR, yR, 1560, "mmlu: every arm sits at chance", GOLD, "mmlu_subjects.png", 880,
        "report fig. 12 - arm A pruned model, 22 subjects with n >= 8",
        [("26.0 / 25.2 / 24.8 % vs 25% chance (130/126/124 of 500)", 30, GOLD),
         ("no unpruned baseline -> no retention or speedup claim", 30, MUTED),
         ("fastest pass 512 tok/s - the collapsed model, not a win", 26, MUTED)], 12)
    b.region = "evidence"
    for i, (txt, col, fill) in enumerate((("A  26.0 %  (130/500)", GREEN, MINT),
                                          ("B  25.2 %  (126/500)", GOLD, YELLOW),
                                          ("C  24.8 %  (124/500)", RED, PINK))):
        b.label(2740, e4y + 330 + i * 130, 520, 96, txt, 30, col, fill)
    chance = b.rect(2740, e4y + 330 + 3 * 130, 520, 96, MUTED)
    chance.update(strokeStyle="dashed")
    ct = b.text(2740 + (520 - measure("chance = 25.0 %", 30)) / 2, e4y + 330 + 3 * 130 + 27,
                "chance = 25.0 %", 30, 520, MUTED)
    yR += h + gap
    h = figcard(
        b, colR, yR, 1560, "one T4, one weekend, three exports", GOLD, "run_timeline.png", 1400,
        "report fig. 4 - execution timeline (UTC)",
        [("arm A replicated identically in all three exports", 30, GREEN),
         ("wall-clock 10,549 / 10,533 / 9,187 s per full pipeline", 30, MUTED)], 4)
    yR += h

    # ---------------- right column: failure, gates, verdict ----------------
    b.region = "failure"
    fx, fw = colF, 3320
    fh = 1370
    b.keep("failure lab", fx, 1650, fw, fh)
    b.card(fx, 1650, fw, fh, RED, WHITE)
    b.tape(fx + 40, 1630, 0.07)
    b.tape(fx + fw - 210, 1630, -0.07)
    b.text(fx + 46, 1678, "arm C - the layer-budget post-mortem", 44, fw - 300, RED)
    b.underline(fx + 48, 1744, measure("arm C - the layer-budget post-mortem", 44), RED)
    img_h = img_size("layer_budget.png", 1560)
    b.rect(fx + 48, 1778, 1584, img_h + 24, MUTED, WHITE, strokeWidth=1.8)
    b.image(fx + 60, 1790, 1560, "layer_budget.png")
    tx = fx + 1740
    b.text(tx, 1800, "kept per layer:", 30, 700, INK)
    b.text(tx, 1856, "[40 1 1 37 42 47 41 46 46 43 40\n 28 37 37 25 1]", 30, 700, INK)
    b.text(tx, 1990, "layers 1, 2, 15 -> 1 expert each:\ntop-8 clamps down to top-1", 28, 760, RED)
    b.rect(tx - 8, 2110, 1560, 176, RED, PINK, strokeWidth=2)
    b.text(tx + 12, 2134, "refit crashed on the first ragged stack:\nRuntimeError: stack expects each tensor to be\nequal size, [40] at entry 0 vs [1] at entry 1",
           26, 1520, RED)
    b.text(tx, 2340, "why it broke - three compounding causes:", 28, 800, INK)
    for i, cause in enumerate(("signal is noise: range 0.0077, no stable gap",
                               "no capacity guard: only 'keep >= 1 expert'",
                               "refit assumed uniform layer sizes")):
        b.label(tx + 4, 2398 + i * 74, 56, 56, str(i + 1), 28, RED, PINK, kind="ellipse")
        b.text(tx + 84, 2404 + i * 74, cause, 27, 1420, INK)
    b.text(fx + 60, 1790 + img_h + 66, "PPL 81,152.73 raw - 73,744.81 sliced (the fig. 8 bar) - storage 45.23%:",
           28, 1560, RED)
    b.text(fx + 60, 1790 + img_h + 116, "a storage success wrapped around a routing-capacity failure", 28, 1560, RED)

    # gates
    b.region = "gates"
    gy = 1650 + fh + 96
    gh = 560
    b.keep("gates table", fx, gy, fw, gh)
    b.card(fx, gy, fw, gh, INK, WHITE)
    b.text(fx + 46, gy + 26, "the four registered gates - decided before looking", 40, fw - 200, INK)
    b.underline(fx + 48, gy + 92, measure("the four registered gates - decided before looking", 40), GOLD)
    col_x = [fx + 60, fx + 1460, fx + 1810, fx + 2210, fx + 2610]
    b.text(col_x[0], gy + 120, "gate", 28, 900, MUTED)
    b.text(col_x[1], gy + 120, "threshold", 28, 400, MUTED)
    b.text(col_x[2], gy + 120, "A sign", 28, 400, MUTED)
    b.text(col_x[3], gy + 120, "B prop", 28, 400, MUTED)
    b.text(col_x[4], gy + 120, "C budget", 28, 400, MUTED)
    rows = [
        ("baseline gini", ">= 0.20", "0.2710", "0.2710", "0.2710", "all proceed", GREEN),
        ("mean held-out KL", "<= 0.05", "0.04464 pass", "0.01735 pass", "0.04464 *", "constraint", GREEN),
        ("gain over frequency", ">= +1.0", "-24.03", "-19.34", "-73,860.10", "FAIL", RED),
        ("balance transfer", ">= 0.50", "0.9074 pass", "0.9417 pass", "0.9074 *", "constraint", GREEN),
    ]
    for i, (gate, thr, a, c_, d, _e, col) in enumerate(rows):
        ry = gy + 178 + i * 78
        if i % 2 == 0:
            b.rect(fx + 40, ry - 8, fw - 80, 66, "transparent", YELLOW, strokeWidth=1, roughness=1.2, opacity=55)
        b.text(col_x[0], ry, gate, 28, 900, INK)
        b.text(col_x[1], ry, thr, 28, 400, MUTED)
        b.text(col_x[2], ry, a, 28, 400, col)
        b.text(col_x[3], ry, c_, 28, 400, col)
        b.text(col_x[4], ry, d, 28, 400, col)
    b.text(fx + 60, gy + 500, "* arm C re-runs the seeded sign stage - those two gates measure the balancing step, not the collapsed budgeted model",
           26, fw - 120, MUTED)

    # verdict
    b.region = "verdict"
    vy = gy + gh + 96
    vh = 1310
    b.keep("verdict", fx, vy, fw, vh)
    b.card(fx, vy, fw, vh, GREEN, WHITE)
    b.text(fx + 46, vy + 30, "the honest verdict", 52, 900, GREEN)
    b.underline(fx + 48, vy + 108, measure("the honest verdict", 52), GREEN)
    b.ring(fx + 30, vy + 140, fw - 60, 420, GREEN)
    b.text(fx + 120, vy + 200, "Balancing works - frozen biases, real transfer, nearly free.", 40, fw - 260, GREEN)
    b.text(fx + 120, vy + 276, "Ranked redundancy does not survive materialization - yet.", 40, fw - 260, RED)
    b.text(fx + 120, vy + 352, "The guardrails caught everything worth catching.", 40, fw - 260, INK)
    b.label(fx + 120, vy + 620, fw - 320, 96,
            "carry forward: frequency @25% + original router = PPL 13.00", 34, GOLD, YELLOW)
    b.text(fx + 120, vy + 760, "next experiments:", 34, 700, INK)
    for i, nxt in enumerate(("hard capacity floor: keep >= 16 experts per layer",
                             "allocation signal with validated spread, not raw cosine",
                             "a refit that stacks ragged per-layer bias tensors",
                             "fit refit on diverse text blocks; sweep u in {0.0005, 0.001, 0.003}")):
        b.arrow([(fx + 128, vy + 836 + i * 62), (fx + 168, vy + 836 + i * 62)], GOLD, width=2.2)
        b.text(fx + 186, vy + 814 + i * 62, nxt, 30, fw - 400, INK)

    # ---------------- footer ----------------
    b.region = "footer"
    fy = max(yL, yR, vy + vh) + 110
    b.path([(140, fy - 30), (6860, fy - 30)], MUTED, width=1.4)
    b.text(140, fy, "arm A 20261115-132639 - arm B 20261115-192307 - arm C 20261115-214158 - code 69c6ddcf6d13 - one Kaggle T4 (cc 7.5) - 15-16 Nov 2026",
           28, 5600, MUTED)
    b.text(140, fy + 48, "tests 178 passed / 11 skipped - PyTorch 2.11.0+cu130 - Transformers 4.48.3 - bitsandbytes 0.50.0 - evidence: the three routerguard-kaggle-results*.zip exports",
           28, 6200, MUTED)
    return b, fy + 140


# -------------------------------------------------------------------- SVG --
def svg_of(b: Board, w_total, h_total):
    esc = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))
    font64 = base64.b64encode((OUT / "assets" / "Virgil-Regular.woff2").read_bytes()).decode()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{w_total}" height="{h_total}" viewBox="0 0 {w_total} {h_total}">',
           f'<style>@font-face{{font-family:Virgil;src:url(data:font/woff2;base64,{font64}) format("woff2")}}</style>',
           f'<rect width="{w_total}" height="{h_total}" fill="#ffffff"/>']
    for e in b.elements:
        x, y, w, h = e["x"], e["y"], e["width"], e["height"]
        op = f' opacity="{e["opacity"] / 100}"' if e.get("opacity", 100) != 100 else ""
        rot = f' transform="rotate({e["angle"] * 180 / math.pi:.2f} {x + w / 2:.1f} {y + h / 2:.1f})"' if e["angle"] else ""
        dash = ' stroke-dasharray="11 9"' if e.get("strokeStyle") == "dashed" else ""
        fill = "none" if e.get("backgroundColor") == "transparent" else e["backgroundColor"]
        common = f'stroke="{e["strokeColor"]}" stroke-width="{e.get("strokeWidth") or 2.4}"{dash}{op}'
        if e["type"] == "rectangle":
            rx = 16 if (e.get("roundness") or {}).get("type") == 3 else 0
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {common}{rot}/>')
        elif e["type"] == "ellipse":
            out.append(f'<ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w / 2}" ry="{h / 2}" fill="{fill}" {common}{rot}/>')
        elif e["type"] == "image":
            out.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" '
                       f'xlink:href="{b.files[e["fileId"]]["dataURL"]}" href="{b.files[e["fileId"]]["dataURL"]}"{op}/>')
        elif e["type"] == "text":
            cx, cy = x + w / 2, y + h / 2
            for i, line in enumerate(e["text"].split("\n")):
                out.append(f'<text x="{x}" y="{y + e["fontSize"] * 0.92 + i * e["fontSize"] * e["lineHeight"]:.1f}" '
                           f'font-family="Virgil" font-size="{e["fontSize"]}" fill="{e["strokeColor"]}"{rot}>{esc(line)}</text>')
        elif e["type"] in ("line", "arrow", "freedraw"):
            pts = " ".join(f"{x + px:.1f},{y + py:.1f}" for px, py in e["points"])
            out.append(f'<polyline points="{pts}" fill="none" {common} stroke-linejoin="round" stroke-linecap="round"{rot}/>')
            if e["type"] == "arrow" and e.get("endArrowhead") == "arrow":
                (ax, ay), (bx, by) = e["points"][-2], e["points"][-1]
                ang = math.atan2(by - ay, bx - ax)
                ln, sp = 24, 0.46
                p1 = (x + bx - ln * math.cos(ang - sp), y + by - ln * math.sin(ang - sp))
                p2 = (x + bx, y + by)
                p3 = (x + bx - ln * math.cos(ang + sp), y + by - ln * math.sin(ang + sp))
                out.append(f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" '
                           f'fill="none" {common}{rot}/>')
    out.append("</svg>")
    return "\n".join(out)


# --------------------------------------------------------------- validate --
def validate(b: Board, H):
    ids = [e["id"] for e in b.elements]
    assert len(ids) == len(set(ids))
    images = [e for e in b.elements if e["type"] == "image"]
    assert len(images) == 9, f"expected 9 embedded figures, got {len(images)}"
    for e in images:
        assert e["fileId"] in b.files and e["files" if False else "fileId"]
        entry = b.files[e["fileId"]]
        assert entry["dataURL"].startswith("data:image/png;base64,")
        assert e["width"] > 200 and e["height"] > 120
    assert len(b.files) == 9, "orphan file entries"
    for e in b.elements:
        x2, y2 = e["x"] + e["width"], e["y"] + e["height"]
        assert e["x"] >= -60 and e["y"] >= -60 and x2 <= W + 60 and y2 <= H + 60, (e["id"], e["type"], x2, y2)
        if e["type"] == "text":
            assert e["fontFamily"] == 1 and e["fontSize"] >= 22
    rects = [(n, x, y, x + w, y + h) for n, x, y, w, h in b.layout_rects if h > 0]
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            n1, ax1, ay1, ax2, ay2 = rects[i]
            n2, bx1, by1, bx2, by2 = rects[j]
            if ax1 < bx2 and bx1 < ax2 and ay1 < by2 and by1 < ay2:
                raise AssertionError(f"layout overlap: {n1} vs {n2}")


def notes():
    return """# RouterGuard - pipeline sketch (with report figures)

A second whiteboard, companion to `RouterGuard_Sketch.excalidraw` (that one stays
pure-vector; this one embeds the nine data figures from the LaTeX report as real
Excalidraw images). Open it at https://excalidraw.com via Menu -> Open.

## The flow
1. **(1) model + data** - OLMoE-1B-7B, 16 MoE layers x 64 experts, top-8, 8-bit on one
   T4; train split 200 x 1,024 tokens for counts, held-out 100 x 1,024 = 102,300 targets.
2. **(2) calibrate bias b** - assignment counts -> sign / proportional update, u = 0.001,
   one pass, then frozen. No gradients anywhere.
3. **(3) guardrail** - router-shift gate (mean KL <= 0.05 nats): sign 0.04464, prop 0.01735.
   Embedded report fig. 6 shows the per-layer picture (sign max 0.06937).
4. **(4) mask ablation** - {original router, biased} x {random 42/123, frequency,
   redundancy} x {25%, 50%} - report fig. 7. Best cell: frequency @25% + original
   router, PPL 13.00.
5. **(5) inside one MoE block** - the bias enters the top-8 comparison only; mixing
   scores stay the original s.
6. **(6) materialize + evaluate** - delete experts + gate rows, re-index b, optional
   refit; three arms (A sign-uniform, B proportional-uniform, C layer-budget).
7. **Evidence wall** - all nine report figures pinned with verdict colours and the
   exact numbers: balance (fig. 5), materialized PPL (fig. 8), storage (fig. 9),
   MMLU (fig. 12), similarity signal (fig. 11), timeline (fig. 4).
8. **Arm C post-mortem** - kept pattern [40 1 1 37 42 47 41 46 46 43 40 28 37 37 25 1],
   PPL 81,152.73 raw / 73,744.81 sliced, refit crash (ragged stack [40] vs [1]),
   three causes; report fig. 10 embedded.
9. **Gates + verdict** - the four pre-registered gates; gain-over-frequency fails in
   every arm. Verdict: balancing works, ranked redundancy does not (yet), carry
   frequency @25% (13.00 PPL) forward; four concrete next experiments.

## Caveats carried on the board
- Arm C's KL / transfer gates measure the seeded sign balancing stage (update mode
  stays sign), not the collapsed budgeted model - marked with * in the gates table.
- Storage 45.23% is a counted state-dict tensor proxy, not a file size or VRAM figure.
- MMLU was measured on pruned models without a matched unpruned baseline: no
  retention or speedup claim is made.
- Expert-bank grids are schematic ID illustrations, not measured token routes.

## Rebuild
From the repository root: `python3 tools/build_excalidraw_pipeline_sketch.py`
(reuses the Virgil assets downloaded by `tools/build_excalidraw_sketch.py`; needs
Pillow for text measuring and, optionally, `rsvg-convert` for the preview PNG).
The original sketch, its builder and its pack are not modified.
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = json.loads((ROOT / "presentation" / "facts.json").read_text())
    b, H = draw(f)
    validate(b, H)
    scene = {
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
        "elements": b.elements, "files": b.files,
        "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None,
                     "scrollX": 0, "scrollY": 0, "zoom": {"value": 0.16},
                     "currentItemFontFamily": 1, "currentItemRoughness": 2},
    }
    target = OUT / "RouterGuard_Pipeline_Sketch.excalidraw"
    target.write_text(json.dumps(scene, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "Pipeline_Sketch_Walkthrough.md").write_text(notes(), encoding="utf-8")

    svg = svg_of(b, W, H)
    svg_path = OUT / "RouterGuard_Pipeline_Sketch.svg"
    svg_path.write_text(svg, encoding="utf-8")
    if shutil.which("rsvg-convert"):
        config = Path("/tmp/opencode/rg-sketch-fonts")
        config.mkdir(parents=True, exist_ok=True)
        fc = config / "fontconfig-pipe.xml"
        ttf_dir = (OUT / "assets" / "preview-font") if (OUT / "assets" / "preview-font").exists() else (OUT / "assets")
        fc.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                      f'<dir>{ttf_dir}</dir><include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
                      f'<cachedir>{config / "cache"}</cachedir></fontconfig>')
        env = {**os.environ, "FONTCONFIG_FILE": str(fc)}
        subprocess.run(["rsvg-convert", "-w", "3200", "-o",
                        str(OUT / "RouterGuard_Pipeline_Sketch.png"), str(svg_path)], check=True, env=env)
    archive = OUT / "RouterGuard_Pipeline_Sketch_Pack.zip"
    new_names = {"RouterGuard_Pipeline_Sketch.excalidraw", "RouterGuard_Pipeline_Sketch.svg",
                 "RouterGuard_Pipeline_Sketch.png", "Pipeline_Sketch_Walkthrough.md"}
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(new_names):
            path = OUT / name
            if path.exists():
                z.write(path, name)
    print(f"pipeline board: {len(b.elements)} elements, {len(b.files)} embedded figures, canvas {W}x{H}")
    print(target)
    print(archive)


if __name__ == "__main__":
    main()
