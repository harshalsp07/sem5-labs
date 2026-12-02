# Rapid-Fire Revision — the last 24 hours before the lab exam

A different mode from the other files: **short, fast, drill-style**. Designed for the final day.

| Drill | What it trains | Time |
|---|---|---|
| §1 Rapid-fire Q&A | recall speed — cover the right column | ~30 min |
| §2 Predict the output | reading code under pressure | ~20 min |
| §3 Spot the bug | the exam's favourite trap format | ~20 min |
| §4 One-number drills | arithmetic you must do without a computer | ~15 min |
| §5 Formula flashcards | pure recall | ~10 min |
| §6 The last-hour checklist | final pass, morning of the exam | 10 min |

---

## §1 Rapid-fire Q&A — one breath per question

Cover the right column. If you hesitate >5 seconds, that topic goes back on your list.

| # | Question | Answer |
|---|----------|--------|
| 1 | Why log probabilities instead of products? | Products of small numbers underflow; logs turn × into + |
| 2 | Perplexity formula (base 2)? | `PP = 2^(−L)` where `L = (1/N)·Σ log₂ P(wᵢ\|history)` |
| 3 | Perplexity of the uniform distribution over V words? | V |
| 4 | Add-k formula? | `(C(h,w) + k) / (C(h) + k·V)` |
| 5 | k=0 in add-k means? | Unsmoothed MLE — zero probability for unseen events |
| 6 | Two start tokens belong to which order? | Trigrams (`<s> <s> w … </s>`); bigrams use one, unigrams none |
| 7 | Is `</s>` counted as a predicted word in PP? | Yes (`N = words + 1`); `<s>` is never |
| 8 | Interpolation constraint? | λ₁+λ₂+λ₃ = 1; biggest λ on the most specific (trigram) model |
| 9 | Noisy channel formula? | `argmax_c P(c) · P(w\|c)` |
| 10 | In noisy channel, which term is the LM? | `P(c)` — scores real/frequent words; `P(w\|c)` is the error model |
| 11 | Lab 1's error model shape? | `P(w\|c) = 0.95^(d²)` — d=1→0.95, d=2→0.81 |
| 12 | Edit distance base cases? | `D[i][0]=i`, `D[0][j]=j` (delete/insert everything) |
| 13 | Edit distance recurrence? | `min(D[i−1][j]+1, D[i][j−1]+1, D[i−1][j−1]+cost)`, cost=0 if chars match |
| 14 | Viterbi initialization? | `V[1][t] = log A(START→t) + log B(t\|w₁)` |
| 15 | Viterbi recurrence? | `V[i][t] = max_s (V[i−1][s] + log A(s→t)) + log B(wᵢ\|t)` |
| 16 | Why backpointers, not final argmax? | The best final tag ≠ best path through every step; backpointers reconstruct the whole path |
| 17 | Greedy vs Viterbi for tagging? | Greedy picks each tag locally — can miss the globally best sequence |
| 18 | Why must CKY grammar be CNF? | Every span splits in two → binary rules only, no unit productions |
| 19 | CKY chart diagonal? | Length-1 spans: lexical rules `X -> word` |
| 20 | Which parse does Viterbi/CKY return? | The MAXIMUM-probability tree, not all trees |
| 21 | Lab 3 "with a telescope" outcome? | NP-attachment wins: 0.7·0.6 > 0.3·1.0 |
| 22 | Valid dependency tree conditions? | No arc into ROOT; every non-root exactly one head; no self-loop; no cycles; all reachable; #arcs = #tokens − 1 |
| 23 | Greedy best-incoming failure mode? | Cycles (e.g. A→B, B→A both top-scored) |
| 24 | Chu-Liu contraction adjusted score? | `s + cycle_total − old_incoming_score(v)` |
| 25 | Structured perceptron update? | `w += η·Φ(gold) − η·Φ(predicted)` |
| 26 | BoW cosine of two one-hot disjoint vectors? | 0 — one-hot vectors are always orthogonal |
| 27 | king − man + woman ≈ ? | queen (`most_similar(positive=[king, woman], negative=[man])`) |
| 28 | CBOW forward pass? | `h = mean(W1[context])`, `u = h @ W2`, `ŷ = softmax(u)` |
| 29 | CBOW error vector? | `e = ŷ − y` (softmax + cross-entropy) |
| 30 | CBOW dW2? | `outer(h, e)` → shape (d, V) |
| 31 | CBOW dh? | `W2 @ e` → shape (d,) |
| 32 | CBOW dW1 pattern? | zeros except context rows, each `+= dh / k` |
| 33 | Skip-gram h vs CBOW h? | skip-gram: `h = W1[input_idx]` exactly (no average) |
| 34 | Skip-gram pair count per position? | up to 2×window (one pair per context word) |
| 35 | Stable softmax trick? | subtract max before exp — same output, no overflow |
| 36 | Cross-entropy loss? | `−log ŷ[target]` (add eps to avoid log(0)) |
| 37 | Which Keras flag makes padding invisible to loss & metrics? | `mask_zero=True` on Embedding |
| 38 | Tagging output layer? | `TimeDistributed(Dense(num_tags+1, softmax))` with `return_sequences=True` LSTM |
| 39 | Tagging loss? | `sparse_categorical_crossentropy` (integer tags) |
| 40 | Masked accuracy mask? | `y != 0` (0 = `<PAD>` tag id) |
| 41 | Why BiLSTM helps tagging? | tags depend on RIGHT context too (e.g. "book" noun vs verb); ~2× params, +accuracy |
| 42 | Lab 6 comparison? | RNN LM < fixed-window NN < n-gram… no — RNN usually LOWEST perplexity (longer history, no sparsity) |
| 43 | Seq2seq decoder input at training time? | Gold target SHIFTED RIGHT with `\t` start marker |
| 44 | Seq2seq target data? | Same sequence SHIFTED LEFT (ends with `\n`) |
| 45 | Encoder `return_state=True` gives? | Final `[h, c]` to initialize the decoder |
| 46 | Greedy decoding stop condition (Lab 8)? | sampled char == `\n` (end marker) or length cap |
| 47 | Beam search score update? | `new_score = score + log(p)` — ADD logs |
| 48 | k=1 beam search must equal? | Greedy decoding, exactly |
| 49 | Why length-normalize beam scores? | Raw log-prob penalizes long outputs → brevity bias; divide by `len^α` (α≈0.7) |
| 50 | HF fine-tune: where do decoder labels go? | `model_inputs["labels"] = tokenizer(text_target=…).input_ids` |
| 51 | In HF compute_metrics, labels == −100 means? | Ignored in loss — replace with `pad_token_id` before decoding |
| 52 | BLEU references shape? | List of lists — `[[ref1], [ref2]]`, multiple refs per prediction |
| 53 | Attention formula? | `softmax(QKᵀ/√d_k)·V` |
| 54 | Why √d_k? | Dot products grow ~√d_k in std → saturated softmax → vanishing gradients |
| 55 | Where does the mask go? | −1e9 via `masked_fill` BEFORE softmax; never on V |
| 56 | Softmax axis? | Last axis (keys), never batch |
| 57 | Head split shape? | (B, T, d_model) → view → (B, h, T, d_k) → transpose(1,2) |
| 58 | After concat heads? | `transpose(1,2).contiguous().view(B, T, d_model)` then `W_o` |
| 59 | Positional encoding added or concatenated? | Added: `x + pe[:, :T, :]`; even dims sin, odd dims cos |
| 60 | Transformer FFN shape? | d_model → d_ff → d_model (Linear-GELU/ReLU-Linear) |
| 61 | Residual + LayerNorm pattern? | `x = LayerNorm(x + Dropout(sublayer(x)))` |
| 62 | Lab 10 result: mini-Transformer vs BERT? | mini (128d, 2 layers, 5k examples) ≈ 75–78%; BERT-base ≈ 92% — pretraining wins |
| 63 | Mean pooling with mask? | `(x * mask).sum(1) / mask.sum(1).clamp(min=1e-9)` |
| 64 | Coref two steps? | Detect mentions (easy) → cluster mentions (hard) |
| 65 | Three mention kinds? | Pronouns, named entities, noun phrases |
| 66 | Coreference vs anaphora? | Coref = same entity; anaphora = interpreted via antecedent (bridging/bound cases aren't coref) |
| 67 | B³ precision per mention? | `|gold(m) ∩ sys(m)| / |sys(m)|` (recall swaps denominator) |
| 68 | Missing mention in B³? | Becomes a singleton cluster |
| 69 | BERT QA logits? | One start logit + one end logit PER token |
| 70 | Best span score? | `start_logits[s] + end_logits[e]`, `e ≥ s`, `e−s < max_len`, span inside context only |
| 71 | Unanswerable question signal (SQuAD 2.0)? | High `[CLS]` start+end logit sum vs. best span score |
| 72 | EM normalization steps? | lowercase → drop a/an/the → strip punctuation → collapse spaces |
| 73 | EM vs F1 relationship? | F1 ≥ EM always; EM is strict, F1 gives partial credit |
| 74 | SQuAD has how many golds per dev/test Q? | 3 → take MAX score over golds, average over questions |
| 75 | Open-domain QA pipeline? | Retriever (TF-IDF/BM25 top-k) → Reader (BERT) → best score across passages wins |
| 76 | MoE layer formula? | `y = Σ G(x)ᵢ · Eᵢ(x)` |
| 77 | Router noise (training only)? | `logits = w_gate(x) + randn_like · softplus(w_noise(x))` |
| 78 | KeepTopK implementation? | topk → scatter top values, others `−inf` → softmax over kept |
| 79 | Switch router k? | 1 (argmax, no noise) |
| 80 | Load-balancing loss? | `N · Σᵢ fᵢ · Pᵢ`; 1 when balanced, N when collapsed |
| 81 | fᵢ vs Pᵢ? | fᵢ = hard fraction routed to i (one-hot mean); Pᵢ = soft mean router prob (differentiable) |
| 82 | Expert capacity formula? | `capacity_factor · tokens · k / N_experts`; excess tokens are DROPPED |
| 83 | Why expert parallelism costs time? | All-to-all token communication + router compute — FLOPs matched ≠ wall-clock matched |
| 84 | MoE-fication of T5-base? | 223M dense → 256 experts, 14.7B params, ~7× faster pretraining |
| 85 | Which model beat dense at matched FLOPs? | Switch Transformer (sparse scaling laws) |

---

## §2 Predict the output

Write the output before checking the key.

**Q1 (Lab 2 logic)**
```python
counts_bigram = Counter({("i","want"):2, ("i","eat"):1})
counts_tri    = Counter({("i","want","to"):2})
V = 5
# calculate_trigram_prob(("i","want","to"), counts_tri, counts_bigram, V, k=1)   -> ?
# calculate_trigram_prob(("i","eat","to"),   counts_tri, counts_bigram, V, k=1)   -> ?
# calculate_trigram_prob(("i","eat","to"),   counts_tri, counts_bigram, V, k=0)   -> ?
```

**Q2 (Lab 5 shapes)**
```python
W1 = np.random.randn(10, 4)   # vocab 10, d=4
W2 = np.random.randn(4, 10)
y_hat, h, u = forward([2, 5, 7], W1, W2)
# y_hat.shape = ?    h.shape = ?    u.shape = ?    y_hat.sum() ≈ ?
# dW1, dW2 = backward(y_hat, h, [2,5,7], target_idx=3, W1, W2, 10)
# dW2.shape = ?   dW1 rows non-zero = ?   dW1[2] += dh/? = dh/?
```

**Q3 (Lab 10 attention)**
```python
Q = torch.randn(2, 4, 8, 32)      # B=2, heads=4, T=8, d_k=32
K = torch.randn(2, 4, 8, 32)
V = torch.randn(2, 4, 8, 32)
out, w = scaled_dot_product_attention(Q, K, V)
# scores.shape = ?   w.shape = ?   w.sum(dim=-1) = ?   out.shape = ?
# with mask zeroing the last 2 key positions: w[:, :, :, -2:].max() ≈ ?
```

**Q4 (Lab 12 MoE sanity)**
```python
top1 = torch.arange(8); probs = torch.full((8, 8), 1/8)
load_balancing_loss(probs, top1, 8)     # -> ?

top1 = torch.zeros(8, dtype=torch.long); probs = torch.zeros(8, 8); probs[:, 0] = 1.0
load_balancing_loss(probs, top1, 8)     # -> ?

routing = [torch.tensor([[0],[0],[0],[1],[2],[2]])]   # 6 tokens, 3 experts
dropped_fraction(routing, 3, capacity_factor=1.0)     # -> ?
```

**Q5 (Lab 11 metrics)**
```python
exact_match("The the Answer!", ["answer"])      # -> ?
# token_f1("left graz", ["left Graz and severed ties"])  ≈ ?
```

**Q6 (Lab 8 loop)**
```python
# decoder emits p = [0.6 'a', 0.4 'b'] then from 'a': p = [0.5 '\n', 0.5 'x'] …
# greedy output after two steps? beam k=2 keeps which two after step 1?
```

**Key:** Q1: `(2+1)/(2+5)=3/7≈0.4286`; `(0+1)/(1+5)=1/6≈0.1667`; `0.0` (k=0, unseen trigram).
Q2: `y_hat (10,)`, `h (4,)`, `u (10,)`, `sum≈1.0`; `dW2 (4,10)`; non-zero rows `{2,5,7}`; `dh/3`.
Q3: `scores (2,4,8,8)`; `w (2,4,8,8)`; `sums = 1.0`; `out (2,4,8,32)`; masked max ≈ 0 (<1e-6).
Q4: `1.000`; `8.000`; `1/6 ≈ 0.167`.
Q5: EM `1` (normalization removes articles/punct/case); F1: pred {left, graz} vs gold {left, graz, and, severed, ties} → P=1, R=2/5 → `2·1·0.4/1.4 ≈ 0.571`.
Q6: greedy = "a" then stop at `\n`; beam k=2 after step 1 keeps {a(0.6), b(0.4)}.

---

## §3 Spot the bug

One real bug per snippet. Name it and fix it.

**B1 (Lab 2)**
```python
def perplexity(tokens, probs):
    total = 1.0
    for p in probs:
        total *= p
    return total ** (1 / len(probs))
```

**B2 (Lab 1)**
```python
def P_c(c):
    return vocab.get(c.lower(), 0) / TOTAL_WORDS      # add-1 smoothing claimed
```

**B3 (Lab 5)**
```python
def stable_softmax(x):
    e = np.exp(x)
    return e / np.sum(e)
```

**B4 (Lab 5 backward)**
```python
dW2 = np.outer(e, h)      # shapes: e (V,), h (d,)
```

**B5 (Lab 7)**
```python
Embedding(len(words), EMBED_DIM, mask_zero=True),
LSTM(RNN_UNITS),
TimeDistributed(Dense(len(tags), activation='softmax'))
```
(Three bugs: vocab ids, sequences, tag ids.)

**B6 (Lab 8)**
```python
target_text = '\t' + target_text          # German side
decoder_target_data[i, t, idx] = 1.0      # filled at the SAME t as decoder input
```

**B7 (Lab 10)**
```python
scores = torch.matmul(Q, K.transpose(-2, -1)) / d_k
attention = torch.softmax(scores, dim=1)
out = torch.matmul(V, attention)
```
(Three bugs.)

**B8 (Lab 10 mask)**
```python
scores = scores.masked_fill(mask == 0, 0)
attention = torch.softmax(scores, dim=-1)
```

**B9 (Lab 9 metrics)**
```python
decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)   # labels contain -100
decoded_preds, decoded_labels = postprocess_text(decoded_preds, decoded_labels)
result = metric.compute(predictions=decoded_preds, references=decoded_labels)  # refs are strings
```

**B10 (Lab 12)**
```python
def load_balancing_loss(probs, top1, n_experts):
    f = F.one_hot(top1, n_experts).float().mean(0)
    return (f * probs).sum()               # missing one thing
```

**B11 (Lab 11 QA)**
```python
for e in range(s, min(s + max_answer_len, len(tokens))):    # span search
    score = start_logits[s] + end_logits[e]
```

**B12 (Lab 12 router)**
```python
kept = torch.full_like(logits, float('-inf'))
kept.scatter_(0, top_idx, top_values)     # logits shape (T, E)
```

**Key:** B1: multiply in linear space underflows → accumulate `Σ log p`, `PP = 2^(−(Σlog₂p)/N)` (also the exponent is wrong; and N must count real words + `</s>`).
B2: no smoothing — unseen words get 0 → use `(count + 1)/(TOTAL + V)`.
B3: no max-subtraction → overflow/NaN on large logits.
B4: transposed — must be `outer(h, e)` → (d, V) to match W2.
B5: `len(words)+2` for `<PAD>/<UNK>`; LSTM needs `return_sequences=True`; Dense needs `len(tags)+1` for the pad tag id 0.
B6: target must be the input shifted LEFT (`if t > 0: decoder_target_data[i, t−1, idx] = 1`) and end with `\n`.
B7: divide by `math.sqrt(d_k)` not d_k; softmax over `dim=-1` (keys) not dim=1 (batch); `matmul(attention, V)` not `V @ attention`.
B8: 0 is not "ignore" (exp(0)=1) → use −1e9 before softmax.
B9: replace −100 with `pad_token_id` before decoding; wrap references as `[[label]]` lists.
B10: needs the `N·` factor: `n_experts * (f * P).sum()` where `P = probs.mean(0)` — and use the mean prob, not per-token probs.
B11: span must stay inside the CONTEXT (`context_end`), and skip subword tokens (`##`); also `e ≥ s` is ensured by starting at s.
B12: scatter dim must be −1 (per row over experts), not 0.

---

## §4 One-number drills (no computer)

1. add-1: C(h)=10, C(h,w)=4, V=6 → P = `(4+1)/(10+6)` = **0.3125**
2. add-k (k=0.5), same counts → `(4.5)/(10+3)` = **0.3462**
3. Sentence log-likelihood (log₂) = −30, N = 10 words (+1 `</s>`) → L = −30/11, PP = 2^(30/11) ≈ **6.56**
4. Edit distance("freind", "friend") = **2** (transpose = 2 ops in Levenshtein: sub + sub… actually delete+insert → still 2)
5. Edit distance("kitten", "sitting") = **3**
6. Interpolation: P₃=0, P₂=0.5, P₁=0.04, λ=(0.6,0.3,0.1) → `0.6·0 + 0.3·0.5 + 0.1·0.04` = **0.154**
7. Attention: QKᵀ row = [10, 12, 8], d_k=64 → scaled: [1.25, 1.5, 1.0] → softmax ≈ **[0.327, 0.419, 0.254]** (e^1.25≈3.49, e^1.5≈4.48, e^1.0≈2.72; sum≈10.69)
8. Same row unscaled (d_k=64, no √): [10, 12, 8] → softmax ≈ **[~0, ~1, ~0]** — saturated, gradient ≈ 0
9. Beam: hypothesis scores −6 (len 4) vs −7 (len 6), α=1 → −1.5 vs −1.167 → **longer wins**
10. B³: mention in gold {A,B,C} and sys {A,B,D,E}: overlap=2 → P=2/4=0.5, R=2/3=0.667, F1 ≈ **0.571**
11. token F1: pred {the, cat, sat}, gold {a, cat, sat}: normalize drops articles → common {cat, sat}=2 → P=2/2, R=2/2 → **1.0**
12. MoE: 8 experts perfectly balanced → LB loss **1.0**; α multiplies it into the total loss
13. Capacity: batch T=512, k=2, N=8, factor 1.25 → capacity = `1.25·512·2/8` = **160** tokens/expert
14. Scaled score std for d_k=512: theoretical ≈ **√512 ≈ 22.6** (mean of |QKᵀ| entries scales with √d_k)

---

## §5 Formula flashcards

```
PP                     2^( −(1/N) Σ log₂ P(wᵢ|…) )
add-k                  (C(h,w)+k)/(C(h)+kV)
interpolation          λ₃P₃ + λ₂P₂ + λ₁P₁,  Σλ = 1
noisy channel          argmax_c P(c)·P(w|c);   P(w|c) = 0.95^(d²)
add-1 LM               (C(c)+1)/(TOTAL+V)
edit distance          min(del+1, ins+1, sub+cost); D[i][0]=i, D[0][j]=j
Viterbi                V[i][t] = max_s(V[i−1][s] + logA(s→t)) + logB(w|t)
CKY                    chart[i][j] splits at k: max over rules X→YZ
CLE contraction        adjusted = s + cycle_total − old_in(v)
perceptron             w += ηΦ(gold) − ηΦ(predicted)
CBOW                   h = mean(W1[ctx]); u = h@W2; ŷ = softmax(u); e = ŷ−y
CBOW grads             dW2 = outer(h,e);  dh = W2@e;  dW1[ctx] += dh/k
skip-gram              h = W1[input]; dW1[input] = dh
cosine                 dot(u,v)/(|u||v|)
stable softmax         softmax(x − max(x))
masked acc             mean over positions where y ≠ 0
attention              softmax(QKᵀ/√d_k + mask·(−1e9))·V
MHA                    heads: (B,T,dm)→(B,h,T,dk); out: concat → W_o
PE                     even: sin(pos/10000^(2i/d)); odd: cos(...)
pooling                (x·mask).sum(1)/mask.sum(1)
B³                     P=|g∩s|/|s|, R=|g∩s|/|g|, avg, F1=2PR/(P+R)
BERT QA span           max_s,e (start[s]+end[e]); e≥s; span in context
unanswerable           CLS_start+CLS_end > best span score → no answer
EM/F1                  normalize → string equal / token bag P,R,F1 (max over golds)
BLEU refs              [[ref]] lists; labels −100 → pad_token_id before decode
MoE                    y = Σ Gᵢ(x)·Eᵢ(x)
router noise           w_gate(x) + randn·softplus(w_noise(x))   [train only]
KeepTopK               topk → others −inf → softmax(kept); probs = softmax(all)
LB loss                N·Σ fᵢ·Pᵢ   (1 balanced … N collapsed)
capacity               cf·T·k/N; overflow = Σ max(0, count − capacity)
```

---

## §6 The last-hour checklist

Do these six passes in order. Tick what you can do from memory.

1. **Formulas** — §5, top to bottom, out loud. Slow down at: PP sign, √d_k placement, −1e9 vs −100, N·ΣfᵢPᵢ.
2. **The three shifts** — decoder input shifted RIGHT (`\t`); decoder target shifted LEFT (`\n`); HF `labels` = target ids (model shifts internally); −100 = ignore in loss.
3. **The three "ignore" tricks** — attention mask −1e9 before softmax · `mask_zero=True` in Keras · −100 in HF labels. Never mix them.
4. **min vs max** — edit distance/CLE costs: min (and argmax for best arc); Viterbi/CKY/attention/beam: max (add logs).
5. **The 5 graders** — perplexity (lower better), accuracy/masked accuracy, BLEU (higher), B³ / EM / F1 (higher), load-balancing loss (1 = good, N = collapsed).
6. **Sizes and shapes** — W1: (V, d); W2: (d, V); scores: (B, h, T_q, T_k); dW2: (d, V); gates: (T, E) with k non-zeros/row.

**If you only remember 10 lines:**

1. PP = 2^(−avg log₂ prob); lower better; same test set to compare.
2. Noisy channel: argmax P(c)·P(w|c).
3. Viterbi: max over PREVIOUS tag + backpointers; greedy fails.
4. CKY needs CNF: binary splits only.
5. CLE: greedy → cycle → contract (`s + cycle_total − old`) → recurse.
6. CBOW: h = mean(W1[ctx]); e = ŷ−y; dW2 = outer(h, e); dW1 only context rows ÷ k.
7. Attention = softmax(QKᵀ/√d_k)·V; −1e9 before softmax.
8. Seq2seq: decoder input = gold shifted right; greedy loop; beam = keep k, add logs, length-normalize.
9. BERT QA: argmax start[s]+end[e] within context; [CLS] = unanswerable.
10. MoE: y = ΣGᵢ·Eᵢ; LB loss = N·ΣfᵢPᵢ (1 balanced, N collapsed); capacity overflow → dropped tokens.
