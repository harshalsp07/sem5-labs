#!/usr/bin/env python3
"""Generate publication-quality vector PDF figures and LaTeX value macros from report/evidence.json."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
EVIDENCE = json.loads((ROOT / "evidence.json").read_text())
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Cohesive palette pinned directly to DESIGN.md
NAVY = "#172B3A"
TEAL = "#006C7B"
TEAL_L = "#5DA7B2"
TEAL_BG = "#E8F4F5"
GREEN = "#226444"
RED = "#A32B35"
AMBER = "#9A6A1F"
SLATE = "#556774"
RULE = "#D8E1E7"
SURFACE = "#F2F5F7"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Fira Sans", "Noto Sans", "DejaVu Sans"],
    "axes.edgecolor": RULE,
    "axes.linewidth": 0.8,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "legend.fontsize": 8.0,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def make_pushdown_work() -> None:
    ds_def = EVIDENCE["datasets"]["default-v1"]["queries"]
    ds_60 = EVIDENCE["datasets"]["classroom-60"]["queries"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.8), gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Left panel: Candidate pairs before vs after pushdown (log or broken/normalized? Let's use % reduction & dual axis / annotated bars on 2 groups or subplot!)
    # Actually comparing default-v1 (12->6, 12->4) and classroom-60 (360->138, 360->115) in % of unoptimized work + raw labels!
    labels = [
        "Demo (4×3)\nSingle filter",
        "Demo (4×3)\nBoth inputs",
        "Classroom (60×6)\nSingle filter",
        "Classroom (60×6)\nBoth inputs",
    ]
    pre_vals = [
        ds_def["pushdown"]["metrics"]["join_pairs_tried"]["pre"],
        ds_def["both_inputs"]["metrics"]["join_pairs_tried"]["pre"],
        ds_60["pushdown"]["metrics"]["join_pairs_tried"]["pre"],
        ds_60["both_inputs"]["metrics"]["join_pairs_tried"]["pre"],
    ]
    post_vals = [
        ds_def["pushdown"]["metrics"]["join_pairs_tried"]["post"],
        ds_def["both_inputs"]["metrics"]["join_pairs_tried"]["post"],
        ds_60["pushdown"]["metrics"]["join_pairs_tried"]["post"],
        ds_60["both_inputs"]["metrics"]["join_pairs_tried"]["post"],
    ]
    pre_pct = [100.0] * 4
    post_pct = [100.0 * p / q for p, q in zip(post_vals, pre_vals)]

    x = np.arange(len(labels))
    w = 0.34
    b1 = ax1.bar(x - w / 2, pre_pct, width=w, color=SLATE, alpha=0.82, label="Before pushdown (Pre)")
    b2 = ax1.bar(x + w / 2, post_pct, width=w, color=TEAL, label="After pushdown (Post)")

    ax1.set_xticks(x, labels)
    ax1.set_ylim(0, 130)
    ax1.set_ylabel("Candidate join pairs (% of unoptimized)")
    ax1.set_title("Join Work Reduction Across Datasets", pad=10)
    ax1.grid(axis="y", linestyle="--", linewidth=0.5, color=RULE, alpha=0.9)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for rect, raw in zip(b1, pre_vals):
        ax1.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 2.2,
                 f"{raw}", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=NAVY)
    for rect, raw, pct in zip(b2, post_vals, post_pct):
        saved = 100.0 - pct
        ax1.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 2.2,
                 f"{raw}\n(-{saved:.0f}%)", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=TEAL)
    ax1.legend(frameon=True, facecolor=SURFACE, edgecolor=RULE, loc="upper right", ncol=2)

    # Right panel: Operator row funnel on classroom-60 (pushdown query)
    stats_pre = {s["operator"]: s for s in ds_60["pushdown"]["node_stats"]["pre"]}
    stats_post = {s["operator"]: s for s in ds_60["pushdown"]["node_stats"]["post"]}
    # Build pipeline stages in bottom-up execution order
    stages = [
        "Scan(student)\nrows_out",
        "Join left_in\n(student rows)",
        "Join pairs\ntried",
        "Join pairs\nmatched",
        "Project\nrows_out",
    ]
    pre_f = [
        60,
        stats_pre["Join"]["left_in"],
        stats_pre["Join"]["join_pairs_tried"],
        stats_pre["Join"]["join_pairs_matched"],
        stats_pre["Project"]["rows_out"],
    ]
    post_f = [
        60,
        stats_post["Join"]["left_in"],
        stats_post["Join"]["join_pairs_tried"],
        stats_post["Join"]["join_pairs_matched"],
        stats_post["Project"]["rows_out"],
    ]
    y = np.arange(len(stages))[::-1]
    h = 0.34
    ax2.barh(y + h / 2, pre_f, height=h, color=SLATE, alpha=0.82, label="Pre-pushdown")
    ax2.barh(y - h / 2, post_f, height=h, color=TEAL, label="Post-pushdown")
    ax2.set_yticks(y, stages)
    ax2.set_xlim(0, 420)
    ax2.set_xlabel("Measured tuple / pair count (classroom-60)")
    ax2.set_title("Per-Operator Cardinality Funnel (marks > 80)")
    ax2.grid(axis="x", linestyle="--", linewidth=0.5, color=RULE)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for yi, pv, qv in zip(y, pre_f, post_f):
        ax2.text(pv + 6, yi + h / 2, str(pv), va="center", ha="left", fontsize=7.8, color=NAVY)
        ax2.text(qv + 6, yi - h / 2, str(qv), va="center", ha="left", fontsize=7.8, fontweight="bold", color=TEAL)
    ax2.legend(frameon=True, facecolor=SURFACE, edgecolor=RULE, loc="lower right")

    fig.tight_layout(w_pad=2.4)
    fig.savefig(FIG_DIR / "pushdown_work.pdf", bbox_inches="tight")
    plt.close(fig)


def make_pipeline_latency() -> None:
    c60 = EVIDENCE["classroom60_timings"]
    mat = {(m["frontend"], m["backend"]): m for m in EVIDENCE["matrix"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.6), gridspec_kw={"width_ratios": [1.0, 1.12]})

    # Left: classroom-60 SQL latency broken into compiler stages across 3 backends
    backends = ["fixtures", "sqlite", "kb_db"]
    b_labels = ["Fixtures\n(in-memory)", "SQLite\n(replica)", "Rust kb_db\n(NDJSON stdio)"]
    stage_names = ["lex", "parse", "bind", "plan", "optimize", "execute", "verify"]
    colors = [NAVY, "#2B4C65", TEAL, TEAL_L, "#89C2CA", GREEN, AMBER]

    y = np.arange(len(backends))[::-1]
    left = np.zeros(len(backends))
    for st, col in zip(stage_names, colors):
        vals = np.array([c60[b]["stage_mean_ms"][st] for b in backends])
        ax1.barh(y, vals, left=left, height=0.50, color=col, label=st)
        left += vals

    for yi, tot in zip(y, left):
        ax1.text(tot + 0.16, yi, f"{tot:.2f} ms", va="center", ha="left", fontsize=8.2, fontweight="bold", color=NAVY)

    ax1.set_yticks(y, b_labels)
    ax1.set_ylim(-0.6, 2.75)
    ax1.set_xlim(0, max(left) * 1.24)
    ax1.set_xlabel("Mean stage time over 15 runs (ms)")
    ax1.set_title("Classroom-60 SQL Stage Latency by Backend", pad=10)
    ax1.grid(axis="x", linestyle="--", linewidth=0.5, color=RULE)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=True, facecolor=SURFACE, edgecolor=RULE, fontsize=7.4)

    # Right: All 4 frontends compared on fixtures & kb_db (default-v1)
    frontends = ["sql", "builder", "nl", "elastic"]
    f_labels = ["SQL", "Visual Builder", "Controlled NL", "Elastic DSL"]
    fx = np.arange(len(frontends))
    w = 0.26
    for i, (bk, col, lbl) in enumerate([("fixtures", TEAL, "Fixtures"), ("sqlite", SLATE, "SQLite"), ("kb_db", NAVY, "Rust kb_db")]):
        vals = [mat[(f, bk)]["total_mean_ms"] for f in frontends]
        bars = ax2.bar(fx + (i - 1) * w, vals, width=w, color=col, label=lbl)
        for rect, v in zip(bars, vals):
            ax2.text(rect.get_x() + rect.get_width() / 2, v + 0.28, f"{v:.1f}",
                     ha="center", va="bottom", fontsize=7.2, color=NAVY)

    ax2.set_xticks(fx, f_labels)
    ax2.set_ylim(0, max(m["total_mean_ms"] for m in EVIDENCE["matrix"]) * 1.18)
    ax2.set_ylabel("Mean end-to-end compile+run (ms)")
    ax2.set_title("4 Frontends × 3 Backends Latency (default-v1)")
    ax2.grid(axis="y", linestyle="--", linewidth=0.5, color=RULE)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=True, facecolor=SURFACE, edgecolor=RULE, loc="upper right")

    fig.tight_layout(w_pad=2.2)
    fig.savefig(FIG_DIR / "pipeline_latency.pdf", bbox_inches="tight")
    plt.close(fig)


def make_frontend_matrix() -> None:
    mat = {(m["frontend"], m["backend"]): m for m in EVIDENCE["matrix"]}
    frontends = ["sql", "builder", "nl", "elastic"]
    f_labels = ["SQL Text\n(Lark LALR)", "Visual Builder\n(JSON → SQL)", "Controlled NL\n(NL AST → Lower)", "Elastic DSL\n(JSON → AST)"]
    backends = ["fixtures", "sqlite", "kb_db"]
    b_labels = ["Python Fixtures", "SQLite Replica", "Rust kb_db (NDJSON)"]

    fig, ax = plt.subplots(figsize=(9.6, 3.2))
    grid = np.zeros((4, 3))
    for i, f in enumerate(frontends):
        for j, b in enumerate(backends):
            grid[i, j] = mat[(f, b)]["total_mean_ms"]

    ax.imshow(np.ones((4, 3)), cmap=mpl.colors.ListedColormap(["#EAF4EF"]), vmin=0, vmax=1, aspect="auto")
    for i, f in enumerate(frontends):
        for j, b in enumerate(backends):
            m = mat[(f, b)]
            pre = m["metrics"]["join_pairs_tried"]["pre"]
            post = m["metrics"]["join_pairs_tried"]["post"]
            out = m["metrics"]["rows_out"]["post"]
            ms = m["total_mean_ms"]
            ok = "SQLite OK" if m["verified"] else "FAIL"
            txt = f"Pairs: {pre} → {post}  |  Rows: {out}\n{ok}  ·  {ms:.2f} ms"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.3, color=NAVY, fontweight="medium")

    ax.set_xticks(range(3), b_labels, fontsize=9.0, fontweight="bold", color=NAVY)
    ax.set_yticks(range(4), f_labels, fontsize=8.6, fontweight="bold", color=NAVY)
    ax.xaxis.tick_top()
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 4, 1), minor=True)
    ax.grid(which="minor", color=GREEN, linestyle="-", linewidth=1.2, alpha=0.45)
    ax.tick_params(which="minor", bottom=False, left=False, top=False)
    for sp in ax.spines.values():
        sp.set_edgecolor(GREEN)
        sp.set_linewidth(1.1)

    ax.set_title("12/12 Frontend × Backend Equivalence & Verification Matrix (Canonical Join Query)",
                 pad=14, fontsize=10.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "frontend_matrix.pdf", bbox_inches="tight")
    plt.close(fig)


def make_scaling_plot() -> None:
    sc = EVIDENCE["scaling"]
    n_rows = [r["student_rows"] for r in sc]
    pre_p = [r["pairs_pre"] for r in sc]
    post_p = [r["pairs_post"] for r in sc]
    kb_ms = [r["kb_exec_ms"] for r in sc]
    fx_ms = [r["fix_exec_ms"] for r in sc]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.4))

    ax1.plot(n_rows, pre_p, marker="o", color=SLATE, linewidth=2.0, linestyle="--", label="Before pushdown (Pre)")
    ax1.plot(n_rows, post_p, marker="s", color=TEAL, linewidth=2.2, label="After pushdown (Post)")
    ax1.fill_between(n_rows, post_p, pre_p, color=TEAL_BG, alpha=0.85, label="Eliminated join pairs")
    for x, p, q in zip(n_rows, pre_p, post_p):
        if x in (4, 60, 120, 240):
            ax1.annotate(f"{p}", (x, p), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.6, color=NAVY)
            ax1.annotate(f"{q}", (x, q), textcoords="offset points", xytext=(0, -11), ha="center", fontsize=7.6, fontweight="bold", color=TEAL)
    ax1.set_ylim(-55, 790)
    ax1.set_xlabel("Student table rows (3 department rows, ~80 B/row)")
    ax1.set_ylabel("Candidate join pairs evaluated")
    ax1.set_title("Pushdown Scaling (4 to 240 Student Rows)")
    ax1.grid(True, linestyle="--", linewidth=0.5, color=RULE)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor=SURFACE, edgecolor=RULE, loc="upper left")

    ax2.plot(n_rows, kb_ms, marker="D", color=NAVY, linewidth=2.1, label="Rust kb_db (4 scan_table IPCs)")
    ax2.plot(n_rows, fx_ms, marker="^", color=GREEN, linewidth=2.0, label="Python fixtures (in-memory)")
    # Mark multi-page buffer pool threshold (>5 pages @ ~80B/row ≈ 50 rows/page -> >200 rows ~ 5+ pages)
    ax2.axvline(180, color=AMBER, linestyle=":", linewidth=1.3)
    ax2.text(177, max(kb_ms) * 0.86, "Multi-page LRU\neviction (>5 pages)", ha="right", fontsize=7.5, color=AMBER, fontweight="bold")
    ax2.set_xlabel("Student table rows persisted in engine")
    ax2.set_ylabel("Execute stage duration (ms)")
    ax2.set_title("Multi-Page Execution Cost (Fixtures vs Rust kb_db)")
    ax2.grid(True, linestyle="--", linewidth=0.5, color=RULE)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=True, facecolor=SURFACE, edgecolor=RULE, loc="upper left")

    fig.tight_layout(w_pad=2.4)
    fig.savefig(FIG_DIR / "scaling_and_pages.pdf", bbox_inches="tight")
    plt.close(fig)


def write_macros() -> None:
    cb = EVIDENCE["codebase"]
    d1 = EVIDENCE["datasets"]["default-v1"]["queries"]
    c60 = EVIDENCE["datasets"]["classroom-60"]["queries"]
    t60 = EVIDENCE["classroom60_timings"]
    mat = {(m["frontend"], m["backend"]): m for m in EVIDENCE["matrix"]}
    sc_last = EVIDENCE["scaling"][-1]

    total_files = cb["python_files"] + cb["rust_files"] + cb["console_files"] + cb["test_files"]
    total_loc = cb["python_loc"] + cb["rust_loc"] + cb["console_loc"] + cb["test_loc"]

    lines = [
        "% Auto-generated from report/evidence.json — do not edit manually",
        f"\\newcommand{{\\PyFiles}}{{{cb['python_files']}}}",
        f"\\newcommand{{\\PyLoc}}{{{cb['python_loc']:,}}}",
        f"\\newcommand{{\\RsFiles}}{{{cb['rust_files']}}}",
        f"\\newcommand{{\\RsLoc}}{{{cb['rust_loc']:,}}}",
        f"\\newcommand{{\\ConsoleFiles}}{{{cb['console_files']}}}",
        f"\\newcommand{{\\ConsoleLoc}}{{{cb['console_loc']:,}}}",
        f"\\newcommand{{\\TestFiles}}{{{cb['test_files']}}}",
        f"\\newcommand{{\\TestLoc}}{{{cb['test_loc']:,}}}",
        f"\\newcommand{{\\TotalFiles}}{{{total_files}}}",
        f"\\newcommand{{\\TotalLoc}}{{{total_loc:,}}}",
        f"\\newcommand{{\\DemoPrePairs}}{{{d1['pushdown']['metrics']['join_pairs_tried']['pre']}}}",
        f"\\newcommand{{\\DemoPostPairs}}{{{d1['pushdown']['metrics']['join_pairs_tried']['post']}}}",
        f"\\newcommand{{\\DemoBothPostPairs}}{{{d1['both_inputs']['metrics']['join_pairs_tried']['post']}}}",
        f"\\newcommand{{\\DemoLeftPre}}{{{d1['pushdown']['metrics']['left_in']['pre']}}}",
        f"\\newcommand{{\\DemoLeftPost}}{{{d1['pushdown']['metrics']['left_in']['post']}}}",
        f"\\newcommand{{\\ClassPrePairs}}{{{c60['pushdown']['metrics']['join_pairs_tried']['pre']}}}",
        f"\\newcommand{{\\ClassPostPairs}}{{{c60['pushdown']['metrics']['join_pairs_tried']['post']}}}",
        f"\\newcommand{{\\ClassBothPostPairs}}{{{c60['both_inputs']['metrics']['join_pairs_tried']['post']}}}",
        f"\\newcommand{{\\ClassRowsOut}}{{{c60['pushdown']['rows_count']}}}",
        f"\\newcommand{{\\ScaleMaxRows}}{{{sc_last['student_rows']}}}",
        f"\\newcommand{{\\ScalePrePairs}}{{{sc_last['pairs_pre']}}}",
        f"\\newcommand{{\\ScalePostPairs}}{{{sc_last['pairs_post']}}}",
        f"\\newcommand{{\\ScaleKbMs}}{{{sc_last['kb_exec_ms']:.2f}}}",
        f"\\newcommand{{\\ScaleFxMs}}{{{sc_last['fix_exec_ms']:.2f}}}",
        f"\\newcommand{{\\SqlFxMs}}{{{mat[('sql','fixtures')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\SqlSqMs}}{{{mat[('sql','sqlite')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\SqlKbMs}}{{{mat[('sql','kb_db')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\BuilderFxMs}}{{{mat[('builder','fixtures')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\NlFxMs}}{{{mat[('nl','fixtures')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\ElasticFxMs}}{{{mat[('elastic','fixtures')]['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\ClassFxMs}}{{{t60['fixtures']['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\ClassSqMs}}{{{t60['sqlite']['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\ClassKbMs}}{{{t60['kb_db']['total_mean_ms']:.2f}}}",
        f"\\newcommand{{\\ClassKbExecMs}}{{{t60['kb_db']['stage_mean_ms']['execute']:.2f}}}",
        f"\\newcommand{{\\ClassFxExecMs}}{{{t60['fixtures']['stage_mean_ms']['execute']:.2f}}}",
    ]
    (ROOT / "generated_values.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    make_pushdown_work()
    make_pipeline_latency()
    make_frontend_matrix()
    make_scaling_plot()
    write_macros()
    print("Generated 4 vector PDF figures + generated_values.tex")
