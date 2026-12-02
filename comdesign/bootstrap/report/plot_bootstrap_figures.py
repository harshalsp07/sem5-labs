#!/usr/bin/env python3
"""Generate publication-style vector charts and LaTeX metrics for MiniC_Bootstrap_Report.pdf."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPORT_DIR = Path(__file__).resolve().parent
FIG_DIR = REPORT_DIR / "figures"
EVIDENCE_PATH = REPORT_DIR / "bootstrap_evidence.json"

# Print-friendly scholarly palette (navy, slate, burnt sienna, neutral gray)
NAVY = "#1F3A52"
SLATE = "#4A6B82"
RUST = "#9E472A"
DARK = "#1E242B"
MUTED = "#5A6570"
GRID = "#E1E6EB"
FILL_LIGHT = "#EEF2F6"


def setup_rc() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["DejaVu Serif", "Noto Serif", "Times New Roman"],
            "font.size": 8.8,
            "axes.titlesize": 9.6,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.8,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "legend.fontsize": 7.8,
            "axes.edgecolor": "#B8C2CC",
            "axes.linewidth": 0.8,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
        }
    )


def plot_evolution_and_folding(data: dict) -> None:
    inv = data["inventory"]
    runs = {r["name"]: r for r in data["minicc_runs"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.65), dpi=300)
    fig.subplots_adjust(wspace=0.34)

    # Panel A: Course Progression (Lexer -> Parser -> Bootstrap) Implementation Footprint
    phases = ["Phase 1\nLexer", "Phase 2\nParser", "Phase 3\nBootstrap"]
    c_loc = [
        inv["lexer_flex_loc"],
        inv["parser_flex_bison_loc"],
        inv["bootstrap_c_loc"],
    ]
    asm_loc = [
        inv["lexer_asm_loc"],
        inv["parser_asm_loc"],
        inv["bootstrap_asm_loc"],
    ]
    x = np.arange(len(phases))
    w = 0.34

    b1 = ax1.bar(x - w / 2, c_loc, width=w, color=NAVY, label="Flex / Bison / C99")
    b2 = ax1.bar(x + w / 2, asm_loc, width=w, color=RUST, label="Intel 8085 Assembly")

    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax1.text(
                b.get_x() + b.get_width() / 2,
                h + 45,
                f"{int(h):,}",
                ha="center",
                va="bottom",
                fontsize=7.5,
                color=DARK,
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(phases)
    ax1.set_ylabel("Source lines of code (LOC)")
    ax1.set_ylim(0, max(c_loc + asm_loc) * 1.18)
    ax1.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.set_title("Coursework Progression: Codebase Size", pad=9, color=DARK)
    ax1.legend(frameon=False, loc="upper left")

    # Panel B: Constant Folding Impact on TAC Instruction Count
    fold_cases = [
        ("parser_sample2", "sample2\n(const chain)"),
        ("test_double_math", "double_math\n(mixed casts)"),
        ("test_bootstrap_vm", "bootstrap_vm\n(self VM loop)"),
        ("sample1_base", "sample1_base\n(var-bound)"),
    ]
    noopt_vals = [runs[k]["tac_noopt"] for k, _ in fold_cases]
    opt_vals = [runs[k]["tac_opt"] for k, _ in fold_cases]
    y = np.arange(len(fold_cases))
    h = 0.34

    bars_pre = ax2.barh(y - h / 2, noopt_vals, height=h, color="#8D99A6", label="--no-opt (baseline)")
    bars_post = ax2.barh(y + h / 2, opt_vals, height=h, color=NAVY, label="Constant folding enabled")

    for i, (pre, post) in enumerate(zip(noopt_vals, opt_vals)):
        ax2.text(pre + 1.2, y[i] - h / 2, f"{pre}", va="center", fontsize=7.5, color=MUTED)
        if post < pre:
            pct = (pre - post) / pre * 100.0
            ax2.text(
                post + 1.2,
                y[i] + h / 2,
                f"{post} (-{pct:.1f}%)",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=RUST,
            )
        else:
            ax2.text(post + 1.2, y[i] + h / 2, f"{post} (0%)", va="center", fontsize=7.5, color=DARK)

    ax2.set_yticks(y)
    ax2.set_yticklabels([lbl for _, lbl in fold_cases])
    ax2.invert_yaxis()
    ax2.set_xlabel("Three-Address Code instructions emitted")
    ax2.set_xlim(0, 95)
    ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.6)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_title("Effect of AST Constant Folding on TAC IR", pad=9, color=DARK)
    ax2.legend(frameon=False, loc="upper right")

    fig.savefig(FIG_DIR / "bootstrap_evolution.pdf", bbox_inches="tight")
    plt.close(fig)


def plot_8085_profiles(data: dict) -> None:
    cases = [c for c in data["i8085"]["cases"] if c["comp_ok"] == 1]
    labels = {
        "embedded_demo": "embedded\ndemo",
        "sample1_with_print": "sample1\n(+print)",
        "double_div_else": "double\ndiv/else",
        "double_loop_eq_neg": "double\nloop/neg",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.65), dpi=300)
    fig.subplots_adjust(wspace=0.30)

    x = np.arange(len(cases))
    names = [labels[c["name"]] for c in cases]
    comp_k = [c["compile_steps"] / 1000.0 for c in cases]
    exec_k = [c["exec_steps"] / 1000.0 for c in cases]

    # Panel A: 8085 instruction counts (compile @ 4000H vs execute @ 2800H)
    w = 0.46
    b_c = ax1.bar(x, comp_k, width=w, color=NAVY, label="Compile phase (PC = 4000H)")
    b_e = ax1.bar(x, exec_k, width=w, bottom=comp_k, color=RUST, label="Execute phase (PC = 2800H)")

    for i, c in enumerate(cases):
        tot = comp_k[i] + exec_k[i]
        ax1.text(
            x[i],
            tot + 0.55,
            f"{comp_k[i]:.1f}k + {exec_k[i]:.2f}k",
            ha="center",
            va="bottom",
            fontsize=7.3,
            color=DARK,
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=7.9)
    ax1.set_ylabel("8085 CPU instructions executed (thousands)")
    ax1.set_ylim(0, max(comp_k[i] + exec_k[i] for i in range(len(cases))) * 1.22)
    ax1.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.set_title("8085 Dynamic Instruction Counts", pad=9, color=DARK)
    ax1.legend(frameon=False, loc="upper right")

    # Panel B: Emitted Machine Code Composition at 2800H+ (467B runtime preamble vs user code)
    pre_b = [467 for _ in cases]
    usr_b = [c["user_code_bytes"] for c in cases]

    ax2.bar(x, pre_b, width=w, color="#7C8B99", label="Embedded Q8.8 runtime (2800H-29D2H, 467 B)")
    ax2.bar(x, usr_b, width=w, bottom=pre_b, color=SLATE, label="Compiled user code (29D3H+)")

    for i in range(len(cases)):
        tot_b = pre_b[i] + usr_b[i]
        ax2.text(
            x[i],
            tot_b + 35,
            f"{tot_b} B\n({usr_b[i]} B usr)",
            ha="center",
            va="bottom",
            fontsize=7.3,
            color=DARK,
        )

    ax2.axhline(2048, color=RUST, linestyle=":", linewidth=1.0)
    ax2.text(3.38, 1960, "2 KB limit (2800H-2FFFH, 2048 B)", ha="right", va="top", fontsize=7.2, color=RUST)

    ax2.set_xticks(x)
    ax2.set_xticklabels(names, fontsize=7.9)
    ax2.set_ylabel("Emitted machine code footprint (bytes)")
    ax2.set_ylim(0, 2280)
    ax2.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_title("Target Footprint at 2800H (Preamble + Emitted)", pad=9, color=DARK)
    ax2.legend(frameon=False, loc=(0.03, 0.56))

    fig.savefig(FIG_DIR / "bootstrap_folding_and_8085.pdf", bbox_inches="tight")
    plt.close(fig)


def write_generated_macros(data: dict) -> None:
    inv = data["inventory"]
    runs = {r["name"]: r for r in data["minicc_runs"]}
    i85 = {c["name"]: c for c in data["i8085"]["cases"]}

    lines = [
        "% Auto-generated by report/plot_bootstrap_figures.py",
        f"\\newcommand{{\\LexFlexLoc}}{{{inv['lexer_flex_loc']}}}",
        f"\\newcommand{{\\LexAsmLoc}}{{{inv['lexer_asm_loc']}}}",
        f"\\newcommand{{\\ParFlexLoc}}{{{inv['parser_flex_bison_loc']}}}",
        f"\\newcommand{{\\ParAsmLoc}}{{{inv['parser_asm_loc']:,}}}",
        f"\\newcommand{{\\BootCLoc}}{{{inv['bootstrap_c_loc']:,}}}",
        f"\\newcommand{{\\BootAsmLoc}}{{{inv['bootstrap_asm_loc']:,}}}",
        f"\\newcommand{{\\BootAsmBytes}}{{{data['i8085']['asm_bytes']:,}}}",
        f"\\newcommand{{\\BootPreambleBytes}}{{{data['i8085']['preamble_bytes']}}}",
        f"\\newcommand{{\\DblNoOptTac}}{{{runs['test_double_math']['tac_noopt']}}}",
        f"\\newcommand{{\\DblOptTac}}{{{runs['test_double_math']['tac_opt']}}}",
        f"\\newcommand{{\\DblFolds}}{{{runs['test_double_math']['folds']}}}",
        f"\\newcommand{{\\SmpTwoNoOpt}}{{{runs['parser_sample2']['tac_noopt']}}}",
        f"\\newcommand{{\\SmpTwoOpt}}{{{runs['parser_sample2']['tac_opt']}}}",
        f"\\newcommand{{\\VmNoOpt}}{{{runs['test_bootstrap_vm']['tac_noopt']}}}",
        f"\\newcommand{{\\VmOpt}}{{{runs['test_bootstrap_vm']['tac_opt']}}}",
        f"\\newcommand{{\\SqrtTac}}{{{runs['test_newton_sqrt']['tac_opt']}}}",
        f"\\newcommand{{\\CtrlTac}}{{{runs['test_control_flow']['tac_opt']}}}",
        f"\\newcommand{{\\DemoUsrBytes}}{{{i85['embedded_demo']['user_code_bytes']}}}",
        f"\\newcommand{{\\DemoTotBytes}}{{{i85['embedded_demo']['out_len']}}}",
        f"\\newcommand{{\\DemoCompSteps}}{{{i85['embedded_demo']['compile_steps']:,}}}",
        f"\\newcommand{{\\DemoExecSteps}}{{{i85['embedded_demo']['exec_steps']:,}}}",
    ]
    (REPORT_DIR / "generated_bootstrap_values.tex").write_text("\n".join(lines) + "\n")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    setup_rc()
    data = json.loads(EVIDENCE_PATH.read_text())
    plot_evolution_and_folding(data)
    plot_8085_profiles(data)
    write_generated_macros(data)
    print(f"Generated figures in {FIG_DIR} and macros in generated_bootstrap_values.tex")


if __name__ == "__main__":
    main()
