"""Data-derived figures + value macros for the RouterGuard full report.

Reads the three completed Kaggle exports (uniform-sign, proportional, layer-budget)
and renders every figure in one warm, restrained palette (no blues).
Outputs vector PDFs (used by LaTeX) and PNG previews.

    python3 tools/report_figures_v2.py
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures_full"
CACHE = OUT / "_cache"

ZIPS = {
    "sign": ROOT / "routerguard-kaggle-results.zip",
    "prop": ROOT / "routerguard-kaggle-results-propotional.zip",
    "lb": ROOT / "routerguard-kaggle-results-layer-budget.zip",
}
RUNS = {
    "sign": "20261115-132639_unknown_kaggle_full",
    "prop": "20261115-192307_unknown_kaggle_proportional",
    "lb": "20261115-214158_unknown_kaggle_layer_budget",
}

# ---- the single palette used by every figure (warm; no blues) ----------------
INK = "#2B2521"
MAROON = "#7A2E2E"
MAROON_D = "#59211F"
MAROON_L = "#B07A6E"
BRONZE = "#9A6A1F"
BRONZE_L = "#C9A96A"
OLIVE = "#5F6F3E"
GRAY = "#6E675F"
GRAY_L = "#B9B1A4"
PAPER = "#FAF6EE"
TINT_M = "#F2E3DF"
TINT_B = "#F5ECDA"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Noto Serif", "DejaVu Serif"],
    "font.size": 9.2,
    "axes.edgecolor": GRAY,
    "axes.labelcolor": INK,
    "axes.linewidth": 0.7,
    "axes.titlecolor": INK,
    "axes.titleweight": "bold",
    "axes.titlesize": 10.2,
    "xtick.color": GRAY,
    "ytick.color": GRAY,
    "xtick.labelcolor": INK,
    "ytick.labelcolor": INK,
    "legend.frameon": False,
    "legend.fontsize": 8.4,
    "pdf.fonttype": 42,
    "savefig.facecolor": "white",
    "axes.axisbelow": True,
})

CMAP_SIM = LinearSegmentedColormap.from_list(
    "warmdiv", [MAROON_D, "#E8D5CB", PAPER, "#EAD9B4", BRONZE])


# --------------------------------------------------------------------------
def load_all():
    for key, zp in ZIPS.items():
        d = CACHE / key / "routerguard-results" / RUNS[key]
        if not (d / "metrics" / "summary.json").exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zp) as z:
                z.extractall(CACHE / key)
    data = {}
    for key in ZIPS:
        d = CACHE / key / "routerguard-results" / RUNS[key]
        data[key] = {"dir": d,
                     "summary": json.load(open(d / "metrics" / "summary.json")),
                     "ablation": json.load(open(d / "metrics" / "ablation_2x2.json")),
                     "pruned": json.load(open(d / "metrics" / "pruned_eval.json")),
                     "balance": json.load(open(d / "metrics" / "balance.json")),
                     "gates": json.load(open(d / "metrics" / "gates.json"))}
    return data


def kl(summary, key, arm):
    return [summary[arm]["kl_per_layer"][str(i)] for i in range(16)]


def layer_redundancies(lb_dir):
    sim_dir = lb_dir / "sim_unbalanced"
    out = []
    for layer in range(16):
        m = np.load(sim_dir / f"layer_{layer:02d}.npy")
        n = m.shape[0]
        off = m[~np.eye(n, dtype=bool)]
        out.append(float(off.mean()))
    return np.array(out)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=0.04)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.04, dpi=200)
    plt.close(fig)
    print("  figure:", name)


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


# ---- 1. headline materialized perplexities --------------------------------
def fig_headline(d):
    rows = [  # label, value, color, note
        ("Unpruned baseline", d["sign"]["summary"]["baseline_ppl"], INK, ""),
        ("Frequency ranking @50% (mask sim.)",
         46.1404, GRAY_L, "reference: best mask-simulated arm"),
        ("Proportional biases + refit", d["prop"]["summary"]["refit_ppl"], BRONZE, ""),
        ("Proportional biases (sliced)", d["prop"]["summary"]["pruned_ppl_balanced"], BRONZE_L, ""),
        ("Sign biases + refit", d["sign"]["summary"]["refit_ppl"], MAROON, ""),
        ("Sign biases (sliced)", d["sign"]["summary"]["pruned_ppl_balanced"], MAROON_L, ""),
        ("Layer budget (sign)", d["lb"]["summary"]["pruned_ppl_balanced"], MAROON_D, ""),
    ]
    fig, ax = plt.subplots(figsize=(6.9, 3.05))
    y = np.arange(len(rows))[::-1]
    for yy, (label, value, color, note) in zip(y, rows):
        ax.barh(yy, value, height=0.62, color=color, edgecolor=INK, linewidth=0.4,
                zorder=3)
        txt = f"{value:,.2f}" if value < 1000 else f"{value:,.0f}"
        ax.text(value * 1.07, yy, txt, va="center", ha="left", fontsize=8.6,
                color=INK, fontweight="bold")
    ax.set_xscale("log")
    ax.set_xlim(10, 3e5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.8)
    ax.set_xticks([15, 50, 100, 500, 1000, 10000, 100000])
    ax.set_xticklabels(["15", "50", "100", "500", "1k", "10k", "100k"])
    ax.set_xlabel("WikiText-103 test perplexity (log scale) - lower is better")
    ax.grid(axis="x", color=GRAY_L, alpha=0.35, lw=0.5)
    ax.axvline(15.2721, color=INK, lw=0.8, ls=(0, (2, 3)), zorder=2)
    style_axes(ax)
    save(fig, "headline_ppl")


# ---- 2. Gini balance, sign vs proportional ---------------------------------
def fig_gini(d):
    s = d["sign"]["summary"]["balance"]
    p = d["prop"]["summary"]["balance"]
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.7), sharey=True)
    for ax, (name, sb, pb) in zip(
            axes, [("Calibration (204,800 tokens)", s["gini_calib"], p["gini_calib"]),
                   ("Held-out test (102,400 tokens)", s["gini_eval"], p["gini_eval"])]):
        x = np.arange(2)
        w = 0.36
        ax.bar(x - w / 2, [sb["before"], pb["before"]], w, color=GRAY_L,
               edgecolor=INK, lw=0.4, label="Original router", zorder=3)
        ax.bar(x + w / 2, [sb["after"], pb["after"]], w, color=[MAROON, BRONZE],
               edgecolor=INK, lw=0.4, zorder=3)
        for xi, (b, a, c) in enumerate([(sb, sb, MAROON), (pb, pb, BRONZE)]):
            gain = b["before"] - b["after"]
            ax.annotate(f"-{gain:.4f}", (xi + w / 2, a["after"]), xytext=(0, 3),
                        textcoords="offset points", ha="center", fontsize=8,
                        color=c, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(["Sign update\n$u=0.001$", "Proportional update\n$u=0.001$"],
                           fontsize=8.6)
        ax.set_title(name)
        ax.set_ylim(0, 0.34)
        ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
        style_axes(ax)
    axes[0].set_ylabel("Mean layer Gini (lower = more even)")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[1].text(0.97, 0.965, "transfer ratio: sign 0.9074 / prop. 0.9417",
                 transform=axes[1].transAxes, ha="right", va="top", fontsize=7.8,
                 color=GRAY)
    fig.tight_layout(w_pad=1.6)
    save(fig, "gini_balance")


# ---- 3. per-layer KL shift ---------------------------------------------------
def fig_kl(d):
    s_bal = kl(d["sign"]["summary"], "sign", "balance")
    s_ref = kl(d["sign"]["summary"], "sign", "refit")
    p_bal = kl(d["prop"]["summary"], "prop", "balance")
    p_ref = kl(d["prop"]["summary"], "prop", "refit")
    x = np.arange(16)
    fig, ax = plt.subplots(figsize=(6.9, 2.85))
    ax.plot(x, s_bal, "-o", color=MAROON, lw=1.3, ms=4, label="sign - balance pass")
    ax.plot(x, s_ref, "--s", color=MAROON, lw=1.0, ms=3.6, mfc="white",
            alpha=0.75, label="sign - refit pass (pruned model)")
    ax.plot(x, p_bal, "-o", color=BRONZE, lw=1.3, ms=4, label="proportional - balance pass")
    ax.plot(x, p_ref, "--s", color=BRONZE, lw=1.0, ms=3.6, mfc="white",
            alpha=0.8, label="proportional - refit pass (pruned model)")
    ax.axhline(0.05, color=GRAY, lw=0.9, ls=(0, (4, 3)))
    ax.text(15.35, 0.0508, "gate = 0.05 nats", color=GRAY, fontsize=7.8, ha="right")
    ax.fill_between([-0.5, 15.5], 0.05, 0.075, color=TINT_M, zorder=0)
    ax.set_xlim(-0.5, 15.5)
    ax.set_ylim(0, 0.078)
    ax.set_xticks(x)
    ax.set_xlabel("OLMoE MoE layer")
    ax.set_ylabel("KL(router$_{biased}$ || router$_{original}$), nats")
    ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
    ax.legend(ncol=2, loc="upper right", fontsize=7.8)
    style_axes(ax)
    save(fig, "kl_per_layer")


# ---- 4. ablation grid ---------------------------------------------------------
def ablation_cells(d, which):
    out = {}
    for c in d[which]["ablation"]["cells"]:
        if c.get("layer_budget"):
            continue
        out[(c["router"], c["ranking"], c["ratio"])] = c["perplexity"]
    return out


def fig_ablation(d):
    cs = ablation_cells(d, "sign")
    cp = ablation_cells(d, "prop")
    ranks = [("random", "random[s42]"), ("random", "random[s123]"),
             ("frequency", "frequency"), ("redundancy", "redundancy")]
    ratios = [0.25, 0.5]
    series = [("unbalanced", GRAY_L, "Original router"),
              ("balanced-sign", MAROON, "Balanced - sign biases"),
              ("balanced-prop", BRONZE, "Balanced - prop. biases")]
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.9), sharey=True)
    base = d["sign"]["summary"]["baseline_ppl"]
    for ax, ratio in zip(axes, ratios):
        w = 0.26
        xs = np.arange(4)
        for i, (router, color, label) in enumerate(series):
            vals = []
            for kind, rank in ranks:
                if router == "unbalanced":
                    vals.append(cs[("unbalanced", rank, ratio)])
                elif router == "balanced-sign":
                    vals.append(cs[("balanced", rank, ratio)])
                else:
                    vals.append(cp[("balanced", rank, ratio)])
            bars = ax.bar(xs + (i - 1) * w, vals, w, color=color, edgecolor=INK,
                          lw=0.35, label=label, zorder=3)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v * 1.06,
                        f"{v:.1f}", ha="center", fontsize=6.9, color=INK,
                        rotation=90, va="bottom")
        ax.axhline(base, color=INK, lw=0.9, ls=(0, (2, 3)), zorder=2)
        ax.set_yscale("log")
        ax.set_ylim(10, 260)
        ax.set_xticks(xs)
        ax.set_xticklabels(["random\nseed 42", "random\nseed 123", "frequency",
                            "redundancy"], fontsize=8.4)
        ax.set_title(f"{int(ratio * 100)}% experts removed (uniform)")
        ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
        style_axes(ax)
    axes[0].set_ylabel("Held-out perplexity (log)")
    axes[0].legend(loc="upper left", fontsize=7.8)
    fig.tight_layout(w_pad=1.4)
    save(fig, "ablation_grid")


# ---- 5. layer-budget allocation failure ---------------------------------------
def fig_layer_budget(d, red):
    kept = [40, 1, 1, 37, 42, 47, 41, 46, 46, 43, 40, 28, 37, 37, 25, 1]
    x = np.arange(16)
    fig, axes = plt.subplots(2, 1, figsize=(6.9, 4.3), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1.25], "hspace": 0.12})
    ax = axes[0]
    ax.bar(x, red, width=0.62, color=BRONZE_L, edgecolor=INK, lw=0.35, zorder=3)
    ax.axhline(red.min(), color=GRAY, lw=0.8, ls=(0, (3, 3)))
    ax.text(-0.42, red.min() - 0.0008, "allocator shift base (least redundant layer)",
            fontsize=7.2, color=GRAY, ha="left", va="top")
    ax.set_ylim(-0.0175, -0.005)
    ax.set_ylabel("Redundancy signal\n(mean off-diag. cosine)")
    ax.text(15.42, red.min() - 0.0008, "dynamic range only 0.0077 - noise, not structure",
            fontsize=8, color=MAROON, ha="right", va="top")
    ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(ax)

    ax = axes[1]
    colors = [MAROON if k <= 8 else OLIVE for k in kept]
    ax.bar(x, kept, width=0.62, color=colors, edgecolor=INK, lw=0.35, zorder=3,
           label="kept $\\geq$ 9 (olive) / collapsed $\\leq$ 8 (maroon)" if False else None)
    for xi, k in zip(x, kept):
        ax.text(xi, k + 0.8, str(k), ha="center", fontsize=7.6,
                color=MAROON_D if k <= 8 else INK,
                fontweight="bold" if k <= 8 else "normal")
    l_top = ax.axhline(8, color=MAROON, lw=1.0, ls=(0, (5, 3)))
    l_cap = ax.axhline(1, color=GRAY, lw=0.8, ls=(0, (2, 3)))
    ax.legend([l_top, l_cap], ["top-8 routing minimum", "hard cap (1 expert)"],
              loc="upper left", fontsize=7.4, handlelength=2.2, borderaxespad=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels([str(i) for i in x], fontsize=8)
    ax.set_xlabel("OLMoE MoE layer")
    ax.set_ylabel("Experts kept after removal")
    ax.set_ylim(0, 54)
    ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(ax)
    save(fig, "layer_budget")


# ---- 6. similarity heatmap of a collapsed layer --------------------------------
def fig_similarity(lb_dir):
    m = np.load(lb_dir / "sim_unbalanced" / "layer_01.npy").copy()
    np.fill_diagonal(m, np.nan)  # unit diagonal would swamp the color scale
    fig, (ax, hx) = plt.subplots(1, 2, figsize=(6.9, 2.95),
                                 gridspec_kw={"width_ratios": [1.45, 1]},
                                 layout="constrained")
    vmax = float(np.nanmax(np.abs(m)))
    cmap = CMAP_SIM.copy()
    cmap.set_bad(PAPER)
    im = ax.imshow(m, cmap=cmap, norm=TwoSlopeNorm(vcenter=0, vmin=-vmax, vmax=vmax),
                   interpolation="nearest")
    ax.set_xticks([0, 16, 32, 48, 63])
    ax.set_yticks([0, 16, 32, 48, 63])
    ax.set_xlabel("expert index")
    ax.set_ylabel("expert index")
    ax.set_title("Layer 1: centered-cosine similarity (64 $\\times$ 64)")
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
    cb.outline.set_edgecolor(GRAY)
    cb.ax.tick_params(labelsize=7.4)

    off = m[~np.eye(m.shape[0], dtype=bool)]
    hx.hist(off.ravel(), bins=60, color=BRONZE_L, edgecolor=INK, lw=0.2)
    hx.axvline(0, color=MAROON, lw=0.9, ls=(0, (4, 3)))
    hx.axvline(off.mean(), color=INK, lw=0.9)
    hx.text(off.mean() - 0.014, hx.get_ylim()[1] * 0.93, f"mean {off.mean():.4f}",
            fontsize=7.6, color=INK, ha="right")
    hx.set_title("Off-diagonal entries", fontsize=9.2)
    hx.set_xlabel("cosine", fontsize=8.4)
    hx.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(hx)
    save(fig, "similarity_heatmap")


# ---- 7. storage ----------------------------------------------------------------
def fig_storage():
    fig, ax = plt.subplots(figsize=(4.4, 2.75))
    vals = [6.654, 3.644]
    labels = ["Before removal\n6,919.2 M params", "After 50% removal\n3,696.9 M params"]
    bars = ax.bar([0, 1], vals, width=0.52, color=[GRAY_L, BRONZE], edgecolor=INK,
                  lw=0.4, zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.12, f"{v:.3f} GiB", ha="center",
                fontsize=9, fontweight="bold", color=INK)
    ax.annotate("",
                xy=(1, 3.644 + 0.42), xytext=(0, 6.654 + 0.42),
                arrowprops=dict(arrowstyle="-|>", color=MAROON, lw=1.2,
                                connectionstyle="arc3,rad=-0.28"))
    ax.text(0.5, 7.6, "saved 3.010 GiB = 45.23%", ha="center", fontsize=9.4,
            color=MAROON_D, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(labels, fontsize=8.4)
    ax.set_ylabel("Counted state-dict tensor storage")
    ax.set_ylim(0, 8.3)
    ax.grid(axis="y", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(ax)
    save(fig, "storage")


# ---- 8. MMLU per subject ---------------------------------------------------------
def fig_mmlu(d):
    subj = d["sign"]["pruned"]["mmlu"]["per_subject"]
    rows = [(k, v["accuracy"], v["n"]) for k, v in subj.items() if v["n"] >= 8]
    rows.sort(key=lambda r: r[1])
    labels = [f"{k}  (n={n})" for k, a, n in rows]
    vals = [a for k, a, n in rows]
    fig, ax = plt.subplots(figsize=(6.4, 0.34 * len(rows) + 1.1))
    y = np.arange(len(rows))
    colors = [MAROON if a < 0.25 else OLIVE for a in vals]
    ax.barh(y, vals, height=0.6, color=colors, edgecolor=INK, lw=0.35, zorder=3)
    for yy, a in zip(y, vals):
        ax.text(a + 0.012, yy, f"{a * 100:.0f}%", va="center", fontsize=7.8, color=INK)
    ax.axvline(0.25, color=GRAY, lw=0.9, ls=(0, (4, 3)))
    ax.text(0.252, len(rows) - 0.28, "chance (4 choices)", fontsize=7.6, color=GRAY)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlim(0, 0.8)
    ax.set_xlabel("Accuracy on the custom three-shot MMLU (pruned, no selection bias)")
    ax.grid(axis="x", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(ax)
    save(fig, "mmlu_subjects")


# ---- 9. run timeline ---------------------------------------------------------------
def fig_timeline():
    import datetime as dt
    runs = [
        ("sign / uniform", dt.datetime(2026, 11, 15, 13, 26, 37), 10549.45, INK),
        ("proportional / uniform", dt.datetime(2026, 11, 15, 19, 23, 5), 10533.20, BRONZE),
        ("sign / layer budget", dt.datetime(2026, 11, 15, 21, 41, 56), 9187.26, MAROON),
    ]
    fig, ax = plt.subplots(figsize=(6.9, 1.85))
    for i, (name, start, secs, color) in enumerate(runs[::-1]):
        end = start + dt.timedelta(seconds=secs)
        ax.barh(i, secs / 86400.0, left=start, height=0.5,
                color=color, edgecolor=INK, lw=0.4, zorder=3, alpha=0.92)
        mid = start + (end - start) / 2
        ax.text(mid, i, f"{secs / 3600:.2f} h", va="center", ha="center",
                fontsize=8, color="white", fontweight="bold")
    ax.set_yticks(range(3))
    ax.set_yticklabels([r[0] for r in runs[::-1]], fontsize=8.6)
    ax.xaxis.set_major_locator(matplotlib.dates.HourLocator(byhour=range(0, 24, 2)))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
    ax.set_xlim(dt.datetime(2026, 11, 15, 12, 40), dt.datetime(2026, 11, 16, 0, 45))
    ax.set_xlabel("UTC clock, 15-16 November 2026 (arms 2 and 3 overlapped on the T4)")
    ax.grid(axis="x", color=GRAY_L, alpha=0.35, lw=0.5)
    style_axes(ax)
    save(fig, "run_timeline")


# ---- value macros for LaTeX -----------------------------------------------------
def write_macros(d, red):
    s, p, lb = d["sign"]["summary"], d["prop"]["summary"], d["lb"]["summary"]
    pe = lambda k: d[k]["pruned"]  # noqa: E731
    mmlu = {k: d[k]["pruned"]["mmlu"] for k in d}
    thr = {k: d[k]["pruned"]["throughput"] for k in d}
    saved_bytes = s["checkpoint_bytes_saved"]
    L = []
    A = L.append
    A("% Auto-generated by tools/report_figures_v2.py - do not edit by hand.")
    A(f"\\newcommand{{\\BaselinePpl}}{{{s['baseline_ppl']:.4f}}}")
    A(f"\\newcommand{{\\SignPrunedPpl}}{{{s['pruned_ppl_balanced']:.4f}}}")
    A(f"\\newcommand{{\\SignRefitPpl}}{{{s['refit_ppl']:.4f}}}")
    A(f"\\newcommand{{\\SignRawPrunedPpl}}{{{s['pruned_ppl']:.4f}}}")
    A(f"\\newcommand{{\\PropPrunedPpl}}{{{p['pruned_ppl_balanced']:.4f}}}")
    A(f"\\newcommand{{\\PropRefitPpl}}{{{p['refit_ppl']:.4f}}}")
    A(f"\\newcommand{{\\PropRawPrunedPpl}}{{{p['pruned_ppl']:.4f}}}")
    A(f"\\newcommand{{\\LBPrunedPpl}}{{{lb['pruned_ppl_balanced']:,.1f}}}")
    A(f"\\newcommand{{\\LBRawPrunedPpl}}{{{lb['pruned_ppl']:,.1f}}}")
    A(f"\\newcommand{{\\SavedGiB}}{{{saved_bytes / 2**30:.3f}}}")
    A(f"\\newcommand{{\\SavedPercent}}{{{saved_bytes / 7144741952 * 100:.2f}}}")
    A(f"\\newcommand{{\\SavedBytes}}{{{saved_bytes:,}}}")
    for tag, run in (("Sign", s), ("Prop", p), ("LB", lb)):
        b = run["balance"]
        A(f"\\newcommand{{\\{tag}GiniCalibBefore}}{{{b['gini_calib']['before']:.4f}}}")
        A(f"\\newcommand{{\\{tag}GiniCalibAfter}}{{{b['gini_calib']['after']:.4f}}}")
        A(f"\\newcommand{{\\{tag}GiniEvalBefore}}{{{b['gini_eval']['before']:.4f}}}")
        A(f"\\newcommand{{\\{tag}GiniEvalAfter}}{{{b['gini_eval']['after']:.4f}}}")
        A(f"\\newcommand{{\\{tag}Transfer}}{{{b['transfer_ratio']:.4f}}}")
        A(f"\\newcommand{{\\{tag}KLMean}}{{{b['kl_mean_nats']:.5f}}}")
        A(f"\\newcommand{{\\{tag}KLMax}}{{{b['kl_max_nats']:.5f}}}")
        if run.get("refit"):
            r = run["refit"]
            A(f"\\newcommand{{\\{tag}RefitTransfer}}{{{r['transfer_ratio']:.4f}}}")
            A(f"\\newcommand{{\\{tag}RefitKLMean}}{{{r['kl_mean_nats']:.5f}}}")
            A(f"\\newcommand{{\\{tag}RefitKLMax}}{{{r['kl_max_nats']:.5f}}}")
    A(f"\\newcommand{{\\PropBiasMax}}{{{p['balance']['max_abs_bias']:.4f}}}")
    A(f"\\newcommand{{\\SignBiasMax}}{{{s['balance']['max_abs_bias']:.4f}}}")
    A(f"\\newcommand{{\\SignGainHeadline}}{{{s['gains_over_frequency']['balanced@0.50']:.2f}}}")
    A(f"\\newcommand{{\\PropGainHeadline}}{{{p['gains_over_frequency']['balanced@0.50']:.2f}}}")
    A(f"\\newcommand{{\\SignElapsed}}{{{s['elapsed_s'] / 3600:.2f}}}")
    A(f"\\newcommand{{\\PropElapsed}}{{{p['elapsed_s'] / 3600:.2f}}}")
    A(f"\\newcommand{{\\LBElapsed}}{{{lb['elapsed_s'] / 3600:.2f}}}")
    for tag, k in (("Sign", "sign"), ("Prop", "prop"), ("LB", "lb")):
        m = mmlu[k]
        A(f"\\newcommand{{\\{tag}MMLUN}}{{{m['n_correct']}}}")
        A(f"\\newcommand{{\\{tag}MMLUPct}}{{{m['accuracy'] * 100:.1f}}}")
        A(f"\\newcommand{{\\{tag}MMLULo}}{{{m['accuracy_ci95'][0] * 100:.1f}}}")
        A(f"\\newcommand{{\\{tag}MMLUHi}}{{{m['accuracy_ci95'][1] * 100:.1f}}}")
        t = thr[k]
        A(f"\\newcommand{{\\{tag}ThrMean}}{{{t['tokens_per_sec_mean']:.2f}}}")
        A(f"\\newcommand{{\\{tag}ThrStd}}{{{t['tokens_per_sec_std']:.2f}}}")
    # dynamic range of the redundancy signal
    A(f"\\newcommand{{\\RedRange}}{{{red.max() - red.min():.4f}}}")
    A(f"\\newcommand{{\\RedMinLayer}}{{{int(np.argmax(red))}}}")
    (ROOT / "report" / "generated_values_full.tex").write_text("\n".join(L) + "\n")
    print("  macros: generated_values_full.tex")

    # ablation table rows ------------------------------------------------------
    cs, cp = ablation_cells(d, "sign"), ablation_cells(d, "prop")
    clb = {(c["router"], c["ranking"], c["ratio"]): c["perplexity"]
           for c in d["lb"]["ablation"]["cells"] if c.get("layer_budget")}
    rows = []
    order = [("random[s42]", "random, seed 42"), ("random[s123]", "random, seed 123"),
             ("frequency", "frequency"), ("redundancy", "redundancy")]
    for ratio in (0.25, 0.5):
        rows.append("\\multicolumn{5}{@{}l}{\\emph{Removal ratio "
                    + str(int(ratio * 100)) + "\\% (uniform)}}\\\\")
        for rank, nice in order:
            rows.append(
                f"{nice} & {cs[('unbalanced', rank, ratio)]:.4f} & "
                f"{cs[('balanced', rank, ratio)]:.4f} & {cp[('balanced', rank, ratio)]:.4f} & "
                f"{cs[('balanced', rank, ratio)] - cp[('balanced', rank, ratio)]:+.2f}\\\\")
        rows.append("\\addlinespace")
    rows.append("\\multicolumn{5}{@{}l}{\\emph{Layer-budget allocator (ratio 0.50, sign biases)}}\\\\")
    rows.append("redundancy, budgeted & "
                f"{clb[('unbalanced', 'redundancy', 0.5)]:,.1f} & "
                f"{clb[('balanced', 'redundancy', 0.5)]:,.1f} & -- & --\\\\")
    (ROOT / "report" / "ablation_rows_full.tex").write_text("\n".join(rows) + "\n")
    print("  rows: ablation_rows_full.tex")


def main():
    print("loading runs ...")
    d = load_all()
    red = layer_redundancies(d["lb"]["dir"])
    print("drawing figures ...")
    fig_headline(d)
    fig_gini(d)
    fig_kl(d)
    fig_ablation(d)
    fig_layer_budget(d, red)
    fig_similarity(d["lb"]["dir"])
    fig_storage()
    fig_mmlu(d)
    fig_timeline()
    write_macros(d, red)
    print("done ->", OUT)


if __name__ == "__main__":
    main()
