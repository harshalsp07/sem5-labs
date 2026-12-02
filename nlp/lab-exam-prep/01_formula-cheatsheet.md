# Formula & Algorithm Cheatsheet (every score you might need)

## 1. Probabilities & basics
- **Conditional probability**: `P(B|A) = P(A,B) / P(A)`
- **Chain rule**: `P(w1..wN) = Π P(wi | w<i)`
- **Bayes rule (Noisy Channel)**: `P(correct|observed) ∝ P(observed | correct) · P(correct)`
- **Cosine similarity**: `cos(a,b) = (a·b) / (||a||·||b||)` ∈ [−1, 1] (orthogonal → 0)

## 2. Smoothing & n-gram LMs
- **MLE unigram**: `P(w) = C(w)/N`
- **MLE trigram**: `P(w3|w1,w2) = C(w1 w2 w3) / C(w1 w2)`
- **Add-1 (Laplace)**: `P(w|h) = (C(h,w) + 1) / (C(h) + V)`
- **Add-k**: `P(w|h) = (C(h,w) + k) / (C(h) + k·V)`  (V = vocab size)
- **Linear (Jelinek–Mercer) interpolation**:
  `P(w|h2 h1) = λ₃·P₃(w|h2 h1) + λ₂·P₂(w|h2) + λ₁·P₁(w)` with `λ₁+λ₂+λ₃ = 1`
- **Backoff (intuition)**: use the most specific available context (trigram → bigram → unigram).
- **Sequence padding for trigrams**: `<s> <s> w1 … wN </s>` — TWO start tokens, ONE end token.

## 3. Perplexity
```
Perplexity = P(w1..wN)^(−1/N)
           = 2^( −(1/N) Σ log₂ P(wi | context) )
```
- Lower = better. It is the *weighted average branching factor*.
- Only comparable across models on the **same test set + tokenization**.

## 4. Spelling correction (Lab 1 / GA1)
- **Noisy channel**: `argmax_c P(c) · P(w|c)`
- **Error model used in lab**: `P(w|c) = 0.95^(d²)` where d = edit distance (1 error → 0.95, 2 errors → 0.9025…)
- **Levenshtein recurrence** (cost 1 for sub, 1 for ins, 1 for del):
```
D[i][0] = i ;  D[0][j] = j
D[i][j] = min( D[i−1][j] + 1,          # delete from s1
               D[i][j−1] + 1,          # insert
               D[i−1][j−1] + cost )    # substitute (cost 0 if chars match)
```
- **Norvig candidate generation (edit 1)**: deletes · transposes · replaces · inserts.
- **SymSpell idea**: precompute every **1-delete** of every dictionary word; lookup = 1 delete of query (fast, ~20–30×).
- **Real-word error check**: if `P_bigram(context, candidate) / P_bigram(context, as-is)` > threshold → replace.

## 5. HMM POS tagging & Viterbi (GA1)
- **Model**: `P(tags, words) = Π P(tag_i | tag_{i−1}) · P(word_i | tag_i)`  (transition × emission)
- **Viterbi (max, log-space)**:
```
V[1][t] = log A(START→t) + log B(t|w1)
V[i][t] = max_s ( V[i−1][s] + log A(s→t) ) + log B(t|wi)
backpointer[i][t] = argmax_s (…)
best path = backtrack from argmax_t V[N][t]
```
- **Unknown-word trick (lab)**: suffix emission backoff (use last n characters to guess a tag); baseline = most frequent tag.

## 6. Parsing (Lab 3)
- **CNF rules**: only `A → B C` (two non-terminals) or `A → word`. Unit rules & ≥3-symbol rules must be binarized (e.g. `VP → V NP PP` → `VP → V X`, `X → NP PP`).
- **CKY chart fill** (O(n³·|G|)):
```
chart[i][i+1] = preterminals for w_i
for span in 2..n:
  for i: j = i+span
    for k in i+1..j−1:
      for B in chart[i][k], C in chart[k][j]:
        if rule A → B C exists: add (A, k, B, C) to chart[i][j]
accept if S ∈ chart[0][n]
```
- **PCFG parse probability** = product of all **rule probabilities** used.
- **Viterbi parser** = same chart but keep the **highest-probability** derivation per cell.
- **PP-attachment ambiguity** (saw the man with a telescope): attach PP to **VP** (low) vs to **NP** (high) — decided by rule probabilities.

## 7. Dependency / MST (Lab 4)
- **Valid tree**: exactly one incoming arc per non-root word, no incoming arc to ROOT, no cycles, all reachable from ROOT. |arcs| = #words (n−1 from real root, 1 from ROOT).
- **Greedy best-in-arc fails** when it forms a cycle.
- **Chu-Liu/Edmonds contraction score**:
  `score′(u → cycle node v) = score(u→v) + CycleScore − score(chosen arc INTO v inside the cycle)`
  then recurse on the contracted graph and **expand**.
- **Structured perceptron**:
```
score(a,h,d) = w · φ(a,h,d)
ŷ = argmax over trees of Σ scores        # inference = Chu-Liu after training
if ŷ ≠ gold:  w ← w + φ(gold) − φ(ŷ)
```
- **Arc-standard transitions**: SHIFT / LEFT-ARC(l) / RIGHT-ARC(l); classifier on features {s0, s1, b0, b1 (+POS, word, direction, distance)}; illegal transitions masked.
- **Evaluation**: UAS (% correct heads), LAS (head + label both correct).

## 8. Word embeddings (Lab 5)
- CBOW: `W1 ∈ R^(V×D)` in, `W2 ∈ R^(D×V)` out.
```
h = (1/C) Σ W1[context word]        # average of context embeddings
u = h · W2 ;  ŷ = softmax(u)
L = −log ŷ[target]                   # cross-entropy for one target
e = ŷ − y                            # softmax + CE gradient shortcut
∂L/∂W2 = hᵀ e  (outer product)
∂L/∂h  = W2 eᵀ,  then ∂L/∂W1[context rows] (additive/split)
```
- Skip-gram: one `(target → context)` pair per context word, no averaging; gradient only to the target's row.
- Stable softmax: `softmax(z) = exp(z − max(z)) / Σ exp(z − max(z))` — mathematically identical, no overflow.

## 9. RNN / LSTM (Labs 6–7)
```
h_t = tanh(Wx x_t + Wh h_{t−1} + b)                      # simple RNN

f_t = σ(Wf [h_{t−1}, x_t] + bf)
i_t = σ(Wi [h_{t−1}, x_t] + bi)
c̃_t = tanh(Wc [h_{t−1}, x_t] + bc)
c_t = f_t ∗ c_{t−1} + i_t ∗ c̃_t                          # additive "highway"
o_t = σ(Wo [h_{t−1}, x_t] + bo)
h_t = o_t ∗ tanh(c_t)
```
- Vanishing gradient in plain RNN: repeated Jacobian multiplication → memory ≈ last few tokens.
- Many-to-many tagging: `Embedding(mask_zero) → LSTM(return_sequences=True) → TimeDistributed(Dense(softmax))`; mask padding when computing accuracy.

## 10. Seq2seq NMT (Lab 8 / GA2 Q1)
- Decoder target shifted: input `\t <chars>`, target `<chars> \n` (teacher forcing).
- Encoder returns `[state_h, state_c]` → decoder init; fixed "thought vector" bottleneck.
- Greedy decode loop: feed latest char until `\n`.
- **Beam search**:
```
score(seq ∪ {t}) = score(seq) + log P(t | seq)     # ADD LOGS, don't multiply probs
candidates = top-k by (score / len^α)              # length normalization
```
- **Bahdanau (additive) attention** (GA2): `e_ij = vᵀ tanh(W·s_{i−1} + U·h_j)`, `α_ij = softmax_j(e_ij)`, `c_i = Σ α_ij h_j`.

## 11. Transformers (Lab 9–10, GA2)
```
scores = Q Kᵀ / √d_k  (+ mask: padding → −1e9, BEFORE softmax)
A = softmax(scores, axis=−1)
Attn(Q,K,V) = A · V
head_i = Attn(QWᵢQ, KWᵢK, VWᵢV);  MultiHead = Concat(heads)·Wᴼ   (d_k = d_model/h)
FFN(x) = Linear₂( GELU( Linear₁(x) ) )          # per-token
EncoderBlock: x = LN(x + MHA(x)); x = LN(x + FFN(x))     # residual + norm
```
- **Sinusoidal PE**: `PE(pos,2i)=sin(pos/10000^(2i/d_model))`, `PE(pos,2i+1)=cos(…)` — needed because attention is permutation-equivariant (ignores order).
- **HF fine-tuning**: padding label = **−100** → `ignore_index` in cross-entropy.
- **BLEU**: geometric mean of **clipped n-gram precisions** (n = 1..4) × **brevity penalty** `BP = e^(1−r/c)` if c ≤ r else 1. Recall-oriented alternative: ROUGE (ROUGE-L = longest common subsequence F).

## 12. BERT fine-tuning & QA (Labs 10–11)
- Classification: `[CLS]` → classifier head. Frozen = only head trained; full = all 109M params.
- **QA span extraction**:
```
start_logit, end_logit per context token
best span = argmax over valid (i ≤ j, j−i+1 ≤ max_len) of logit_start[i] + logit_end[j]
SQuAD 2.0: also compute CLSscore = start_logit[CLS] + end_logit[CLS]
if CLSscore > best_span_score → predict "no answer"
```
- **EM**: normalized string equality. **F1**: overlap of token bags.
```
P = |pred ∩ gold tokens| / |pred|,  R = |pred ∩ gold| / |gold|,  F1 = 2PR/(P+R)
normalization: lowercase, strip articles (a/an/the), strip punctuation/whitespace
```
- **Retriever–Reader**: TF-IDF cosine over passages (sparse) or DPR-style dense embeddings → top-k → BERT reader extracts the span.
- **B³ coreference**:
```
for each mention m:  P_m = |S(m) ∩ G(m)| / |S(m)| ;  R_m = |S(m) ∩ G(m)| / |G(m)|
B³-P = mean over system mentions, B³-R = mean over gold mentions (micro-average)
```

## 13. Mixture of Experts (Lab 12)
```
G(x) = softmax(W_g x)                    # router/gate (G ∈ R^N)
y = Σ_{i∈top-k}  G_i(x) · E_i(x)         # mixture over chosen experts only
Switch Transformer: k = 1
```
- **Load-balancing loss**: `L_lb = N · Σ_i f_i · P_i`
  - `f_i` = fraction of tokens actually routed to expert i; `P_i` = mean router prob for i.
  - **Balanced → 1; fully collapsed (all tokens to one expert) → N.** Added as auxiliary loss.
- **Expert capacity**: `C = capacity_factor × tokens × k / N` → tokens beyond capacity are **dropped** (hurt quality; visible during training).
- Noisy top-k router: logits + noise `N(0, softplus(W_n x))` during training → exploration + balance.

## 14. Sampling for generation (GA2 Q4)
- **Greedy**: argmax → safe but repetitive.
- **Temperature**: `p_i ∝ exp(logit_i / T)`; T < 1 sharpen (safe), T > 1 flatten (diverse).
- **Top-k**: keep only k highest-probability tokens, renormalize, sample.

## 15. Mini reflexes
| Signal in question | Answer to attach |
|---|---|
| "unseen n-gram gets 0 probability" | smoothing / add-k / interpolation |
| "probabilities multiply to ~1e-40" | switch to log-space |
| "loss over padded positions" | mask (label = −100 / ignore_index) |
| "attention to padded positions is nonzero" | add −1e9 mask before softmax |
| "model ignores word order" | attention is permutation-equivariant → positional encoding |
| "gradient explodes/vanishes with depth" | residual connections / LayerNorm / gradient clipping |
| "decoder repeats the same word" | greedy decoding → temperature/top-k/beam |
| "router sends everything to one expert" | load-balancing loss missing/too weak |
| "beam output is always 2 words long" | beam favors short sentences → length normalization |
| "model answers confidently on an unanswerable question" | CLS (no-answer) score NOT compared to best span |
