# RouterGuard diagrams for OpenDiagram

Paste the text inside one code block at a time into a new diagram. For a short presentation, use **1 → 2 → 5 → 6 → 7**. Use **1** by itself if you have room for one figure. Each prompt has a short speaker note underneath. [OpenDiagram dashboard](https://opendiagram.ink/dashboard)

## 1. What we built and what happened

```text
Create one editable, left-to-right flowchart titled “RouterGuard | Can router balancing make expert pruning safer?” for an NLP class presentation. Use a white background, large type, navy for shared steps, teal for calibration, and amber for failures. Keep every box to a short heading and one line of detail.

Connect “Frozen 8-bit OLMoE” (16 MoE layers, 64 experts per layer, top-8 routing) → “Fit and freeze selection biases” (WikiText-103 train, 204,800 tokens) → “Compare expert outputs” (mean-centered cosine on shared inputs) → “Simulate pruning” (random, frequency, redundancy at 25% and 50%) → “Physically remove experts” (predeclared 50% redundancy configuration) → “Evaluate pruned model” (perplexity before bias, with sliced bias, and after refit). Place “Held-out WikiText-103 test, 102,400 input tokens” below the flow and connect it with dashed arrows to “Check frozen routing,” “Simulate pruning,” and “Evaluate pruned model.” Attach “Check frozen routing” as a side box to the bias stage. Label dashed arrows “evaluation only.” Put “One Kaggle Tesla T4, pretrained weights frozen during calibration” under the title.

Place three labeled experiment cards alongside the pruning stage. Label A “Sign update + uniform budget,” B “Proportional update + uniform budget,” and C “Sign update + layer-wise budget for redundancy.” Add three result callouts along the bottom. Use “Both bias rules lowered held-out load imbalance,” “Frequency beat centered-cosine redundancy in all uniform comparisons,” and “50% expert removal saved 45.23% of counted tensor storage.” Under the third callout use “Best physical refit PPL 59.9987 vs. unpruned 15.2721.” Attach “Three layers ran top-1 and refit failed” to card C. Define PPL as perplexity and indicate that lower is better.
```

> “We tested whether balancing the router could make it safer to delete experts. We improved how evenly tokens were routed, but our similarity-based pruning still lost to the simple frequency baseline.”

## 2. How one token is routed

```text
Create a two-lane technical diagram titled “Selection-only router bias in one OLMoE layer.” Use teal for expert selection and navy for mixing weights. Use a grouped bank labeled “64 feed-forward experts” and highlight eight selected slots schematically.

Start with “Token state x” → “Frozen router s = Wg x.” Split the logits into two paths. In the upper lane connect “Add frozen per-expert bias b” → “Select TopK(s + b, 8)” → “Eight expert IDs.” Send those IDs to the expert bank to select the modules that process x. Draw an arrow carrying x from the input to the expert bank. In the lower lane connect “Softmax(s) over the expert bank” → “Gather probabilities for the eight selected IDs.” Draw an arrow from the selected IDs into the gather operation. Feed the expert outputs and gathered weights into “Weighted sum of eight expert outputs” → “MoE layer output.” Add the formula y = sum of p_i × f_i(x) over selected experts.

Place the bias entirely in the upper lane. Label the original checkpoint “64 stored, 8 active per token.” Add the footnote “OLMoE uses norm_topk_prob = false, so the eight gathered probabilities are used as-is.” Show the bank schematically.
```

> “The router bias changes which eight experts get picked. If an expert is picked, its weight comes from the model’s original logits.”

## 3. How we calibrated and checked the router

```text
Create an editable diagram titled “Two bias update rules, evaluated on held-out text.” Put the calibration loop across the top and a compact Sign versus Proportional scorecard below it.

Draw the calibration loop as “Start with zero bias in each layer” → “Route one training sequence with current biases” → “Accumulate expert assignment counts c_i” → “Update biases” → repeat for 200 sequences in one pass → “Freeze biases.” Show 200 × 1,024 WikiText-103 train tokens, batch size 1, and step size u = 0.001. Beside “Update biases,” show “Sign update” with Δb_i = u × sign(c_mean − c_i) and “Proportional update” with Δb_i = u × (c_mean − c_i) / (c_mean + 10⁻¹²). Define c_mean as the layer’s mean cumulative expert count. Show an independent WikiText-103 test input going only to “Measure original and frozen-bias routing.”

Scorecard columns are Sign and Proportional. Use these rows and values in column order.
Calibration Gini | 0.2710 → 0.1563 | 0.2710 → 0.1914
Held-out Gini | 0.2833 → 0.1793 | 0.2833 → 0.2084
Transfer ratio | 0.9074 | 0.9417
Mean held-out KL (nats) | 0.04464 | 0.01735
Max layer KL (nats) | 0.06937 | 0.03889
Layers above 0.05 nats | 8/16 | 0/16

Label Gini “load imbalance, lower is more even” and KL “shift from original routing, lower is closer.” Explain that the implemented 0.05 nats gate applies to the mean across layers, so both rules pass it. Define transfer as held-out Gini decrease divided by calibration Gini decrease (minimum 0.50, both pass). Record baseline calibration Gini 0.2710 ≥ 0.20 as “proceed with balancing.”
```

> “The sign update spread the load more evenly. The proportional update also improved balance, but it kept routing closer to the original model.”

## 4. How we ranked experts for removal

```text
Create an editable loop diagram titled “From shared inputs to a greedy pruning decision.” Show a measurement phase, a ranking loop, and a small comparison strip along the bottom.

For measurement, connect “Same calibration token states” → “Run all 64 experts in one layer on those states” → “For each token, subtract the mean output across experts” → “Flatten each expert’s centered outputs and compute pairwise cosine” → “64 × 64 similarity matrix per layer.” Label the input “up to 100,000 tokens per layer.” Use a simple matrix icon labeled S, with a schematic grid.

For the greedy loop, connect “For each survivor, average its off-diagonal cosine to the other survivors” → “Min–max normalize that redundancy over survivors” → “Compute removal priority” → “Drop the expert with the highest priority” → decision diamond “Reached the keep count?” Draw “No” back to recompute redundancy from the cached survivor submatrix. Draw “Yes” to “Save expert IDs to keep.” Put this formula next to priority. “0.75 × normalized redundancy + 0.25 × (1 − normalized calibration utilization).” Normalize utilization once over the original expert set and reuse it. Label 25% uniform removal as 48 kept per layer and 50% uniform removal as 32 kept per layer.

In a comparison strip, show “Random (seed 42 or 123)” | “Frequency (keep the most assigned)” | “Redundancy (greedy score).” Add an observation from the original versus sign-biased similarity comparison. “Layer 0 matrices were identical. The ten strongest pairs had 80–100% overlap by layer.”
```

> “Frequency uses routing counts. Our heuristic also checks how similarly the experts respond to the same inputs, then updates the score after each removal.”

## 5. Which pruning strategy won

```text
Create one editable results figure titled “Frequency pruning wins the uniform-budget comparison.” Use two side-by-side result tables made from editable text or shapes, one for 25% removal and one for 50%. Put “Held-out WikiText-103 mask-simulation PPL, lower is better” under the title. Label the unpruned original-router PPL reference as 15.2721. Label the three columns “Original router”, “Sign-balanced (A)”, “Proportional-balanced (B)”. Use the same row order in both tables and highlight the frequency row in teal.

25% removed (48 kept per layer)
Random, seed 42 | 24.0414 | 24.5777 | 24.2990
Random, seed 123 | 22.2666 | 22.7112 | 22.4209
Frequency | 13.0027 | 15.5888 | 15.0339
Redundancy | 23.0266 | 24.1859 | 22.9974

50% removed (32 kept per layer)
Random, seed 42 | 131.3425 | 138.1435 | 136.4583
Random, seed 123 | 77.9862 | 79.9635 | 78.6750
Frequency | 40.5650 | 46.1404 | 40.9508
Redundancy | 61.1325 | 70.1658 | 60.2902

Under the tables, draw the sequence “Keep-set IDs → slice logits to survivors before top-k and softmax → score PPL on the same held-out block.” Label it “MaskSim, model weights intact.” Use “Frequency lowest in every column at both ratios” as one callout. Define the registered 50% gain as frequency PPL − redundancy PPL. Show the target of ≥ +1.0 points and both failures (sign −24.03, proportional −19.34). Label 13.0027 “Best simulated cell on one test block” and label the physical evaluation “Predeclared 50% redundancy configuration.”
```

> “Every uniform comparison favored frequency over our redundancy score. The best simulated configuration removed the least-used 25% with the original router, on this held-out block.”

## 6. What physical pruning saved and what it cost

```text
Create an editable two-panel figure titled “50% expert removal saves storage and raises perplexity.” Use distinct units and headers for storage and quality. Label the physical configuration “50% redundancy-ranked keep sets selected using the respective fitted bias.”

In the left panel, draw a before-and-after expert bank for the uniform arms A and B. Use “64 stored per layer → 32 stored per layer” and put “top-8 active per token” under both banks. Below that, show the all-arm tensor-storage comparison “6.654 GiB → 3.644 GiB” and “3.010 GiB saved (45.23%).” Label it “Counted state-dict tensor bytes, a storage proxy.” Optionally include “6.92 B → 3.70 B counted parameters” in a smaller label.

In the right panel, use a compact table with columns “Raw, no selection bias”, “Sliced pre-pruning bias”, and “Bias refitted on pruned model.” Show the original unpruned PPL reference 15.2721 near the header. Write “Lower PPL is better.” Use the following rows in column order.
A Sign + uniform | 70.2780 | 70.1675 | 69.5742
B Proportional + uniform | 60.4971 | 60.2962 | 59.9987
C Sign + layer-wise | 81,152.7 | 73,744.8 | Refit failed

Use text for comparisons across such large differences. Highlight 59.9987 as “lowest physical pruned PPL.” Below the columns show “Delete expert modules and slice gate rows → re-index old bias to survivor IDs → fit a new bias on calibration text.”
```

> “Physical removal saved just over 3 GiB in counted tensors. Refitting helped a little, and the best pruned model still had about four times the unpruned perplexity.”

## 7. Why the layer-wise budget failed

```text
Create a failure-analysis figure titled “The layer-wise budget starved three MoE layers.” Use a cause-and-effect flow at the top and an editable bar chart or labeled block strip below. Use amber for affected layers and navy for the others.

Start the cause-and-effect flow with “16 layers × 64 experts = 1,024” → “Remove 512 experts in total” → “Allocate deletions by each layer’s mean off-diagonal centered cosine, shifted by the minimum + epsilon, with a largest-remainder allocator.” Attach “Layer score range of only 0.0077” and “Minimum of one expert per layer” to that stage. Continue to “Layers 1, 2 and 15 each kept one expert.” Split into “Top-8 clamped to top-1 in those layers → sliced-bias PPL 73,744.8” and “Refit tried to stack different-size layer tensors ([40] and [1]) → refit failed.”

For the chart use zero-based layer IDs 0–15. Expert counts in layer order are 40, 1, 1, 37, 42, 47, 41, 46, 46, 43, 40, 28, 37, 37, 25, 1. Mark reference lines at 32 for uniform 50% removal and 8 for top-8 capacity. Use actual values on all bars. Add the footer “512 experts survive across the model under either budget, with 45.23% counted tensor savings. Their distribution across layers differs.”
```

> “The overall removal count was correct. The allocator concentrated too many deletions in three layers, and the refit code also failed when it encountered different expert counts across layers.”

## 8. What the MMLU and throughput numbers measure

```text
Create a compact editable benchmark scorecard titled “What we measured on the physical pruned models.” Under the title write “Raw pruned models with selection bias disabled, one Kaggle Tesla T4.” Use three rows labeled A Sign + uniform, B Proportional + uniform, C Sign + layer-wise. Use separate columns for custom three-shot MMLU, Wilson 95% interval, and mean ± sample SD forward-pass throughput.

Use the following rows in column order.
A | 130/500 = 26.0% | 22.3–30.0% | 455.86 ± 7.44 tokens/s
B | 126/500 = 25.2% | 21.6–29.2% | 461.82 ± 6.14 tokens/s
C | 124/500 = 24.8% | 21.2–28.8% | 512.03 ± 8.63 tokens/s

Below MMLU, add “500 questions with three-shot answer-letter scoring. All intervals include 25% four-choice chance.” Below throughput, add “Batch 1, 512 tokens, 5 warm-ups, 10 timed full-sequence forward passes, KV cache disabled.” Attach “Three layers ran top-1” to row C. Add “Unpruned MMLU and throughput were unmeasured” and “Autoregressive generation was unmeasured” in the footer.
```

> “These benchmarks were measured on the physical pruned models with the bias switched off. We have PPL for the unpruned model, but no matched unpruned MMLU or throughput measurement.”

## 9. How we built and verified the experiment

```text
Create an editable software and reproducibility diagram titled “How we ran and validated RouterGuard.” Use three horizontal bands with arrows between them.

Connect the execution boxes in the top band. “04_kaggle_safe_run.ipynb” → “GPU, dependency and int8 checks” → “Tiny CUDA preflight” → “Smoke run” → “Full protocol runs A, B and C” → “Export logs and results.” Tag the smoke run “runtime check.” Mark the local suite in a side box “178 passed, 11 skipped, 2 subtests passed.” Connect it to the test coverage labels “selection-only weights,” “mask vs. physical removal on tiny models,” and “CUDA device placement.” Add a note that the completed runs used one Tesla T4, 8-bit model weights and FP16 compute.

In the middle band, draw “pipeline.py” as the orchestrator. Connect it to “data.py | deterministic calibration and test blocks,” “stats.py + balance.py | expert counts and bias fitting,” “similarity.py + prune.py | cosine matrices, rankings, budgets,” “moe.py | selection patch, MaskSim, gate slicing,” and “eval.py | PPL, MMLU, throughput, storage.”

Connect the evidence boxes in the bottom band. “Frozen protocol + recorded revision” → “Per-run metrics JSON, saved biases, similarity matrices and logs” → “Report tables and figures.” Add the note “Reported results use full-protocol runs. A and B completed refit. C exported metrics and the recorded refit error.” Keep the three bands readable on one landscape canvas.
```

> “We checked CUDA and quantized inference before the full runs, covered the router behavior on tiny models, and saved the raw metrics behind the report figures.”

## Follow-up prompt to clean up an existing diagram

```text
Refine the current diagram for a classroom projector. Keep its measured values, units, labels and arrow directions. Shorten box text to one short heading plus one detail. Align related boxes, enlarge labels, and route connectors around text. If the diagram shows a pipeline, use solid arrows for the main steps and dashed arrows for any held-out inputs. Group supporting details under their relevant section. Keep the whole figure on one landscape canvas.
```

The experiment details come from the [RouterGuard final report](/home/harshal/course/nlp/project/RouterGuard_NLP_2026/RouterGuard_Final_Report.pdf), the [three-arm results table](/home/harshal/course/nlp/project/routerguard/report/ablation_rows_full.tex), and the [proportional](/home/harshal/course/nlp/project/routerguard/routerguard-kaggle-results-propotional.zip) and [layer-budget](/home/harshal/course/nlp/project/routerguard/routerguard-kaggle-results-layer-budget.zip) Kaggle exports.
