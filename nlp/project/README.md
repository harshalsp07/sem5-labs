# NLP Course Project — RouterGuard

This directory contains the NLP course project and its packaged submission.

| Path | What it is |
| :--- | :--- |
| [`routerguard/`](./routerguard) | Full source tree: library, notebooks, tests, tools, report sources, figures, and submission packaging |
| [`RouterGuard_NLP_2026/`](./RouterGuard_NLP_2026) | Packaged submission: report PDFs, evidence, source snapshot, and manifest |
| [`RouterGuard_OpenDiagram_Prompts.md`](./RouterGuard_OpenDiagram_Prompts.md) | Prompts used to generate the architecture diagrams |

**Topic:** post-training compression for sparse Mixture-of-Experts language models, in two
parts — post-hoc router load balancing and redundancy-aware expert pruning. The completed
8-bit OLMoE experiment is documented in
[`routerguard/RESULTS_README.md`](./routerguard/RESULTS_README.md) and the main
[`README.md`](./routerguard/README.md).

## Run the tests

```bash
cd routerguard
python -m venv .venv
source .venv/bin/activate
# CPU-only PyTorch first; on a CUDA/Kaggle runtime use the preinstalled build instead.
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -m pytest tests/ -q
```

Model weights, the virtual environment, generated result bundles, and the submission zip are
not committed. See the project README for the full pipeline and expected hardware.

**Upstream:** [`ishwar170695/routerguard`](https://github.com/ishwar170695/routerguard). The
course-assignment remote used during development was
[`harshalsapa7/nlpGA-`](https://github.com/harshalsapa7/nlpGA-).
