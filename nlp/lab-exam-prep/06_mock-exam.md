# MOCK EXAM — 90 minutes, 100 marks

Attempt closed-book. Grade with `05_answer-key.md` (bottom section). Marks are printed per question.

---

## Section A — one-line answers (Q1–Q20, 1 mark each, 20 total)

Answer in at most two lines each. Precision beats length.

1. State the noisy-channel spelling-correction objective and say what each factor scores.
2. Write the perplexity of a language model over N words, in both forms.
3. What exactly breaks if a word-level LM is NOT smoothed, and why?
4. Why are sequence probabilities computed in log space?
5. Sketch the edit-distance DP: the two base cases, the three-term recurrence, and where the answer lives.
6. Why does CKY need the grammar in Chomsky Normal Form?
7. For "saw the man with a telescope": how many parses do the standard rules give, and which mechanism finally picks one?
8. In MST dependency parsing, what does simple greedy per-node arc selection get wrong, and what is the fix called?
9. Write the structured-perceptron update rule.
10. Why is cosine similarity between two different one-hot vectors always 0, and what does that imply for meaning?
11. CBOW vs Skip-gram: state the `(input → output)` pair construction of each and the gradient consequence.
12. BLEU vs ROUGE: which is precision-oriented, which recall-oriented, and what does ROUGE-L add?
13. Why does a vanilla RNN suffer vanishing gradients, and which design fixes it?
14. Sentiment (one label) → POS tagging (a label per token): which architecture switches are required?
15. In seq2seq training: how are decoder inputs and targets laid out relative to each other, and what is this scheme called?
16. In transformer attention, where exactly does the padding mask −1e9 go, and why there?
17. Why is the attention dot product divided by √d_k?
18. Write the MoE load-balancing loss and give its value when perfectly balanced and when collapsed. Also state the expert-capacity formula.
19. Why do Transformers need positional encodings at all?
20. EM vs F1 in QA evaluation: define both in one line each.

---

## Section B — find the planted errors (Q21–Q25, 5 marks each, 25 total)

Each snippet contains a fixed number of conceptual bugs. Underline them and state the corrected logic in one line each. (No syntax complaints — logic only.)

**Q21. Edit distance — find FOUR bugs.**
```text
D[i][0] ← 0                                   # row base case
D[0][j] ← j
for i in 1..m:
    for j in 1..n:
        cost ← (s1[i−1] == s2[j−1]) ? 1 : 0
        D[i][j] ← max( D[i−1][j] + 1,
                       D[i][j−1] + 1,
                       D[i−1][j−1] + cost )
return D[0][0]
```

**Q22. Viterbi — find FOUR bugs.**
```text
V[1][t] ← log A(START → t)
for i in 2..N:
    for t in tags:
        V[i][t] ← Σ over s of ( V[i−1][s] + log A(s→t) ) + log B(wᵢ | t)
best_score ← max over t of V[N][t]
return best_score
```

**Q23. CKY — find THREE bugs.** (the grammar "as supplied" contains unit rules and some 3-child rules)
```text
for length in 2..n:
    for i in 0..n−length:
        j ← i + length − 1
        for k in i..j−1:
            for B in chart[i][k]:
                for C in chart[k][j]:
                    for rule A → B C in grammar:
                        chart[i][j].add(A)
accepts ← (any non-terminal present in chart[0][n−1])
```

**Q24. Beam search — find THREE bugs.**
```text
beams ← [ ( [START], score = 0 ) ]
for each decoding step:
    pool ← [ ]
    for (seq, s) in beams:
        probs ← P(next token | seq) from the decoder
        for t in the top-k tokens of probs:
            pool.add( seq + [t], s + p_t )
    beams ← top-k of pool by score
finished ← every beam ending in 〈END〉, then DELETE it from beams
return the best-scoring finished beam by raw score
```

**Q25. Attention — find THREE bugs.**
```text
scores ← Q @ Kᵀ
scores ← scores + pad_mask        # mask: 0 at real positions, −1e9 at pads
A ← softmax(scores, axis = 0)
out ← A @ Q
```

---

## Section C — short conceptual (Q26–Q30, 4 marks each, 20 total)

**Q26. Add-k smoothing, three parts:**
(i) write P(w|h) with add-k, labelling every symbol (k, C(h,w), C(h), V); (ii) what happens as k grows very large? (iii) why is k tuned on a *held-out* set rather than on training data?

**Q27. MST, one contraction round:** arcs are `ROOT→a (5), ROOT→b (4), a→b (9), b→a (8)`.
(i) which arcs does greedy best-in-arc pick, and why is that NOT a tree? (ii) contract: compute CycleScore, then both blended scores for ROOT entering at a and at b; (iii) expand — final arcs and total score; (iv) explain in one sentence WHY the blended score must both "+CycleScore" and "−(current in-cycle arc)".

**Q28. CBOW averaging:** the CBOW hidden state is the average of the context-word embeddings. Name TWO distinct situations where averaging hurts, and say how Skip-gram addresses each.

**Q29. Vanishing gradients:** explain the numeric reason a SimpleRNN forgets long contexts; explain exactly which equation of the LSTM repairs it; quote the experimental evidence your lab collected.

**Q30. Three quick rationales:** (a) why fine-tune a pretrained `opus-mt` model instead of training an MT model from scratch on a 10k-pair corpus? (b) what does label = −100 do in seq2seq fine-tuning, mechanically? (c) name one conceptual weakness of BLEU, and give the ROUGE–BLEU orientation difference in one line.

---

## Section D — long questions (Q31–Q34, 10 + 8 + 9 + 8 = 35 marks)

**Q31. LM selection report (10).** Two trigram LMs were evaluated on the SAME held-out test corpus: model A (add-k, k=1) average log₂-likelihood per word = −5.5; model B (linearly interpolated trigram+bigram+unigram) = −3.0.
(a) Compute both perplexities; (b) state the winner and why; (c) describe precisely how you would have tuned k and the λ weights in the lab (which data, which criterion); (d) under what condition could B's advantage fail to transfer (one-line); (e) why was everything computed in log space; and what is the ONE property that makes comparing A and B legitimate here?

**Q32. Viterbi numeric (8).**
```text
            t→N     t→V               word/tag:   N     V
START        .5     .5                dog        .9    .1
N            .7     .3                bite       .4    .6
V            .3     .7
```
Sentence: `dog bite`. (a) V[1][N], V[1][V]; (b) V[2][N], V[2][V] each with its backpointer; (c) final argmax and the FULL output tag path; (d) what is stored in the backpointers and what breaks if you don't store them?
(Bonus, part of the 8 marks: if B(bite|V) were 0.9 and B(bite|N) were 0.1 instead, would the winning final tag flip? Justify with the new V[2] values.)

**Q33. Transformer encoder block (9).**
(a) Write the exact order of operations of one encoder block (both sub-layers, including residual & norm placement). (b) State the per-head dimension formula for d_model = 512, h = 8, and why that choice keeps compute constant; (c) give the full multi-head pipeline from x to output (projections, attention, concat, output matrix); (d) in ONE sentence each: what do residuals give and what does LayerNorm give?

**Q34. Arc-standard transition trace (8).** Words: `I saw her`. Gold arcs (head → dependent): `ROOT→saw (root), saw→I (nsubj), saw→her (obj)`.
Initial configuration: stack = [ROOT], buffer = [I, saw, her], arcs = ∅. Using the COURSE convention (LEFT-ARC(l): top-of-stack s₀ becomes head of s₁, pop s₁; RIGHT-ARC(l): s₁ becomes head of top-of-stack s₀, pop s₀):
(a) fill the configuration table (stack / buffer / action / arcs after) for the entire parse; (b) name the PRECONDITION that BLOCKS using LEFT-ARC when s₁ = ROOT; (c) name the general correctness precondition for popping a word as a dependent (related to its own dependents); (d) at inference the head-assignment classifier returns probabilities — state how invalid transitions are handled and what failure the masking prevents.
