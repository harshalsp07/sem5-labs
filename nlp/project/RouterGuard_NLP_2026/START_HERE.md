# RouterGuard — NLP 2026 group project

## Submission

Open **RouterGuard_Project_Report.pdf** first. This package contains the complete
project source, report source and figures, the original Kaggle export, extracted
experiment evidence, a test log, and SHA-256 checksums.

Members:
- Harshal Patel | B24CS016
- Ishwar Meena | B24CS017
- Gourav Gour | B24CS014
- Kanad Bajpai | B24CS018
- Kumar Utkarsh | B24CS021

Course: Natural Language Processing 2026  
Assignment: Group Project Submission  
Posted by: Kaivalya Vanmali  
Deadline supplied in the assignment: **16 November 2026, 5:00 PM**.
Only one group member should upload the final ZIP to Google Classroom.

## Evidence summary

- Completed full run: `20261115-132639_unknown_kaggle_full`; revision `69c6ddcf6d1333628fbcd5d2b7fc601c1cd06669`.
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
