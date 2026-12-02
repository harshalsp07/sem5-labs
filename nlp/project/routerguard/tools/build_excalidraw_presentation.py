"""Build an evidence-backed, editable Excalidraw viva deck.

Reads only the three explicitly selected full runs; never picks the best run or
includes smoke results. SVG/PDF previews use the same native element geometry.
Requires Pillow for text measurement; rsvg-convert/pdfunite are optional.

    python3 tools/build_excalidraw_presentation.py
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import shutil
import subprocess
import textwrap
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation"
W, H = 1440, 960
INK, MUTED = "#2b2521", "#655d56"
MAROON, BRONZE, OLIVE = "#7a2e2e", "#865b17", "#506334"
ROSE, SAND, LEAF = "#f2e3df", "#f5ecda", "#eff1e4"
PAPER, WHITE, LINE = "#faf8f4", "#ffffff", "#c9c1b8"
RUNS = {
    "sign": ("routerguard-kaggle-results.zip", "20261115-132639_unknown_kaggle_full"),
    "prop": ("routerguard-kaggle-results-propotional.zip", "20261115-192307_unknown_kaggle_proportional"),
    "lb": ("routerguard-kaggle-results-layer-budget.zip", "20261115-214158_unknown_kaggle_layer_budget"),
}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load_facts():
    facts = {}
    for key, (archive, run) in RUNS.items():
        with zipfile.ZipFile(ROOT / archive) as z:
            prefix = f"routerguard-results/{run}/"
            record = {"archive": archive, "run_id": run}
            for metric in ("summary", "balance", "ablation_2x2", "pruned_eval", "pruned_removal", "gates"):
                record[metric] = json.loads(z.read(prefix + f"metrics/{metric}.json"))
            record["manifest"] = json.loads(z.read(prefix + "notebook_settings.json"))
            facts[key] = record
    return facts


def cell(facts, run, router, ranking, ratio):
    return next(
        r["perplexity"] for r in facts[run]["ablation_2x2"]["cells"]
        if (r["router"], r["ranking"], r["ratio"]) == (router, ranking, ratio)
    )


def wrap(text, size, width):
    font = ImageFont.truetype(FONT, size)
    lines = []
    for paragraph in str(text).split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for word in paragraph.split():
            candidate = (current + " " + word).strip()
            if current and font.getlength(candidate) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return "\n".join(lines)


class Slide:
    def __init__(self, number, title, subtitle, source, notes):
        self.number, self.title, self.notes = number, title, notes
        self.slug = f"{number:02d}-" + "".join(c.lower() if c.isalnum() else "-" for c in title).strip("-")
        self.elements = []
        self.counter = 0
        self.frame_id = self.add("frame", 0, 0, W, H, name=f"{number:02d} | {title}", frameId=None)
        self.rect(0, 0, W, H, fill=PAPER, stroke=PAPER, roughness=0)
        self.text(60, 38, f"{number:02d} / {title}", 44, 1320)
        self.text(64, 110, subtitle, 24, 1300, MUTED)
        self.line(64, 162, 1376, 162, LINE, 1)
        self.line(64, 886, 1376, 886, LINE, 1)
        self.text(64, 902, source, 19, 1200, MUTED)
        self.text(1310, 900, f"{number:02d}", 24, 65, MAROON)

    def add(self, kind, x, y, width, height, **kwargs):
        self.counter += 1
        eid = f"s{self.number:02d}-{self.counter:03d}"
        seed = int(hashlib.sha256(eid.encode()).hexdigest()[:7], 16)
        element = {
            "id": eid, "type": kind, "x": x, "y": y, "width": width, "height": height,
            "angle": 0, "strokeColor": INK, "backgroundColor": "transparent",
            "fillStyle": "solid", "strokeWidth": 2, "strokeStyle": "solid",
            "roughness": 1, "opacity": 100, "groupIds": [], "roundness": None,
            "seed": seed, "version": 1, "versionNonce": seed + 1, "isDeleted": False,
            "boundElements": None, "updated": 1, "link": None, "locked": False,
            "frameId": getattr(self, "frame_id", None),
            "customData": {"slide": self.number},
            **kwargs,
        }
        self.elements.append(element)
        return eid

    def rect(self, x, y, width, height, fill=WHITE, stroke=LINE, **kwargs):
        return self.add("rectangle", x, y, width, height, backgroundColor=fill, strokeColor=stroke, **kwargs)

    def text(self, x, y, text, size=26, width=1200, color=INK, container=None, center=False):
        text = wrap(text, size, width)
        font = ImageFont.truetype(FONT, size)
        measured = max((font.getlength(line) for line in text.split("\n")), default=0)
        height = len(text.split("\n")) * size * 1.25
        eid = self.add(
            "text", x, y, width if center else max(measured + 4, 1), height,
            text=text, originalText=text, fontSize=size, fontFamily=2,
            textAlign="center" if center else "left", verticalAlign="middle" if container else "top",
            lineHeight=1.25, autoResize=not center, containerId=container, strokeColor=color,
            roughness=0,
        )
        if container:
            shape = next(e for e in self.elements if e["id"] == container)
            shape["boundElements"] = [{"id": eid, "type": "text"}]
        return eid

    def box(self, x, y, width, height, text, fill=SAND, color=BRONZE, size=26):
        eid = self.rect(x, y, width, height, fill, color, roundness={"type": 3})
        content = wrap(text, size, width - 36)
        text_h = len(content.split("\n")) * size * 1.25
        if text_h > height - 20:
            raise ValueError(f"Text too tall in slide {self.number}: {text!r}")
        self.text(x + 18, y + (height - text_h) / 2, content, size, width - 36, color, eid, center=True)
        return eid

    def line(self, x1, y1, x2, y2, color=INK, weight=2, arrow=False, dashed=False):
        return self.add(
            "arrow" if arrow else "line", x1, y1, abs(x2 - x1), abs(y2 - y1),
            points=[[0, 0], [x2 - x1, y2 - y1]], strokeColor=color, strokeWidth=weight,
            startArrowhead=None, endArrowhead="arrow" if arrow else None,
            startBinding=None, endBinding=None, lastCommittedPoint=None,
            strokeStyle="dashed" if dashed else "solid", roughness=0.6,
        )

    def arrow(self, x1, y1, x2, y2, color=MAROON):
        return self.line(x1, y1, x2, y2, color, 2, arrow=True)

    def heading(self, x, y, title, width=600, color=MAROON):
        self.text(x, y, title, 30, width, color)

    def bullets(self, x, y, items, width=600, size=26, gap=24, color=INK):
        for item in items:
            self.rect(x, y + 12, 7, 7, MAROON, MAROON, roughness=0)
            content = wrap(item, size, width - 28)
            self.text(x + 25, y, content, size, width - 28, color)
            y += len(content.split("\n")) * size * 1.25 + gap
        return y

    def takeaway(self, text, color=OLIVE, fill=LEAF):
        self.box(64, 782, 1312, 80, text, fill, color, 25)

    def table(self, x, y, widths, headers, rows, row_height=68, size=25):
        for r, values in enumerate([headers, *rows]):
            cx = x
            for c, (width, value) in enumerate(zip(widths, values)):
                self.rect(cx, y + r * row_height, width, row_height,
                          SAND if r == 0 else WHITE, LINE, roughness=0, strokeWidth=1)
                self.text(cx + 15, y + r * row_height + 16, str(value),
                          size, width - 30, MAROON if r == 0 else INK)
                cx += width

    def bank(self, x, y, retained=64, active=8):
        # Illustrative locations, not the actual identities of retained experts.
        for i in range(64):
            fill = MAROON if i < active else SAND if i < retained else WHITE
            stroke = MAROON if i < active else BRONZE if i < retained else LINE
            self.rect(x + (i % 16) * 31, y + (i // 16) * 40, 24, 28, fill, stroke)
            if i >= retained:
                self.line(x + (i % 16) * 31, y + (i // 16) * 40,
                          x + (i % 16) * 31 + 24, y + (i // 16) * 40 + 28, LINE, 1)


def build_slides(f):
    slides = []

    def new(title, subtitle, source, notes):
        s = Slide(len(slides), title, subtitle, source, notes)
        slides.append(s)
        return s

    s = new("RouterGuard", "A research experiment in post-hoc Mixture-of-Experts compression",
            "Evidence: three selected full Kaggle runs; sources are bundled in facts.json.",
            "Open with the research question, not a claim of success. We modify an existing model; we did not train an LLM from scratch. The older RESULTS_README covers only sign balancing; this deck includes the two newer exported variants.")
    s.text(64, 205, "Can better routing make\nexpert removal safer?", 52, 1200, MAROON)
    for x, label, fill, color in [(64, "MEASURE\nexpert usage", SAND, BRONZE),
                                  (510, "BALANCE\nrouter selection", LEAF, OLIVE),
                                  (956, "PRUNE + TEST\nstorage vs quality", ROSE, MAROON)]:
        s.box(x, 405, 420, 140, label, fill, color, 31)
    s.arrow(490, 475, 503, 475)
    s.arrow(936, 475, 949, 475)
    s.text(64, 591, "What worked: held-out load balance.\nWhat failed: quality-preserving redundancy pruning.", 34, 1300)
    s.takeaway("Present the mechanism, then the evidence. A completed run is not a passed hypothesis.")

    s = new("Why compress an MoE?", "Sparse computation does not mean sparse storage.",
            "Model: allenai/OLMoE-1B-7B-0924. Counts are approximate unless explicitly measured.",
            "Explain the difference between total and active parameters. The unselected experts still need to be stored. Quantization reduces bytes per weight; pruning removes expert networks. Our storage reduction is measured relative to the already 8-bit model, not the original bf16 checkpoint.")
    s.heading(64, 205, "Stored capacity", 600)
    s.text(64, 259, "~6.9B parameters", 48, 640)
    s.bullets(64, 354, ["All experts occupy storage, even when not selected.",
                       "8-bit loading makes the existing checkpoint fit a T4."], 610)
    s.heading(770, 205, "Work per token", 600)
    s.text(770, 259, "~1.3B active", 48, 600)
    s.bullets(770, 354, ["Each layer selects 8 of its 64 experts.",
                        "Removing experts need not reduce the number selected."], 600)
    s.box(64, 605, 615, 110, "Quantization: fewer bytes per weight", SAND, BRONZE)
    s.box(762, 605, 614, 110, "Pruning: fewer expert networks", ROSE, MAROON)
    s.takeaway("Goal: reduce stored capacity while keeping prediction quality. That goal must be measured.")

    s = new("Where do we intervene?", "Inside every MoE feed-forward block, across transformer layers 0–15.",
            "Architecture: 16 MoE layers × 64 routed experts; top-8 per token, per layer.",
            "Trace the left-hand model stack and zoom into one block on the right. There are 16 layers, not 64 layers. Each layer has its own 64 expert modules. Attention, embeddings, and the output head are not the target of our compression. Residuals and normalization are omitted in this teaching diagram.")
    for y, label in [(205, "Text → tokens → embeddings"), (325, "Transformer layer 0"),
                     (445, "Transformer layers 1 … 14"), (565, "Transformer layer 15"),
                     (685, "Output head → next-token scores")]:
        s.box(64, y, 560, 82, label, WHITE, INK)
        if y < 685:
            s.arrow(344, y + 87, 344, y + 114, BRONZE)
    s.rect(736, 205, 640, 530, WHITE, LINE)
    s.heading(770, 230, "One transformer layer", 580)
    s.box(790, 310, 530, 90, "Self-attention: unchanged", SAND, BRONZE)
    s.arrow(1055, 405, 1055, 445)
    s.box(790, 450, 530, 138, "MoE block: router + experts\nROUTERGUARD OPERATES HERE", ROSE, MAROON, 28)
    s.text(780, 630, "64 stored experts → select 8\nExpert IDs are local to each layer.", 27, 560)
    s.takeaway("Experts are not transformer layers. We remove experts within layers, not whole layers.")

    s = new("One token inside an MoE block", "The bias changes expert selection, not the source of mixing scores.",
            "Implementation: routerguard/moe.py; native normalization behavior is preserved.",
            "Split the route into two paths: selection uses s+b; mixing uses the original unbiased s for the selected experts, under the model's native normalization. We mirror the original forward to separate these operations. The miniature example on the next frame is synthetic, not a measured routing distribution.")
    s.box(64, 230, 240, 110, "Hidden state h", SAND, BRONZE)
    s.box(418, 230, 480, 110, "Router scores s = softmax(gate(h))", WHITE, INK)
    s.arrow(311, 285, 409, 285)
    s.box(418, 425, 445, 115, "SELECTION\nI = top-k(s + b)", ROSE, MAROON, 29)
    s.box(944, 425, 432, 115, "MIXING SCORES\nfrom original s, indexed by I", LEAF, OLIVE, 27)
    s.arrow(610, 347, 610, 415)
    s.arrow(871, 483, 936, 483)
    s.line(900, 285, 1160, 285, OLIVE)
    s.arrow(1160, 285, 1160, 415, OLIVE)
    s.box(64, 613, 485, 115, "Selected expert networks E_i(h)", SAND, BRONZE)
    s.arrow(640, 548, 310, 604)
    s.arrow(184, 348, 184, 604, BRONZE)
    s.box(768, 613, 608, 115, "Combine selected outputs\nusing the unbiased mixing scores", LEAF, OLIVE, 28)
    s.arrow(557, 670, 760, 670)
    s.arrow(1160, 548, 1160, 604, OLIVE)
    s.takeaway("The original expert weights stay frozen; b is a small calibrated per-expert selection bias.")

    s = new("A tiny routing example", "Synthetic teaching example: 4 experts, top-2. The real model uses 64 and top-8.",
            "Illustration only — not experiment data. Mixing still draws scores from s.",
            "Walk through the arithmetic. Original scores choose experts 1 and 2; adjusted selection scores choose experts 3 and 2. Selected expert 3 does not receive its boosted 0.35 as a mixing score; its original score is 0.15, with whatever normalization the model normally applies. Avoid implying all experts have fixed language-domain labels.")
    s.table(64, 215, [280, 250, 250, 260, 272],
            ["Expert", "Original s", "Bias b", "Selection s+b", "Selected after"],
            [["E1", "0.50", "−0.25", "0.25", "No"],
             ["E2", "0.30", "0.00", "0.30", "Yes"],
             ["E3", "0.15", "+0.20", "0.35", "Yes"],
             ["E4", "0.05", "0.00", "0.05", "No"]], 77)
    s.box(64, 656, 590, 100, "Before bias: E1 + E2", SAND, BRONZE, 30)
    s.box(786, 656, 590, 100, "After bias: E3 + E2", LEAF, OLIVE, 30)
    s.arrow(662, 706, 778, 706)
    s.takeaway("Balanced routing changes who gets work. It does not prove better language predictions.")

    s = new("Calibration is not gradient training", "Fit on WikiText train; evaluate frozen choices on held-out WikiText test.",
            "Protocol: configs/protocol.yaml; batch size 1; same 8-bit checkpoint for comparisons.",
            "Calibration uses 200 sequences of length 1024, 204800 input tokens. Evaluation uses 100 sequences of length 1024, which yields 102300 next-token targets, not 102400 prediction targets. Biases are updated by counts, not backpropagation. The sign and proportional variants use the same sample recipe. Similarity construction also uses calibration hidden states.")
    s.box(64, 220, 580, 130, "CALIBRATION: WikiText-103 train\n200 × 1,024 = 204,800 input tokens", SAND, BRONZE, 28)
    s.box(794, 220, 582, 130, "EVALUATION: WikiText-103 test\n100 × 1,024 input tokens", LEAF, OLIVE, 28)
    s.box(64, 435, 580, 130, "Count assignments → fit bias b\nMeasure expert similarity → select removals", ROSE, MAROON, 27)
    s.box(794, 435, 582, 130, "Freeze b and removal choices\nMeasure balance, perplexity and guards", LEAF, OLIVE, 27)
    s.arrow(354, 356, 354, 426)
    s.arrow(1085, 356, 1085, 426, OLIVE)
    s.arrow(652, 500, 785, 500)
    s.text(64, 640, "No optimizer. No backward pass. No expert-weight fine-tuning.\nRefit = another count-based bias calibration after pruning.", 30, 1260)
    s.takeaway("Test data measures transfer and quality; it is not the data used to fit the selection biases.")

    s = new("How the balancing update works", "Underused experts receive a boost; overused experts receive a penalty.",
            "Source of truth: routerguard/balance.py::bias_delta. u = 0.001; cumulative counts.",
            "c_i is an expert's cumulative assignment count and c_bar is the within-layer mean. The sign rule takes a fixed-magnitude step. The proportional rule scales by the relative gap. Important implementation caveat: the proportional negative update is not clipped to −u; heavily overused experts can receive a larger-magnitude negative step. We do not claim proportional updates are bounded by u or eliminate all overshoot.")
    s.heading(64, 220, "A / sign update", 610)
    s.box(64, 285, 615, 130, "b_i ← b_i + u · sign(c_mean − c_i)", ROSE, MAROON, 28)
    s.bullets(64, 467, ["Uses the direction of imbalance.",
                       "A fixed step can keep moving near balance."], 610)
    s.heading(762, 220, "B / proportional update", 610, OLIVE)
    s.box(762, 285, 614, 130, "b_i ← b_i + u · (c_mean − c_i)\n                       / (c_mean + ε)", LEAF, OLIVE, 27)
    s.bullets(762, 467, ["Uses the relative size of the gap.",
                        "Step shrinks near balance; it is not clipped."], 610)
    s.text(64, 689, "Per layer: 64 bias values initially; freeze them after one calibration pass.", 28, 1300)
    s.takeaway("Choose the update by measured balance, routing shift and prediction quality — not intuition alone.")

    s = new("What does redundancy mean?", "Compare expert outputs on the same inputs — not their names or usage counts.",
            "Implementation: similarity.py + prune.py; all experts run during this calibration analysis.",
            "Each expert sees the same hidden states, making output comparisons meaningful. We subtract the across-expert mean for each token and compute cosine similarities. Greedy pruning prioritizes lack of uniqueness with utilization as a secondary term, recomputing as experts are removed. Similarity is a heuristic; it is not a guarantee that a network can be deleted without loss. This calibration analysis is more expensive than ordinary top-8 sparse inference.")
    s.box(64, 225, 380, 120, "Common calibration\nhidden states h", SAND, BRONZE, 29)
    for y, label in [(225, "Expert E1(h)"), (390, "Expert E2(h)"), (555, "… Expert E64(h)")]:
        s.box(575, y, 330, 105, label, WHITE, INK, 29)
        s.arrow(452, 285, 566, y + 52, BRONZE)
    s.box(1020, 340, 356, 190, "Mean-center outputs\n↓\nCosine similarity\nmatrix per layer", ROSE, MAROON, 28)
    for y in (277, 442, 607):
        s.arrow(912, y, 1011, 435)
    s.text(64, 696, "Greedy removal: low uniqueness + utilization signal → remove → recompute.", 28, 1300)
    s.takeaway("Similar outputs on sampled text are evidence to test, not proof that two experts are interchangeable.", MAROON, ROSE)

    s = new("What physical pruning changes", "Uniform 50% removal keeps 32 experts in every layer; transformer depth stays 16.",
            "Diagram is schematic; actual kept expert IDs are recorded in pruned_removal.json.",
            "The highlighted cells show eight selected experts; they are schematic, not observed IDs for one token. Physical pruning removes expert modules and corresponding gate rows. We slice and recompute routing over the kept experts rather than dropping outputs after routing. Bias vectors must be re-indexed to the kept expert order. Uniform 25% pruning keeps 48; uniform 50% keeps 32. The layer-budget variant is different and is discussed separately.")
    s.heading(64, 220, "Before: 64 stored / top-8", 600)
    s.heading(815, 220, "After: 32 stored / top-8", 600)
    s.bank(64, 310, 64, 8)
    s.bank(815, 310, 32, 8)
    s.arrow(584, 385, 781, 385)
    s.text(600, 320, "remove\nhalf", 27, 160, MAROON)
    s.bullets(64, 550, ["Remove complete expert modules.",
                       "Slice matching rows of the router gate."], 600)
    s.bullets(815, 550, ["Re-index the saved bias to surviving experts.",
                        "Optional refit recalibrates the smaller model."], 560)
    s.takeaway("Stored expert count shrinks; uniform pruning still selects eight experts per token per layer.")

    s = new("How we test the hypothesis", "Controlled comparisons: same checkpoint, precision and held-out token block.",
            "Sources: ablation_2x2.json for each selected full run; 16 mask-evaluation cells per run.",
            "The core interaction compares original vs biased routing and frequency vs redundancy pruning. Random rankings with seeds 42 and 123 are additional controls. Each run tests 25% and 50% removal. This produces 16 cells: 2 router states × 2 ratios × (2 random seeds + frequency + redundancy). The materialized headline is predeclared redundancy at 50%, not whichever cell looks best after seeing results.")
    s.table(64, 220, [290, 340, 340, 342], ["Router", "Random control", "Frequency", "Redundancy"],
            [["Original", "Seeds 42 / 123", "Least-used first", "Least-unique first"],
             ["Frozen bias", "Seeds 42 / 123", "Counts after bias", "Similarity + counts"]], 100, 26)
    s.box(64, 590, 610, 120, "Repeat for 25% and 50% removal", SAND, BRONZE, 29)
    s.box(766, 590, 610, 120, "Then physically prune the\npredeclared 50% redundancy arm", ROSE, MAROON, 28)
    s.arrow(682, 650, 758, 650)
    s.takeaway("Question: does balancing change which experts can be removed safely?")

    s = new("Engineering checks and evidence", "A working notebook is necessary, but it is not evidence that the method wins.",
            "Sources: tests/, configs/protocol.yaml, env.txt, notebook_settings.json and metrics/*.json.",
            "Explain the separation of software correctness from scientific validity. Tests use small real Transformers model classes on CPU. They cover no-op behavior, selection-only bias, pruning semantics, device handling and pipeline output. The real GPU experiment separately tests the hypothesis. Physical and simulated 8-bit outputs are not claimed bitwise identical; small numerical differences exist. Logs and manifests make the recorded experiment inspectable.")
    for x, title, items in [
        (64, "Software checks", ["Zero-bias/no-removal patch preserves behavior.",
                                 "Mask simulation agrees with physical removal under tested tolerances.",
                                 "Bias selection is separated from mixing."]),
        (762, "Experiment record", ["Pinned versions + actual 8-bit CUDA preflight.",
                                  "Resolved config, code revision, bias tensors and logs.",
                                  "Separate smoke runs from full-run evidence."]),
    ]:
        s.heading(x, 215, title, 610)
        s.bullets(x, 300, items, 610, gap=32)
    s.takeaway("Passing regression tests validates implementation behavior, not compression quality.")

    s = new("What the metrics tell us", "Read balance, quality, storage and runtime as different questions.",
            "Perplexity and Gini: lower is better. Accuracy: higher is better. Context matters for every number.",
            "Perplexity is exp(mean next-token negative log likelihood); it is not a percentage accuracy. Gini measures uneven assignment counts, not language competence. The KL guard measures routing shift. Tensor storage counts state-dict tensor bytes, not serialized file size or peak VRAM. Forward-pass throughput does not equal autoregressive generation speed. MMLU is our custom 3-shot letter-scoring setup, not a published lm-eval score.")
    s.table(64, 210, [280, 600, 432], ["Metric", "Question", "Do not confuse it with"],
            [["Gini ↓", "Are expert assignments more even?", "Language quality"],
             ["Routing KL ↓", "How much did router scores shift?", "A per-layer safety guarantee"],
             ["Perplexity ↓", "How well are test tokens predicted?", "Percentage accuracy"],
             ["Tensor bytes ↓", "How much counted storage remains?", "Peak VRAM / checkpoint file"],
             ["MMLU / tok·s⁻¹", "QA accuracy / forward-pass rate", "Accuracy retention / speedup"]], 83, 24)
    s.takeaway("Better load balance can coexist with worse language quality. Measure both.")

    sign, prop, lb = (f[k] for k in ("sign", "prop", "lb"))
    sb, pb = sign["balance"], prop["balance"]
    s = new("Result 1 / balance transfers", "Both update rules improve held-out Gini; proportional routing shifts less.",
            "Evidence: sign.balance and prop.balance in facts.json. Gini averages across all 16 layers.",
            "Lower Gini is better: sign improves held-out Gini more, while proportional has a lower routing KL. The transfer ratio is the held-out Gini reduction divided by the calibration reduction. The configured field max_kl_nats is checked against the layer mean in this implementation. Sign's mean passes 0.05, but 8 individual layers exceed it; proportional's maximum is below 0.05. Do not say every layer passed in the sign run.")
    s.table(64, 215, [455, 420, 437], ["Measured quantity", "A / sign", "B / proportional"],
            [["Held-out Gini before", f"{sb['gini_eval']['before']:.4f}", f"{pb['gini_eval']['before']:.4f}"],
             ["Held-out Gini after ↓", f"{sb['gini_eval']['after']:.4f}", f"{pb['gini_eval']['after']:.4f}"],
             ["Transfer ratio", f"{sb['transfer_ratio']:.4f}", f"{pb['transfer_ratio']:.4f}"],
             ["Mean layer KL ↓", f"{sb['kl_mean_nats']:.5f}", f"{pb['kl_mean_nats']:.5f}"],
             ["Maximum layer KL", f"{sb['kl_max_nats']:.5f}", f"{pb['kl_max_nats']:.5f}"]], 78, 27)
    s.text(64, 724, "Guard caveat: the 0.05 threshold is applied to the mean, not every layer.", 27, 1300, MAROON)
    s.takeaway("Trade-off: sign gives stronger load equalization; proportional preserves routing more closely.")

    s = new("Result 2 / frequency wins", "Mask-simulation perplexity; lower is better. Baseline unpruned PPL = 15.2721.",
            "Evidence: selected sign/prop ablation_2x2.json files. All figures below are mask simulation.",
            "At both removal ratios the centered-cosine redundancy ranking loses to frequency. The original-router frequency 25% cell is 13.0027, better than baseline on this one test block, but it was not materialized or measured on another corpus, so do not sell it as a confirmed deployment result. The key registered sign gain is 46.1404 minus 70.1658, which is negative 24.0254 instead of the required positive 1.0. Proportional still loses to frequency.")
    rows = []
    for key, label, router, rank in [
        ("sign", "Original / frequency", "unbalanced", "frequency"),
        ("sign", "Original / redundancy", "unbalanced", "redundancy"),
        ("sign", "Sign / frequency", "balanced", "frequency"),
        ("sign", "Sign / redundancy", "balanced", "redundancy"),
        ("prop", "Proportional / frequency", "balanced", "frequency"),
        ("prop", "Proportional / redundancy", "balanced", "redundancy"),
    ]:
        rows.append([label, f"{cell(f, key, router, rank, .25):.4f}", f"{cell(f, key, router, rank, .5):.4f}"])
    s.table(64, 210, [620, 346, 346], ["Router / ranking", "25% removed", "50% removed"], rows, 73, 25)
    s.takeaway("Registered redundancy advantage: FAIL. Do not hide the frequency baseline.", MAROON, ROSE)

    s = new("Result 3 / storage is not quality", "Physical 50% redundancy pruning; compare each router condition explicitly.",
            "Evidence: summary.json + pruned_eval.json. Bytes are state-dict tensor proxies, not file sizes.",
            "The physical uniform models save 3.010 GiB or 45.23% counted tensor bytes relative to the 8-bit starting point. That does not make them good language models. Sign's biased PPL is 70.1675 and proportional's 60.2962, versus 15.2721 unpruned original routing. Refit yields 69.5742 and 59.9987 respectively, only a small recovery. All values are same-precision comparisons; no speedup or accuracy retention is established.")
    before = sign["pruned_eval"]["params"]["checkpoint_bytes"] + sign["summary"]["checkpoint_bytes_saved"]
    after = sign["pruned_eval"]["params"]["checkpoint_bytes"]
    saved_pct = 100 * (before - after) / before
    s.heading(64, 220, "Counted tensor storage", 610)
    for y, label, value, color in [(320, "Before", before / 2**30, BRONZE), (455, "After", after / 2**30, MAROON)]:
        s.text(64, y - 40, f"{label}: {value:.3f} GiB", 29, 600)
        s.rect(64, y, 600 * value / (before / 2**30), 60, SAND if label == "Before" else ROSE, color)
    s.text(64, 595, f"{saved_pct:.2f}% saved", 48, 610, MAROON)
    s.table(762, 220, [330, 284], ["Model condition", "Test PPL ↓"],
            [["Unpruned", f"{sign['summary']['baseline_ppl']:.4f}"],
             ["Sign + bias", f"{sign['summary']['pruned_ppl_balanced']:.4f}"],
             ["Sign + refit", f"{sign['summary']['refit_ppl']:.4f}"],
             ["Prop. + bias", f"{prop['summary']['pruned_ppl_balanced']:.4f}"],
             ["Prop. + refit", f"{prop['summary']['refit_ppl']:.4f}"]], 80, 25)
    s.takeaway("We reduced storage, but did not preserve quality. Better than another pruned arm ≠ good enough.", MAROON, ROSE)

    s = new("Result 4 / layer budgets collapsed", "Same total removals; concentrating damage can destroy useful capacity.",
            "Evidence: lb.pruned_removal + lb.summary. Interpretation is a failure analysis, not a proven causal ablation.",
            "The layer-budget arm keeps 512 experts total but distributes them unevenly. Layers 1, 2 and 15 retain one expert each; their top-k becomes 1 rather than 8. Small differences in the mean-centered similarity signal get amplified by allocation. This is a plausible explanation for failure, not an independently isolated causal proof. The optional refit fails separately because a stack operation assumes equal expert-vector lengths. The failure is recorded in notes; refit_ppl is null, not zero.")
    kept = lb["pruned_removal"]["kept_per_layer"]
    s.text(64, 211, "Experts kept by layer (uniform reference = 32)", 29, 1250)
    x0, y0, scale = 100, 545, 4.6
    s.line(x0 - 10, y0 - 32 * scale, 1325, y0 - 32 * scale, OLIVE, 2, dashed=True)
    for i in range(16):
        count = kept[str(i)]
        color = MAROON if count < 8 else BRONZE
        s.rect(x0 + i * 77, y0 - count * scale, 42, max(6, count * scale),
               ROSE if count < 8 else SAND, color)
        s.text(x0 + i * 77 - 2, y0 - count * scale - 38, str(count), 23, 65, color)
        s.text(x0 + i * 77, y0 + 18, str(i), 23, 65)
    s.text(64, 624, f"Biased physical-model PPL: {lb['summary']['pruned_ppl_balanced']:,.1f}\nRefit: failed on unequal expert-count tensor shapes; no refit PPL.", 29, 1300, MAROON)
    s.takeaway("Next version needs per-layer capacity floors, a stable allocation signal and ragged-count support.", MAROON, ROSE)

    s = new("What MMLU and throughput do not prove", "Measured on the physical pruned models without selection bias, before refit.",
            "Evidence: each run's pruned_eval.json. No unpruned MMLU or throughput baseline was measured.",
            "These are not measurements of the refitted models. All three Wilson intervals include 25% chance accuracy in the four-option setup. Throughput is a 512-token, batch-1 forward pass with 5 warmups and 10 measured passes, not generation. No unpruned baseline means no speedup or retained accuracy can be calculated. Layer-budget's faster figure is particularly misleading because three layers route to one expert and quality collapsed.")
    rows = []
    for key, label in [("sign", "Sign-derived weights"), ("prop", "Prop.-derived weights"), ("lb", "Layer-budget weights")]:
        m, t = f[key]["pruned_eval"]["mmlu"], f[key]["pruned_eval"]["throughput"]
        rows.append([label, f"{100*m['accuracy']:.1f}%",
                     f"{100*m['accuracy_ci95'][0]:.1f}–{100*m['accuracy_ci95'][1]:.1f}%",
                     f"{t['tokens_per_sec_mean']:.1f} ± {t['tokens_per_sec_std']:.1f}"])
    s.table(64, 225, [430, 200, 320, 362], ["Pruned model", "MMLU", "95% Wilson interval", "Forward tokens/s"],
            rows, 100, 24)
    s.bullets(64, 660, ["No accuracy-retention percentage, no measured speedup, no generation-speed claim."], 1312, 28)
    s.takeaway("Performance numbers need a matched baseline and the same router condition.")

    s = new("What we built vs what we ran", "Keep implementation, real-model execution and future work separate.",
            "Evidence: selected run manifests + code. These are three configurations, not three independent seeds.",
            "The main sign experiment, proportional variant, and layer-budget variant were executed. Sign and proportional refit completed. Layer-budget refit was attempted and failed. Repeated main runs bundled in later exports are not new independent scientific configurations or additional seed evidence. Merge and Qwen are implemented support, not completed experiments. There was no gradient-based recovery training.")
    s.table(64, 220, [600, 712], ["Component", "Evidence status"],
            [["Sign / uniform pruning", "Executed; refit completed"],
             ["Proportional / uniform pruning", "Executed; refit completed"],
             ["Layer-wise removal budget", "Executed; optional refit failed"],
             ["Merge-instead-of-remove", "Implemented; not run on checkpoint"],
             ["Qwen / other precisions", "Loader/support; not evaluated here"],
             ["Gradient fine-tuning after pruning", "Not performed"]], 76, 26)
    s.takeaway("Acknowledge the negative results and the unfinished experiments explicitly.")

    s = new("The conclusion we can defend", "Useful engineering and a measured negative pruning result — not a production compressor.",
            "Scope: one OLMoE checkpoint, one precision, one WikiText recipe; limited random-control seeds.",
            "Say exactly what was supported: calibration-fitted biases transfer and proportional updates reduce routing shift. Say what was not supported: the centered-cosine redundancy ranking does not beat frequency pruning, and 50% removal loses substantial quality. Layer allocation exposes a failure mode. Future fixes need a new recorded protocol and new measurements. Do not claim first-ever novelty; the literature claim remains unverified.")
    s.heading(64, 220, "Supported by these runs", 620, OLIVE)
    s.bullets(64, 300, ["Frozen selection biases improve held-out balance.",
                       "Proportional updates reduce routing shift.",
                       "Our pipeline exposes storage–quality trade-offs."], 610, gap=32)
    s.heading(762, 220, "Not supported", 610, MAROON)
    s.bullets(762, 300, ["Redundancy beats frequency pruning.",
                        "50% pruning preserves language quality.",
                        "Faster generation or retained QA accuracy."], 610, gap=32)
    s.text(64, 663, "Next: preserve per-layer capacity → improve importance signals → validate across data/models.", 29, 1300)
    s.takeaway("“Balancing works; our pruning heuristic does not yet deliver quality-preserving compression.”")

    s = new("Viva questions / short answers", "Use this as an appendix, not a wall of text to read aloud.",
            "More detailed answers, formulas and presentation transitions are in Presenter_Notes.md.",
            "If challenged, point back to the exact frame and metric. The useful distinction is always mechanism vs measured claim. No need to defend an unsupported success narrative.")
    s.table(64, 210, [530, 782], ["Professor might ask", "Answer in one sentence"],
            [["Did you train a new model?", "No; count-calibrated biases, then expert removal."],
             ["Which layer did you change?", "MoE blocks in all 16 layers; not attention/depth."],
             ["Why 64 experts but top-8?", "64 stored alternatives; 8 selected per token/layer."],
             ["Why did better balance not help?", "Usage equality is not preservation of useful specialization."],
             ["Why not choose the best PPL cell?", "The physical headline was predeclared; best cell needs confirmation."],
             ["What exactly does 45.23% mean?", "Counted tensor-byte reduction vs the same 8-bit baseline."],
             ["Did all layers pass the KL guard?", "No for sign; the implemented guard checks the mean."]], 75, 23)
    s.takeaway("When unsure, say what was measured, what was not, and which experiment would answer it.")

    s = new("How to present and show the evidence", "A short main story, with technical frames available for questions.",
            "Files: RouterGuard_Professor.excalidraw • individual slides/ • Presenter_Notes.md • facts.json",
            "For a 7-minute explanation follow the short route listed on this frame. For a 12-minute explanation add 04, 05, 09, 10, 11 and 16 as time allows. Open the frame panel in Excalidraw for navigation. Keep the PDF as an offline fallback. Prefer saved metrics to launching a multi-hour GPU job in a viva.")
    s.heading(64, 215, "7-minute route", 1260)
    s.text(64, 280, "00 → 01 → 02 → 03 → 06 → 07 → 08\n→ 12 → 13 → 14 → 15 → 18", 36, 1260, MAROON)
    s.heading(64, 428, "Live explanation, not live retraining", 1260)
    s.bullets(64, 495, ["Open one saved balance.json, one ablation table and one summary.json.",
                       "Point to run settings: model, precision, dataset, batch sizes and code revision.",
                       "Show the layer-budget notes: completion does not mean every optional arm succeeded."], 1280, 27, 25)
    s.takeaway("Lead with the research question. End with the measured answer and the next experiment.")
    return slides


def scene(elements):
    return {
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
        "elements": elements,
        "appState": {"viewBackgroundColor": WHITE, "gridSize": None,
                     "scrollX": 60, "scrollY": 60, "zoom": {"value": 0.5},
                     "frameRendering": {"enabled": True, "clip": True, "name": True, "outline": True}},
        "files": {},
    }


def as_svg(slide):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L8,3 z" fill="context-stroke"/></marker></defs>']
    for e in slide.elements:
        x, y, w, h = (e[k] for k in ("x", "y", "width", "height"))
        stroke, fill = e["strokeColor"], e["backgroundColor"]
        if e["type"] == "rectangle":
            r = 10 if e.get("roundness") else 0
            parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{e["strokeWidth"]}"/>')
        elif e["type"] == "text":
            fs = e["fontSize"]
            center = e["textAlign"] == "center"
            tx = x + w / 2 if center else x
            for i, line in enumerate(e["text"].split("\n")):
                parts.append(f'<text x="{tx}" y="{y + fs + i*fs*1.25}" font-family="DejaVu Sans,Arial,sans-serif" font-size="{fs}" text-anchor="{"middle" if center else "start"}" fill="{stroke}">{html.escape(line)}</text>')
        elif e["type"] in ("line", "arrow"):
            points = " ".join(f"{x+dx},{y+dy}" for dx, dy in e["points"])
            marker = ' marker-end="url(#arrow)"' if e["type"] == "arrow" else ""
            dash = ' stroke-dasharray="8 6"' if e["strokeStyle"] == "dashed" else ""
            parts.append(f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="{e["strokeWidth"]}"{marker}{dash}/>')
    parts.append("</svg>")
    return "\n".join(parts)


def validate(slides):
    all_ids = set()
    problems = []
    for s in slides:
        ids = {e["id"] for e in s.elements}
        for e in s.elements:
            if e["id"] in all_ids:
                problems.append(f"duplicate id {e['id']}")
            all_ids.add(e["id"])
            if e["type"] == "text":
                if e["fontSize"] < 19:
                    problems.append(f"small type {e['id']}")
                if e["x"] < 0 or e["y"] < 0 or e["x"] + e["width"] > W + 2 or e["y"] + e["height"] > H:
                    problems.append(f"text outside frame {e['id']}")
                if e["y"] < 886 and e["y"] + e["height"] > 876:
                    problems.append(f"text hits footer {e['id']}")
            if e.get("containerId") and e["containerId"] not in ids:
                problems.append(f"missing container {e['id']}")
    if problems:
        raise ValueError("\n".join(problems))


def write_notes(slides, f):
    lines = [
        "# RouterGuard — professor presentation guide",
        "",
        "## Open and navigate",
        "",
        "1. Open https://excalidraw.com and use the menu → Open → `RouterGuard_Professor.excalidraw`.",
        "2. Start at frame 00. The frames are laid out left-to-right, top-to-bottom.",
        "3. Use the frame selector (if offered), select a frame and zoom to selection, or import a file from `slides/` for a single-page view.",
        "4. Every box, arrow, table entry and bar is editable. There are no raster screenshots embedded.",
        "5. `RouterGuard_Professor.pdf` is the offline presentation fallback; SVGs in `previews/` also open in a browser.",
        "",
        "## Opening pitch (about 45 seconds)",
        "",
        "> Our project studies post-training compression for a Mixture-of-Experts language model. "
        "Although only a few experts process each token, all experts occupy storage. "
        "We asked whether count-calibrated routing biases and output-similarity-based expert removal "
        "could reduce that storage without retraining. We tested three configurations on the same "
        "8-bit OLMoE checkpoint. Balancing transferred to held-out text, but the redundancy heuristic "
        "lost to frequency pruning and damaged quality. Our contribution is the controlled implementation, "
        "comparison and failure analysis—not a claim of a deployment-ready compressor.",
        "",
        "## Main route (about 7 minutes)",
        "",
        "| Frame | Time | Explain |",
        "|---|---:|---|",
        "| 00 | 25 s | The research question and honest headline |",
        "| 01 | 30 s | Total vs active parameters; quantization vs pruning |",
        "| 02 | 40 s | All 16 MoE blocks; experts are not layers |",
        "| 03 | 45 s | Selection uses s+b; mixing uses s |",
        "| 06 | 35 s | Sign vs proportional count updates |",
        "| 07 | 35 s | Shared-input output similarity is a heuristic |",
        "| 08 | 30 s | What physical expert removal changes |",
        "| 12 | 35 s | Balance transfers; the KL guard checks the mean |",
        "| 13 | 40 s | Frequency baseline beats redundancy |",
        "| 14 | 45 s | 45.23% tensor bytes saved, poor perplexity |",
        "| 15 | 45 s | Uneven budgets collapse three layers; refit fails |",
        "| 18 | 30 s | Supported conclusion and next experiments |",
        "",
        "For 12 minutes, add frames 04 (toy example), 05 (data), 09 (controls), "
        "10 (engineering checks), 11 (metric definitions) and 16 (MMLU/throughput). Frame 19 is the viva appendix.",
        "",
        "## Frame-by-frame speaker notes",
        "",
    ]
    for s in slides:
        lines += [f"### {s.number:02d}. {s.title}", "", s.notes, ""]
    lines += [
        "## Answers to likely follow-up questions",
        "",
        "**Why might similarity pruning fail?** Similarity on sampled calibration outputs can miss "
        "rare but important specialization and interactions. Balanced selection may route tokens "
        "to less suitable experts. These are hypotheses; the experiment does not isolate their causes.",
        "",
        "**What is the exact proportional rule?** `u * (mean_count - count_i) / (mean_count + 1e-12)`. "
        "There is no clipping in `bias_delta`. Positive steps are at most `u` for nonnegative counts; "
        "negative steps can exceed `u` in magnitude. Do not repeat the older docstring's bounded-step claim.",
        "",
        "**How much is the bias storage?** Initially 16 × 64 = 1,024 float32 bias entries, "
        "about 4 KiB of raw numeric values, excluding Python/tensor metadata. It is small compared with model weights.",
        "",
        "**Why does uniform pruning not guarantee a large speedup?** Top-8 stays top-8, so the number "
        "of selected expert computations does not halve. Kernel behavior and memory traffic also matter. "
        "We did not measure a matched unpruned throughput baseline.",
        "",
        "**Is the layer-budget run a clean top-8 comparison?** No. Layers 1, 2 and 15 retain one expert "
        "and clamp to top-1. Its throughput must not be advertised as a quality-preserving speedup.",
        "",
        "**What should be fixed next?** Register a new experiment with a per-layer capacity floor "
        "(at least top-k, preferably a stronger cap), a more stable importance/allocation signal, "
        "ragged-count refit support, and confirmation on other held-out blocks/corpora. "
        "These changes are proposals, not completed improvements.",
        "",
        "**Is this novel?** The combined interaction is our research question. The literature claim "
        "has not been comprehensively verified, so do not claim 'first ever'.",
        "",
        "**Why do some run directories say unknown?** That label reflects missing git discovery at runtime, "
        "not a claim of a new revision. Consult the explicit revision files/manifests and report. "
        "Repeated sign runs inside later exports are not extra independent seeds.",
        "",
        "## Demo without spending GPU quota",
        "",
        "Open saved `balance.json`, `ablation_2x2.json`, `pruned_removal.json` and `summary.json` "
        "from the named archives listed in `facts.json`. The deck derives numbers from those exact full runs. "
        "Do not launch a roughly three-hour full experiment during a viva. If showing the notebook, "
        "show the pinned setup, CUDA test, tiny smoke settings and opt-in full-run gates.",
        "",
        "## Claim boundaries",
        "",
        "- Smoke figures never enter the results slides.",
        "- Balancing success is not accuracy success.",
        "- Mask-simulation tables and physical-model tables are labelled separately.",
        "- 45.23% is a counted state-dict tensor-byte proxy, not a measured `.safetensors` file size or peak VRAM saving.",
        "- MMLU/throughput were measured before applying selection bias/refit contexts to the pruned weights.",
        "- No unpruned MMLU or throughput baseline: no accuracy-retention or speedup percentage.",
        "- The sign KL gate passes its mean despite eight layers individually exceeding 0.05.",
        "- Layer-budget refit failed and its missing result is not a zero.",
        "- Qwen and merging are not executed experiments in these exports.",
        "",
        "## Evidence map",
        "",
    ]
    for key, record in f.items():
        lines += [f"- **{key}**: `{record['archive']}` → `routerguard-results/{record['run_id']}/`"]
    lines += [
        "",
        "The `facts.json` file is an unchanged JSON snapshot of the chosen source metrics and manifests. "
        "The newer full report `report/routerguard_full_report.tex` covers all three configurations; "
        "`RESULTS_README.md` describes only the older sign run and must not be treated as the current "
        "three-run status.",
        "",
    ]
    (OUT / "Presenter_Notes.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for folder in ("slides", "previews"):
        (OUT / folder).mkdir(exist_ok=True)
    facts = load_facts()
    slides = build_slides(facts)
    validate(slides)
    master = []
    for i, slide in enumerate(slides):
        (OUT / "slides" / f"{slide.slug}.excalidraw").write_text(
            json.dumps(scene(slide.elements), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (OUT / "previews" / f"{slide.slug}.svg").write_text(as_svg(slide), encoding="utf-8")
        dx, dy = (i % 4) * (W + 120), (i // 4) * (H + 120)
        for e in slide.elements:
            element = dict(e)
            element["x"], element["y"] = e["x"] + dx, e["y"] + dy
            master.append(element)
    (OUT / "RouterGuard_Professor.excalidraw").write_text(
        json.dumps(scene(master), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
    write_notes(slides, facts)
    manifest = {
        "source_runs": RUNS, "frame_count": len(slides), "element_count": len(master),
        "slides": [{"number": s.number, "title": s.title, "file": f"slides/{s.slug}.excalidraw",
                    "preview": f"previews/{s.slug}.svg", "element_count": len(s.elements)} for s in slides],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    # Same editable geometry is used for an offline vector-PDF fallback.
    if shutil.which("rsvg-convert") and shutil.which("pdfunite"):
        pdfs = []
        for s in slides:
            pdf = OUT / "previews" / f"{s.slug}.pdf"
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdf),
                            str(OUT / "previews" / f"{s.slug}.svg")], check=True)
            pdfs.append(str(pdf))
        subprocess.run(["pdfunite", *pdfs, str(OUT / "RouterGuard_Professor.pdf")], check=True)
    if shutil.which("rsvg-convert"):
        thumbs = []
        for slide in slides:
            svg = OUT / "previews" / f"{slide.slug}.svg"
            png = svg.with_suffix(".png")
            subprocess.run(["rsvg-convert", "-w", "1008", "-o", str(png), str(svg)], check=True)
            image = Image.open(png).convert("RGB")
            image.thumbnail((480, 320))
            tile = Image.new("RGB", (500, 355), "#e8e4df")
            tile.paste(image, (10, 25))
            ImageDraw.Draw(tile).text((10, 5), f"{slide.number:02d}  {slide.title}", fill=INK)
            thumbs.append(tile)
        overview = Image.new("RGB", (2000, 355 * math.ceil(len(thumbs) / 4)), "#e8e4df")
        for i, image in enumerate(thumbs):
            overview.paste(image, ((i % 4) * 500, (i // 4) * 355))
        overview.save(OUT / "overview.png")
    (OUT / "README.md").write_text(textwrap.dedent("""\
        # RouterGuard — Excalidraw professor presentation

        Open `RouterGuard_Professor.excalidraw` at https://excalidraw.com using menu → Open.
        Frames are numbered 00–20, left-to-right then top-to-bottom.
        The entire board and each file in `slides/` are natively editable.
        Use `RouterGuard_Professor.pdf` for an offline presentation fallback.

        Start with `Presenter_Notes.md`: it has a 7-minute route, a longer route,
        frame-by-frame explanations, viva answers, caveats and source locations.
        `facts.json` preserves the selected raw metric records; `manifest.json` indexes frames.
        `previews/` contains vector SVG/PDF copies rendered from the same geometry.

        This deck includes the sign, proportional and layer-budget full runs.
        It does not use smoke figures as scientific results or claim that pruning preserved quality.
        It does not modify experiment code or overwrite existing reports/submission files.

        Rebuild from the repository root:
        `python3 tools/build_excalidraw_presentation.py`
        (Pillow required; rsvg-convert and pdfunite optional for PDF output.)
        """), encoding="utf-8")
    archive_path = OUT / "RouterGuard_Presentation_Pack.zip"
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(OUT.rglob("*")):
            if path.is_file() and path != archive_path:
                z.write(path, path.relative_to(OUT))
    print(json.dumps(manifest, indent=2))
    print("Presentation pack:", archive_path)


if __name__ == "__main__":
    main()
