# ANSWER KEY — for `03_pseudocode-blanks.md`, `04_trace-exercises.md`, `06_mock-exam.md`

Don't peek until you've committed to answers. The "why" lines matter more than the word itself.

---

## A1. Levenshtein edit distance

1. **i** — turning the first i characters into "" = delete i times.
2. **j** — building the j-prefix from "" = insert j times.
3. **0** — same character = free substitution.
4. **min** — we never want MORE edits. (max would measure similarity, not cost!)
5–6. **m** and **n** — the answer sits in the bottom-right cell (full s1 → full s2).

**Why:** each cell = best edit cost for that prefix pair; the three options are literally the three edit operations.

---

## A2. Noisy-channel spelling correction

1. **2** — candidates are typically generated at edit distance ≤ 2 (Norvig edit-1 + its word insertions == edit 2 reach).
2. **argmax**
3. **P_LM(c)** — the language model scores "is `c` a plausible English word in context"; the other factor is the error model.
4. **0.95^(d²)** — 1 edit → 0.95, 2 edits → 0.9025. (Two typos happen, but much less often.)

▶ Trap: `P(c|w)` is direction-flipped Bayes — it's what we're *computing*, not what we plug in. If unsmoothed, a valid word with count 0 gets probability 0 and dies before the error model matters.

---

## A3. Add-k smoothing

1. **k**
2. **k**
3. **V**

So `P(w|h) = (C(h,w) + k)/(C(h) + k·V)`. k=0 → raw MLE. k → ∞ → uniform 1/V (destroys counts). The k·V term is "the虚拟 mass of all vocab words you're adding".

---

## A4. Trigram LM + interpolation + perplexity

1. **two** (`〈s〉〈s〉`) — the first real word needs a full trigram context.
2. **λ₃** — the most specific (trigram) component usually gets the biggest weight.
3. **λ₂**
4. **log** (then ADD) — in the lab: total += log p. Multiplying raw probabilities underflows.
5. **2**, 6. **−L** — `PP = 2^(−avg log₂ P)`; equivalently `P(w1..wN)^(−1/N)`.

λ's must sum to 1 so the mixed model is a proper distribution. If PP = 2^(+L) you'd REWARD bad models (L negative → grows exponentially).

---

## A5. Viterbi

1. **B(w₁ | t)** — you need the first word's emission too (transition alone isn't a probability over paths).
2. **max**
3. **A(s → t)** — transition from the previous tag.
4. **argmax** — the backpointer stores WHICH previous tag won, for later path recovery.
5. **argmax**
6. **V[N][t]** — the best final tag is the one whose last-step score is largest.

Sum instead of max → that's the *forward* algorithm (total probability mass over paths), which is for P(words), not for the best tags — useful conceptually, not for tagging.

---

## A6. CKY

1. **k** (from i to j−1) — the split index.
2. **k+1** — the RIGHT cell starts just after the split.
3. **j** — so left = `[i][k]`, right = `[k+1][j]` and they tile the span without gaps/overlap.

If the right cell started at k you'd double-count word k+1? (word k) — spans must be contiguous halves.

4. **max** — Viterbi-PCFG keeps only the highest-probability derivation per cell (the plain CKY keeps a set/all).
5. **n−1** — cell (0, n−1) with 0-indexed last word; i.e., the full sentence cell.

Why binary: any span is (left, right); unit rules A→B would let identical spans propagate forever (loops), and 3+ children have no single split point.

---

## A7. Chu-Liu/Edmonds

1. **highest**
2. **cycles** — if the per-node greedy choices contain a cycle, some node(s) also get orphaned from ROOT.
3. **the best arc INTO v inside the cycle** — `score′(u→v entering C) = score(u→v) + CycleScore − score(arc_into_v_within_C)`: you're buying the whole cycle but must evict the current entry arc to v.
4. **expand** — unwrap the supernode, remove the displaced in-cycle arc, keep the rest.

▶ Why greedy breaks: ROOT→a (5) vs b→a (8): a prefers b; b prefers a → 2-node cycle disconnected from ROOT. Contraction = the global fix.

---

## A8. Structured perceptron

1. **gold** (features get + weight)
2. **ŷ** (pred) (features get − weight)

Intuition: boost the features of what you SHOULD have built, penalize features of what you DID build. Repeat → in the separable case it converges; one update per mistake only.

---

## A9. CBOW step

1. **average** (mean of the context rows of W1)
2. **softmax** (over the vocab axis)
3. **target** — cross-entropy = −log ŷ[target]
4. **e = ŷ − y_onehot[target]** — gradient of softmax+CE wrt logits in one clean expression
5. **dW2 = outer(h, e)** — every output logit is scaled by the hidden vector h
6. **/num_context** — h was an average, so chain-rule credit flows back ÷ context-count, additively into each context row of W1.

▶ Trap: `inner(h,e)` gives one scalar, not a matrix. Subtract-max before exp → identical softmax, no overflow. Why W1 and W2 differ: input ("as evidence") vs output ("as a class to score") roles.

---

## A10. Scaled dot-product attention

1. **√d_k** — q·k over d_k dims has variance ≈ d_k; without scaling, huge logits → saturated softmax → vanishing gradients (lab measured this!).
2. **−1e9**
3. **softmax**
4. **−1** (last axis — competition among keys, never across batch/heads)
5. **V** — values are what get mixed; the weights come from Q·K similarity.

Masking AFTER softmax can't fix it: softmax already normalized WITH the junk scores — winners were picked before you could veto. V (not Q/K) is aggregated because V is the "content"; Q·K decides *where to look*.

---

## A11. Multi-head attention

1. **W_v** (V = content projection)
2. **concat**
3. **W_o** — mixes heads' outputs back into d_model space; without it heads sit in isolated h-way subspaces.

Per-head dim = d_model / h so total compute/params ≈ single-head attention. Each head can learn a different relation (in the lab's heatmaps: attend-[SEP], attend-[CLS], next-token heads...).

---

## A12. Beam search

1. **log(p_t)** — ADD log-probabilities; adding raw p_t treats a probability as a SCORE.
2. **k** (2 = same width; total candidates = k × k, then prune to k)
3. **len^α** — length normalization; without it, every extra token subtracts another log-prob, so short outputs always "win".

Beam (k=2) keeps a low-prob-but-good-later prefix alive; greedy (k=1) is beam width 1 and can't.

---

## A13. LSTM cell

1. **forget** (f_t gates how much of c_{t−1} survives)
2. **tanh** — candidate content in (−1, 1)
3. **c_{t−1}** — c_t = f_t ∗ c_{t−1} + i_t ∗ c̃_t (this ADDITIVE update is the "highway" that defeats vanishing gradients)
4. **tanh**

σ for gates: a proportion (0..1) to keep — a doorman. tanh for content: a value (−1..1) to write. The last two equations are the answer to "why LSTM over RNN".

---

## A14. B³

1. **system** (mentions — scoring side)
2. **|S(m) ∩ G(m)|**
3. **|G(m)|**
4. **mean** (sum ÷ count = micro-averaged; over system mentions for P, gold mentions for R)

P asks "of the mentions I grouped together, how many belong together?"; R asks "of the mentions that belong together, how many did I group?" They can differ when cluster sizes differ.

---

## A15. BERT QA

1. **end_logit**
2. **max (= argmax)**
3. **〉** (greater than)
4. **no answer**

CLS was trained as a legitimate start/end target for unanswerable questions in SQuAD 2.0; a span only "wins" if it beats CLS.

---

## A16. EM / F1

1. **lowercase**
2. **gold_norm** (string equality after normalization)
3. **len(pred)** (precision = of my tokens, how many were right)
4. **len(gold)**
5. **2·P·R/(P+R)** — harmonic mean punishes extremes.

"John" vs "John Smith": EM=0, F1=0.667 — F1 gives partial credit, EM is pass/fail.

---

## A17. MoE routing

1. **softmax** (over experts; Σ G_i = 1)
2. **k** (top-k; Switch uses k=1)
3. **G_i(x)** — weight · expert output (the mixture)
4. **N** — L_lb = N·Σ f_i·P_i: 1 when balanced, N when collapsed.

Collapsed = all tokens → one expert: its f_i and P_i → 1, everything else → 0. Capacity: `capacity_factor · tokens · k / N`; tokens beyond capacity are DROPPED (skip the expert → wasted compute + quality drop).

---

## A18. Encoder block

1. **MHA(x, x, x, mask)** — token-mixing sub-layer (Q=K=V from x for self-attention)
2. **FFN(x)** — per-token MLP (Linear → GELU → Linear), no cross-token mixing.

Residuals: gradient highway; LayerNorm: stable scale; both AFTER the addition ("post-norm" order as in the orig paper; pre-norm is the other convention — don't be confused if a paper differs).

---

## A19. Positional encoding

1. **2i**
2. **cos**
3. **permutation**
4. **order**

sin for even dims, cos for odd dims. Added (not concatenated) to keep dims fixed.

---

## A20. Teacher forcing batch

1. **START token** (`〈START〉 + target[:-1]`)
2. **shifted** (right by one)
3. **−100** (= HF's ignore_index; masked loss)

Mismatch = **exposure bias**: training never sees the model's own mistakes; inference does.

---
---

# Trace answers (file 04)

## T1. Edit distance

horse → ros:

```text
          ""   r   o   s
    ""     0   1   2   3
    h      1   1   2   3
    o      2   2   1   2
    r      3   2   2   2
    s      4   3   3   2
    e      5   4   4   3
```

(a) Distance = **3**, bottom-right cell.
(b) One optimal path: horse → **rorse** (substitute h→r) → **rose** (delete r) → **ros** (delete e) = 3 ops. In the table this reads as D[5][3] ← D[4][3] + 1 (delete "e"), D[4][3] ← D[3][2] + 1 (substitute s↔r), D[3][2] ← D[2][1] + 1 (delete "r"), D[2][1] ← D[1][0] + 1 (substitute o↔r), D[1][0] ← D[0][0] + 1. Any backtrace through adjacent ↑/↖ moves summing to 3 is a valid answer.
(c) teh → the: table rows t,e,h × cols t,h,e → distance **2** (replace e→h, h→e). It's NOT 1 because plain Levenshtein has no transposition (adjacent swap) operation — the *Damerau–Levenshtein* variant adds it and would give 1. The lab's DP only had insert/delete/substitute.

## T2. Viterbi trace

(a) V[1][N] = 0.8·0.9 = **0.72**; V[1][V] = 0.2·0.1 = **0.02**.
(b)
V[2][N]: from N: 0.72·0.1=0.072; from V: 0.02·0.6=0.012 → max **0.072** (backpointer N) → ×B(bark|N)=0.3 → **0.0216**.
V[2][V]: from N: 0.72·0.9=0.648; from V: 0.02·0.4=0.008 → max 0.648 (back N) → ×0.7 → **0.4536**.
So at t=2 the previous tag for both current options is **N**.
(c)
V[3][N]: from N: 0.0216·0.1=0.00216; from V: 0.4536·0.6=0.27216 → ×1.0 → **0.27216** (back V).
V[3][V]: 0.0216·0.9=0.01944 vs 0.4536·0.4=0.18144 → ×0 → **0**.
(d) Final argmax = **N** (0.27216). Path backward: t3=N ← t2=V ← t1=N → **N V N** ✓ (dogs=N, bark=V, trees=N).
(e) With B(trees|N)=0.01, B(trees|V)=0.02:
V[3][N] = 0.27216·0.01 = 0.0027216; V[3][V] = 0.18144·0.02 = 0.0036288 → final argmax flips to **V** → path N V V.
Lesson: Viterbi ALWAYS reasons over complete paths (transition + emission together). The final tag comes from comparing V[N][·] — the path-level winner — and here the flipped emissions overrode the transition advantage (V→N was 0.6 but the N-emission collapsed). A per-word greedy tagger has no such global view.

## T3. CKY chart

Cell notation (i, j) = words i..j (1-indexed, inclusive). Length-1 cells from the lexicon:
(1,1)Det (2,2)N (3,3)V (4,4)Det (5,5)N (6,6)P (7,7)Det (8,8)N. Length-2:
(1,2) **NP** (Det N); (4,5) **NP** (Det N); (7,8) **NP** (Det N). (2,3),(3,4),(5,6),(6,7) empty (no rule N V / V Det / N P / P Det).
(b) (3,5): split k=3 → (3,3) V + (4,5) NP → **VP**. (6,8): split k=7 → (6,6) P + (7,8) NP → **PP**.
(c) (1,5): k=2 → (1,2)NP + (3,5)VP → **S** ("the dog" + "saw a man"). (4,8): k=5 → (4,5)NP + (6,8)PP → **NP** ("a man with a telescope") — proves the PP can attach INTO the object NP.
(d) (3,8): TWO independent derivations of VP: k=3 → V + NP(4,8) ["saw [a man with a telescope]"]; k=5 → VP(3,5) + PP(6,8) ["[saw a man] [with a telescope]"]. One cell, two parses.
(e) (1,8): S via k=2 → NP(1,2) + VP(3,8). Both VP derivations propagate up → **2 parse trees**:
  - low attachment: `[the dog] [saw [a man [with a telescope]]]` (telescope modifies man)
  - high attachment: `[the dog] [[saw a man] [with a telescope]]` (seeing done with telescope)
(f) The product of rule probabilities along each parse (Viterbi-PCFG keeps the max per cell) — the higher-probability bracketing wins; grammar accepts both.

## T4. Add-k + interpolation

(a) k=0 MLE: 3/10 = 0.3. For `miaows` (count 0): 0/10 = 0 — the whole sentence probability collapses to zero; that's the sparsity problem smoothing solves.
(b) k=1: (3+1)/(10+1·100) = **4/110 ≈ 0.036**.
(c) k=1: (0+1)/(110) = **0.0091** — tiny but nonzero; note it's ~1/(kΔ) — all unseen words get the same small mass.
(d) P₃ = 3/10 = 0.30; P₂ = 4/12 ≈ 0.333; P₁ = 6/100 = 0.06.
Mix = 0.6(0.30) + 0.3(0.333) + 0.1(0.06) = 0.18 + 0.10 + 0.006 = **0.286**.
(e) λ₃ = 1 → pure trigram: `miaows` → probability 0 again. Interpolation exists precisely because specific contexts are unreliable for unseen events.

## T5. Perplexity

(a) 2² = **4**. (b) 2³ = **8**. (c) PP = (2⁻⁸)^(−1/4) = 2⁸ᐟ⁴ = **4**.
(d) NO — perplexity is only comparable on the same test set, same tokenizer/vocab. Different test sets can differ in intrinsic predictability (e.g. novel vs code), so B's number is not evidence. (Also different N.)

## T6. Chu-Liu/Edmonds

(a) Best incoming: a ← b (8) [beats ROOT→a 5]; b ← a (9) [beats ROOT→b 4] → chosen {b→a, a→b} = a CYCLE; ROOT reaches nothing. 
(b) CycleScore = 8 + 9 = 17. Blends: ROOT→(enter at a): 5 + 17 − 8 = **14** (evicts b→a); ROOT→(enter at b): 4 + 17 − 9 = **12** (evicts a→b). Pick entering at a (14).
(c) Expand and drop the displaced in-cycle arc b→a: final arcs {ROOT→a, a→b}; total = 5 + 9 = **14**.
(d) All trees: {ROOT→a, ROOT→b} = 9; {ROOT→a, a→b} = 14 ✓max; {ROOT→b, b→a} = 12; {ROOT→b, a→b} = 13.
(e) Random/dumb repair isn't guaranteed optimal — the blended score compares "buy the cycle then evict" systematically; naive fixes can strand the wrong node or under-buy the cycle. (Also why the algorithm recurses: multiple cycles interact.)

## T7. Beam search

(a) survives: x (−0.51), y (−1.20).
(b) Scores: xx = −0.51−0.92 = **−1.43**; xy = **−1.43**; xEND = −0.51−1.61 = **−2.12** (finished);
yx = −1.20−1.20 = **−2.40**; yy = **−2.40**; yEND = −1.20−0.36 = **−1.56** (finished).
(c) Continue top-2: **x x** and **x y** (−1.43). Finished list: y〈END〉 −1.56, x〈END〉 −2.12. (yx, yy die.)
(d) Greedy argmaxes x at step 1 and (from x) gets stuck exploring a single path; it never holds the y 〈END〉 option, and at this point it has NO finished candidate while the beam already has two.
(e) Summed log-prob decreases monotonically with length (~one negative term per token) → shorter is systematically advantaged; fix: divide by len^α when comparing finished beams (lab's length normalization).

## T8. B³

(a) overlaps: m1: 2, m2: 2, m3: 1, m4: 1.
(b) P_m: 1, 1, 0.5, 0.5. R_m: 2/3 ≈ 0.667, 2/3 ≈ 0.667, 1/3 ≈ 0.333, 1.
(c) B³-P = (1+1+0.5+0.5)/4 = **0.75**; B³-R = (0.667+0.667+0.333+1)/4 = **0.667**; F1 ≈ **0.706**.
(d) 0/no mentions ("whole-cluster exact match") — every mention's system cluster differs from its gold cluster.
(e) Clustering is graded work: 3-of-4 grouped correctly deserves most of the credit, not zero.

## T9. EM/F1

Case 1: EM = **0** (strings differ). common tokens = {smith}. P = 1/2 = 0.5; R = 1/1 = 1; F1 = 2(0.5·1)/(1.5) = **0.667**.
Case 2: un-normalized: EM = 0; tokens: pred [the,black,cat] vs gold [black,cat]; common = 2; P = 2/3 ≈ 0.667, R = 2/2 = 1, F1 = **0.8**.
With normalization (lowercase + strip articles): both = "black cat" → EM = **1**, F1 = **1**.
(c) Normalization removes differences that don't change whether you found the answer (case, the article "the", punctuation) — otherwise the metrics punish style, not correctness.

## T10. MoE load-balancing

A: Σ fP = 4·(0.25·0.25) = 0.25 → L = 4·0.25 = **1.0** (balanced ⇒ 1).
B: 0.525+0.015+0.01+0.0025 = 0.5525 → L = **2.21** (drifting toward collapse).
C: Σ = 1 → L = **4** (= N = fully collapsed).
(d) Range **[1, N]**; A = perfect balance, C = the rich-get-richer collapse the auxiliary loss fights.
(e) Capacity = 1.25 × 12 tokens × k=1 / 4 experts = **3.75 ≈ 3–4 tokens per expert**; tokens routed beyond capacity are DROPPED (they skip the expert — pass through the residual/skip path — and count as dropped tokens, which the lab measured).

## T11. Concept mini-derivations

(a) softmax[2,0]: 0.881 / 0.119. softmax[12,10]: same ratio → 0.881 / 0.119 — subtract-max is mathematically EXACT (identical result). The numerical danger is at large logits: e^1000 = inf → inf/inf = nan. Subtracting the max keeps every exponent ≤ 0 → overflow impossible.
(b) Variance of a dot product of two d_k-length vectors with independent unit variance entries adds up: Var ≈ d_k (≈64) so scores ~ N(0, 64), std 8. After √d_k scaling std ≈ 1 → softmax stays soft (no saturation) → gradients keep flowing.
(c) exp(−1e9) ≈ 0, so masked positions get EXACTLY 0 attention after softmax and the remaining weights renormalize over real tokens. If added after, the junk scores already participated in the competition and the result is corrupted.
(d) Yes: probabilities multiply ⇒ logs add. 0.6·0.4 = 0.24 and ln 0.6 + ln 0.4 = −1.43 = ln 0.24 ✓.
(e) Positions whose label = −100 are skipped by cross-entropy (ignore_index): no loss term, no gradient contribution — otherwise the model would waste capacity learning to predict padding, and accuracy/metrics would be poisoned.
(f) `best[j] = max over i<j of ( best[i] + LM_score(text[i:j]) )`, where LM_score = log of the interpolated trigram probability of the candidate word given the (up to) two preceding words (with boundary handling). Greedy longest-match is locally sensible but globally wrong when two short frequent words outscore one long infrequent word — DP guarantees the global optimum over splits.

---
---

# Mock exam answers (file 06)

## Section A (Q1–20)

1. `argmax_c P(c) · P(w|c)`. `P(c)` = language model — is `c` a plausible English word/sentence; `P(w|c)` = error model — how likely did `c` become the typo `w`.
2. `PP = P(w1..wN)^(−1/N) = 2^(−(1/N)·Σ log₂ P(wi|ctx))`. Intuition: the effective number of uniformly-likely choices per word; lower = better.
3. Any unseen n-gram gets probability 0 → the whole sentence probability becomes 0 (PP ∞); the argmax over corrections becomes meaningless. Smoothing shifts a little mass to unseen events.
4. Products of many small probabilities underflow (~1e−40 and lower); logs convert products into sums, are cheap, and are numerically stable.
5. Base cases `D[i][0] = i` (delete the prefix), `D[0][j] = j` (insert the prefix); recurrence `D[i][j] = min(D[i−1][j]+1, D[i][j−1]+1, D[i−1][j−1]+cost)` with cost 0 iff chars match; answer at `D[m][n]`.
6. The recurrence requires exactly ONE split point per span → every rule must be binary (or preterminal). Unit rules have no split (they loop); rules with ≥3 children have no single split.
7. Two parses (PP attaches to VP vs to the object NP). Grammar alone accepts both; the PCFG/Viterbi parser keeps, per cell, the derivation with the highest product of rule probabilities — probabilities decide.
8. Greedy best-in-arc can create cycles and leave nodes disconnected from ROOT. Fix: Chu-Liu/Edmonds — contract each cycle into a supernode with blended arc scores, recurse, expand.
9. Run inference (Chu-Liu/Edmonds) → ŷ; if ŷ ≠ gold: `w ← w + φ(gold) − φ(ŷ)`; no update when ŷ = gold.
10. Any two distinct one-hots are orthogonal — dot product 0 — so the representation carries no similarity information at all. Dense embeddings remove orthogonality so geometry carries meaning.
11. CBOW: average the context rows of W1 → predict the ONE target (softmax + cross-entropy; gradient split over the context rows). Skip-gram: for EACH context word, one (target → that context word) pair — the target row gets the gradient per pair; finer signal, better for rare words.
12. BLEU = precision-oriented (clipped n-gram precisions + brevity penalty); ROUGE = recall-oriented (coverage of reference); ROUGE-L adds the longest-common-subsequence score (order-tolerant).
13. SimpleRNN backprop multiplies the same Jacobian across timesteps (norm < 1 → geometric decay) → memory ≈ last few tokens; lab showed accuracy falling with sentence length. LSTM repairs it with the ADDITIVE cell state `c_t = f_t∗c_{t−1} + i_t∗c̃_t` (gradient highway; the forget gate can pass memory through unchanged).
14. `return_sequences=True` so the LSTM emits a state per timestep; `TimeDistributed(Dense(num_tags, softmax))`; masking of padded positions in loss and accuracy.
15. Decoder input = `〈START〉 + target[:-1]`, decoder target = `target + 〈END〉` (input = target shifted right by one); feeding gold previous tokens during training = **teacher forcing**.
16. Added to the scores BEFORE softmax: exp(−1e9) ≈ 0 → padded keys get exactly zero attention and the competition/renormalization happens only among real tokens.
17. Dot products over d_k dims grow with d_k (variance ≈ d_k) → saturated softmax → near-zero gradients. /√d_k keeps score variance ≈ 1 (soft, trainable).
18. `L_lb = N · Σᵢ fᵢ·Pᵢ` = 1 when balanced, N when collapsed. Expert capacity = `capacity_factor × tokens × k / N`; tokens beyond capacity are dropped.
19. Self-attention is permutation-equivariant — without positional information "dog bites man" and "man bites dog" produce identical outputs; encodings inject token position.
20. EM = 1 only if the normalized strings are identical; F1 = harmonic mean of token-level precision/recall (partial credit).

## Section B (Q21–25)

**21.** (1) `D[i][0]` must be `i` — turning i characters into "" takes i deletions (0 is the bug). (2) The cost flag is INVERTED: equal characters → cost 0 (free), different → 1. (3) `max` must be `min` — the DP minimizes the number of edits; max would measure similarity. (4) Return `D[m][n]`, not `D[0][0]`.

**22.** (1) Initialization is missing the first word's emission: `V[1][t] = log A(START→t) + log B(w₁|t)`. (2) `Σ` must be `max` — Viterbi keeps the BEST path per cell (summing gives the forward algorithm instead). (3) Backpointers are never stored — the tag sequence cannot be recovered. (4) Returning only the score is not a tagger output — you need the best final tag + backtrack. (In linear space the products would also underflow — logs required.)

**23.** (1) The right child must start AFTER the split: left `chart[i][k]`, right `chart[k+1][j]` — `chart[k][j]` overlaps the left part. (2) The grammar must be CNF: unit rules `A→B` have no split point (infinite loops) and 3+-child rules have more than one split — both break the chart fill. (3) Acceptance must check exactly `S ∈ chart[0][n−1]` — any other non-terminal at the top-right cell (or a partial span) is not a parse of the whole sentence.

**24.** (1) `s + p_t` must be `s + log(p_t)` — probabilities multiply in the model, so path scores ADD in log space. (2) Finished beams must be COLLECTED (kept in a finished list), not deleted. (3) Comparing finished beams by raw score biases toward short outputs — divide by `len^α` (length normalization, as in the lab).

**25.** (1) Missing the /√d_k scaling of `Q Kᵀ`. (2) `axis=0` is wrong — softmax runs over the LAST axis (competition among keys per query). (3) `A @ Q` must be `A @ V` — the attention weights aggregate the VALUES (V = content); Q/K only produce weights.

## Section C (Q26–30, 4 marks each)

**26.** (i) `P(w|h) = (C(h,w) + k)/(C(h) + k·V)` — numerator adds k pseudo-counts per vocabulary word; denominator adds k·V so the distribution still sums to 1. (ii) k → ∞ approaches uniform 1/V: every n-gram equal, frequency signal erased (over-smoothing); k = 0 is raw MLE (0-probability unseen events). (iii) On training data k=0 is already "optimal" (all counts exact → overfits); the generalizing k must maximize held-out/dev likelihood (minimize dev perplexity) — hence the lab's held-out grid search over k and λ.

**27.** (i) a's best incoming = b→a (8) [beats ROOT→a 5]; b's best incoming = a→b (9) [beats ROOT→b 4] → {b→a, a→b} = a CYCLE; ROOT reaches nothing. (ii) CycleScore = 8+9 = 17. Blends: ROOT entering at a: 5 + 17 − 8 = **14** (evicts b→a); entering at b: 4 + 17 − 9 = **12** → enter at a. (iii) Expand, dropping the displaced arc b→a: final {ROOT→a, a→b}, total **14** (brute force: 9 / 14 / 12 / 13 → 14 is max ✓). (iv) "+CycleScore" pays for the whole profitable loop ROOT buys into; "−(arc into v within the cycle)" evicts the in-cycle arc that ROOT's entry displaces — both terms are needed for a fair comparison of entry points.

**28.** (1) Averaging destroys the identity of individual context words: any reordering/mix with the same mean gives one identical vector — word order, interactions ("not good" vs "very good"), and window size all collapse into one h. (2) Rare/specific collocates are diluted by common context words in the mean. Skip-gram: one (target → context word) pair PER context word — each context word votes separately on the target's embedding (gradient to the input row per pair), preserving per-word signal and giving better rare-word vectors, at higher compute cost.

**29.** The t-step gradient is a PRODUCT of Jacobians; with norm < 1 (typical for tanh(W…)) it decays exponentially with distance → only the last few tokens get gradient; the lab's per-length evaluation showed SimpleRNN accuracy dropping as test sentence length grew. LSTM repair: `c_t = f_t ∗ c_{t−1} + i_t ∗ c̃_t` is ADDITIVE — the gradient through the cell state is scaled by the forget gate value f_t (which the model can keep ≈ 1), not by a fresh Jacobian each step → information persists across hundreds of steps; the LSTM curve stayed flat with length.

**30.** (a) The pretrained model already knows EN↔DE grammar, vocabulary, and alignment from millions of pairs; a from-scratch model on 10k pairs undertrains/overfits — fine-tuning is a cheap domain adaptation with a warm start. (b) −100 is the cross-entropy `ignore_index`: those label positions contribute NO loss and NO gradient (padding is excluded from the objective). (c) BLEU is precision-driven and meaning-blind (synonyms/rephrasings score 0 on exact n-grams; favors short outputs without the brevity penalty). ROUGE is recall-oriented (does the output cover the reference?) and ROUGE-L uses the longest common subsequence.

## Section D (Q31–34)

**31.** (a) PP_A = 2^5.5 ≈ 45.3; PP_B = 2^3.0 = 8.0. (b) B wins ("confused between 8 words" vs ~45); the unigram/bigram fallback keeps B alive on sparse trigram contexts. (c) Grid-search k ({0.01 … 2}) and the λ simplex (Σλ = 1) on the HELD-OUT dev set, minimizing dev perplexity; never on train data (train-optimum is k→0, λ₃→1 — overfitting). (d) If B were evaluated on a different corpus/tokenization/vocab, the numbers are not comparable — PP is only meaningful on identical test data. (e) Log space: raw products underflow; comparability is legitimate because both models were evaluated on the same held-out corpus with the same preprocessing.

**32.**
(a) V[1][N] = 0.5·0.9 = **0.45**; V[1][V] = 0.5·0.1 = **0.05**.
(b) V[2][N] = max(0.45·0.7 = 0.315; 0.05·0.3 = 0.015) × B(bite|N)=0.4 = **0.126**, backpointer **N**.
V[2][V] = max(0.45·0.3 = 0.135; 0.05·0.7 = 0.035) × B(bite|V)=0.6 = **0.081**, backpointer **N**.
(c) Final argmax = **N** (0.126 > 0.081); backtrack: t2=N ← t1=N → output **N N**.
(d) Backpointers store WHICH previous tag maximized each V[i][t]. Without them, picking per-position argmax tags independently can give an INCONSISTENT sequence — Viterbi's optimality is at path level and only recoverable via the backpointers.
Bonus: B(bite|V)=0.9, B(bite|N)=0.1 → V[2][N] = 0.315·0.1 = 0.0315; V[2][V] = 0.135·0.9 = **0.1215** → final argmax flips to **V**, path **N V**. Yes — a strong emission removes the transition advantage.

**33.**
(a) `x ← LayerNorm(x + MultiHeadAttention(x, x, x, mask))`; then `x ← LayerNorm(x + FFN(x))`; FFN(x) = Linear₂(GELU(Linear₁(x))) — sub-layer 1 mixes ACROSS tokens; sub-layer 2 transforms each token independently.
(b) d_k = d_model/h = 512/8 = **64**; heads run in parallel on 64-dim slices so total compute/params ≈ one full 512-dim attention — h-way capacity at single-head cost.
(c) Q,K,V ← xW_Q, xW_K, xW_V (512→512, split 8×64); per head scaled dot-product attention (softmax(QKᵀ/√64)V); CONCAT the 8 outputs (=512); final Linear W_O (512→512).
(d) Residual: identity/gradient highway (deep stacks stay trainable); LayerNorm: keeps per-token activation scale consistent → stable optimization.

**34.**
(a) Trace (stack | buffer | action | arcs after):
```text
1. [ROOT]          | [I, saw, her] | SHIFT            | —
2. [ROOT, I]       | [saw, her]    | SHIFT            | —
3. [ROOT, I, saw]  | [her]         | LEFT-ARC(nsubj)  | {saw→I}   (s0=saw head of s1=I, pop I)
4. [ROOT, saw]     | [her]         | SHIFT            | —
5. [ROOT, saw, her]| []            | RIGHT-ARC(obj)   | {saw→her} (s1=saw head of s0=her, pop her)
6. [ROOT, saw]     | []            | RIGHT-ARC(root)  | {ROOT→saw} (s1=ROOT head of s0=saw, pop saw)
7. [ROOT]          | []            | terminal ✓       | 3 arcs, all reachable from ROOT
```
(b) LEFT-ARC is blocked when s₁ = ROOT — no word may govern ROOT (no arc INTO ROOT).
(c) Subtree completeness: a word may be popped as a dependent only when ALL of its own dependents are already attached (bottom-up construction) — otherwise its subtree is stranded.
(d) The classifier's distribution is masked: invalid transitions (LEFT-ARC with |stack|<2 or s₁=ROOT; RIGHT-ARC with incomplete s₀ subtree; SHIFT on empty buffer) are excluded, and the highest-probability LEGAL action runs (with a deterministic fallback). Without masking the parser deadlocks/loops or throws IndexError — the GA1 precondition validity filter.
