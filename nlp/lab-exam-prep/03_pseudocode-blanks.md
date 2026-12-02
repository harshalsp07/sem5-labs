# Pseudocode Fill-in-the-Blanks — the famous algorithms of this course

Rules: cover the word bank, fill each `___(n)___` from logic alone. Then open `05_answer-key.md`.
Blank style tests *logic*, not syntax: min/max, log/exp, where the softmax goes, which matrix gets which gradient, what gets subtracted, what gets shifted.

---

## A1. Levenshtein edit distance (Lab 1)

**Bank:** `{ i, j, 0, min, m, n, max, +2, bottom-left }`

```text
function EDIT_DISTANCE(s1, s2):
    m ← len(s1);  n ← len(s2)
    D ← zero matrix of size (m+1) × (n+1)

    for i from 0 to m:  D[i][0] ← ___(1)___      # prefix of s1 → empty string
    for j from 0 to n:  D[0][j] ← ___(2)___      # empty string → prefix of s2

    for i from 1 to m:
        for j from 1 to n:
            if s1[i−1] == s2[j−1]:  sub_cost ← ___(3)___
            else:                   sub_cost ← 1
            D[i][j] ← ___(4)___ of:
                        D[i−1][j]   + 1        # delete 1 char from s1
                        D[i][j−1]   + 1        # insert 1 char
                        D[i−1][j−1] + sub_cost # substitute
    return D[___(5)___][___(6)___]               # the cell that holds the answer
```

---

## A2. Noisy-channel spelling correction (Lab 1)

**Bank:** `{ argmax, max, min, sum, 2, 1, P_LM(c), P(w|c), P(c|w), 0.95^(d²) }`

```text
function CORRECT(word):
    candidates ← every vocab word within edit distance ≤ ___(1)___ of the typo
    if candidates is empty: return word
    best ← ___(2)___ over c in candidates of:
                 ___(3)___ × P(w | c)
    where the error model is P(w|c) = ___(4)___  (d = edit distance)
    return best
```

**Logic check:** which term is the *language model* and which is the *error model*? What happens to a candidate not in the corpus when you DON'T smooth?

---

## A3. n-gram MLE with add-k smoothing (Lab 2)

**Bank:** `{ k, 1, V, 2V, C(h,w), C(w), count }  (V = vocabulary size, k > 0)`

```text
function ADDK_PROB(w, h):
    numerator   ← C(h, w) + ___(1)___
    denominator ← C(h)   + ___(2)___ × ___(3)___
    return numerator / denominator
```

**Logic check:** k=0 gives which estimator? As k → ∞ the distribution tends to what shape?

---

## A4. Trigram LM score with interpolation + perplexity (Lab 2)

**Bank:** `{ λ₁, λ₂, λ₃, PRODUCT, SUM, log, exp, max, −L, L/N, 2 }` where L = average log₂-likelihood.

```text
function LM_LOGSCORE(tokens):
    tokens ← 〈s〉〈s〉 + tokens + 〈/s〉          # ___(1)___ start token(s) for a trigram model
    total ← 0
    for each real word position i:
        p ← ___(2)___ · P₃(wᵢ | wᵢ₋₂ wᵢ₋₁)     # most specific component (highest λ)
          + ___(3)___ · P₂(wᵢ | wᵢ₋₁)
          + λ₁   · P₁(wᵢ)                       # the fallback component
        total ← total + ___(4)___(p)            # combine into the total (avoid underflow)
    N ← number of predicted words
    L ← total / N                                # average log₂-likelihood
    PP ← ___(5)___ ^ ( ___(6)___ )               # perplexity from L
```

**Logic check:** what do the three λ sum to? Why does PP = 2^−L and not 2^(+L)?

---

## A5. Viterbi for POS tagging (GA1 / Lab 3-variant)

**Bank:** `{ B(wi|t), A(s→t), A(t→s), min, max, sum, argmax, V[N][t], back[i−1][s], the first tag }`

```text
function VITERBI(words, tags):
    # A[s][t] = P(tag t | previous tag s), B[t][w] = P(word w | tag t)   — all in log space
    for t in tags:                                            # initialization
        V[1][t] ← log A(START → t) + log ___(1)___
        back[1][t] ← START

    for i from 2 to N:                                        # recurrence
        for t in tags:
            V[i][t] ← ___(2)___ over s in tags of ( V[i−1][s] + log ___(3)___ )
                      + log B(wᵢ | t)
            back[i][t] ← ___(4)___ over s in tags of ( V[i−1][s] + log A(s→t) )

    last ← ___(5)___ over t of ( ___(6)___ )                  # best final state
    path ← backtrack using back[] from last                   # BACKPOINTERS, not argmax!
    return path
```

**Logic check:** Viterbi classifier= max over the *previous* tag (not the current). If you replaced max by sum you'd get which other DP algorithm — and would its answer still be a single best tag sequence?

---

## A6. CKY / Viterbi parse chart (Lab 3)

**Bank:** `{ i, k, j, i+1, k+1, i−1, argmax, max, n, span }`

```text
function CKY(words, grammar_in_CNF):
    n ← len(words)
    for i in 0..n−1:                                   # length-1 spans: lexicon lookup
        add every preterminal A with rule A → words[i] to chart[i][i]

    for length from 2 to n:
        for i from 0 to n−length:
            j ← i + length − 1
            for ___(1)___ from i to j−1:               # every legal split point
                for B in chart[i][k]:
                    for C in chart[___(2)___][___(3)___]:
                        for each rule A → B C:
                            add A (with backpointer (k, B, C)) to chart[i][j]
                            # PCFG/Viterbi version: instead keep the derivation with
                            # the ___(4)___ probability, when adding duplicates of A
    parse succeeds iff S ∈ chart[0][___(5)___]
```

**Logic check:** the C-part must live in which pair of cells, and why must its LEFT edge equal k+1?

---

## A7. Chu-Liu/Edmonds, one contraction round (Lab 4)

**Bank:** `{ highest, lowest, argmin, a cycle, a cycle ✓, the best arc INTO v inside C, the best arc OUT of v, all arcs, contract, expand }`

```text
function EDmonds_ROUND(root, nodes, arcs):
    for each node v ≠ ROOT:  keep only the ___(1)___ -scoring arc INTO v
    if the kept arcs connect everything to ROOT without ___(2)___:  done — produce the tree
    else:
        walk parent pointers to find a cycle C (otherwise the loop___) and contract C into a supernode
        for every external arc u → v (v inside C):
            blend:  score′(u → C) ← score(u→v) + CycleScore − score( ___(3)___ )
        recurse on the contracted graph,
        then ___(4)___ the cycle and rewire the blended arc so the cycle becomes a tree
```

**Logic check:** why "− score(chosen arc into v)"? What does CycleScore stand for (sum of the arcs INSIDE the cycle between C's members)? What greedy choice CAUSED the cycle?

---

## A8. Structured perceptron (Lab 4)

**Bank:** `{ ŷ (pred), gold, min, max, loss, feature }`

```text
ŷ     ← the best dependency tree under the current weights   # inference: Chu-Liu/Edmonds
update only if ŷ ≠ gold:
    w ← w + φ( ___(1)___ ) − φ( ___(2)___ )
```

**Logic check:** which tree's features get POSITIVE weight, which get SUBTRACTED? What would repeated training do in the separable case?

---

## A9. CBOW training step (Lab 5)

**Bank:** `{ average, sum, max, softmax, sigmoid, ŷ, y_onehot, target, context, W1, W2, e = ŷ − y, outer, inner, h.T @ e, count }`

```text
function CBOW_STEP(context_words, target):
    # W1: V×D input embedding matrix,  W2: D×V output matrix

    h ← ___(1)___ of the W1 rows of the context words          # aggregation of context
    u ← h · W2                                                 # output logits over vocab
    ŷ ← ___(2)___(u)                                           # → probability distribution
    L  ← −log ŷ[ ___(3)___ ]                                   # cross-entropy loss

    e ← ___(4)___                                              # softmax+CE shortcut
    dW2 ← ___(5)___                                            # h × e, NOT inner product
    grad_h ← W2 · eᵀ,  then spread into dW1[context rows] ÷ ___(6)___ of context words
    SGD: params ← params − lr·grads
```

**Logic check:** why subtract the max before exp? Which matrix row(s) get the shared gradient, and why divide by the number of context words?

---

## A10. Scaled dot-product attention (Lab 10)

**Bank:** `{ √d_k, √d_model, d_k, +1e9, −1e9, softmax, sigmoid, Q, K, V, Q·V, axis=−1, axis=0 }`

```text
function ATTENTION(Q, K, V, pad_mask):
    scores ← (Q @ Kᵀ) / ___(1)___                    # WHY divide? (dot products grow with dim)
    scores ← scores + mask,  where mask = ___(2)___ at PAD positions, else 0
    A      ← ___(3)___(scores, axis=___(4)___)
    out    ← A @ ___(5)___
    return out
```

**Logic check:** the −1e9 goes in BEFORE the softmax — what goes wrong if you mask AFTER? Which input gets multiplied by the attention weights?

---

## A11. Multi-head attention (Lab 10)

**Bank:** `{ W_o, W_v, W_q, concat, mean, max, split, heads, d_model, h }`

```text
function MULTI_HEAD(x):
    for each head i in 1..h:
        Q_i ← x @ W_qᵢ ;  K_i ← x @ W_kᵢ ;  V_i ← x @ ___(1)___
        head_i ← ATTENTION(Q_i, K_i, V_i)
    joined ← ___(2)___(head₁ … head_h)
    return joined @ ___(3)___
```

**Logic check:** to keep total compute equal, each head's dimension = ?

---

## A12. Beam search decoding (Lab 8)

**Bank:** `{ log(p_t), p_t, exp(log p_t), k, 1, average, length, len^α, sum, max, argmax, min }`

```text
function BEAM_SEARCH(model, k):
    beams ← [ ( 〈START〉 , score = 0 ) ]
    finished ← [ ]
    while not all finished:
        pool ← [ ]
        for (seq, s) in beams:
            probs ← P(next token | seq) from the decoder
            for t among the top-k tokens of probs:
                pool.add( seq + [t], s + ___(1)___ )   # combine in LOG space: ADD, not multiply
        beams ← the top-___(2)___ of pool by score
        move any beam ending in 〈END〉 into finished (with its length normalization)
    normalize each finished beam: score ÷ ___(3)___     # fixes the short-sentence bias
    return the best normalized one
```

**Logic check:** why is "score + p_t" wrong and "score + log p_t" right? Why does an un-normalized sum always prefer 2-word outputs?

---

## A13. LSTM cell (Lab 7)

**Bank:** `{ σ (sigmoid), tanh, softmax, i_t, o_t, c_t, h_{t−1}, c̃_t, f_t, c_{t−1}, +, −, ∗ }`

```text
f_t ← σ( W_f [h_{t−1}, x_t] + b_f )        # what to ___(1)___ from memory
i_t ← σ( W_i [h_{t−1}, x_t] + b_i )        # what NEW info to admit
c̃_t ← ___(2)___( W_c [h_{t−1}, x_t] )      # candidate content (range −1..1)
c_t ← f_t ∗ ___(3)___ + i_t ∗ c̃_t          # THE additive "highway" update
o_t ← σ( W_o [h_{t−1}, x_t] + b_o )
h_t ← o_t ∗ ___(4)___(c_t)                 # exposed state
```

**Logic check:** why sigmoid for gates but tanh for the candidate? Which equation makes long-term memory possible (vs plain RNN)?

---

## A14. B³ coreference evaluation (Lab 11)

**Bank:** `{ |S(m)|, |G(m)|, |S ∩ G|, mean, recall, precision, system, gold, max, min }`

```text
for each ___(1)___ mention m:
    S ← my (system) cluster containing m
    G ← the gold cluster that contains m
    P_m ← ___(2)___ / |S(m)|              # fraction of MY cluster that is RIGHT
    R_m ← |S ∩ G| / ___(3)___             # fraction of the GOLD cluster that I FOUND
B³-P ← ___(4)___ over all system mentions (micro-average), B³-R likewise over gold mentions
F1 ← 2·P·R / (P+R)
```

**Logic check:** which side is summed over system mentions and which over gold mentions — and why can they differ when cluster counts differ?

---

## A15. BERT extractive QA span rule + SQuAD-2 no-answer (Lab 11)

**Bank:** `{ end_logit, start_logit, cls_score, best_span_score, max, min, argmax, no answer, <, >, i+j, j−i+1 }`

```text
consider every context span (i, j) with i ≤ j and length ≤ max_len:
    span_score(i, j) ← start_logit[i] + ___(1)___[j]
    best_span      ← the (i, j) with the ___(2)___ span_score
    best_span_score ← that score
cls_score ← start_logit[CLS] + end_logit[CLS]        # trained to mean "no answer"
if cls_score ___(3)___ best_span_score:  predict ___(4)___
else:                                   answer = context[i..j]
```

---

## A16. EM and token-F1 for QA (Lab 11)

**Bank:** `{ lowercase, uppercase, remove articles, gold_norm, pred_norm, len(pred), len(gold), len(common), 2PR/(P+R), (P+R)/2 }`

```text
normalize both strings: ___(1)___, remove articles (a/an/the), remove punctuation/extra whitespace
exact_match ←  ( pred_norm == ___(2)___ )   as 0/1

common ← multiset intersection of pred tokens with gold tokens
precision ← |common| / ___(3)___
recall    ← |common| / ___(4)___
f1        ← ___(5)___                        # harmonic mean
macro-average both metrics over the dataset
```

**Logic check:** prediction "John", gold "John Smith" → EM? F1? Why is F1 ≥ EM's penalty, never more lenient than 1?

---

## A17. MoE layer: top-k routing + load balancing (Lab 12)

**Bank:** `{ softmax, sigmoid, argmax, tanh, E_i(x), G_i(x), x, k, N, k·N, f_i·P_i, tokens }`

```text
G ← ___(1)___(x · W_gate)                 # all-expert probabilities, Σ G_i = 1
during TRAINING add noise to the logits   # why? exploration / avoid router collapse
keep only the top-___(2)___ experts per token, renormalize their G values

y ← Σ over the KEPT experts i of ( ___(3)___ · E_i(x) )

# --- load-balancing auxiliary loss (batch level) ---
f_i ← fraction of tokens actually routed to expert i
P_i ← mean router probability mass given to expert i
L_lb ← ___(4)___ · Σ_i ( f_i · P_i )        # equals 1 when balanced, N when collapsed
total_loss ← task_loss + α · L_lb
```

**Logic check:** what exactly is "collapsed" routing and which term in the formula skyrockets? Where does **expert capacity** `capacity_factor · tokens · k / N` come in, and what happens to a token beyond capacity?

---

## A18. Encoder block (Lab 10)  — order of the two sub-layers

**Bank:** `{ MHA(x,x,x,mask), self-attention, FFN(x), add-and-norm-first, dropout, linear }`

```text
x ← LayerNorm( x + ___(1)___ )      # sub-layer 1 (tokens talk to each other)
x ← LayerNorm( x + ___(2)___ )      # sub-layer 2 (per-token MLP: Linear → GELU → Linear)
```

---

## A19. Sinusoidal positional encoding (Lab 10)

**Bank:** `{ d_model, h, d_k, 2i, 2i+1, sin, cos, exp, permutation, order, translation }`

```text
PE(pos, ___(1)___)   ← sin( pos / 10000^(2·i / d_model) )
PE(pos, 2i+1)        ← ___(2)___( pos / 10000^(2·i / d_model) )
PE is ADDED to the token embedding, because attention alone is
___(3)___-equivariant — it has no built-in sense of word ___(4)___.
```

---

## A20. Seq2seq teacher-forcing batch (Lab 8)

**Bank:** `{ one, shifted, right, left, START, END, −100, −1, 0, 1e9 }`

```text
For each pair (source, target):
    decoder_input  ← ___(1)___ + target[ : −1]          # ___(2)___ versions of the target
    decoder_target ← target + END                       # what we DEMAND at each position
    loss: cross-entropy with padded label positions set to ___(3)___ so they are ignored
```

**Logic check:** why feed the GOLD previous character during training but your OWN output at inference (what is that mismatch called)?
