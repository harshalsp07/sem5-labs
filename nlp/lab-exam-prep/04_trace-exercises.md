# Trace Exercises — "run the algorithm by hand"

These are the questions that fail people who memorized code but can't *execute* logic.
Do them on paper, in order. Full worked answers are in `05_answer-key.md`.

---

## T1. Edit distance table (Lab 1)

Fill the DP table for `s1 = horse`, `s2 = ros`. Rule: delete = 1, insert = 1, substitute = 1 (0 if same char).

```text
          ""   r   o   s
    ""    ?    ?   ?   ?
    h     ?    ?   ?   ?
    o     ?    ?   ?   ?
    r     ?    ?   ?   ?
    s     ?    ?   ?   ?
    e     ?    ?   ?   ?
```

(a) What is the final distance and where does it sit in the table?
(b) Trace ONE optimal edit path back through the table (name the operations).
(c) Repeat for `teh` → `the`. What distance do you get, and why is it 2 and not 1? (which operation is the lab's DP missing?)

---

## T2. Viterbi trace (HMM POS)

Tiny tagset {N=NN?→ actually just N, V}. Transition (row = previous), emission, start:

```text
              t→N     t→V           word/tag:   N     V
START          .8     .2           dogs       .9    .1
N              .1     .9           bark       .3    .7
V              .6     .4           trees      1.0   0.0
```

Sentence: `dogs bark trees`.

(a) Compute V[1][N], V[1][V].
(b) Compute V[2][N], V[2][V] and the backpointers (which previous tag wins for each?).
(c) Compute V[3][N], V[3][V] and backpointers.
(d) Which final tag wins, and what is the full path?
(e) At t=2, a "greedy per-word" tagger that ignores transitions would tag `bark` = ? Does Viterbi agree here? Replace B(trees|N) with 0.01 and B(trees|V) with 0.02 — recompute t=3 and say whether Viterbi's answer changes or stays same despite the emission flipping (motivation: path, not per-step, decisions).

---

## T3. CKY chart trace (Lab 3)

Grammar (CNF): `S→NP VP ; NP→Det N ; NP→NP PP ; VP→V NP ; VP→VP PP ; PP→P NP`
Lexicon: the/a→Det, dog/man/telescope→N, saw→V, with→P.

Sentence: `the dog saw a man with a telescope` (words 1..8).

(a) Fill ALL length-1 and length-2 cells.
(b) Fill (3,5) and (6,8) — which rules fire, from which split k?
(c) Fill (1,5) and (4,8) — what does (4,8) prove about where "with a telescope" can attach?
(d) Fill (3,8) — how many DIFFERENT derivations of VP land in this one cell?
(e) Fill (1,8): how many parse trees does the sentence have? What are the two bracketings (one phrase each, in words)?
(f) In the Viterbi-PCFG version, which quantity would decide which parse is returned?

---

## T4. Add-k + interpolation numbers (Lab 2)

Vocab V = 100. Counts: `C(the)=20, C(dog)=12, C(barks)=6, C(the dog)=10, C(the dog barks)=3, C(dog barks)=4`.

(a) Plain MLE: P(barks | the dog) with add-k, k = 0? What goes wrong with a word never seen after "the dog" (e.g. `miaows`, C = 0)?
(b) Add-k with k=1: P(barks | the dog) = ?
(c) Add-k with k=1: P(miaows | the dog) = ? (comment on the number's size)
(d) Interpolation with λ₃=0.6, λ₂=0.3, λ₁=0.1 using the counts above:
    P₃(barks|the dog), P₂(barks|dog), P₁(barks) unsmoothed, then the mixture.
(e) If λ₃ were 1.0, what would happen on `miaows`?

---

## T5. Perplexity mini (Lab 2)

(a) Model A: average log₂-likelihood per word = −2. Perplexity?
(b) Model B: average log₂-likelihood = −3. Perplexity?
(c) Model C gives a 4-word sentence probability 2⁻⁸. Its perplexity on that sentence?
(d) Model B is trained on a DIFFERENT test set than A — can you still rank A vs B? Why not?

---

## T6. Chu-Liu/Edmonds contraction (Lab 4)

ROOT with arcs (score first):

```text
ROOT→a : 5      ROOT→b : 4
a→b    : 9      b→a    : 8
```

(a) Greedy "best incoming arc per node": which two arcs get chosen? What goes wrong structurally?
(b) Contract and state CycleScore, and the two blended scores for ROOT's arcs (score′(ROOT→C) for entering at a and at b). Which enters?
(c) Expand: which cycle arc gets dropped, what are the final arcs, and the total score?
(d) Sanity-check by brute force: list ALL valid trees (ROOT's arc + one internal arc) and their scores. Confirm the algorithm's answer is the max.
(e) In ONE sentence: what goes wrong if you just greedily pick the best arc INTO every node and delete "problem" arcs at random afterwards?

---

## T7. Beam search mini (Lab 8)

Decoder vocab {x, y, 〈END〉}, beam width k = 2. Log values supplied:

```text
ln 0.6=−0.51   ln 0.4=−0.92   ln 0.3=−1.20   ln 0.2=−1.61   ln 0.1=−2.30
```

Step 1 from 〈START〉: x 0.6, y 0.3, 〈END〉 0.1.
Step 2 from x: x 0.4, y 0.4, 〈END〉 0.2.   From y: x 0.3, y 0.3, 〈END〉 0.7.

(a) Which two beams survive step 1, with scores?
(b) Expand: compute ALL six step-2 candidate scores (score + log p).
(c) Which 2 beams continue? Which go to "finished"?
(d) What would GREEDY (k=1) have done at step 1, and what does it end up exploring vs the beam?
(e) Without length normalization, why will a 1-token finished beam with a good normalized score still tend to lose/wins unfairly in a long run? State the fix used in the lab.

---

## T8. B³ trace (Lab 11)

System clusters: {m1, m2}, {m3, m4}. Gold clusters: {m1, m2, m3}, {m4}.

(a) Per-mention overlap |S(m) ∩ G(m)| for m1..m4.
(b) P_m and R_m for each mention.
(c) B³-P (micro over SYSTEM mentions), B³-R (micro over GOLD mentions), and F1.
(d) What would true "whole-cluster" accuracy be (a mention counts correct only if its system cluster EXACTLY equals its gold cluster)?
(e) One sentence: why does B³ prefer this over exact-match scoring?

---

## T9. EM / F1 trace (Lab 11)

Case 1: prediction "John Smith", gold "Smith".
(a) EM? (b) precision, recall, F1?

Case 2: prediction "the black cat", gold "Black cat".
(a) Without normalization: EM? P, R, F1?
(b) With SQuAD normalization: EM? F1?
(c) What does this demonstrate normalization is FOR?

---

## T10. MoE load-balancing numbers (Lab 12)

N = 4 experts.

Case A (balanced): f = P = (0.25, 0.25, 0.25, 0.25). Compute L_lb = N · Σ f_i·P_i.
Case B (drifting): f = (0.75, 0.1, 0.1, 0.05), P = (0.7, 0.15, 0.1, 0.05). Compute L_lb.
Case C (collapsed): f = (1, 0, 0, 0), P = (1, 0, 0, 0). Compute L_lb.
(d) What is the range of L_lb in theory and what do A / C correspond to?
(e) If 12 tokens arrive in a batch with capacity_factor = 1.25 and k = 1: what is each expert's capacity, and what happens to tokens that exceed it?

---

## T11. Concept mini-derivations (do these in your head)

(a) Stable softmax: compute softmax([2, 0]) and softmax([12, 10]) with and without subtracting the max (give 2 decimal places). What breaks numerically without it?
(b) Scaling: with d_k = 64, unit-variance q,k entries, explain why `q·k` typically has variance ≈ d_k and why the √d_k restores gradient flow. (No exact numbers — just the argument.)
(c) Attention mask: why must the −1e9 be added BEFORE softmax? What's the softmax output at a masked position, exactly (approximately)?
(d) Beam score: are scores ADDED in log space — is score(seq+tok) = score(seq) + log p equivalent to multiplying probabilities? Show it with 2 steps numerically.
(e) Why does the decoder's loss ignore padded positions (label −100)? What happens to the gradient at those positions?
(f) Segmentation DP (GA1): for text `abcab`, scan left→right and write the recurrence that `best[j]` satisfies using candidate words text[i:j]. What does the LM component of the score look like assuming interpolated trigram probabilities? Why can greedy longest-match be wrong?
