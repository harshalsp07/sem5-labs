# RouterGuard — professor presentation guide

## Open and navigate

1. Open https://excalidraw.com and use the menu → Open → `RouterGuard_Professor.excalidraw`.
2. Start at frame 00. The frames are laid out left-to-right, top-to-bottom.
3. Use the frame selector (if offered), select a frame and zoom to selection, or import a file from `slides/` for a single-page view.
4. Every box, arrow, table entry and bar is editable. There are no raster screenshots embedded.
5. `RouterGuard_Professor.pdf` is the offline presentation fallback; SVGs in `previews/` also open in a browser.

## Opening pitch (about 45 seconds)

> Our project studies post-training compression for a Mixture-of-Experts language model. Although only a few experts process each token, all experts occupy storage. We asked whether count-calibrated routing biases and output-similarity-based expert removal could reduce that storage without retraining. We tested three configurations on the same 8-bit OLMoE checkpoint. Balancing transferred to held-out text, but the redundancy heuristic lost to frequency pruning and damaged quality. Our contribution is the controlled implementation, comparison and failure analysis—not a claim of a deployment-ready compressor.

## Main route (about 7 minutes)

| Frame | Time | Explain |
|---|---:|---|
| 00 | 25 s | The research question and honest headline |
| 01 | 30 s | Total vs active parameters; quantization vs pruning |
| 02 | 40 s | All 16 MoE blocks; experts are not layers |
| 03 | 45 s | Selection uses s+b; mixing uses s |
| 06 | 35 s | Sign vs proportional count updates |
| 07 | 35 s | Shared-input output similarity is a heuristic |
| 08 | 30 s | What physical expert removal changes |
| 12 | 35 s | Balance transfers; the KL guard checks the mean |
| 13 | 40 s | Frequency baseline beats redundancy |
| 14 | 45 s | 45.23% tensor bytes saved, poor perplexity |
| 15 | 45 s | Uneven budgets collapse three layers; refit fails |
| 18 | 30 s | Supported conclusion and next experiments |

For 12 minutes, add frames 04 (toy example), 05 (data), 09 (controls), 10 (engineering checks), 11 (metric definitions) and 16 (MMLU/throughput). Frame 19 is the viva appendix.

## Frame-by-frame speaker notes

### 00. RouterGuard

Open with the research question, not a claim of success. We modify an existing model; we did not train an LLM from scratch. The older RESULTS_README covers only sign balancing; this deck includes the two newer exported variants.

### 01. Why compress an MoE?

Explain the difference between total and active parameters. The unselected experts still need to be stored. Quantization reduces bytes per weight; pruning removes expert networks. Our storage reduction is measured relative to the already 8-bit model, not the original bf16 checkpoint.

### 02. Where do we intervene?

Trace the left-hand model stack and zoom into one block on the right. There are 16 layers, not 64 layers. Each layer has its own 64 expert modules. Attention, embeddings, and the output head are not the target of our compression. Residuals and normalization are omitted in this teaching diagram.

### 03. One token inside an MoE block

Split the route into two paths: selection uses s+b; mixing uses the original unbiased s for the selected experts, under the model's native normalization. We mirror the original forward to separate these operations. The miniature example on the next frame is synthetic, not a measured routing distribution.

### 04. A tiny routing example

Walk through the arithmetic. Original scores choose experts 1 and 2; adjusted selection scores choose experts 3 and 2. Selected expert 3 does not receive its boosted 0.35 as a mixing score; its original score is 0.15, with whatever normalization the model normally applies. Avoid implying all experts have fixed language-domain labels.

### 05. Calibration is not gradient training

Calibration uses 200 sequences of length 1024, 204800 input tokens. Evaluation uses 100 sequences of length 1024, which yields 102300 next-token targets, not 102400 prediction targets. Biases are updated by counts, not backpropagation. The sign and proportional variants use the same sample recipe. Similarity construction also uses calibration hidden states.

### 06. How the balancing update works

c_i is an expert's cumulative assignment count and c_bar is the within-layer mean. The sign rule takes a fixed-magnitude step. The proportional rule scales by the relative gap. Important implementation caveat: the proportional negative update is not clipped to −u; heavily overused experts can receive a larger-magnitude negative step. We do not claim proportional updates are bounded by u or eliminate all overshoot.

### 07. What does redundancy mean?

Each expert sees the same hidden states, making output comparisons meaningful. We subtract the across-expert mean for each token and compute cosine similarities. Greedy pruning prioritizes lack of uniqueness with utilization as a secondary term, recomputing as experts are removed. Similarity is a heuristic; it is not a guarantee that a network can be deleted without loss. This calibration analysis is more expensive than ordinary top-8 sparse inference.

### 08. What physical pruning changes

The highlighted cells show eight selected experts; they are schematic, not observed IDs for one token. Physical pruning removes expert modules and corresponding gate rows. We slice and recompute routing over the kept experts rather than dropping outputs after routing. Bias vectors must be re-indexed to the kept expert order. Uniform 25% pruning keeps 48; uniform 50% keeps 32. The layer-budget variant is different and is discussed separately.

### 09. How we test the hypothesis

The core interaction compares original vs biased routing and frequency vs redundancy pruning. Random rankings with seeds 42 and 123 are additional controls. Each run tests 25% and 50% removal. This produces 16 cells: 2 router states × 2 ratios × (2 random seeds + frequency + redundancy). The materialized headline is predeclared redundancy at 50%, not whichever cell looks best after seeing results.

### 10. Engineering checks and evidence

Explain the separation of software correctness from scientific validity. Tests use small real Transformers model classes on CPU. They cover no-op behavior, selection-only bias, pruning semantics, device handling and pipeline output. The real GPU experiment separately tests the hypothesis. Physical and simulated 8-bit outputs are not claimed bitwise identical; small numerical differences exist. Logs and manifests make the recorded experiment inspectable.

### 11. What the metrics tell us

Perplexity is exp(mean next-token negative log likelihood); it is not a percentage accuracy. Gini measures uneven assignment counts, not language competence. The KL guard measures routing shift. Tensor storage counts state-dict tensor bytes, not serialized file size or peak VRAM. Forward-pass throughput does not equal autoregressive generation speed. MMLU is our custom 3-shot letter-scoring setup, not a published lm-eval score.

### 12. Result 1 / balance transfers

Lower Gini is better: sign improves held-out Gini more, while proportional has a lower routing KL. The transfer ratio is the held-out Gini reduction divided by the calibration reduction. The configured field max_kl_nats is checked against the layer mean in this implementation. Sign's mean passes 0.05, but 8 individual layers exceed it; proportional's maximum is below 0.05. Do not say every layer passed in the sign run.

### 13. Result 2 / frequency wins

At both removal ratios the centered-cosine redundancy ranking loses to frequency. The original-router frequency 25% cell is 13.0027, better than baseline on this one test block, but it was not materialized or measured on another corpus, so do not sell it as a confirmed deployment result. The key registered sign gain is 46.1404 minus 70.1658, which is negative 24.0254 instead of the required positive 1.0. Proportional still loses to frequency.

### 14. Result 3 / storage is not quality

The physical uniform models save 3.010 GiB or 45.23% counted tensor bytes relative to the 8-bit starting point. That does not make them good language models. Sign's biased PPL is 70.1675 and proportional's 60.2962, versus 15.2721 unpruned original routing. Refit yields 69.5742 and 59.9987 respectively, only a small recovery. All values are same-precision comparisons; no speedup or accuracy retention is established.

### 15. Result 4 / layer budgets collapsed

The layer-budget arm keeps 512 experts total but distributes them unevenly. Layers 1, 2 and 15 retain one expert each; their top-k becomes 1 rather than 8. Small differences in the mean-centered similarity signal get amplified by allocation. This is a plausible explanation for failure, not an independently isolated causal proof. The optional refit fails separately because a stack operation assumes equal expert-vector lengths. The failure is recorded in notes; refit_ppl is null, not zero.

### 16. What MMLU and throughput do not prove

These are not measurements of the refitted models. All three Wilson intervals include 25% chance accuracy in the four-option setup. Throughput is a 512-token, batch-1 forward pass with 5 warmups and 10 measured passes, not generation. No unpruned baseline means no speedup or retained accuracy can be calculated. Layer-budget's faster figure is particularly misleading because three layers route to one expert and quality collapsed.

### 17. What we built vs what we ran

The main sign experiment, proportional variant, and layer-budget variant were executed. Sign and proportional refit completed. Layer-budget refit was attempted and failed. Repeated main runs bundled in later exports are not new independent scientific configurations or additional seed evidence. Merge and Qwen are implemented support, not completed experiments. There was no gradient-based recovery training.

### 18. The conclusion we can defend

Say exactly what was supported: calibration-fitted biases transfer and proportional updates reduce routing shift. Say what was not supported: the centered-cosine redundancy ranking does not beat frequency pruning, and 50% removal loses substantial quality. Layer allocation exposes a failure mode. Future fixes need a new recorded protocol and new measurements. Do not claim first-ever novelty; the literature claim remains unverified.

### 19. Viva questions / short answers

If challenged, point back to the exact frame and metric. The useful distinction is always mechanism vs measured claim. No need to defend an unsupported success narrative.

### 20. How to present and show the evidence

For a 7-minute explanation follow the short route listed on this frame. For a 12-minute explanation add 04, 05, 09, 10, 11 and 16 as time allows. Open the frame panel in Excalidraw for navigation. Keep the PDF as an offline fallback. Prefer saved metrics to launching a multi-hour GPU job in a viva.

## Answers to likely follow-up questions

**Why might similarity pruning fail?** Similarity on sampled calibration outputs can miss rare but important specialization and interactions. Balanced selection may route tokens to less suitable experts. These are hypotheses; the experiment does not isolate their causes.

**What is the exact proportional rule?** `u * (mean_count - count_i) / (mean_count + 1e-12)`. There is no clipping in `bias_delta`. Positive steps are at most `u` for nonnegative counts; negative steps can exceed `u` in magnitude. Do not repeat the older docstring's bounded-step claim.

**How much is the bias storage?** Initially 16 × 64 = 1,024 float32 bias entries, about 4 KiB of raw numeric values, excluding Python/tensor metadata. It is small compared with model weights.

**Why does uniform pruning not guarantee a large speedup?** Top-8 stays top-8, so the number of selected expert computations does not halve. Kernel behavior and memory traffic also matter. We did not measure a matched unpruned throughput baseline.

**Is the layer-budget run a clean top-8 comparison?** No. Layers 1, 2 and 15 retain one expert and clamp to top-1. Its throughput must not be advertised as a quality-preserving speedup.

**What should be fixed next?** Register a new experiment with a per-layer capacity floor (at least top-k, preferably a stronger cap), a more stable importance/allocation signal, ragged-count refit support, and confirmation on other held-out blocks/corpora. These changes are proposals, not completed improvements.

**Is this novel?** The combined interaction is our research question. The literature claim has not been comprehensively verified, so do not claim 'first ever'.

**Why do some run directories say unknown?** That label reflects missing git discovery at runtime, not a claim of a new revision. Consult the explicit revision files/manifests and report. Repeated sign runs inside later exports are not extra independent seeds.

## Demo without spending GPU quota

Open saved `balance.json`, `ablation_2x2.json`, `pruned_removal.json` and `summary.json` from the named archives listed in `facts.json`. The deck derives numbers from those exact full runs. Do not launch a roughly three-hour full experiment during a viva. If showing the notebook, show the pinned setup, CUDA test, tiny smoke settings and opt-in full-run gates.

## Claim boundaries

- Smoke figures never enter the results slides.
- Balancing success is not accuracy success.
- Mask-simulation tables and physical-model tables are labelled separately.
- 45.23% is a counted state-dict tensor-byte proxy, not a measured `.safetensors` file size or peak VRAM saving.
- MMLU/throughput were measured before applying selection bias/refit contexts to the pruned weights.
- No unpruned MMLU or throughput baseline: no accuracy-retention or speedup percentage.
- The sign KL gate passes its mean despite eight layers individually exceeding 0.05.
- Layer-budget refit failed and its missing result is not a zero.
- Qwen and merging are not executed experiments in these exports.

## Evidence map

- **sign**: `routerguard-kaggle-results.zip` → `routerguard-results/20261115-132639_unknown_kaggle_full/`
- **prop**: `routerguard-kaggle-results-propotional.zip` → `routerguard-results/20261115-192307_unknown_kaggle_proportional/`
- **lb**: `routerguard-kaggle-results-layer-budget.zip` → `routerguard-results/20261115-214158_unknown_kaggle_layer_budget/`

The `facts.json` file is an unchanged JSON snapshot of the chosen source metrics and manifests. The newer full report `report/routerguard_full_report.tex` covers all three configurations; `RESULTS_README.md` describes only the older sign run and must not be treated as the current three-run status.
