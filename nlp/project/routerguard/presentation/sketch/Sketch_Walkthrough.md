# RouterGuard — sketch whiteboard

This is **one connected chalk-talk canvas**, not a set of slides. No frames,
page numbers, tables or slide backgrounds. Text uses Excalidraw's handwritten
Virgil font; diagrams use rough strokes, hachure fills and editable freehand marks.

## Open it
At https://excalidraw.com choose Menu → Open → `RouterGuard_Sketch.excalidraw`.
Start at “Start here” on the left. Pan and zoom instead of advancing slides.
The full-map PNG/SVG/PDF are reference previews, not the editable original.

## Talk through it (about 5–7 minutes)
1. **Left, model tower:** explain total vs active parameters. All 16 layers
   remain. We touch each layer's MoE router/expert bank, not attention or depth.
2. **Upper green branch:** calibrate biases using train tokens and assignment
   counts, without gradients. Freeze them for held-out evaluation.
3. **Middle, routing:** selection uses `s+b`, while mixing draws scores from the
   original `s` under native normalization. The bank sketches show 64 stored
   experts with eight active for an illustrative token; expert IDs are schematic.
4. **Right, scissors:** physically remove expert modules and corresponding gate
   rows. Uniform 25% pruning keeps 48; uniform 50% keeps 32. Top-8 is unchanged
   for those uniform models. Bias vectors must be re-indexed; refit is optional.
5. **Lower left, expert comparison:** compare outputs on shared inputs, mean-center,
   compute cosine, and greedily remove/recompute with utilization as a secondary
   signal. All experts run for this calibration analysis, unlike sparse inference.
6. **Lower middle/right, evidence:** Gini improves, but frequency beats redundancy.
   Uniform arms save 45.23% counted tensor bytes and suffer poor perplexity.
   The uneven layer-budget variant collapses three layers and its refit fails.
7. **Bottom-left, conclusion:** useful controlled research, not a deployment-ready
   compressor. Propose capacity floors, stronger importance signals and broader
   held-out validation as new experiments.

## Important qualifications
- Calibration: WikiText train, 200 × 1,024 inputs. Test: 100 × 1,024 inputs,
  giving 102,300 next-token prediction targets. Smoke data is not evidence.
- The tiny expert cells and token paths are illustrations, not observed routes.
- The proportional update is `u*(mean-count)/(mean+epsilon)`, without clipping.
- Sign mean layer KL is 0.04464, but its max is 0.06937; the implemented 0.05
  gate checks the mean. Proportional mean/max are 0.01735/0.03889.
- The frequency 46.14 vs redundancy 70.17 comparison is **mask simulation**.
  Physical-model bars instead show 15.27 baseline, 70.17 sign + bias and 60.30
  proportional + bias. The unrounded mask/physical numbers differ slightly.
- Sign and proportional physical refit PPL are 69.5742 and 59.9987. Layer-budget
  PPL is 73,744.8 under the sliced selection bias; no refit PPL was produced.
- 45.23% is relative to the same 8-bit baseline and counts state-dict tensor bytes,
  not a measured saved checkpoint file or allocator/peak VRAM.
- MMLU/forward throughput were measured on pruned models without selection bias,
  before refit, with no matched unpruned baseline. No speedup or retention claim.
- Merging and Qwen were not executed in these three selected configurations.
- `../Presenter_Notes.md` supplies detailed viva questions; `../facts.json`
  preserves exact metrics, selected run IDs and archive names.

## Rebuild
From the repository root: `python3 tools/build_excalidraw_sketch.py`.
Pillow is required. The first build downloads Virgil and its SIL Open Font License
if absent. Native `.excalidraw` creation does not need Node or RoughJS.

For optional rough-stroke previews, install RoughJS outside the project:
`npm install --prefix /tmp/opencode/routerguard-sketch-tools roughjs@4.6.6`
and rebuild. `rsvg-convert` creates PNG/PDF if available. A TTF copy of Virgil
is bundled for Pango; recreating it requires `fontTools[woff]`. The preview renderer
uses a process-local font configuration, not a global font installation.

The older slide deck is left untouched.
