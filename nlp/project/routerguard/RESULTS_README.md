# RouterGuard: completed experiment results

We ran the main RouterGuard experiment on OLMoE in 8-bit precision using one Kaggle Tesla T4. The run completed, including post-pruning bias refitting.

Frozen router biases improved held-out load balance. However, our centered-cosine redundancy ranking performed worse than frequency pruning at both removal ratios. Removing half the experts saved 45.23% of the counted tensor storage, but substantially increased perplexity. This configuration did not preserve model quality.

[Read the project report](submission/RouterGuard_NLP_2026/RouterGuard_Project_Report.pdf) · [Open the experiment evidence](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/) · [Submission ZIP](submission/RouterGuard_NLP_2026_Submission.zip)

## What we implemented and ran

We implemented selection-only router biases, calibration and held-out routing statistics, shared-input expert similarity, greedy pruning, mask simulation, physical expert removal, and evaluation. We also added environment checks and regression tests for the CUDA device failures encountered before the completed run.

The submitted export contains one smoke test and one full experiment. Only the full experiment supplies the results below. The smoke test used smaller data and is not research evidence.

| Run setting | Executed value |
|---|---|
| Checkpoint | `allenai/OLMoE-1B-7B-0924` |
| Precision | 8-bit weights; float16 computation |
| Hardware | One Tesla T4; 14.56 GiB reported usable memory |
| Model structure | 16 MoE layers; 64 routed experts per layer; top-8 routing |
| Calibration | WikiText-103 raw v1 train; 200 × 1,024 = 204,800 tokens |
| Held-out evaluation | WikiText-103 raw v1 test; 100 × 1,024 input tokens |
| Perplexity targets | 102,300 next-token targets |
| Bias update | Sign update; step size 0.001; one calibration pass |
| Similarity | Mean-centered expert-output cosine; cap of 100,000 tokens per layer |
| Pruning ratios | 25% and 50%, uniform across layers |
| Random ranking seeds | 42 and 123 |
| Batch sizes | 1 for statistics, similarity, perplexity and MMLU |
| Full-run duration | 10,549.45 seconds, about 2 h 56 min |

### Which flags were enabled?

```python
RUN_FULL = True
RUN_PROPORTIONAL = False
RUN_LAYER_BUDGET = False
```

Post-pruning refitting is enabled by default within the main full run, so it was completed even though both optional variant flags were false. We did not run proportional updates, layer-wise removal budgets, merging, Qwen, or another precision.

## 1. Frozen biases reduced load imbalance

Gini is averaged across the 16 MoE layers; lower values mean more even expert assignment counts.

| Split | Original router | Frozen bias | Absolute Gini decrease |
|---|---:|---:|---:|
| Calibration | 0.2710 | 0.1563 | 0.1147 |
| Held-out test | 0.2833 | 0.1793 | 0.1041 |

Held-out Gini decreased by 36.73% relative to its starting value. The held-out decrease was 90.74% of the calibration decrease, giving a transfer ratio of 0.9074.

The recorded mean layer KL was 0.044639 nats, which passes the implemented 0.05 threshold. The maximum layer KL was 0.069371 nats, and eight layers exceeded 0.05 individually. Despite its name, `max_kl_nats` is checked against the **layer mean**, not the maximum.

Source: [balance.json](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/metrics/balance.json).

## 2. Frequency pruning beat our redundancy ranking

Each cell below is a mask-simulation perplexity on the same held-out token block. Lower is better. The unpruned, original-router baseline was **15.2721**.

| Ranking | Router condition | 25% removed | 50% removed |
|---|---|---:|---:|
| Random, seed 42 | Original | 24.0414 | 131.3425 |
| Random, seed 42 | Frozen bias | 24.5777 | 138.1435 |
| Random, seed 123 | Original | 22.2666 | 77.9862 |
| Random, seed 123 | Frozen bias | 22.7112 | 79.9635 |
| Frequency | Original | 13.0027 | 40.5650 |
| Frequency | Frozen bias | 15.5888 | 46.1404 |
| Redundancy | Original | 23.0266 | 61.1325 |
| Redundancy | Frozen bias | 24.1859 | 70.1658 |

For the registered biased-router, 50%-removal comparison:

```text
gain over frequency = frequency PPL − redundancy PPL
                    = 46.1404 − 70.1658
                    = −24.0254 PPL points
required gain       = at least +1.0 PPL point
outcome             = FAIL
```

The best observed cell was original-router frequency pruning at 25% removal, with perplexity 13.0027. That result comes from one contiguous test block. We did not materialize that cell or measure its MMLU and throughput, so it needs confirmation before any deployment recommendation.

Source: [ablation_2x2.json](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/metrics/ablation_2x2.json).

## 3. Physical pruning saved storage, with a large quality cost

We materialized the predeclared 50%-removal redundancy arm rather than switching to the best-looking ablation cell after seeing the results. Each layer retained 32 experts; top-8 routing remained unchanged.

| Materialized-model condition | Test perplexity |
|---|---:|
| Unpruned, original router | 15.2721 |
| Pruned, no selection bias | 70.2780 |
| Pruned, re-indexed pre-pruning bias | 70.1675 |
| Pruned, newly refitted bias | 69.5742 |

Refitting recovered 0.5934 perplexity points relative to the re-indexed bias. It did not recover most of the loss caused by pruning.

| Storage measure | Before removal | After removal |
|---|---:|---:|
| Counted parameters | 6,919,161,856 | 3,696,887,808 |
| State-dict tensor-byte proxy | 7,144,741,952 bytes | 3,913,029,184 bytes |
| Same proxy in GiB | 6.654 | 3.644 |

The saved tensor storage was **3,231,712,768 bytes = 3.010 GiB = 45.23%**. This counts tensor entries exposed by `state_dict()`. It is not a measured serialized checkpoint file size, and it excludes serialization overhead and unexposed or non-tensor quantization metadata.

Source: [summary.json](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/metrics/summary.json), [pruned_eval.json](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/metrics/pruned_eval.json), [pruned_refit_ppl.json](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/metrics/pruned_refit_ppl.json).

## 4. MMLU and throughput: measured conditions

These measurements belong to the physically pruned model **without selection bias**, before applying the sliced or refitted bias contexts.

| Metric | Recorded result |
|---|---|
| Custom three-shot MMLU | 130/500 correct; 26.00% accuracy |
| Wilson 95% interval | 22.35–30.02%; includes the four-choice chance level of 25% |
| Forward-pass throughput | 455.86 tokens/s mean; 7.44 tokens/s sample standard deviation |
| Timing setup | Batch 1; 512 tokens; 5 warm-ups; 10 measured passes; no KV cache |

We did not measure unpruned MMLU or throughput, or repeat these metrics after bias refitting. There is therefore no measured MMLU retention percentage, accuracy delta, or throughput speedup. Forward-pass tokens/s is not autoregressive generation speed.

## 5. Registered checks

| Check | Threshold | Measured | Outcome |
|---|---:|---:|---|
| Baseline calibration Gini | ≥ 0.20 | 0.27098 | Proceed with balancing |
| Held-out mean layer KL, nats | ≤ 0.05 | 0.04464 | Pass |
| Redundancy gain over frequency, PPL points | ≥ +1.00 | −24.02541 | Fail |
| Balance transfer ratio | ≥ 0.50 | 0.90737 | Pass |

A completed run and a passed scientific hypothesis are different outcomes. The pipeline finished successfully, but the pruning comparison did not support our redundancy heuristic.

## Reproduce and inspect

The experiment revision is `69c6ddcf6d1333628fbcd5d2b7fc601c1cd06669`. The completed run is `20261115-132639_unknown_kaggle_full`; the explicit revision files identify the code despite `unknown` appearing in the directory name.

1. Open `notebooks/04_kaggle_safe_run.ipynb` on Kaggle, enable a T4 GPU and Internet.
2. Use the flags shown above and run setup, preflight, smoke and full cells in order.
3. Keep the registered data counts, ratios and seeds. Do not report smoke numbers as full-run results.
4. Export the logs and results before ending the session. Future runs still depend on Kaggle quota, downloads and compatible libraries.

The bundled local test log records **178 passed, 11 skipped, and two subtests passed**. These are CPU/tiny-model checks, not another full-checkpoint experiment.

Useful files:

- [Resolved protocol](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/config.resolved.yaml)
- [Full-run manifest](submission/RouterGuard_NLP_2026/evidence/routerguard-results/20261115-132639_unknown_kaggle_full/notebook_settings.json)
- [Original Kaggle export](routerguard-kaggle-results.zip)
- [Test log](submission/RouterGuard_NLP_2026/test_results.txt)
- [Report source](report/routerguard_report.tex)

## Team

| Name | Registration number |
|---|---|
| Harshal Patel | B24CS016 |
| Ishwar Meena | B24CS017 |
| Gourav Gour | B24CS014 |
| Kanad Bajpai | B24CS018 |
| Kumar Utkarsh | B24CS021 |

Course: Natural Language Processing 2026. Submit one project ZIP on behalf of the group, as required by the assignment.
