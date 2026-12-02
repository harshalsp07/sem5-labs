# Code Fill-in-the-Blanks — REAL code from the labs

Unlike `03_pseudocode-blanks.md` (logic-level), this file uses the **actual Python/NumPy/Keras/PyTorch
code from your labs** with blanks. This is the "they ask me to write the function" exam format.

Rules: each exercise has a **word bank**. Fill every `___(n)___` without looking. Full answer key at the
bottom of this file (fold past it while practising).

---

## Part A — Language models (Labs 1–2)

### A1. Preprocess + n-grams (Lab 2)

**Bank:** `{ split, lower, START, END, 2, 1, n, len(tokens) - n + 1, tuple }`

```python
START, END = "<s>", "</s>"

def preprocess(sentence):
    cleaned = re.sub(r"[^a-z\s]", "", sentence.___(1)___())     # normalise case first
    words = cleaned.___(2)___()
    return [___(3)___, ___(3)___] + words + [___(4)___]         # TWO starts, ONE end

def extract_ngrams(tokens, n):
    return [___(5)___(tokens[i:i + n])
            for i in range(___(6)___)]                          # window count
```

**Logic check:** how many start tokens for a trigram vs bigram model? What is the last index `i`
can take, and why?

### A2. Add-k smoothed probability (Lab 2)

**Bank:** `{ hist_count, tri_count, k, V, 0.0, get, 0 }`

```python
def calculate_trigram_prob(trigram, trigram_counts, bigram_counts, V, k=1.0):
    history = trigram[:2]
    tri_count  = trigram_counts.___(1)___(trigram, ___(2)___)   # missing -> count this
    hist_count = bigram_counts.___(1)___(history, ___(2)___)
    if k == 0:
        return ___(3)___ if ___(4)___ == 0 else tri_count / hist_count
    return (___(5)___ + k) / (___(6)___ + k * ___(7)___)
```

**Logic check:** which count must be 0-guarded for k=0, and why can the denominator never be 0 when k>0?

### A3. Perplexity (Labs 2 & 6)

**Bank:** `{ log, 2, -total, N, len(words), 1, inf }`

```python
def calculate_perplexity(sentence, trigram_counts, bigram_counts, V, k=1.0):
    tokens = preprocess(sentence)
    total = 0.0
    for trigram in extract_ngrams(tokens, 3):
        prob = calculate_trigram_prob(trigram, trigram_counts, bigram_counts, V, k)
        if prob == 0:
            return float("___(1)___")            # one zero probability does THIS to the sentence
        total += math.___(2)___(prob, ___(3)___)  # combine in log-space (base 2)
    N = ___(4)___ + ___(5)___                    # real words + the </s> token
    return 2 ** (___(6)___ / ___(7)___)          # PP from average log-likelihood
```

**Logic check:** why `+1` for `</s>` but not for the two `<s>`? (Because `<s>` is never *predicted*.)

### A4. Linear interpolation (Lab 2)

**Bank:** `{ l1, l2, l3, p_tri, p_bi, p_uni, 1 }`

```python
def calculate_interpolated_prob(trigram, trigram_counts, bigram_counts,
                                unigram_counts, total_tokens, lambdas):
    l1, l2, l3 = lambdas                         # the lambdas must sum to ___(1)___
    p_tri = ml_trigram_prob(trigram, trigram_counts, bigram_counts)   # P(w3|w1,w2)
    p_bi  = ml_bigram_prob(trigram, bigram_counts, unigram_counts)    # P(w3|w2)
    p_uni = ml_unigram_prob(trigram, unigram_counts, total_tokens)    # P(w3)
    return ___(2)___ * ___(3)___ + l2 * p_bi + ___(4)___ * ___(5)___
```

**Logic check:** which λ should be biggest in a well-tuned model? What happens to perplexity if
ONE of the three components can be 0 and its λ > 0?

---

## Part B — Spelling correction (Lab 1)

### B1. Edit distance DP

**Bank:** `{ i, j, 0, 1, min, m, n, dp[m][n] }`

```python
def edit_distance(s1, s2):
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = ___(1)___          # delete everything from s1
    for j in range(n + 1):
        dp[0][j] = ___(2)___          # insert everything into s2
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]          # match: cost ___(3)___
            else:
                dp[i][j] = 1 + ___(4)___(
                    dp[i - 1][j],      # delete
                    dp[i][j - 1],      # insert
                    dp[i - 1][j - 1])  # substitute
    return ___(5)___                                  # the answer cell
```

### B2. Noisy channel scoring

**Bank:** `{ P_c(c), P_w_given_c(w, c), max, 0.95, dist * dist, 1 }`

```python
def P_c(c):                                  # language model, add-1 smoothed
    return (vocab.get(c.lower(), 0) + ___(1)___) / (TOTAL_WORDS + VOCAB_SIZE)

def P_w_given_c(w, c):                       # error model: exponential decay on edit distance
    dist = edit_distance(w, c)
    return math.pow(___(2)___, ___(3)___)    # d=0 -> 1.0, d=1 -> 0.95, d=2 -> 0.81

def noisy_channel_score(w, c):
    return ___(4)___ * ___(5)___             # multiply the two models

best = ___(6)___(candidates, key=lambda c: noisy_channel_score(w_lower, c))
```

**Logic check:** which term pulls toward *real, frequent* words and which toward *small edit distance*?
What happens if you forget `P_c` (argmax of error model only)?

---

## Part C — Dependency parsing (Labs 4 + GA-1)

### C1. Best-incoming greedy + cycle detection (Lab 4)

**Bank:** `{ max, min, head, dep, root, continue, pair[1], heads[dep] }`

```python
def best_incoming(tokens, score, root="ROOT"):
    arcs = []
    for dep in tokens:
        if dep == ___(1)___:
            ___(2)___                        # ROOT never gets a head
        candidates = [(h, score[(h, dep)])
                      for h in tokens
                      if h != dep and (h, dep) in score]
        best_head, _ = ___(3)___(candidates, key=lambda ___(4)___: ___(5)___)
        arcs.append((best_head, dep))
    return arcs

def find_cycle(arcs):
    head_of = {dep: head for head, dep in arcs}
    visited, path, seen = set(), [], {}
    current = start
    while current in head_of and current not in visited:
        if current in seen:
            return path[path.index(current):]   # the ___(6)___ nodes form the cycle
        seen[current] = True
        path.append(current)
        current = ___(7)___                     # follow the parent pointer
```

### C2. Chu-Liu/Edmonds adjusted score (Lab 4 contraction step)

**Bank:** `{ cycle_total, selected_arcs[v][1], s, min, plus, minus }`

```python
def contract_cycle(nodes, edges, selected_arcs, cycle, root="ROOT"):
    cycle_set = set(cycle)
    cycle_total = sum(selected_arcs[dep][1] for dep in cycle)   # sum of scores INSIDE the cycle

    for (u, v), s in edges.items():
        if v in cycle_set and u not in cycle_set:               # edge ENTERING the cycle
            old_incoming_score = ___(1)___                       # score of the arc currently feeding v
            adjusted = ___(2)___ + cycle_total - ___(3)___
            key = (u, supernode)
            if key not in contracted_edges or adjusted > contracted_edges[key]:
                contracted_edges[key] = adjusted
```

**Logic check (the exam favourite):** why `+ cycle_total − old_incoming_score`?
(Replacing the cycle's old incoming edge to v with a new one must *not lose* the rest of the cycle.)

### C3. Structured perceptron update (Lab 4)

**Bank:** `{ +=, -=, learning_rate, gold_features, predicted_features }`

```python
def perceptron_update(weights, gold_features, predicted_features, learning_rate=1.0):
    new_weights = Counter(weights)
    for f, c in ___(1)___.items():        # features of the GOLD tree
        new_weights[f] ___(2)___ learning_rate * c
    for f, c in ___(3)___.items():        # features of the PREDICTED tree
        new_weights[f] ___(4)___ learning_rate * c
    return new_weights
```

---

## Part D — Word embeddings (Lab 5)

### D1. CBOW forward pass (NumPy)

**Bank:** `{ np.mean, W1[context_idxs], axis=0, h @ W2, stable_softmax, W2, outer }`

```python
def stable_softmax(x):
    x = x - np.___(1)___(x)          # the stability trick
    e = np.exp(x)
    return e / np.sum(e)

def forward(context_idxs, W1, W2):
    h = ___(2)___(___(3)___, ___(4)___)   # (5,100)-ish: average the context rows -> (d,)
    u = ___(5)___                         # (d,) @ (d, V) -> (V,) scores
    y_hat = ___(6)___(u)                  # (V,) probabilities
    return y_hat, h, u
```

**Logic check:** CBOW = "average the context, predict the target". Which matrix row *is* the
target word's embedding during training — `W1[target]` or `W2[:, target]`?

### D2. CBOW backward pass (NumPy)

**Bank:** `{ y_hat - y_true, np.outer, W2 @ e, len(context_idxs), dh / k, zeros_like }`

```python
def backward(y_hat, h, context_idxs, target_idx, W1, W2, vocab_size):
    y_true = np.zeros(vocab_size)
    y_true[target_idx] = 1.0
    e = ___(1)___                          # the error vector, shape (V,)
    dW2 = np.___(2)___(h, e)               # (d, V): gradient of the OUTPUT matrix
    dh = ___(3)___                         # push error back through W2 -> (d,)
    dW1 = np.___(4)___(W1)                 # start from all-zeros: only CONTEXT rows update
    k = ___(5)___
    for idx in context_idxs:
        dW1[idx] += ___(6)___              # average over the k context words
    return dW1, dW2
```

**Logic check:** why is `dW2 = outer(h, e)` and not `outer(e, h)`? Which rows of `dW1` are non-zero?

### D3. Skip-gram — the two lines that differ (Lab 5)

**Bank:** `{ W1[input_idx], tokens[i], c, += , =, mean }`

```python
def generate_skipgram_pairs(tokens, window_size):
    for i in range(n):
        context = left + right
        for c in context:
            pairs.append((___(1)___, ___(2)___))    # (center, ONE context word) each

def skipgram_forward(input_idx, W1, W2):
    h = ___(3)___                          # NOT an average: h is exactly this row
    u = h @ W2
    y_hat = stable_softmax(u)
    return y_hat, h, u

def skipgram_backward(y_hat, h, input_idx, context_idx, W1, W2, vocab_size):
    e = y_hat - y_true
    dW2 = np.outer(h, e)
    dh = W2 @ e
    dW1[input_idx] ___(4)___ dh            # assignment, no loop, no /k
```

**Logic check:** CBOW emits ONE pair per position (context list → target); skip-gram emits
`2 × window` pairs. Which one trains faster per epoch and which ends up better for rare words?

---

## Part E — RNN tagging & sentiment (Labs 6–7, Keras)

### E1. Tagging model assembly (Lab 7)

**Bank:** `{ mask_zero, return_sequences, TimeDistributed, softmax, sparse_categorical_crossentropy, len(words) + 2, len(tags) + 1 }`

```python
model_lstm = Sequential([
    Input(shape=(MAX_LEN,)),
    Embedding(input_dim=___(1)___, output_dim=EMBED_DIM, ___(2)___=True),
    LSTM(RNN_UNITS, ___(3)___=True),                       # one output per TIMESTEP
    ___(4)___(Dense(___(5)___, activation='___(6)___'))
])
model_lstm.compile(optimizer='adam', loss='___(7)___', metrics=['accuracy'])
```

**Logic check:** why `+2`? (id 0 = `<PAD>`, id 1 = `<UNK>`.) Why `sparse_`? (tags are integers, not one-hot.)
What does `mask_zero=True` do to (a) the loss, (b) `evaluate()` accuracy?

### E2. Masked accuracy (Lab 7)

**Bank:** `{ argmax(-1), y != 0, mask, mean }`

```python
def masked_accuracy(model, X, y):
    y_pred = model.predict(X, verbose=0).___(1)___        # best tag per position
    mask = (___(2)___)                                    # keep REAL tokens only
    return float((y_pred[___(3)___] == y[___(3)___]).___(4)___())
```

---

## Part F — Seq2Seq (Lab 8, Keras LSTM)

### F1. The seq2seq model

**Bank:** `{ return_state=True, return_sequences=True, initial_state=encoder_states, softmax, [encoder_inputs, decoder_inputs] }`

```python
encoder_inputs = Input(shape=(None, num_encoder_tokens))
encoder = LSTM(latent_dim, ___(1)___)                        # need the final h, c out
encoder_outputs, state_h, state_c = encoder(encoder_inputs)
encoder_states = [state_h, state_c]

decoder_inputs = Input(shape=(None, num_decoder_tokens))
decoder_lstm = LSTM(latent_dim, ___(2)___, ___(1)___)        # full sequence AND states
decoder_outputs, _, _ = decoder_lstm(decoder_inputs, ___(3)___)
decoder_dense = Dense(num_decoder_tokens, activation='___(4)___')

model = Model(___(5)___, decoder_outputs)                    # two inputs in training
```

**Logic check:** decoder target data = decoder input data **shifted left by one** (`\t` leads, `\n` ends).

### F2. Greedy decode loop (Lab 8)

**Bank:** `{ encoder_model.predict, target_token_index['\t'], argmax, '\n', [h, c], reverse_target_char_index }`

```python
def decode_sequence(input_seq):
    states_value = ___(1)___(input_seq)              # encode ONCE
    target_seq = np.zeros((1, 1, num_decoder_tokens))
    target_seq[0, 0, ___(2)___] = 1.0                # feed the START marker first
    decoded_sentence = ''
    while True:
        output_tokens, h, c = decoder_model.predict([target_seq] + states_value)
        sampled_token_index = int(np.___(3)___(output_tokens[0, -1, :]))
        sampled_char = ___(4)___[sampled_token_index]
        if sampled_char == ___(5)___ or len(decoded_sentence) > max_decoder_seq_length:
            break                                     # stop at the END marker
        decoded_sentence += sampled_char
        target_seq[0, 0, sampled_token_index] = 1.0   # feed BACK the sampled char
        states_value = ___(6)___                      # carry the states forward
    return decoded_sentence
```

### F3. Beam search (Lab 8)

**Bank:** `{ log, +, reverse=True, [:k], length ** alpha, completed_beams }`

```python
for score, text, seq, s in live_beams:
    output_tokens, h, c = decoder_model.predict([seq] + s)
    probs = output_tokens[0, -1, :]
    top_k_idx = np.argsort(probs)[-k:]
    for idx in top_k_idx:
        p = probs[idx]
        new_score = score ___(1)___ np.___(2)___(p + 1e-12)   # ADD logs, never multiply
        if ch == '\n':
            ___(3)___.append((new_score, text))              # a finished hypothesis
        else:
            candidates.append((new_score, text + ch, next_seq, [h, c]))

candidates.sort(key=lambda x: x[0], ___(4)___)
live_beams = candidates___(5)___                            # keep only k live beams

# at the end, length-normalise:
final_score = score / (___(6)___)                           # alpha ≈ 0.7
```

**Logic check:** k=1 must reproduce greedy exactly. Why does raw log-prob favour short outputs,
and what exactly does `score / len^α` fix?

---

## Part G — Transformers (Lab 10, PyTorch)

### G1. Scaled dot-product attention

**Bank:** `{ transpose(-2, -1), math.sqrt(d_k), masked_fill, -1e9, softmax, dim=-1, attention_weights, V }`

```python
def scaled_dot_product_attention(Q, K, V, mask=None):
    d_k = Q.size(-1)
    scores = torch.matmul(Q, K.___(1)___) / ___(2)___       # (B, h, T_q, T_k)
    if mask is not None:
        scores = scores.___(3)___(mask == 0, ___(4)___)      # BEFORE softmax
    attention_weights = torch.___(5)___(scores, ___(6)___)  # over the KEY axis
    output = torch.matmul(___(7)___, ___(8)___)              # weighted sum of values
    return output, attention_weights
```

**Logic check:** why √d_k on QKᵀ and never on V? Why −1e9 and not 0 for masked positions?
(0 after softmax would still be `exp(0)=1` worth of weight.)

### G2. Multi-head attention

**Bank:** `{ d_model // num_heads, view, transpose(1, 2), contiguous, W_o, self.d_model }`

```python
self.d_k = ___(1)___                       # per-head size

def split_heads(self, x):                  # (B, T, d_model) -> (B, h, T, d_k)
    B, T, _ = x.shape
    return x.___(2)___(B, T, self.num_heads, self.d_k).___(3)___

def forward(self, x, mask=None):
    Q = self.split_heads(self.W_q(x))      # same x -> three different projections
    K = self.split_heads(self.W_k(x))
    V = self.split_heads(self.W_v(x))
    out, self.attn_weights = scaled_dot_product_attention(Q, K, V, mask=mask)
    out = out.___(3)___(1, 2).___(4)___().view(B, T, ___(5)___)   # merge heads
    return self.___(6)___(out)
```

### G3. Positional encoding (Lab 10)

**Bank:** `{ sin, cos, 2, 1, + }`

```python
pe[:, 0::___(1)___] = torch.___(2)___(position * div_term)   # even dimensions
pe[:, 1::___(3)___] = torch.___(4)___(position * div_term)   # odd dimensions
# forward:  return x ___(5)___ self.pe[:, :x.size(1), :]     # ADDED to embeddings
```

---

## Part H — Fine-tuning + metrics (Lab 9 / GA-2 / Lab 11)

### H1. Seq2Seq fine-tuning preprocessing (Lab 9)

**Bank:** `{ tokenizer, text_target, labels, max_length, truncation }`

```python
def preprocess_function(examples):
    model_inputs = ___(1)___(examples["en"], max_length=max_input_length, ___(2)___=True)
    labels = tokenizer(___(3)___=examples["de"], ___(4)___=max_target_length, truncation=True)
    model_inputs["___(5)___"] = labels["input_ids"]      # the decoder's supervised target
    return model_inputs
```

### H2. BLEU compute_metrics with label masking (Lab 9)

**Bank:** `{ -100, pad_token_id, batch_decode, skip_special_tokens, [[label.strip()]] }`

```python
decoded_preds = tokenizer.___(1)___(preds, ___(2)___=True)
labels = np.where(labels != ____(3)____, labels, tokenizer.___(4)___)  # un-ignore padded labels
decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)
decoded_preds, decoded_labels = postprocess_text(decoded_preds, decoded_labels)
result = metric.compute(predictions=decoded_preds, references=decoded_labels)
```

and inside `postprocess_text`: `labels = ___(5)___` (BLEU wants a LIST of references per prediction).

### H3. Coreference B³ (Lab 11)

**Bank:** `{ gold_map, sys_map, | , len(sc), len(gc), 2 * precision * recall / (precision + recall) }`

```python
gold_map = {m: c for c in gold_clusters for m in c}      # mention -> its gold cluster
sys_map  = {m: c for c in system_clusters for m in c}
all_mentions = set(gold_map.keys()) ___(1)___ set(sys_map.keys())

for m in all_mentions:
    gc = gold_map.get(m, {m})        # a missing mention becomes a SINGLETON
    sc = sys_map.get(m, {m})
    overlap = len(gc & sc)
    pm = overlap / ___(2)___         # per-mention precision
    rm = overlap / ___(3)___         # per-mention recall
    p_total += pm; r_total += rm

precision = p_total / n
f1 = ___(4)___
```

### H4. BERT extractive QA (Lab 11)

**Bank:** `{ start_logits[s] + end_logits[e], e >= s, min(s + max_answer_len, context_end), sep_token_id, [CLS] }`

```python
for s in range(context_start, context_end):          # context starts right AFTER the first ___(1)___
    for e in range(s, ___(2)___):                    # span length cap
        score = ___(3)___
        if score > best_score:
            best_score, best_s, best_e = score, s, e
# constraint: the inner loop starting at s already enforces ___(4)___

# unanswerable (SQuAD 2.0): compare the best span score with the score at position
# ___(5)___ (cls_start + cls_end); if CLS wins -> "no answer"
```

### H5. EM & token F1 (Lab 11)

**Bank:** `{ lower, a|an|the, split, Counter, common / sum(pred_tokens.values()), common / sum(gold_tokens.values()), 2 * p * r / (p + r) }`

```python
def normalize_answer(text):
    text = text.___(1)___()                          # 1) case
    text = re.sub(r'\b(a|an|the)\b', ' ', text)      # 2) drop articles
    text = re.sub(r'[' + re.escape(string.punctuation) + r']', ' ', text)  # 3) punct -> space
    return ' '.join(text.___(2)___())                # 4) collapse whitespace

def token_f1(prediction, gold_answers):
    pred_tokens = ___(3)___(normalize_answer(prediction).split())
    gold_tokens = Counter(normalize_answer(gold).split())
    common = sum((pred_tokens & gold_tokens).values())   # bag-of-words intersection
    p = ___(4)___
    r = ___(5)___
    f1 = ___(6)___
```

---

## Part I — Mixture of Experts (Lab 12, PyTorch)

### I1. NoisyTopKRouter

**Bank:** `{ bias=False, self.training, softplus, randn_like, float('-inf'), scatter, topk, softmax }`

```python
class NoisyTopKRouter(nn.Module):
    def __init__(self, d_model, n_experts, k):
        super().__init__()
        self.w_gate  = nn.Linear(d_model, n_experts, ___(1)___)
        self.w_noise = nn.Linear(d_model, n_experts, ___(1)___)
        self.k = k

    def forward(self, x):
        clean_logits = self.w_gate(x)
        if ___(2)___:                                        # noise during TRAINING only
            noise = torch.___(3)___(clean_logits) * F.___(4)___(self.w_noise(x))
            logits = clean_logits + noise
        else:
            logits = clean_logits
        top_values, top_idx = logits.___(5)___(self.k, dim=-1)
        kept = torch.full_like(logits, ___(6)___).___(7)___(-1, top_idx, top_values)
        gates = F.softmax(kept, dim=-1)     # softmax over the KEPT logits only
        probs = F.softmax(logits, dim=-1)   # softmax over ALL logits (for the LB loss)
        return gates, top_idx, probs
```

**Logic check:** why is `probs` computed over ALL logits even though only k experts run?
(It's the differentiable term in the load-balancing loss.)

### I2. MoELayer forward

**Bank:** `{ gates[:, i] > 0, nonzero().squeeze(1), x[idx], gates[idx, i:i+1] *, expert(x[idx]), torch.zeros_like(x) }`

```python
def forward(self, x):
    gates, top_idx, probs = self.router(x)
    self.probs, self.top_idx = probs, top_idx
    self.top1 = top_idx[:, 0]
    y = ___(1)___                                    # tokens not routed here stay 0
    for i, expert in enumerate(self.experts):
        idx = (___(2)___).___(3)___                  # rows whose gate for expert i is open
        if len(idx) > 0:
            y[idx] += ___(4)___ ___(5)___            # weighted expert output, only those rows
    return y
```

**Logic check:** each token's `y` row gets contributions from exactly **k** experts (k=2 here) —
what is `gates[idx, i:i+1]` doing and why broadcast a column?

### I3. Switch router (k=1, no noise) (Lab 12 Task 2)

**Bank:** `{ softmax, max(dim=-1, keepdim=True), zeros_like(probs).scatter, 1 }`

```python
probs = F.___(1)___(self.w_gate(x), dim=-1)      # over ALL experts
top_val, top_idx = probs.___(2)___               # argmax, shape (T, 1)
gates = torch.___(3)___(-1, top_idx, top_val)    # one-hot weighted by the prob
self.k = ___(4)___                               # Switch always routes to ONE expert
```

### I4. Load-balancing loss

**Bank:** `{ one_hot(top1, n_experts), mean(0), probs.mean(0), n_experts * (f * P).sum() }`

```python
def load_balancing_loss(probs, top1, n_experts):
    f = F.___(1)___).float().___(2)___    # fraction of tokens whose top-1 is expert i
    P = ___(3)___                          # mean router probability for expert i
    return ___(4)___                       # 1.0 when balanced, N when collapsed
```

**Logic check:** sanity values — perfectly balanced (N=8): **1.000**; all tokens → expert 0: **8.000**.
Why does `f` need `one_hot` while `P` doesn't?

### I5. Expert capacity / dropped tokens (Lab 12 Task 4)

**Bank:** `{ capacity_factor * T * k / n_experts, bincount, (counts - capacity).clamp(min=0), T * k }`

```python
for r in routing:                    # r: (T, k) expert ids, best first
    T, k = r.shape
    capacity = int(___(1)___)        # average load, inflated by the factor
    counts = torch.___(2)___(r.flatten(), minlength=n_experts)
    overflow = ___(3)___).sum().item()
    total_overflow += overflow
    total_assignments += ___(4)___
return total_overflow / total_assignments
```

**Logic check:** toy check — 6 tokens, 3 experts, routing `[0,0,0,1,2,2]`, factor 1.0 → capacity 2,
expert 0 overflows by 1 → dropped fraction **1/6 ≈ 0.167**. Higher capacity factor or higher α ⇒ fewer drops.

---

# ⛔ ANSWER KEY — stop scrolling until you've attempted everything

### A1
1 `lower` · 2 `split` · 3 `START` (twice) · 4 `END` · 5 `tuple` · 6 `len(tokens) - n + 1`
### A2
1 `get` · 2 `0` · 3 `0.0` · 4 `hist_count` · 5 `tri_count` · 6 `hist_count` · 7 `V`
### A3
1 `inf` · 2 `log` · 3 `2` · 4 `len(words)` · 5 `1` · 6 `-total` · 7 `N`
### A4
1 `1` · 2 `l1` · 3 `p_tri` · 4 `l3` · 5 `p_uni`
### B1
1 `i` · 2 `j` · 3 `0` (free) · 4 `min` · 5 `dp[m][n]`
### B2
1 `1` · 2 `0.95` · 3 `dist * dist` · 4 `P_w_given_c(w, c)` · 5 `P_c(c)` · 6 `max`
### C1
1 `root` · 2 `continue` · 3 `max` · 4 `pair` · 5 `pair[1]` · 6 `remaining (path[idx:])` · 7 `heads[dep]` (its head)
### C2
1 `selected_arcs[v][1]` · 2 `s` · 3 `old_incoming_score` — adjusted = `s + cycle_total − old_incoming_score`
### C3
1 `gold_features` · 2 `+=` · 3 `predicted_features` · 4 `-=`
### D1
1 `max` · 2 `np.mean` · 3 `W1[context_idxs]` · 4 `axis=0` · 5 `h @ W2` · 6 `stable_softmax` — the **input** embedding is `W1[target]`; the *output* (softmax) side uses `W2[:, target]`.
### D2
1 `y_hat - y_true` · 2 `outer` · 3 `W2 @ e` · 4 `zeros_like` · 5 `len(context_idxs)` · 6 `dh / k` — `outer(h, e)` because h is (d,) rows × e is (V,) columns → (d, V); only context rows non-zero.
### D3
1 `tokens[i]` · 2 `c` · 3 `W1[input_idx]` · 4 `=`
### E1
1 `len(words) + 2` · 2 `mask_zero` · 3 `return_sequences` · 4 `TimeDistributed` · 5 `len(tags) + 1` · 6 `softmax` · 7 `sparse_categorical_crossentropy`
### E2
1 `argmax(-1)` · 2 `y != 0` · 3 `mask` · 4 `mean`
### F1
1 `return_state=True` · 2 `return_sequences=True` · 3 `initial_state=encoder_states` · 4 `softmax` · 5 `[encoder_inputs, decoder_inputs]`
### F2
1 `encoder_model.predict` · 2 `target_token_index['\t']` · 3 `argmax` · 4 `reverse_target_char_index` · 5 `'\n'` · 6 `[h, c]`
### F3
1 `+` · 2 `log` · 3 `completed_beams` · 4 `reverse=True` · 5 `[:k]` · 6 `max(len(text), 1) ** alpha`
### G1
1 `transpose(-2, -1)` · 2 `math.sqrt(d_k)` · 3 `masked_fill` · 4 `-1e9` · 5 `softmax` · 6 `dim=-1` · 7 `attention_weights` · 8 `V`
### G2
1 `d_model // num_heads` · 2 `view` · 3 `transpose(1, 2)` · 4 `contiguous` · 5 `self.d_model` · 6 `W_o`
### G3
1 `2` · 2 `sin` · 3 `1` · 4 `cos` · 5 `+`
### H1
1 `tokenizer` · 2 `truncation` · 3 `text_target` · 4 `max_length` · 5 `labels`
### H2
1 `batch_decode` · 2 `skip_special_tokens` · 3 `-100` · 4 `pad_token_id` · 5 `[[label.strip()] for label in labels]`
### H3
1 `|` (union) · 2 `len(sc)` · 3 `len(gc)` · 4 `2 * precision * recall / (precision + recall)` (guard P+R > 0)
### H4
1 `[SEP]` (first `sep_token_id`; the span search runs from `sep_indices[0] + 1`) · 2 `min(s + max_answer_len, context_end)` · 3 `start_logits[s] + end_logits[e]` · 4 `e >= s` · 5 `[CLS]` (index 0)
### H5
1 `lower` · 2 `split` · 3 `Counter` · 4 `common / sum(pred_tokens.values())` · 5 `common / sum(gold_tokens.values())` · 6 `2 * p * r / (p + r)`
### I1
1 `bias=False` · 2 `self.training` · 3 `randn_like` · 4 `softplus` · 5 `topk` · 6 `float('-inf')` · 7 `scatter`
### I2
1 `torch.zeros_like(x)` · 2 `gates[:, i] > 0` · 3 `nonzero().squeeze(1)` · 4 `gates[idx, i:i+1] *` · 5 `expert(x[idx])`
### I3
1 `softmax` · 2 `max(dim=-1, keepdim=True)` · 3 `zeros_like(probs).scatter` · 4 `1`
### I4
1 `one_hot(top1, n_experts)` · 2 `mean(0)` · 3 `probs.mean(0)` · 4 `n_experts * (f * P).sum()` — `f` counts *hard* choices (not differentiable alone), `P` is *soft* and differentiable; their dot product couples them.
### I5
1 `capacity_factor * T * k / n_experts` · 2 `bincount` · 3 `(counts - capacity).clamp(min=0)` · 4 `T * k`
