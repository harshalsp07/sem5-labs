"""Vector diagrams for the RouterGuard report; no model measurements are invented."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

INK = "#183957"
TEAL = "#087784"
AMBER = "#996719"
RUST = "#B44C38"
MUTED = "#586B79"
PALE = "#EDF3F6"
GREEN_PALE = "#E7F3F1"
WARM_PALE = "#FBF2DF"


def canvas(height):
    fig, ax = plt.subplots(figsize=(7, height))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    fig.subplots_adjust(left=.005, right=.995, bottom=.015, top=.985)
    return fig, ax


def box(ax, xy, wh, title, body, color=INK, fill=PALE, title_size=9.3):
    x, y = xy
    w, h = wh
    ax.add_patch(Rectangle((x, y), w, h, linewidth=.8, edgecolor=color, facecolor=fill))
    points_per_unit = ax.figure.get_figheight() * 72 * .97
    ax.text(x + .015, y + h - 4 / points_per_unit, title, color=color, fontsize=title_size,
            weight="bold", va="top", ha="left")
    ax.text(x + .015, y + h - 17 / points_per_unit, body, color=INK, fontsize=8.8,
            va="top", ha="left", linespacing=1.15)


def arrow(ax, points, color=INK, dashed=False):
    for a, b in zip(points[:-2], points[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=1.0,
                linestyle="--" if dashed else "-")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>",
                                mutation_scale=10, linewidth=1.0, color=color,
                                linestyle="--" if dashed else "-",
                                shrinkA=0, shrinkB=1))


def save(fig, directory, name):
    directory = Path(directory)
    fig.savefig(directory / (name + ".pdf"), bbox_inches="tight", pad_inches=.03)
    fig.savefig(directory / (name + ".png"), bbox_inches="tight", pad_inches=.03, dpi=210)
    plt.close(fig)


def build_diagrams(directory):
    """Draw the actual data boundaries and model conditions used by the run."""
    fig, ax = canvas(3.65)
    box(ax, (.015, .80), (.625, .18), "FROZEN MODEL + CALIBRATION TEXT",
        "8-bit OLMoE  /  WikiText train: 204,800 tokens")
    box(ax, (.685, .80), (.30, .18), "HELD-OUT TEST TEXT",
        "102,400 input tokens", color=INK)
    box(ax, (.015, .52), (.295, .17), "ORIGINAL ROUTER",
        "Counts, baseline PPL\nExpert-output similarities")
    box(ax, (.345, .52), (.295, .17), "CALIBRATED ROUTER",
        "Fit and freeze selection biases\nRecollect counts + similarities", TEAL, GREEN_PALE)
    box(ax, (.015, .255), (.625, .16), "16 MASK-SIMULATION EVALUATIONS",
        "2 routers × 4 ranking instances × 2 removal ratios")
    box(ax, (.015, .015), (.295, .15), "PHYSICAL REMOVAL",
        "Fixed 50% redundancy arm\n32 experts per MoE layer")
    box(ax, (.345, .015), (.64, .15), "NATIVE-MODEL MEASUREMENTS",
        "No-bias metrics  →  sliced-bias PPL  →  refitted-bias PPL", TEAL, GREEN_PALE)
    arrow(ax, [(.165, .80), (.165, .69)])
    arrow(ax, [(.49, .80), (.49, .69)], TEAL)
    arrow(ax, [(.165, .52), (.165, .415)])
    arrow(ax, [(.49, .52), (.49, .415)], TEAL)
    arrow(ax, [(.165, .255), (.165, .165)])
    arrow(ax, [(.31, .085), (.345, .085)])
    arrow(ax, [(.82, .80), (.82, .335), (.64, .335)], INK, True)
    arrow(ax, [(.82, .335), (.82, .165)], INK, True)
    ax.text(.84, .55, "Evaluation only;\nnot used to fit\nbiases or keep sets",
            color=MUTED, fontsize=8.4, va="center", linespacing=1.4)
    save(fig, directory, "workflow")

    fig, ax = canvas(2.35)
    box(ax, (.015, .365), (.175, .255), "TOKEN STATE", "Input x")
    box(ax, (.235, .365), (.18, .255), "GATE LOGITS", "s = Wg x")
    box(ax, (.48, .69), (.28, .28), "SELECTION PATH",
        "Top-8 from s + b\nBias changes indices only", TEAL, GREEN_PALE)
    box(ax, (.48, .025), (.28, .28), "WEIGHTING PATH",
        "Softmax from unbiased s\nGather selected probabilities")
    box(ax, (.815, .365), (.17, .255), "MoE OUTPUT", "Selected experts\nweighted sum", title_size=8.7)
    arrow(ax, [(.19, .49), (.235, .49)])
    arrow(ax, [(.415, .49), (.445, .49), (.445, .83), (.48, .83)], TEAL)
    arrow(ax, [(.445, .49), (.445, .165), (.48, .165)])
    arrow(ax, [(.76, .83), (.90, .83), (.90, .62)], TEAL)
    arrow(ax, [(.76, .165), (.90, .165), (.90, .365)])
    arrow(ax, [(.62, .69), (.62, .305)], TEAL, True)
    ax.text(.64, .50, "selected\nindices", va="center", fontsize=8.1, color=TEAL)
    save(fig, directory, "selection_only")

    fig, ax = canvas(2.75)
    box(ax, (.015, .60), (.29, .28), "1  COMPARE", "Run all 64 experts on\ncommon calibration states")
    box(ax, (.35, .60), (.29, .28), "2  MEASURE", "Center expert outputs;\ncompute cosine matrix S")
    box(ax, (.685, .60), (.29, .28), "3  RANK + REMOVE",
        "Score surviving experts;\ndrop highest removal priority", TEAL, GREEN_PALE)
    box(ax, (.685, .075), (.29, .28), "4  CHECK BUDGET",
        "Keep 48 experts (25% removed)\nor 32 experts (50% removed)", AMBER, WARM_PALE)
    box(ax, (.35, .075), (.29, .28), "5  MATERIALIZE", "Registered 50% arm only:\nslice gate + expert modules")
    box(ax, (.015, .075), (.29, .28), "6  EVALUATE", "Native model, sliced bias,\nthen calibration-only refit")
    arrow(ax, [(.305, .74), (.35, .74)])
    arrow(ax, [(.64, .74), (.685, .74)], TEAL)
    arrow(ax, [(.83, .60), (.83, .355)], TEAL)
    arrow(ax, [(.685, .215), (.64, .215)], AMBER)
    arrow(ax, [(.35, .215), (.305, .215)])
    arrow(ax, [(.975, .215), (.997, .215), (.997, .96), (.83, .96), (.83, .88)], TEAL)
    ax.text(.68, .985, "Otherwise: update survivor scores and repeat",
            color=TEAL, fontsize=8.0, va="bottom", ha="center")
    ax.text(.015, .45, "Similarity is collected once per router condition; only survivor scores are recomputed.",
            fontsize=8.2, color=MUTED, va="center")
    save(fig, directory, "greedy_pruning")

    # Schematic banks, not the actual keep set or routing choices for a token.
    fig, ax = canvas(1.12)
    ax.text(.015, .94, "Original layer", color=INK, fontsize=10, weight="bold", va="top")
    ax.text(.59, .94, "Pruned layer", color=TEAL, fontsize=10, weight="bold", va="top")
    for start, kept in [(.015, 8), (.59, 4)]:
        for row in range(4):
            for col in range(16):
                present = col < kept * 2
                selected = present and row == 1 and col < 8
                ax.add_patch(Rectangle(
                    (start + col * .022, .26 + row * .12), .015, .072,
                    edgecolor=TEAL if selected else "#a2b4bf",
                    facecolor=TEAL if selected else (PALE if present else "white"),
                    linewidth=.55,
                ))
    arrow(ax, [(.40, .48), (.54, .48)], TEAL)
    ax.text(.47, .71, "Remove 50%", ha="center", fontsize=9, color=TEAL)
    ax.text(.015, .09, "64 stored experts · top-8 routing", color=INK, fontsize=8.5)
    ax.text(.59, .09, "32 stored experts · top-8 routing", color=INK, fontsize=8.5)
    save(fig, directory, "expert_banks")
