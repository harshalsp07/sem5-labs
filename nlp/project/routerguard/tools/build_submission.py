#!/usr/bin/env python3
"""Audit the Kaggle export, draw evidence-based figures, and build the submission.

Run from the repository root:
    python tools/build_submission.py

Requires numpy, matplotlib, PyYAML, XeLaTeX and the LaTeX packages used by the
report. No checkpoint download or GPU experiment is performed by this script.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
import numpy as np
import yaml

from report_diagrams import build_diagrams

ROOT = Path(__file__).resolve().parents[1]
BLUE, TEAL, RED, GREY, AMBER = "#183957", "#087784", "#b44c38", "#586b79", "#996719"
MEMBERS = [
    ("Harshal Patel", "B24CS016"),
    ("Ishwar Meena", "B24CS017"),
    ("Gourav Gour", "B24CS014"),
    ("Kanad Bajpai", "B24CS018"),
    ("Kumar Utkarsh", "B24CS021"),
]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def safe_extract(archive, destination):
    with zipfile.ZipFile(archive) as source:
        if source.testzip() is not None:
            raise ValueError("The input ZIP failed its CRC check")
        for member in source.infolist():
            target = (destination / member.filename).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise ValueError(f"Unsafe archive member: {member.filename}")
            if member.is_dir():
                continue
            if target.exists() and target.read_bytes() != source.read(member):
                raise FileExistsError(f"Refusing to overwrite changed evidence: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read(member))


def audit(evidence, archive):
    runs = []
    for p in sorted((evidence / "routerguard-results").glob("*/notebook_settings.json")):
        manifest = load(p)
        runs.append((p.parent, manifest))
    full = [(p, m) for p, m in runs if not m["smoke_only"] and m["settings"]["tag"] == "kaggle_full"]
    if len(full) != 1:
        raise ValueError("Expected exactly one completed main full run")
    run, manifest = full[0]
    metrics = run / "metrics"
    data = {name: load(metrics / (name + ".json")) for name in [
        "summary", "balance", "balance_after_prune", "ablation_2x2", "gates",
        "pruned_eval", "pruned_eval_balanced", "pruned_refit_ppl",
        "load", "load_stats_calib", "load_stats_eval", "similarity", "splits",
    ]}
    cfg = yaml.safe_load((run / "config.resolved.yaml").read_text())
    summary, evaluation = data["summary"], data["pruned_eval"]
    assert summary["notes"] == [], summary["notes"]
    assert summary["refit_ppl"] is not None
    assert manifest["code_sha"] == (run / "git_sha.txt").read_text().strip()
    assert manifest["settings"]["precision"] == "8bit"
    assert manifest["settings"]["with_merge"] is False
    assert cfg["calibration"]["n_seqs"] == 200 and cfg["calibration"]["seq_len"] == 1024
    assert cfg["eval"]["n_seqs"] == 100 and cfg["eval"]["seq_len"] == 1024
    assert cfg["pruning"]["ratios"] == [0.25, 0.5] and cfg["pruning"]["seeds"] == [42, 123]
    assert cfg["balance"]["update_mode"] == "sign"
    assert cfg["extensions"] == {
        "post_prune_refit": True, "merge_instead_of_remove": False, "layer_wise_budget": False,
    }
    assert all(manifest["settings"][k] == 1 for k in [
        "stats_batch_size", "ppl_batch_size", "mmlu_batch_size", "similarity_batch_size",
    ])
    assert evaluation == load(metrics / "pruned_eval_partial.json")
    assert evaluation["mmlu"]["n_questions"] == 500
    assert evaluation["mmlu"]["n_correct"] == 130
    assert evaluation["perplexity"]["tokens"] == 100 * 1023
    assert evaluation["throughput"]["runs"] == 10
    assert len(data["ablation_2x2"]["cells"]) == 16
    assert data["gates"]["gates"]["min_gain_over_frequency_pts"]["status"] == "fail"
    full_log = list((evidence / "routerguard-logs").glob("*_full.log"))
    assert len(full_log) == 1
    log = full_log[0].read_text()
    assert "SUCCESS: " + str(summary["run_dir"]) in log
    assert "Traceback (most recent call last)" not in log
    similarities = {}
    for condition in ["unbalanced", "balanced"]:
        matrices = [np.load(run / f"sim_{condition}" / f"layer_{layer:02d}.npy",
                            allow_pickle=False) for layer in range(16)]
        assert all(m.shape == (64, 64) and np.isfinite(m).all() for m in matrices)
        assert all(np.allclose(m, m.T, atol=1e-5) for m in matrices)
        similarities[condition] = matrices
    post = evaluation["params"]["checkpoint_bytes"]
    pre = post + summary["checkpoint_bytes_saved"]
    derived = {
        "run_id": run.name,
        "code_sha": manifest["code_sha"],
        "input_archive_sha256": digest(archive),
        "run_elapsed_seconds": summary["elapsed_s"],
        "stored_tensor_bytes_before": pre,
        "stored_tensor_bytes_after": post,
        "stored_tensor_bytes_saved": summary["checkpoint_bytes_saved"],
        "stored_tensor_reduction_percent": 100 * summary["checkpoint_bytes_saved"] / pre,
        "held_out_gini_reduction_percent": 100 * data["balance"]["gini_gain_eval"]
            / data["balance"]["gini_eval"]["before"],
        "layers_above_0_05_kl": sum(v > .05 for v in data["balance"]["kl_per_layer"].values()),
        "unpruned_mmlu_available": False,
        "unpruned_throughput_available": False,
        "mmlu_throughput_router_condition": "materialized redundancy@0.50, no selection bias",
        "smoke_runs_excluded_from_report_results": [p.name for p, m in runs if m["smoke_only"]],
        "checks": [
            "input ZIP CRC", "full manifest and revision", "full protocol sample counts and seeds",
            "16 ablation cells", "complete evaluation and post-pruning refit",
            "500 MMLU questions / 130 correct", "10 throughput runs", "32 valid similarity matrices",
            "SUCCESS log marker, no traceback, no summary notes",
        ],
    }
    return run, data, similarities, derived


def figure_style():
    plt.rcParams.update({
        "font.family": ["Fira Sans", "DejaVu Sans"], "font.size": 9, "axes.labelsize": 9,
        "axes.titlesize": 10, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#bac3cb", "text.color": BLUE, "axes.labelcolor": BLUE,
        "xtick.color": GREY, "ytick.color": GREY, "grid.color": "#e4e9ed",
        "pdf.fonttype": 42, "savefig.facecolor": "white", "axes.axisbelow": True,
        "axes.labelpad": 6, "axes.titlepad": 12,
        "xtick.labelsize": 8, "ytick.labelsize": 8,
    })


def save_figure(fig, figures, name):
    fig.savefig(figures / f"{name}.pdf", bbox_inches="tight", pad_inches=.1)
    fig.savefig(figures / f"{name}.png", bbox_inches="tight", dpi=190, pad_inches=.1)
    plt.close(fig)


def figures(data, sims, derived, out):
    out.mkdir(parents=True, exist_ok=True)
    figure_style()
    build_diagrams(out)
    b, e, s = data["balance"], data["pruned_eval"], data["summary"]
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.8), layout="constrained")
    x = np.arange(2)
    axes[0].bar(x - .17, [b["gini_calib"]["before"], b["gini_eval"]["before"]],
                .34, color=BLUE, label="Original routing")
    axes[0].bar(x + .17, [b["gini_calib"]["after"], b["gini_eval"]["after"]],
                .34, color=TEAL, label="Frozen selection bias")
    axes[0].set(xticks=x, xticklabels=["Calibration", "Held-out test"],
                ylabel="Mean layer Gini", ylim=(0, .40), title="Assignment balance")
    axes[0].grid(axis="y")
    axes[0].legend(frameon=False, fontsize=7.7, loc="upper right")
    for cont in axes[0].containers:
        axes[0].bar_label(cont, fmt="%.3f", fontsize=8, padding=3)
    kl = np.array([b["kl_per_layer"][str(i)] for i in range(16)])
    axes[1].bar(np.arange(16), kl, color=[RED if k > .05 else TEAL for k in kl])
    axes[1].axhline(.05, color=RED, ls="--", lw=1, label="0.05 reference")
    axes[1].axhline(b["kl_mean_nats"], color=BLUE, ls=":", lw=1.5, label="Layer mean = 0.04464")
    axes[1].set(xlabel="Layer index", ylabel="Held-out routing KL (nats)",
                title="Layer mean passes; 8 layers exceed 0.05", ylim=(0, .103), xticks=[0, 3, 6, 9, 12, 15])
    axes[1].grid(axis="y")
    axes[1].legend(frameon=False, fontsize=7.2, loc="upper right")
    save_figure(fig, out, "balance_kl")

    cells = data["ablation_2x2"]["cells"]
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.9), layout="constrained")
    names = ["random[s42]", "random[s123]", "frequency", "redundancy"]
    for ax, ratio in zip(axes, [.25, .5]):
        for offset, condition, color in [(-.18, "unbalanced", BLUE), (.18, "balanced", TEAL)]:
            values = [next(c["perplexity"] for c in cells if c["router"] == condition
                           and c["ranking"] == n and c["ratio"] == ratio) for n in names]
            bars = ax.bar(np.arange(4) + offset, values, .36, color=color,
                          label="Original router" if condition == "unbalanced" else "Frozen bias")
            ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=7.4, rotation=90 if ratio == .25 else 0)
        ax.axhline(s["baseline_ppl"], color=RED, ls="--", lw=1, label="Unpruned baseline")
        ax.set(xticks=np.arange(4), xticklabels=["Random\n42", "Random\n123", "Frequency", "Redundancy"],
               title=f"{ratio:.0%} experts removed", ylim=(0, 42 if ratio == .25 else 175))
        ax.grid(axis="y")
        ax.set_ylabel("Test perplexity")
    axes[0].legend(frameon=False, fontsize=7.1, loc="upper right")
    save_figure(fig, out, "ablation")

    # Every matrix uses the same expert ordering and fixed color limits.
    fig, axes = plt.subplots(1, 3, figsize=(7, 2.45), layout="constrained")
    cosine_cmap = LinearSegmentedColormap.from_list("routerguard_cosine", [BLUE, "#f9faf9", RED])
    cosine_cmap.set_bad("#e4e9ed")
    for ax, layer in zip(axes, [0, 1, 15]):
        matrix = np.ma.masked_where(np.eye(64, dtype=bool), sims["unbalanced"][layer])
        im = ax.imshow(matrix, norm=TwoSlopeNorm(vmin=-.15, vcenter=0, vmax=.55),
                       cmap=cosine_cmap, interpolation="nearest")
        ax.set(title=f"Layer {layer}", xlabel="Expert index")
        ax.set_xticks([0, 32, 63])
        ax.set_yticks([0, 32, 63])
    axes[0].set_ylabel("Expert index")
    fig.colorbar(im, ax=axes, shrink=.75, label="Centered cosine", ticks=[-.15, 0, .25, .55])
    save_figure(fig, out, "similarity_heatmaps")

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.4), layout="constrained")
    changes, overlaps = [], []
    for i in range(16):
        a, bmat = sims["unbalanced"][i], sims["balanced"][i]
        mask = ~np.eye(64, dtype=bool)
        changes.append(float(np.mean(np.abs(a[mask] - bmat[mask]))))
        ii, jj = np.triu_indices(64, 1)
        def strongest(matrix):
            order = np.argsort(matrix[ii, jj])[-10:]
            return set(zip(ii[order].tolist(), jj[order].tolist()))
        overlaps.append(len(strongest(a) & strongest(bmat)) / 10)
    axes[0].bar(np.arange(16), np.array(changes) * 1e4, color=TEAL)
    axes[0].set(xlabel="Layer index", ylabel="Mean |cosine change| (×10⁻⁴)",
                title="Small matrix changes", xticks=[0, 3, 6, 9, 12, 15])
    axes[1].bar(np.arange(16), overlaps, color=BLUE)
    axes[1].set(xlabel="Layer index", ylabel="Top-10 pair overlap", ylim=(0, 1.15),
                title="Most strong pairs persist", xticks=[0, 3, 6, 9, 12, 15])
    for ax in axes:
        ax.grid(axis="y")
    save_figure(fig, out, "similarity_change")
    write_json(out.parent / "similarity_diagnostics.json", {
        "mean_absolute_off_diagonal_change_by_layer": changes,
        "top_10_pair_overlap_by_layer": overlaps,
        "definition": "Pair overlap counts unordered expert pairs. Diagnostic, not a quality test.",
    })

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.85), layout="constrained")
    storage = [derived["stored_tensor_bytes_before"] / 2**30,
               derived["stored_tensor_bytes_after"] / 2**30]
    bars = axes[0].bar(["Unpruned", "50% removed"], storage, color=[BLUE, TEAL], width=.55)
    axes[0].bar_label(bars, fmt="%.3f GiB", padding=3, fontsize=8.5)
    axes[0].set(ylabel="Tensor-byte proxy (GiB)", ylim=(0, 8.8), title="45.23% less counted storage")
    values = [s["baseline_ppl"], s["pruned_ppl"], s["pruned_ppl_balanced"], s["refit_ppl"]]
    bars = axes[1].bar(["Unpruned", "Pruned:\nno bias", "Pruned:\nsliced bias", "Pruned:\nrefitted bias"],
                       values, color=[BLUE, GREY, TEAL, AMBER], width=.6)
    axes[1].bar_label(bars, fmt="%.2f", padding=3, fontsize=7.9, rotation=90)
    axes[1].set(ylabel="Test perplexity", ylim=(0, 91), title="Refit gives limited recovery")
    for ax in axes:
        ax.grid(axis="y")
    save_figure(fig, out, "storage_refit")

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.65), layout="constrained")
    m = e["mmlu"]
    low, high = np.array(m["accuracy_ci95"]) * 100
    axes[0].errorbar(m["accuracy"] * 100, 0,
                    xerr=[[m["accuracy"] * 100 - low], [high - m["accuracy"] * 100]],
                    fmt="o", color=TEAL, capsize=7, markersize=7)
    axes[0].axvline(25, color=GREY, ls="--", lw=1, label="Four-choice chance: 25%")
    axes[0].set(xlim=(15, 38), ylim=(-.7, .7), yticks=[], xlabel="MMLU accuracy (%)",
                title="MMLU: 130 / 500 correct")
    axes[0].legend(frameon=False, fontsize=8, loc="lower center")
    axes[0].text(26, .22, f"26.00% [{low:.2f}, {high:.2f}]", ha="center", fontsize=8.3)
    rates = 512 / np.array(e["throughput"]["seconds_per_run"])
    axes[1].plot(np.arange(1, 11), rates, "o-", color=BLUE, markersize=4)
    axes[1].axhline(rates.mean(), color=TEAL, ls="--", label=f"Mean {rates.mean():.2f} tok/s")
    axes[1].set(xlabel="Timed pass (after 5 warm-ups)", ylabel="Forward tokens / second",
                ylim=(425, 480), xticks=[1, 3, 5, 7, 10], title="Batch 1 · sequence length 512")
    axes[1].grid(axis="y")
    axes[1].legend(frameon=False, fontsize=8)
    save_figure(fig, out, "mmlu_throughput")

    # A machine-readable table matching the values used in the report.
    with (out.parent / "ablation.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)


def generated_tex(data, derived, target):
    s, e, b = data["summary"], data["pruned_eval"], data["balance"]
    macros = {
        "BasePPL": f'{s["baseline_ppl"]:.4f}',
        "PrunedPPL": f'{s["pruned_ppl"]:.4f}',
        "BiasedPPL": f'{s["pruned_ppl_balanced"]:.4f}',
        "RefitPPL": f'{s["refit_ppl"]:.4f}',
        "SavedPercent": f'{derived["stored_tensor_reduction_percent"]:.2f}',
        "SavedGiB": f'{s["checkpoint_bytes_saved"] / 2**30:.3f}',
        "BeforeGiB": f'{derived["stored_tensor_bytes_before"] / 2**30:.3f}',
        "AfterGiB": f'{derived["stored_tensor_bytes_after"] / 2**30:.3f}',
        "MeanTPS": f'{e["throughput"]["tokens_per_sec_mean"]:.2f}',
        "StdTPS": f'{e["throughput"]["tokens_per_sec_std"]:.2f}',
        "EvalGiniBefore": f'{b["gini_eval"]["before"]:.4f}',
        "EvalGiniAfter": f'{b["gini_eval"]["after"]:.4f}',
        "Transfer": f'{b["transfer_ratio"]:.4f}',
        "RunSeconds": f'{s["elapsed_s"]:,.2f}',
    }
    lines = [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]
    target.write_text("\n".join(lines) + "\n")
    rows = []
    for ranking in ["random[s42]", "random[s123]", "frequency", "redundancy"]:
        for condition in ["unbalanced", "balanced"]:
            vals = [next(c["perplexity"] for c in data["ablation_2x2"]["cells"]
                         if c["ranking"] == ranking and c["router"] == condition and c["ratio"] == r)
                    for r in [.25, .5]]
            rows.append(f"{ranking.replace('[s', ' (').replace(']', ')').title()} & "
                        f"{'Original' if condition == 'unbalanced' else 'Biased'} & "
                        f"{vals[0]:.4f} & {vals[1]:.4f} \\\\")
    (target.parent / "ablation_rows.tex").write_text(
        "\\newcommand{\\ablationrows}{%\n" + "\n".join(rows) + "\n}\n"
    )


def package_readme(text):
    """Resolve results links both from the repository and an extracted source ZIP."""
    text = text.replace("submission/RouterGuard_NLP_2026/", "")
    for relative in ["evidence/", "RouterGuard_Project_Report.pdf", "test_results.txt", "START_HERE.md"]:
        text = text.replace("](../" + relative, "](" + relative)
    text = text.replace("[Submission ZIP](submission/RouterGuard_NLP_2026_Submission.zip)",
                        "[Package guide](START_HERE.md)")
    return text.replace("](routerguard-kaggle-results.zip)",
                        "](evidence/original_kaggle_export.zip)")


def source_snapshot(destination):
    if (ROOT / ".git").exists():
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    else:
        tracked = [
            p.relative_to(ROOT).as_posix()
            for folder in ["routerguard", "tests", "configs", "notebooks", "tools"]
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        ] + ["README.md", ".gitignore", "pytest.ini"]
    wanted = [p for p in tracked if p and (
        p.startswith(("routerguard/", "tests/", "configs/", "notebooks/", "tools/"))
        or p in ("README.md", ".gitignore", "pytest.ini")
    )]
    wanted += ["tools/build_submission.py", "tools/report_diagrams.py",
               "report/routerguard_report.tex", "pytest.ini"]
    for relative in sorted(set(wanted)):
        path = ROOT / relative
        if path.is_file():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    requirements = """# Kaggle provides the CUDA-enabled torch build; do not replace it blindly.
transformers==4.48.3
huggingface-hub>=0.24,<1.0
datasets>=2.19,<5
bitsandbytes>=0.43.3
accelerate>=0.34
safetensors
pyyaml
numpy
matplotlib
sentencepiece
pytest
"""
    (destination / "requirements.txt").write_text(requirements)
    results_readme = ROOT / "RESULTS_README.md"
    if results_readme.exists():
        text = package_readme(results_readme.read_text())
        for relative in ["evidence/", "RouterGuard_Project_Report.pdf", "test_results.txt", "START_HERE.md"]:
            text = text.replace("](" + relative, "](../" + relative)
        (destination / "RESULTS_README.md").write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "routerguard-kaggle-results.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "submission")
    parser.add_argument("--skip-tests", action="store_true", help="reuse an existing recorded test log")
    args = parser.parse_args()
    package = args.output.resolve() / "RouterGuard_NLP_2026"
    report = package / "report"
    report.mkdir(parents=True, exist_ok=True)
    evidence = package / "evidence"
    safe_extract(args.archive.resolve(), evidence)
    run, data, similarities, derived = audit(evidence, args.archive)
    write_json(report / "verified_results.json", derived)
    figures(data, similarities, derived, report / "figures")
    generated_tex(data, derived, report / "generated_values.tex")
    shutil.copy2(ROOT / "report/routerguard_report.tex", report / "routerguard_report.tex")
    source_snapshot(package / "source")
    readme = package_readme((ROOT / "RESULTS_README.md").read_text())
    (package / "README.md").write_text(readme)
    (report / "requirements.txt").write_text("numpy\nmatplotlib\npyyaml\n")
    shutil.copy2(args.archive, evidence / "original_kaggle_export.zip")
    if not args.skip_tests:
        python = ROOT / ".venv/bin/python"
        if not python.exists():
            import sys
            python = Path(sys.executable)
        result = subprocess.run(
            [str(python), "-m", "pytest", "tests/", "-q", "-rs", "--tb=short"], cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        (package / "test_results.txt").write_text(result.stdout)
        if result.returncode:
            raise RuntimeError("Tests failed; submission not finalized")
    test_log = (package / "test_results.txt").read_text()
    if "178 passed, 11 skipped" not in test_log:
        raise RuntimeError("Update the report's test count to match current results")
    for iteration in range(3):
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "routerguard_report.tex"],
            cwd=report, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        (report / "build.log").write_text(result.stdout)
        if result.returncode:
            raise RuntimeError(f"LaTeX failed; inspect {report / 'build.log'}")
    if "Overfull " in result.stdout:
        raise RuntimeError(f"Report has overflowing content; inspect {report / 'build.log'}")
    shutil.copy2(report / "routerguard_report.pdf", package / "RouterGuard_Project_Report.pdf")
    (package / "START_HERE.md").write_text(f"""# RouterGuard — NLP 2026 group project

## Submission

Open **RouterGuard_Project_Report.pdf** first. This package contains the complete
project source, report source and figures, the original Kaggle export, extracted
experiment evidence, a test log, and SHA-256 checksums.

Members:
{chr(10).join(f'- {name} | {reg}' for name, reg in MEMBERS)}

Course: Natural Language Processing 2026  
Assignment: Group Project Submission  
Posted by: Kaivalya Vanmali  
Deadline supplied in the assignment: **16 November 2026, 5:00 PM**.
Only one group member should upload the final ZIP to Google Classroom.

## Evidence summary

- Completed full run: `{run.name}`; revision `{derived['code_sha']}`.
- Only RUN_FULL was enabled. Post-pruning refit is part of that main run.
- Smoke outputs are retained for diagnostics, **not used as protocol evidence**.
- Balancing transfers; redundancy pruning fails the frequency-comparison gate.
- 50% expert removal saves 45.23% of the state-dict tensor-byte proxy, but greatly
  worsens perplexity. This is not a quality-preserving compression result.
- MMLU and throughput are for the materialized, **unbiased** pruned model only.
  Unpruned MMLU/throughput and post-refit MMLU/throughput were not measured.

## Layout

```
RouterGuard_Project_Report.pdf   final PDF
README.md                       completed-run results and interpretation
report/                         editable LaTeX, vector figures, data tables
source/                         Python modules, tests, configs, notebooks, tools
evidence/original_kaggle_export.zip
evidence/routerguard-results/    original JSON, biases, token splits, similarities
evidence/routerguard-logs/       original setup and experiment logs
test_results.txt                local CPU validation (not a repeated T4 run)
submission_manifest.json        revision and file provenance
SHA256SUMS.txt                  file-integrity checks
```

## Reproduce

Upload `source/notebooks/04_kaggle_safe_run.ipynb` to Kaggle; select T4 GPU,
turn Internet on, use RUN_FULL=True and leave both variant flags False. Follow
the notebook from the top and export results after completion. Public model
weights are downloaded at run time; they are not bundled. The code uses only
one GPU. Budget about three hours for the main full run based on this export.
Kaggle hardware, quota, downloads and future image changes can affect this.

For CPU tests: create an environment, install CPU PyTorch and the compatible
dependencies in `source/requirements.txt`, then run `python -m pytest -q` from
`source/`. CUDA and opt-in real-model tests will be skipped without a GPU.

To regenerate the entire package, from `source/` run:
`python tools/build_submission.py --archive ../evidence/original_kaggle_export.zip`
The report builder additionally needs NumPy, Matplotlib, PyYAML, XeLaTeX and its
LaTeX packages (fontspec, TikZ, booktabs, tabularx, caption, fancyhdr, titlesec,
enumitem, hyperref, xurl, microtype, amsmath). Main fonts are Noto Serif,
Fira Sans, and Noto Sans Mono; see the LaTeX source for fallbacks.
To rebuild just the PDF: run XeLaTeX twice on `report/routerguard_report.tex`
from `report/`; the data-derived figures and tables are already included.

The source README is preserved as supplied and contains historical pre-run
status/timing statements. The final report and raw evidence supersede those
statements; no user-authored README changes were overwritten.
""", encoding="utf-8")
    manifest = {
        "project": "RouterGuard", "course": "Natural Language Processing 2026",
        "members": [{"name": n, "registration": r} for n, r in MEMBERS],
        "experiment_revision": derived["code_sha"],
        "local_source_head": (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
            if (ROOT / ".git").exists() else "source archive; see experiment_revision"
        ),
        "source_note": "Results documentation and report tools updated; prior README notes preserved; core experiment code unchanged.",
        "input_export_sha256": derived["input_archive_sha256"],
        "full_run_id": run.name, "evidence_audit": derived["checks"],
        "excluded": [".git", ".venv", "__pycache__", "pytest cache", "external model weights"],
    }
    write_json(package / "submission_manifest.json", manifest)
    # Keep sources and final outputs, not LaTeX intermediates. Only builder outputs
    # with these exact known names are removed.
    for suffix in ["aux", "log", "out", "toc"]:
        (report / f"routerguard_report.{suffix}").unlink(missing_ok=True)
    checksums = [f"{digest(p)}  {p.relative_to(package).as_posix()}"
                 for p in sorted(package.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.txt"]
    (package / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n")
    archive = args.output.resolve() / "RouterGuard_NLP_2026_Submission.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(package.rglob("*")):
            if p.is_file():
                z.write(p, (Path(package.name) / p.relative_to(package)).as_posix())
    print(f"Completed audit: {run.name}")
    print(f"PDF: {package / 'RouterGuard_Project_Report.pdf'}")
    print(f"ZIP: {archive} ({archive.stat().st_size / 2**20:.2f} MiB)")


if __name__ == "__main__":
    main()
