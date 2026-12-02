# RouterGuard - pipeline sketch (with report figures)

A second whiteboard, companion to `RouterGuard_Sketch.excalidraw` (that one stays
pure-vector; this one embeds the nine data figures from the LaTeX report as real
Excalidraw images). Open it at https://excalidraw.com via Menu -> Open.

## The flow
1. **(1) model + data** - OLMoE-1B-7B, 16 MoE layers x 64 experts, top-8, 8-bit on one
   T4; train split 200 x 1,024 tokens for counts, held-out 100 x 1,024 = 102,300 targets.
2. **(2) calibrate bias b** - assignment counts -> sign / proportional update, u = 0.001,
   one pass, then frozen. No gradients anywhere.
3. **(3) guardrail** - router-shift gate (mean KL <= 0.05 nats): sign 0.04464, prop 0.01735.
   Embedded report fig. 6 shows the per-layer picture (sign max 0.06937).
4. **(4) mask ablation** - {original router, biased} x {random 42/123, frequency,
   redundancy} x {25%, 50%} - report fig. 7. Best cell: frequency @25% + original
   router, PPL 13.00.
5. **(5) inside one MoE block** - the bias enters the top-8 comparison only; mixing
   scores stay the original s.
6. **(6) materialize + evaluate** - delete experts + gate rows, re-index b, optional
   refit; three arms (A sign-uniform, B proportional-uniform, C layer-budget).
7. **Evidence wall** - all nine report figures pinned with verdict colours and the
   exact numbers: balance (fig. 5), materialized PPL (fig. 8), storage (fig. 9),
   MMLU (fig. 12), similarity signal (fig. 11), timeline (fig. 4).
8. **Arm C post-mortem** - kept pattern [40 1 1 37 42 47 41 46 46 43 40 28 37 37 25 1],
   PPL 81,152.73 raw / 73,744.81 sliced, refit crash (ragged stack [40] vs [1]),
   three causes; report fig. 10 embedded.
9. **Gates + verdict** - the four pre-registered gates; gain-over-frequency fails in
   every arm. Verdict: balancing works, ranked redundancy does not (yet), carry
   frequency @25% (13.00 PPL) forward; four concrete next experiments.

## Caveats carried on the board
- Arm C's KL / transfer gates measure the seeded sign balancing stage (update mode
  stays sign), not the collapsed budgeted model - marked with * in the gates table.
- Storage 45.23% is a counted state-dict tensor proxy, not a file size or VRAM figure.
- MMLU was measured on pruned models without a matched unpruned baseline: no
  retention or speedup claim is made.
- Expert-bank grids are schematic ID illustrations, not measured token routes.

## Rebuild
From the repository root: `python3 tools/build_excalidraw_pipeline_sketch.py`
(reuses the Virgil assets downloaded by `tools/build_excalidraw_sketch.py`; needs
Pillow for text measuring and, optionally, `rsvg-convert` for the preview PNG).
The original sketch, its builder and its pack are not modified.
