# NLP Lab Exam Prep — Study Material

Built from **all 12 labs (lab-1 … lab12) + both group assignments** in this course.
The exam is **conceptual and logical** — not syntax completion. The material below is organized for that style: *why* things work, algorithm logic in pseudocode with blanks, numeric traces, and formulas.

---

## What's in this folder

| # | File | What it is | How to use |
|---|------|------------|------------|
| 1 | `01_formula-cheatsheet.md` | Every formula from the course on one sheet (smoothing, perplexity, Viterbi, attention, BLEU, load-balancing…) | Read last 10 min before exam / keep beside you while solving |
| 2 | `02_concept-QA.md` | ~90 conceptual Q&A organised lab-by-lab, with short "answer" bullets and ▸ **Trap** warnings | Study mode: read Q, guess, then read A |
| 3 | `03_pseudocode-blanks.md` | The famous algorithms written as pseudocode with `____` blanks + word banks | Practice mode: fill every blank WITHOUT looking |
| 4 | `04_trace-exercises.md` | "Do it on paper" exercises: edit-distance table, Viterbi trace, CKY chart, Chu-Liu contraction, beam search, B³, EM/F1, load-balancing numbers | After (3): proves you can *execute* the logic, not just memorize |
| 5 | `05_answer-key.md` | Full answer key for files 3, 4 (and mock exam) | Check only AFTER attempting |
| 6 | `06_mock-exam.md` | A timed 90-minute mock exam in exam format (Sections A–D) | 1–2 days before the exam, then grade yourself |
| 7 | `07_code-fill-in-the-blanks.md` | The labs' **real code** (NumPy/Keras/PyTorch) with blanks + word banks — the "write the function" exam format, answer key included | Practice mode: same rules as (3), but syntax-level |
| 8 | `08_rapid-fire-revision.md` | Last-24h drills: 85 rapid-fire Q&As, predict-the-output, spot-the-bug, one-number drills, formula flashcards, last-hour checklist | Exam eve + morning of exam |
| 9 | `09_lab-study-notes.md` | The **understanding** file: plain-language explanation of every lab + the 7 cross-cutting concepts (smoothing, log space, DP, masks, training≠inference, metrics, pretraining), each with "how the exam asks it" phrasings | First reading pass — read a section, then answer that lab's questions in (2) |
| 10 | [10_question-bank.md](10_question-bank.md) | **110 question → solution pairs**, covering Labs 1–13, both group assignments, and lecture topics: pseudocode blanks, error-and-fix, logic, calculations, shapes, MCQ/T-F, ICL, and instruction tuning | Attempt first, then expand the solution; includes a coverage guide and a 90-minute practice selection |

**Latest coverage:** file (10) includes **Lab 13** and all four GA-2 tasks; older files primarily cover Labs 1–12.

Suggested plan: **(9) study notes → (2) concept QA → (3) blanks → (5) check → (7) code blanks → (4) traces → (6) mock → (8) rapid-fire the last day → (1) cheatsheet morning of exam.**

---

## The 20 things your labs keep returning to (highest-yield ideas)

1. **Smoothing**: MLE gives probability 0 to anything unseen → smoothing (add-1, add-k, interpolation, backoff) redistributes probability mass.
2. **Log probabilities**: products of small numbers underflow → work in log-space (mark × becomes +).
3. **Perplexity** = 2^(− average log-likelihood) = "effective branching factor"; lower is better; only comparable on the SAME test set.
4. **Noisy channel**: `argmax_c P(c)·P(w|c)` — language model scores real words, error model scores typo plausibility.
5. **Edit distance**: classic DP — answer at bottom-right cell; base cases = deleting/inserting everything.
6. **Viterbi**: DP over tag positions, max over previous tags, backpointers for the path; greedy fails, exhaustive is exponential.
7. **CKY needs CNF** because it splits every span in two (binary rules only, no unit productions).
8. **Chu-Liu/Edmonds**: greedy "best incoming arc" breaks on cycles → contract the cycle, adjust arc scores, recurse.
9. **Sparse vs dense**: one-hot vectors are orthogonal (similarity always 0) → learn dense embeddings where geometry (cosine) carries meaning.
10. **CBOW vs Skip-gram**: average the context → predict target, vs target → predict each context word.
11. **Stable softmax**: subtract the max before exp — same result, no overflow.
12. **Backprop of CBOW**: error `e = ŷ − y`; gradient to output matrix = outer(h, e); then push it back to the context rows of the input embedding.
13. **Vanishing gradient**: plain RNN repeatedly multiplies by Jacobians → memory of only recent tokens; LSTM's cell state is an additive "highway".
14. **Teacher forcing**: feed the GOLD previous token during training (shifted targets), but the model's own output during inference (exposure bias).
15. **Attention scaling by √d_k**: big dot products → saturated softmax → vanishing gradients; √d_k keeps variance ~1.
16. **Padding masks**: invalid positions get −1e9 BEFORE softmax (so exp ≈ 0); padded labels get −100 (ignored by cross-entropy).
17. **Beam search**: keep k partial hypotheses, score in log-space, length-normalize (`score / len^α`) to stop bias toward short outputs; greedy is just k=1.
18. **BERT QA**: start/end logits over the context span; `[CLS]` score is the "unanswerable" signal in SQuAD 2.0.
19. **EM vs F1**: EM = exact string match after normalization; F1 = token-overlap (lenient).
20. **MoE**: `y = Σ G_i(x)·E_i(x)`; top-k routing forces specialization; **load-balancing loss = N·Σ f_i·P_i** (1 when balanced, N when collapsed) prevents router collapse; expert **capacity** → dropped tokens when exceeded.

---

## Exam-trap patterns (meta-list — learn these as reflexes)

- **min vs max**: edit distance & costs → *min*; Viterbi/probabilities & attention/beam → *max* (log-space: add logs).
- **product vs sum**: probability of a sequence = *product* (sum of logs); perplexity = *power* of the inverse.
- **softmax direction**: over the *vocabulary* / over the *next axes*, never over batch.
- **√d_k** appears ONLY in the dot product QKᵀ — not on V.
- **−1e9 before softmax, −100 in labels** — two different "ignore this" tricks; don't mix them.
- **shift by one** in seq2seq: decoder input = target *shifted right* (start token), never include the target's own next token.
- **two start tokens** `<s> <s>` for trigrams; ONE for bigrams; none for unigrams.
- **argmax over transitions/tags/previous states**, not over words, in HMM-Viterbi.
- Whenever a question says "**held-out / dev set**" → answer is *tuning hyperparameters (k, λ, thresholds), not training*.
- Whenever a question is about beam/sequence output **length** → answer is *length normalization / brevity bias*.
