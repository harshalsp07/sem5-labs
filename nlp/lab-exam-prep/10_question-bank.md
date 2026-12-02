# Question Bank — question first, solution right below

Practice questions based on Labs 1–13, both group assignments, and the lecture material.
These are revision exercises, **not predictions of the actual exam**. **Every question is followed
immediately by its solution inside a collapsible block** — in GitHub / VS Code preview, click
"Solution" to reveal it. In a plain text editor, just cover the next few lines.

**How to use:** attempt the question *before* opening the solution. If you get it wrong, mark it
and redo it tomorrow. The bank is organised by the question types the lab exam uses:

| Section | Question type | Qs |
|---------|---------------|----|
| A | Fill in the blanks — **pseudocode** | 1–12 |
| B | Find the error and **fix it** | 13–30 |
| C | **Logical** questions (why / what-if) | 31–45 |
| D | **Numbers & traces by hand** | 46–56 |
| E | **Predict the output** / shapes | 57–62 |
| F | MCQ & True/False **with reasons** | 63–72 |
| G | More core-algorithm pseudocode blanks | 73–84 |
| H | Lab 13: ICL, instruction tuning, and text-to-SQL | 85–100 |
| I | Harder synthesis and experiment-design questions | 101–110 |

**Conventions:** slices are Python-style (end excluded) unless stated otherwise; logs are
natural logs unless `log₂` is written. Pseudocode is intentionally language-neutral.
`mask=1` means keep in our handwritten attention code; library APIs may use other conventions.
Numerical examples are constructed practice examples, not reported experimental results.

**Coverage guide:** Labs 1–4 → Q1–6, 13–18, 31–36, 46–49, 73–76;
Labs 5–7 → Q7–9, 19–21, 37–39, 50, 57–58, 77–78;
Labs 8–10 and GA-2 → Q10, 22–26, 40–42, 51–52, 59, 79–81;
Lab 11 → Q12, 27–28, 43, 53–54, 60, 82–83;
Lab 12 → Q11, 29–30, 44–45, 55–56, 61–62, 84, 101–102;
Lab 13 → Q85–100. GA-1 also appears in Q5–6, 17, 35–36, 49, 75, 106–107.
Lectures are threaded through the relevant labs and Q63–72, 103–110.

---

## Section A — Fill in the blanks: pseudocode

Fill every `___(n)___` from logic alone. Word bank above each block.

### Q1. Candidate generation, Norvig-style (Lab 1)

**Bank:** `{ len(w) + 1, 1, R[0], len(R) ≥ 2, c, letters }`

```text
function EDITS1(w):                      # one edit away from w
    splits ← [ (w[:i], w[i:]) for i in range( ___(1)___ ) ]
    deletes    ← [ L + R[___(2)___:] for L, R in splits if R ]
    transposes ← [ L + R[1] + ___(3)___ + R[2:] for L, R in splits if ___(4)___ ]
    replaces   ← [ L + ___(5)___ + R[1:] for L, R in splits if R for c in ___(6)___ ]
    inserts    ← [ L + c + R     for L, R in splits for c in letters ]
    return set(deletes + transposes + replaces + inserts)
```

<details><summary><b>Solution</b></summary>

(1) `len(w) + 1` — N+1 split points so inserts/deletes at the very end are covered.
(2) `1` (drop the first char of R). (3) `R[0]` (swap the first two chars of R).
(4) `len(R) ≥ 2` (can't transpose with only one char left — index error otherwise).
(5) `c` (replace R's first char). (6) `letters` (the alphabet set, a–z).

▸ Why generate instead of scanning the whole vocab with edit distance? ~26·len strings
instead of V full DP computations — orders of magnitude faster, and candidates not in the
vocab are thrown away by `known()` anyway. `EDITS2(w) = known(EDITS1 applied to every
EDITS1 result of w)` filtered to real words.
</details>

---

### Q2. Tuning the interpolation λs on held-out data (Lab 2)

**Bank:** `{ train, dev, test, 1.0 − λ₃, 1, <, >, counts, probabilities }`

```text
function TUNE_LAMBDAS(train, dev):
    build unigram/bigram/trigram ___(1)___ on ___(2)___ only
    best_pp ← +∞
    best ← (1/3,1/3,1/3)                 # fallback if every grid score is infinite
    for λ₃ in {0.0, 0.1, …, 1.0}:
        for λ₂ in {0.0, 0.1, …, ___(3)___}:
            λ₁ ← ___(4)___ − λ₂                       # the three must sum to ___(5)___
            pp ← PERPLEXITY( ___(6)___, λ₁, λ₂, λ₃ )
            if pp ___(7)___ best_pp:
                best_pp ← pp
                best ← (λ₁, λ₂, λ₃)
    return best
```

<details><summary><b>Solution</b></summary>

(1) counts. (2) `train` — model estimation happens only on train. (3) `1.0 − λ₃` (so λ₁ ≥ 0).
(4) `1`. (5) `1`. (6) `dev` — hyperparameters are tuned on the held-out set, never train
(overfit) and never test (leakage). (7) `<` (lower perplexity is better).

▸ A higher-order component is more specific, but not necessarily the best predictor on sparse
data. Choose the weights by dev perplexity, not a rule that λ₃ must be largest. Use integer
grid indices in actual code to avoid floating-point endpoints producing negative weights.
</details>

---

### Q3. Converting a PCFG to Chomsky Normal Form (Lab 3)

**Bank:** `{ p (the rule's original probability), 1.0, rhs, two, three, p/2 }`

Assume an epsilon-free grammar with an acyclic unit-production graph. Use a fresh auxiliary
symbol for each original long rule; combine duplicate resulting rules by summing probabilities.

```text
for each rule  A → X₁ X₂ … Xₘ   with m ≥ 3:
    create a fresh symbol B (e.g. "A_X₂")
    emit  A → X₁ B      with probability ___(1)___
    emit  B → X₂ … Xₘ   with probability ___(2)___
    recurse on B → X₂ … Xₘ
for each unit rule  A → B:
    remove it; for every rule  B → ___(3)___  add  A → rhs
               with probability  p(A→B) · p(B→rhs)
repeat until every rule has exactly ___(4)___ symbols on the right (or one terminal)
```

<details><summary><b>Solution</b></summary>

(1) `p` — the first half carries ALL of the original probability. (2) `1.0` — so the product
p·1.0 = p is preserved exactly. (3) `rhs` (whatever B expands to), with multiplied probabilities.
(4) `two` nonterminals (or exactly one terminal). This is a simplified conversion under the
stated assumptions; cyclic unit productions need unit-closure calculations, and terminals
inside longer right-hand sides need their own preterminal symbols.

▸ Why not `p/2`? Then the two-step probability becomes p²/4 — every n-ary rule is
systematically deflated, and comparisons between parses (e.g. 0.42 vs 0.30) collapse.
</details>

---

### Q4. Chu-Liu/Edmonds: finding and undoing a cycle (Lab 4)

**Bank:** `{ head, cycle, parent, CycleScore (sum of the arcs inside the cycle), currently chosen, replaced }`

```text
function DETECT_CYCLE(best_head):            # best_head[v] = v's current best head
    for each not-yet-processed non-root node:
        follow ___(1)___ pointers, tracking nodes on this walk
        stop at ROOT or an already-processed path
        a node revisited ON THIS WALK marks a ___(2)___

# during contraction, for every external arc u → v (v inside the cycle):
score′(u → C) ← score(u → v) + ___(3)___ − score of the arc ___(4)___ into v

# when expanding:
u points at the member v it originally entered; the cycle's old incoming arc
into v is ___(5)___, so the cycle becomes a tree hanging below u
```

**Mini-trace:** the graph has only ROOT, A, B, with arcs A→B=8, B→A=7,
ROOT→A=4, ROOT→B=4. Which ROOT edge survives contraction and expansion?

<details><summary><b>Solution</b></summary>

(1) `head`. (2) `cycle`. (3) `CycleScore` — the total score of the arcs currently inside
the cycle. (4) `currently chosen` (the best internal incoming arc into v). (5) `replaced`.

▸ Intuition: choosing u → v as v's head means *dismissing* v's current (in-cycle) incoming
edge — but only that edge. Everything else the cycle was "buying" stays, so u → v gets credit
of `s(u→v) + CycleScore − s(old incoming)`. Without the `− old incoming` term you'd double-count.

Mini-trace: greedy selects the A↔B cycle, score 15. Adjusted entering scores are
ROOT→A: `4+15−7=12`, ROOT→B: `4+15−8=11`. Keep ROOT→A; expansion removes B→A
and keeps A→B. Final tree ROOT→A→B has score `4+8=12`, versus 11 for the alternative.
</details>

---

### Q5. Arc-standard transition legality (GA-1 Q2)

**Bank:** `{ ROOT, non-empty, s₀ (top of stack), complete, one, buffer, SHIFT }`

```text
initial configuration:  stack = [ ___(1)___ ],  buffer = w₁ … wₙ,  A = ∅

SHIFT        : precondition: buffer is ___(2)___
               move the front of the ___(3)___ onto the top of the stack

LEFT-ARC(l)  : head = ___(4)___ , dependent = s₁ (the item below the top); POP s₁
               gold-oracle reduction condition: s₁ ≠ ___(5)___ and s₁'s subtree is ___(6)___

RIGHT-ARC(l) : head = s₁, dependent = s₀ (the top); POP s₀
               gold-oracle reduction condition: s₀'s subtree is complete

loop until buffer is empty and the stack holds only ROOT.
Invariant: every word receives exactly ___(7)___ head.
```

<details><summary><b>Solution</b></summary>

(1) `ROOT`. (2) `non-empty`. (3) `buffer`. (4) `s₀ (top of stack)` — LEFT-ARC reduces the
second stack item *under* the top item. (5) `ROOT` — ROOT can never be a dependent.
(6) `complete` (all its own dependents already attached — subtrees are built bottom-up).
(7) `one`.

▸ Both arc actions also require at least two stack items; ROOT cannot be a dependent.
At inference, guards enforce these observable structural constraints. Gold-subtree completeness
is an **oracle** condition: the classifier cannot inspect gold dependents at inference.
</details>

---

### Q6. SymSpell: the symmetric-delete index (GA-1 Q3)

**Bank:** `{ max_edit_distance (delete limit d), misspelled query, 2, insertions, deletions }`

```text
BUILD (offline, once):
    for every dictionary word w:
        for every word d obtained by deleting up to ___(1)___ characters of w:
            index[d].add(w)                    # offline index uses deletion keys only

LOOKUP:
    key ← delete up to ___(1)___ characters of the ___(2)___
    candidates ← index[key] for every such key
    keep candidates whose TRUE edit distance ≤ max_edit_distance,
    because  delete_d(w) == delete_d(x)  ⟹  editDistance(w, x) ≤ ___(3)___ · d
```

<details><summary><b>Solution</b></summary>

(1) `max_edit_distance` (d = 2 in the lab). (2) `misspelled query` — the *query* is also
reduced by deletions, which is why the method is *symmetric*. (3) `2` — both words are within
d deletions of the same key, and deleting only shortens strings, so the true distance is
bounded by d + d.

▸ Why 8–12× faster than Norvig-style generation: at lookup time there are no
replacements/insertions to expand — just dictionary hits on precomputed delete keys
(~280k keys in the lab). Edits are paid once, offline, for the whole vocabulary.
</details>

---

### Q7. Skip-gram training step (Lab 5)

**Bank:** `{ center_idx, context_idx, k (number of context words), mean, lookup }`

```text
function SKIPGRAM_STEP(center_idx, context_idx):
    h  ← W1[ ___(1)___ ]                 # a single-ROW ___(2)___ , NOT an average
    u  ← h @ W2
    ŷ  ← stable_softmax(u)
    L  ← −log( ŷ[ ___(3)___ ] + eps )    # predict the context word
    e  ← ŷ − onehot(context_idx)
    dW2 ← outer(h, e)
    dW1[center_idx] ← W2 @ e             # exactly ONE row touched
```

 Contrast with CBOW, which averages k context rows and divides their gradient by ___(4)___.

<details><summary><b>Solution</b></summary>

(1) `center_idx`. (2) `lookup`. (3) `context_idx`. (4) `k`.

▸ Skip-gram generates up to **2w pairs per centre position** (one per context word), CBOW
one when context is nonempty. Skip-gram therefore usually does more work per epoch. Its
separate predictions can help rare-word representations, but superiority is not guaranteed.
</details>

---

### Q8. Masked accuracy for POS tagging (Lab 7)

**Bank:** `{ !=, ==, &, |, sum(mask), len(y_true), sum(matches) }`

```text
function MASKED_ACCURACY(y_true, y_pred):        # ids: <PAD>=0
    mask    ← (y_true ___(1)___ 0)
    matches ← (y_pred ___(2)___ y_true) ___(3)___ mask
    return sum(matches) / ___(4)___
```

<details><summary><b>Solution</b></summary>

(1) `!=`. (2) `==`. (3) `&` (logical AND — right prediction on a real token). (4) `sum(mask)`.

▸ Unmasked accuracy counts padded positions, where the model is usually "correct" for free
(everything is PAD) — the number is inflated and meaningless. The mask must match the model's
`mask_zero=True` convention: **id 0 = PAD**. Keras propagates that mask through the Embedding
and LSTM automatically, which is why `masked_accuracy` agrees with `model.evaluate()`.
</details>

---

### Q9. RNN language-model training loop (Lab 6)

**Bank:** `{ 1:, −1:, 0:, RNN, Dense, with, ignoring }`

```text
for each batch of padded id-sequences (B, T), padded on the right:
    x ← seq[:, :−1]                    # input  = every token except the last
    y ← seq[:, ___(1)___ ]             # target = every token except the first
    h ← ___(2)___(emb(x))              # (B, T−1, units) — the FULL output sequence
    logits ← Linear(h)                 # (B, T−1, V)
    loss ← cross_entropy(logits, y)    # averaged over positions, ___(3)___ padded ones
```

<details><summary><b>Solution</b></summary>

(1) `1:` — shifted by one: position t's target is token t+1. (2) `RNN` (must return the whole
sequence, i.e. `return_sequences=True` equivalent). (3) `ignoring` (mask-aware loss; padded
positions contribute nothing).

▸ An unpadded length-T sequence gives T−1 supervised predictions through the same recurrent
weights. A fixed-window model has a truncated context. An RNN can use longer history, but
lower test perplexity is an experimental result, not a guarantee of the architecture.
</details>

---

### Q10. Mini-Transformer sentence classifier (Lab 10)

**Bank:** `{ EncoderBlock, masked, mean, sum, 1, 2, 4, concatenated, added }`

```text
x ← Embedding(ids) + PE[:T]                 # positional encoding is ___(1)___ to embeddings
repeat 2 times:  x ← ___(2)___(x)           # LN(x + Drop(MHA(x))), then LN(x + Drop(FFN(x)))
mask ← valid_token_mask[..., None]          # (B,T,1), broadcast over hidden features
pooled ← (x · mask).___(3)___(dim=1) / mask.sum(dim=1).clamp(min= ___(4)___ )
                                            # ___(5)___ pooling over REAL tokens only
logits ← Linear( ___(6)___ )(pooled)        # SST-2 sentiment heads
```

<details><summary><b>Solution</b></summary>

(1) `added` (not concatenated). (2) `EncoderBlock`. (3) `sum`. (4) `1` (avoid ÷0 for an
all-pad row). (5) `masked` mean. (6) `2` (binary classes).

▸ Without the mask, pooling includes padded positions. Their hidden states need not be zero
even when the PAD embedding is zero, because positional encodings and attention can change them.
</details>

---

### Q11. Expert capacity and dropped tokens (Lab 12)

**Bank:** `{ capacity_factor (cf), k, N, max, min, T · k, N · k }`

```text
capacity ← int( ___(1)___ · T · ___(2)___ / ___(3)___ )    # per expert, per batch
for expert i:  overflow_i ← ___(4)___(0, count_i − capacity)
dropped_fraction ← Σ overflow_i / ___(5)___
```

<details><summary><b>Solution</b></summary>

(1) `capacity_factor`. (2) `k` (each token demands k expert slots). (3) `N`. (4) `max`.
(5) `T · k` (total expert-slot demand of the batch).

▸ Capacity grows with cf and k and shrinks as N grows, apart from floor-rounding effects.
Overflow drops a token-to-expert assignment: another selected expert may still process that
token when k > 1. If all its assignments drop, only its residual path remains. In Lab 12,
Task 4 measures hypothetical overflow from recorded routings, without changing inference.
Lab sanity check: T=6, k=1, N=3, cf=1 → capacity = 2;
routing [0,0,0,1,2,2] → counts [3,1,2] → overflow 1 → dropped = 1/6 ≈ 0.167.
</details>

---

### Q12. Retrieve-then-read open-domain QA (Lab 11)

**Bank:** `{ TF-IDF, cosine, question, passage, reader, retriever, BM25 }`

```text
passages ← split the corpus
for each question:
    score each passage with ___(1)___ similarity between ___(2)___ vectors
    keep the top-k passages
    run the BERT span ___(3)___ on each (question, passage) pair
    return the span with the highest ___(4)___ score across all k passages
```

<details><summary><b>Solution</b></summary>

(1) `cosine`. (2) `TF-IDF` (query and passage each become sparse TF-IDF vectors).
(3) `reader`. (4) `reader` — the span's `start_logits[s] + end_logits[e]` decides the final
answer, NOT the retriever score: retrieval only proposes candidates. This is the lab's simple
selection rule; raw reader logits across different passages are not necessarily calibrated.

▸ Failure mode to know: if the retriever never surfaces the passage containing the answer,
the reader can't fix it — retrieval recall is the system's ceiling. That's why k > 1.
</details>

---

## Section B — Find the error and fix it

For each snippet, name the error, give corrected logic, and explain the consequence.
Unless a fixed count is stated, there may be several errors.

### Q13. An edit-distance table that always says zero (Lab 1)

```text
D[i,0] ← 0; D[0,j] ← 0
cost ← 1 if a[i−1] == b[j−1] else 0
D[i,j] ← max(D[i−1,j]+1, D[i,j−1]+1, D[i−1,j−1]+cost)
return D[0,0]
```

Find four errors. What should `distance("", "cat")` return?

<details><summary><b>Solution</b></summary>

1. Boundary costs must be `D[i,0]=i`, `D[0,j]=j`.
2. Substitution cost is **0 for equal characters, 1 otherwise**.
3. Choose `min`, not `max`: this is the cheapest edit sequence.
4. Return `D[len(a),len(b)]`, not the initial cell.

The empty-string test returns **3**, because three insertions are needed.
</details>

### Q14. A corrector that favours unlikely words (Lab 1)

```text
score(c) ← P(typo | c) / P(c)
return argmax_c score(c)
```

Fix the score and express it in log space. What happens if a candidate has prior zero?

<details><summary><b>Solution</b></summary>

Use `P(c) × P(typo|c)`, or `log P(c) + log P(typo|c)`.
Dividing by the prior rewards rare words, contrary to Bayes' rule. A zero prior makes the
candidate impossible under the correct score; smoothing over the model's candidate vocabulary
can give it positive mass. The omitted denominator `P(typo)` is constant across candidates.
</details>

### Q15. A smoothed distribution whose mass is wrong (Lab 2)

```text
P(w|h) ← (C(h,w)+k) / (C(h)+k)
```

Assume V possible next tokens and `C(h)=Σ_w C(h,w)`. Fix the denominator and justify it.

<details><summary><b>Solution</b></summary>

The denominator is `C(h)+kV`. Adding k to **each of V outcomes** adds kV total mass.
The incorrect probabilities sum to `(C(h)+kV)/(C(h)+k)`, greater than 1 when V>1 and k>0.
For an unseen history and k>0, the corrected distribution is uniform: `1/V`.
</details>

### Q16. A CKY recogniser masquerading as a best parser (Lab 3)

```text
for every split k of inclusive span [i,j]:
    for A → B C:
        if B in chart[i,k] and C in chart[k,j]:
            chart[i,j].add(A)
return any category in chart[0,n−1]
```

Assume lexical cells are already initialised and grammar is CNF. What must change to return
the highest-probability parse rooted at S?

<details><summary><b>Solution</b></summary>

- For inclusive spans, use children `[i,k]` and `[k+1,j]`; the original overlaps token k.
- Store a **best score for each category in each cell**, not only set membership.
- Candidate score is `P(A→BC) × best(B,i,k) × best(C,k+1,j)`; maximise over rules/splits.
- Save winning rule/split backpointers and reconstruct the S tree.
- Accept only if S spans the whole sentence, not merely any category.

A recogniser answers whether a parse exists; a Viterbi parser also scores and reconstructs it.
</details>

### Q17. Dependency-path BFS gets stuck below the subject (Lab 3)

```text
queue ← [subject]
while queue not empty:
    t ← pop_front(queue)
    for neighbour in children(t): queue.push(neighbour)
```

Why can this miss the object? Give corrected neighbour selection and traversal logic.

<details><summary><b>Solution</b></summary>

The path can go **up to a common head, then down**. Use undirected neighbours:
`children(t) ∪ {head(t)}`. Maintain a visited set, mark on enqueue, and store predecessor
pointers; stop when the destination is reached and backtrack. Ignore the root's self-head.
BFS yields a shortest path by edge count in this unweighted graph.
</details>

### Q18. Perceptron updates make the wrong parse stronger (Lab 4)

```text
pred ← best_tree(scores(w))
w ← w + η * (features(pred) − features(gold))
```

Fix it. If a feature occurs once in gold and three times in prediction, what is its update?

<details><summary><b>Solution</b></summary>

Use `w += η*(Φ(gold)−Φ(pred))`, normally only on a mistaken prediction.
The feature's update is `η*(1−3)=−2η`. This reduces the reward for a feature overused by the
wrong tree. Tree features sum arc-feature counts; they are not just sets of feature names.
</details>

### Q19. Stable softmax across the wrong dimension (Lab 5)

`x` has shape `(B,V)`:

```python
e = np.exp(x - x.max(axis=1))
p = e / e.sum(axis=0)
```

Fix both reduction/broadcasting problems.

<details><summary><b>Solution</b></summary>

```python
e = np.exp(x - x.max(axis=1, keepdims=True))
p = e / e.sum(axis=1, keepdims=True)
```

Keep the reduced axis for subtraction/division to broadcast correctly. Normalise **over
vocabulary per example**, not over the batch. Each row sums to 1. Subtracting a constant
from a row preserves its softmax while avoiding exponential overflow.
</details>

### Q20. CBOW silently loses a repeated word's gradient (Lab 5)

For `context=[2,2,5]`, each context occurrence contributes `dh/3`:

```python
dW1[context] = dh / len(context)
```

Why is replacing `=` with NumPy advanced-indexing `+=` still unsafe for duplicates?

<details><summary><b>Solution</b></summary>

Occurrences of id 2 must **accumulate**: its row needs `2*dh/3`; row 5 needs `dh/3`.
NumPy's buffered advanced indexing may not accumulate repeated indices with `+=`.

```python
dW1 = np.zeros_like(W1)
np.add.at(dW1, context, dh / len(context))
```

A simple loop `for idx in context: dW1[idx] += dh/len(context)` also works. Compute all
gradients using the old W2 before updating either parameter matrix.
</details>

### Q21. A tagger reports 98% but fails on real words (Lab 7)

```text
predicted_tags ← argmax(probabilities, axis=1)     # probabilities: (B,T,C)
accuracy ← count(predicted_tags == labels) / (B*T)
```

Fix the axis and denominator, and explain the suspicious accuracy.

<details><summary><b>Solution</b></summary>

Use `argmax(..., axis=-1)` to get shape `(B,T)`. With PAD label 0:
`valid=(labels!=0)` and `accuracy=sum((pred==labels)&valid)/sum(valid)`.
Padding-heavy batches can inflate unmasked accuracy. Mask the **loss as well as the metric**.
If a batch has no valid labels, skip its metric contribution or define an explicit safe rule.
</details>

### Q22. Teacher forcing leaks the answer (Lab 8)

For target tokens `a,b,EOS`:

```text
decoder_input  ← [a,b,EOS]
decoder_target ← [a,b,EOS]
```

Correct both arrays. Why can the broken setup have low training loss but bad generation?

<details><summary><b>Solution</b></summary>

`decoder_input=[BOS,a,b]`; `decoder_target=[a,b,EOS]`.
Each step predicts the **next** token, not its current input. With identical arrays the model
can learn to copy the supplied target, which will not be available at inference. This bug is
different from normal exposure bias (gold past during training versus generated past at test).
</details>

### Q23. Greedy decoding accumulates a multi-hot input (Lab 8)

```python
next_id = probs.argmax()
target_seq[0, 0, next_id] = 1.0
# target_seq still contains the previous token's 1
```

Fix the input update. What else must be carried between calls to an LSTM decoder?

<details><summary><b>Solution</b></summary>

```python
target_seq.fill(0.0)
target_seq[0, 0, next_id] = 1.0
states = [new_h, new_c]
```

The next input must be one-hot, not all generated tokens combined. Carry the returned hidden
and cell states; resetting them every step discards decoder history. Encode the source once,
stop on EOS, and keep a maximum-length guard.
</details>

### Q24. Beam search ranks the worst hypotheses first (Lab 8 / GA-2)

```text
new_score ← old_score + probability(next_token)
candidates.sort(ascending by score)
live ← first k candidates
```

Fix scoring and ranking. Should EOS hypotheses be expanded again?

<details><summary><b>Solution</b></summary>

Add **log probability**, then keep the **largest** scores. Log probabilities are usually
negative: −1 is better than −5. Do not expand finished EOS hypotheses; store them separately
or explicitly preserve them without appending tokens. Apply the chosen length penalty
consistently when comparing final hypotheses. Beam search remains approximate.
</details>

### Q25. BLEU is computed on invalid label ids (Lab 9)

```text
predictions ← argmax(teacher_forced_logits)
references ← tokenizer.decode(labels)       # contains −100
BLEU(predictions, references)
```

What must change to evaluate actual translation quality?

<details><summary><b>Solution</b></summary>

Generate translations from source-only inputs (`predict_with_generate=True` with the lab's
Seq2SeqTrainer setup). Replace −100 in a **decoding copy** of labels with `pad_token_id`;
decode predictions and references with special tokens removed. For the lab's Evaluate
SacreBLEU interface, references are nested **per prediction**, e.g. `[[ref1],[ref2]]`.
Teacher-forced argmax sees gold history and is not free-running translation.
</details>

### Q26. Attention masks look right but change nothing (Lab 10)

```text
scores ← QKᵀ / d_model
weights ← softmax(scores, over queries)
weights[padding_keys] ← 0
output ← V @ weights
```

Fix four conceptual errors.

<details><summary><b>Solution</b></summary>

1. Divide by `sqrt(d_k)`, the per-head key dimension's square root.
2. Softmax over **keys**, the last axis of `(B,h,Tq,Tk)`.
3. Mask forbidden score entries to −∞ (or a suitable large negative value) **before** softmax.
4. Use `output=weights @ V`.

Post-softmax zeroing without renormalisation reduces row sums. Ensure every normal query
has at least one valid key; an all-masked row needs explicit safe handling.
</details>

### Q27. QA chooses an impossible span (Lab 11)

```text
s ← argmax(start_logits over every input token)
e ← argmax(end_logits over every input token)
return decode(tokens[s:e])
```

Explain three ways this can fail and give valid selection logic.

<details><summary><b>Solution</b></summary>

It may choose question/special tokens, choose `e<s`, or omit the end token in an exclusive
slice. Search context-only pairs with `s≤e` and `e−s+1≤max_answer_len`; maximise
`start_logits[s]+end_logits[e]`; decode `tokens[s:e+1]`. For SQuAD2, also compare a null score
at CLS using a threshold chosen on dev data. Tokenizer sequence ids/offsets are safer than
assuming every model uses BERT's separator layout.
</details>

### Q28. B³ accidentally merges two people named Alex (Lab 11)

```text
mention_id ← mention.text
mention_to_cluster[mention_id] ← cluster
```

What is the hidden assumption? How do you repair it without changing the B³ formula?

<details><summary><b>Solution</b></summary>

Mention strings are **not unique identities**. Two occurrences of “Alex” can be different
mentions and even different entities. Use `(document_id,start_offset,end_offset)` as the id,
with matching token/character conventions for gold and system. Keep surface text for display.
Then compute intersections and denominators over mention ids. String-only classroom examples
work only when each string uniquely identifies an occurrence.
</details>

### Q29. Top-1 gating freezes the router (Lab 12)

```text
kept ← keep_only_largest_logit(logits); all other entries ← −∞
gates ← softmax(kept)
y ← selected_gate * selected_expert(x)
```

Training uses task loss only. Why can experts learn while router weights do not? Fix it in
the Switch style without running extra experts.

<details><summary><b>Solution</b></summary>

With one finite logit, the selected gate is identically **1**. Its derivative is zero;
hard expert selection supplies no ordinary gradient either. Selected experts still receive
task gradients, so reasonable accuracy does not prove that routing learned.

Switch computes `p=softmax(all_logits)`, chooses `i=argmax(p)`, and uses
`y=p[i]*Expert_i(x)` **without renormalising p[i] to 1**. The selected probability remains
differentiable with respect to router logits. A separate differentiable auxiliary loss can
also train the otherwise-stuck router; the task-only assumption matters.
</details>

### Q30. A global capacity calculation hides overflow (Lab 12)

```text
counts ← count expert assignments across the entire test set
capacity ← floor(cf * total_test_tokens * k / N)
overflow ← Σ_i max(0, counts[i] − capacity)
```

Repair it, including the final dropped-fraction denominator.

<details><summary><b>Solution</b></summary>

For **each batch b**, calculate `cap_b=floor(cf*T_b*k/N)` and count that batch's assignments.
Sum `max(0,count_bi−cap_b)` over experts and batches. Divide by `Σ_b T_b*k`, not the number
of batches or experts. An expert's idle capacity in one batch cannot compensate for overflow
in another. With top-k, flatten all k assignments when counting demand.
</details>

---

## Section C — Logical questions: why and what if?

### Q31. Is a valid dictionary word necessarily the intended word? (Lab 1)

A fallback corrector returns the input immediately when it is in the vocabulary. Can it fix
“I went too school”? What extra information would help?

<details><summary><b>Solution</b></summary>

No: “too” is a valid word, a **real-word error**. A known-word-first fallback does not consider
“to”. Score candidate substitutions in sentence context using an n-gram or contextual LM,
alongside an error model. Don't replace every uncommon word indiscriminately; precision matters.
</details>

### Q32. Does a zero trigram component force infinite perplexity? (Lab 2)

`λ3=0.6, λ2=0.3, λ1=0.1`, with `P3=0, P2=0.2, P1=0.05`. Explain, without just saying
“smoothing fixes it,” whether this prediction is impossible.

<details><summary><b>Solution</b></summary>

The mixture is `0.6*0+0.3*0.2+0.1*0.05=0.065>0`. The lower-order components save it.
Only a **zero final mixture probability** makes that event's negative log-likelihood infinite.
Interpolation does not automatically handle a word outside every component's vocabulary;
use a consistent UNK policy or suitable smoothing.
</details>

### Q33. Why not choose the smoothing k with the lowest training perplexity? (Lab 2)

<details><summary><b>Solution</b></summary>

Training measures fit to already-seen events and tends to favour insufficient smoothing.
Tune k on dev data to estimate generalisation to unseen events, then evaluate once on test.
Fit vocabulary/counts on train, mapping later unseen words with a defined UNK policy.
Repeatedly choosing k from test scores turns the test set into a tuning set.
</details>

### Q34. Can a valid dependency tree have several ROOT children? (Lab 4)

Distinguish an arborescence rooted at an artificial ROOT from the usual single-root-token
dependency convention. Does ordinary Chu-Liu/Edmonds enforce the second convention?

<details><summary><b>Solution</b></summary>

A rooted arborescence can give artificial ROOT several outgoing arcs while maintaining one
incoming arc per other node and no cycles. Many dependency datasets additionally require
**exactly one word attached directly to ROOT**. Unconstrained CLE does not impose that.
Enforce it explicitly, for example by trying each possible root child with the other ROOT
arcs forbidden and keeping the best feasible tree.
</details>

### Q35. Why is greedy POS tagging different from Viterbi? (GA-1)

Can “pick the most likely tag now” discard the globally best tag sequence?

<details><summary><b>Solution</b></summary>

Yes. A locally weaker tag can enable much better later transitions/emissions. Viterbi keeps
the best prefix **for each sufficient state**, then combines future evidence before selecting
a final path. For a first-order HMM the state is the last tag; for the assignment's second-order
HMM it is the last **two** tags. Keeping only one prefix overall is greedy, not Viterbi.
</details>

### Q36. Why must arc-standard reductions wait for dependents? (GA-1)

Suppose `s1` has an unattached right dependent still in the buffer. What goes wrong if the
oracle LEFT-ARCs and removes `s1` immediately?

<details><summary><b>Solution</b></summary>

After removal, `s1` cannot return to the stack to attach that dependent. The gold tree becomes
unreachable under this transition system. A gold oracle reduces only when the dependent's
subtree is complete. At inference gold dependents are unknown: a learned policy approximates
these decisions, while structural legality guards prevent basic invalid actions.
</details>

### Q37. Does averaging word embeddings preserve word order? (Lab 5)

Compare “dog bites man” and “man bites dog” using BoW or averaged static embeddings.

<details><summary><b>Solution</b></summary>

They have identical counts and the same average of static word vectors. Neither representation
encodes who bit whom. A sequence model or positional/contextual representation can distinguish
the order. Dense embeddings improve lexical similarity, but averaging them does not add order.
</details>

### Q38. Must an RNN LM beat an n-gram LM? (Lab 6)

State an architectural advantage and two reasons it might still lose on a test set.

<details><summary><b>Solution</b></summary>

Its recurrent state can summarise history beyond a fixed n-gram window, with shared parameters.
But poor optimisation/insufficient data, an undersized model, overfitting, or a mismatched domain
can outweigh that advantage. It also has finite state and may forget distant information.
Compare under the same tokenisation, split, vocabulary/UNK policy, and prediction-count rules.
</details>

### Q39. Why is a BiLSTM valid for tagging but suspect for a next-token LM? (Lab 7)

<details><summary><b>Solution</b></summary>

Offline POS tagging may use the whole observed sentence, including right context. Autoregressive
next-token prediction may use only previous tokens. If the backward direction sees the target
or later text, evaluation leaks information unavailable at generation time. Bidirectionality is
not intrinsically wrong; it must match which evidence the task legally provides.
</details>

### Q40. Can beam search fix a bad translation model? (Lab 8 / GA-2)

Does increasing beam width guarantee better BLEU?

<details><summary><b>Solution</b></summary>

No. It searches the model's distribution more broadly, but the model can assign high scores
to wrong translations. Higher likelihood need not mean higher BLEU; length bias and imperfect
penalties can even make larger beams worse. Beam width 1 matches greedy only under matching
scoring, tie-breaking, EOS handling, and stopping rules.
</details>

### Q41. What exactly causes the seq2seq bottleneck? (Lab 8 / NMT lecture)

How does encoder-decoder attention change access to the source?

<details><summary><b>Solution</b></summary>

Without attention, all source information must pass through fixed-size final encoder states.
With attention, each decoding step forms a context vector from **all encoder states**, selecting
different source information as needed. This shortens information paths; it does not remove
the need for training or guarantee correct alignment.
</details>

### Q42. Why does a scratch Transformer versus pretrained BERT comparison not isolate architecture? (Lab 10)

<details><summary><b>Solution</b></summary>

Both already use Transformer attention. They also differ in pretraining, parameter count,
depth, training budget, and potentially pooling and optimisation. The result shows a practical
system comparison, not the causal effect of architecture alone. Compare matched models with
and without pretraining to investigate pretraining more directly.
</details>

### Q43. B³ precision is 1 but recall is low. Diagnose it. (Lab 11)

What is the opposite error pattern?

<details><summary><b>Solution</b></summary>

Pure but fragmented system clusters: an entity's mentions have been split across clusters.
The opposite is excessive **merging** of different entities: high recall but low precision.
Singleton predictions give precision 1, but their recall depends on gold cluster sizes; it
is not necessarily zero. Check missed/spurious mentions as well as linking errors.
</details>

### Q44. Why can a globally balanced MoE still drop tokens? (Lab 12)

<details><summary><b>Solution</b></summary>

Capacity is per expert **per batch**; balanced totals hide bursty assignments. Floor rounding
can also make total capacity smaller than demand. With k>1, balanced first-choice usage does
not imply balanced counts across all selected experts. More capacity reduces overflow but
costs buffer memory and can waste compute/communication resources.
</details>

### Q45. Does every expert become a topic specialist? (Lab 12)

How would you distinguish real topic specialisation from a universally popular expert?

<details><summary><b>Solution</b></summary>

There is no guarantee. Inspect per-topic routing distributions against overall usage, not just
each topic's favourite expert. If the same expert gets 40% of every topic, that is popularity,
not topic-specific routing. Top-token lists may instead reveal lexical/syntactic patterns.
Compare neighbouring-token agreement to `Σ_i u_i²` and exclude cross-article neighbours.
</details>

---

## Section D — Numerical questions and hand traces

Show intermediate steps. Tiny examples test whether you can execute the algorithm.

### Q46. Prior versus typo plausibility (Lab 1)

Candidate A has prior 0.08 and distance 2; B has prior 0.03 and distance 1.
Use `P(w|c)=0.95^(distance²)`. Which wins? Is the nearest candidate always best?

<details><summary><b>Solution</b></summary>

`score(A)=0.08*0.95^4=0.0651605`; `score(B)=0.03*0.95=0.0285`. **A wins** among these
candidates because its larger prior outweighs the distance penalty. `0.95^4=0.81450625`.
A staged candidate generator might never compare A if it stops once distance-1 candidates
exist; candidate generation and ranking are separate design choices.
</details>

### Q47. Add-k, unseen histories, and normalisation (Lab 2)

V=5, k=0.5, and next-token counts after h are `[4,2,0,0,0]`.
Compute all five probabilities, their sum, and the result for a wholly unseen history.

<details><summary><b>Solution</b></summary>

Denominator `6+0.5*5=8.5`. Probabilities are
`[4.5,2.5,0.5,0.5,0.5]/8.5 = [9,5,1,1,1]/17`.
Their sum is `17/17=1`. For an unseen history each outcome is `0.5/2.5=0.2`.
</details>

### Q48. Corpus perplexity is not an average of sentence perplexities (Labs 2, 6)

Sentence A: total log₂ probability −4 over 2 predictions.
Sentence B: total log₂ probability −12 over 3 predictions.
Find each sentence's PP and the corpus PP.

<details><summary><b>Solution</b></summary>

`PP_A=2^(4/2)=4`; `PP_B=2^(12/3)=16`.
Corpus `PP=2^((4+12)/(2+3))=2^3.2≈9.1896`, **not** `(4+16)/2=10`.
Aggregate log loss and valid-token count before exponentiating. The supplied counts already
include every predicted boundary token, so do not add EOS a second time.
</details>

### Q49. Viterbi beats the locally best first tag (GA-1)

Two words, tags N/V, first-order HMM. Ignore EOS transitions.

| Quantity | N | V |
|---|---:|---:|
| P(first tag) | 0.6 | 0.4 |
| P(word1\|tag) | 0.5 | 0.5 |
| P(word2\|tag) | 0.1 | 0.9 |

Transitions: N→N=0.8, N→V=0.2, V→N=0.1, V→V=0.9.
Compute the best path and show why greedy fails.

<details><summary><b>Solution</b></summary>

First-position scores: N=0.3, V=0.2. At position 2:

- End N: `max(0.3*0.8,0.2*0.1)*0.1=0.024`, predecessor N.
- End V: `max(0.3*0.2,0.2*0.9)*0.9=0.162`, predecessor V.

Viterbi returns **V,V**. Greedy starts N, then chooses V (`0.2*0.9 > 0.8*0.1`), reaching
only .054. Full path scores: NN=.024, NV=.054, VN=.002, VV=.162.
</details>

### Q50. One CBOW update by hand (Lab 5)

Let h=`[1,2]`, predicted distribution=`[0.2,0.5,0.3]`, target index=1.
Find e and dW2. If dh=`[0.6,−0.3]` and context ids are `[0,2,2]`, find nonzero dW1 rows.

<details><summary><b>Solution</b></summary>

`e=[0.2,−0.5,0.3]`.

```text
dW2 = outer(h,e) = [[0.2, −0.5, 0.3],
                    [0.4, −1.0, 0.6]]
dW1[0] = dh/3   = [0.2, −0.1]
dW1[2] = 2*dh/3 = [0.4, −0.2]
```

Other rows are zero. Gradients accumulate for repeated id 2. SGD subtracts learning-rate
times these gradients; it does not add them.
</details>

### Q51. Greedy versus beam width two (Lab 8)

First token: A=.6, B=.4. Second token: from A, EOS=.45 and X=.55;
from B, EOS=.9 and X=.1. Stop after two generated tokens; compare raw probability, no length
penalty. Does greedy find the most probable two-step path?

<details><summary><b>Solution</b></summary>

Greedy takes A then X, probability `.6*.55=.33` (unfinished).
Beam width 2 first keeps A and B, then evaluates:
A→X=.33, A→EOS=.27, B→EOS=.36, B→X=.04.
The highest-probability two-step path is **B→EOS**, which greedy discarded at step one.
Beam width two retains it and reaches the better completed hypothesis.
Always specify how completed and unfinished paths are compared at a length limit.
</details>

### Q52. Masked attention with easy arithmetic (Lab 10)

One query has raw dot products `[0, log(3), 99]`, d_k=1, and key mask `[1,1,0]`.
Value vectors are `[2,0]`, `[0,4]`, `[100,100]`. Compute weights and output.

<details><summary><b>Solution</b></summary>

Scores after masking: `[0,log(3),−∞]`. Exponentials `[1,3,0]` give weights `[.25,.75,0]`.
Output `.25*[2,0]+.75*[0,4]=[0.5,3]`. The huge third raw score has no effect because it is
masked **before** softmax. Here `sqrt(d_k)=1`, so scaling changes nothing.
</details>

### Q53. B³ after one entity is split (Lab 11)

Gold clusters: `{a,b}`, `{c,d}`. System: `{a}`, `{b}`, `{c,d}`.
All ids denote distinct mention occurrences. Calculate macro mention-averaged P, R, F1.

<details><summary><b>Solution</b></summary>

For a and b: P=1, R=1/2. For c and d: P=1, R=1.
`P=1`, `R=(.5+.5+1+1)/4=.75`, `F1=2*1*.75/1.75=6/7≈.8571`.
Compute the harmonic mean of **averaged P and R**, not the mean of per-mention F1s.
</details>

### Q54. Repeated tokens in QA F1 (Lab 11)

After normalisation, prediction is `"red red blue"`, gold is `"red blue blue blue"`.
Find EM, overlap, precision, recall, and token F1.

<details><summary><b>Solution</b></summary>

EM=0. Multiset overlap is `min(2,1)+min(1,3)=2`, not the number of shared token types
used with set-sized denominators. P=2/3, R=2/4=1/2, F1=`2*(2/3)*(1/2)/(7/6)=4/7≈.5714`.
Use Counter intersections so repetitions count correctly.
</details>

### Q55. Load-balancing loss between uniform and collapse (Lab 12)

N=4, first-choice fractions `f=[.5,.25,.25,0]`, average full-softmax probabilities
`P=[.4,.3,.2,.1]`. Compute the unweighted auxiliary loss and total loss when task loss=.8,
alpha=.1. Which expert gets the largest coefficient in the auxiliary gradient w.r.t. P?

<details><summary><b>Solution</b></summary>

`L_lb=4*(.5*.4+.25*.3+.25*.2+0*.1)=4*.325=1.3`.
Total `.8+.1*1.3=.93`. Treating f as fixed, `∂L_lb/∂P_i=N*f_i=[2,1,1,0]`.
Expert 0 has the largest coefficient, penalising additional probability mass on it. The
softmax couples logits, so gradients w.r.t. logits are not simply these four numbers.
</details>

### Q56. Top-2 capacity counts assignments, not unique tokens (Lab 12)

T=4, N=4, k=2, cf=1. Routes are `[[0,1],[0,1],[0,2],[0,3]]`.
Find capacity, counts, overflow, dropped-assignment fraction, and how many tokens lose every
expert assignment if expert 0 keeps its first two assignments.

<details><summary><b>Solution</b></summary>

Capacity `floor(1*4*2/4)=2`. Counts `[4,2,1,1]`; overflow `[2,0,0,0]`.
Dropped fraction `2/(4*2)=.25`. **Zero tokens lose every assignment**: tokens 3 and 4 still
reach experts 2 and 3. Distinguish dropping an assignment from dropping an entire token.
</details>

---

## Section E — Predict outputs, shapes, and invariants

### Q57. Boundary contexts (Lab 5)

For `[a,b,c,d]` with context window radius 2, list all CBOW `(context,target)` examples and
the total number of skip-gram pairs. Exclude the centre and clip at sentence boundaries.

<details><summary><b>Solution</b></summary>

`([b,c],a)`, `([a,c,d],b)`, `([a,b,d],c)`, `([b,c],d)`.
Four CBOW examples, but `2+3+3+2=10` directed skip-gram `(centre,context)` pairs.
No wrapping negative indices into the end of the sentence and no cross-sentence contexts.
</details>

### Q58. Sentiment versus tagger shapes (Lab 7)

B=3, T=6, embedding size 10, LSTM hidden size 8, five real POS tags plus PAD.
Give embedding, sentiment LSTM, tagging LSTM, tagging logits, and concatenated BiLSTM shapes.

<details><summary><b>Solution</b></summary>

- Embedding: `(3,6,10)`.
- Sentiment LSTM, final output only: `(3,8)`; sigmoid head `(3,1)`.
- Tagging LSTM with full sequence: `(3,6,8)`.
- POS logits: `(3,6,6)` (five tags plus PAD class).
- BiLSTM, 8 units **per direction**, concatenation: `(3,6,16)`.

Sparse labels have shape `(3,6)`, not one-hot `(3,6,6)`.
</details>

### Q59. Cross-attention has two sequence lengths (Lab 10 / GA-2)

B=2, h=4, d_model=32, decoder length=5, encoder length=7. Give shapes of Q, K, V after
head-splitting, scores, output per head, merged output, and a source padding mask.

<details><summary><b>Solution</b></summary>

`d_k=32/4=8`. Q=`(2,4,5,8)`, K=V=`(2,4,7,8)`.
Scores/weights=`(2,4,5,7)`; per-head output=`(2,4,5,8)`; merged=`(2,5,32)`.
Source key mask can be `(2,1,1,7)`. The output length follows the **queries** (decoder),
not the keys (encoder). The values' feature dimension is assumed to be 8 here.
</details>

### Q60. Span constraints versus independent argmax (Lab 11)

Context-only positions 0,1,2 have start logits `[5,0,4]`, end logits `[0,6,7]`.
Maximum answer length is 2. Which span wins? Does unrestricted independent argmax agree?

<details><summary><b>Solution</b></summary>

Allowed scores: (0,0)=5, (0,1)=11, (1,1)=6, (1,2)=7, (2,2)=11.
There is a tie between **(0,1)** and **(2,2)**; specify tie-breaking.
Independent argmax selects (0,2), score 12, but that span has length 3 and is forbidden.
This shows why valid joint span search matters even when `s≤e` is satisfied.
</details>

### Q61. Noisy top-1 versus Switch top-1 (Lab 12)

At evaluation, logits are `[log(2),0]`. Predict gates for (a) keep-top-1 then softmax,
(b) full softmax then retain the largest probability. What are the selected-gate derivatives
with respect to the first logit, locally away from a selection boundary?

<details><summary><b>Solution</b></summary>

(a) `[1,0]`, derivative 0. (b) `[2/3,0]`, derivative `(2/3)*(1−2/3)=2/9`.
Both run only expert 0, but their weights and router gradient paths differ. Switch's sparse
gate row need **not** sum to 1: it sums to the selected full-softmax probability.
</details>

### Q62. Router movement measured with an alias (Lab 12)

```python
before = router.w_gate.weight
train_model(model)
movement = (router.w_gate.weight - before).norm()
```

Predict the reported movement and repair the experiment.

<details><summary><b>Solution</b></summary>

Under normal in-place optimiser updates it reports **0**, even if the router learned:
`before` refers to the same parameter. Snapshot with
`before=router.w_gate.weight.detach().clone()` before training. Compare the trained weights
to that snapshot after training. Zero movement is evidence only if the measurement is valid.
</details>

---

## Section F — MCQ and true/false, with reasons

### Q63. Which operation changes a row's softmax? (Lab 5 / Lab 10)

A. Subtracting its maximum. B. Adding 10 to every entry.
C. Multiplying every entry by 2. D. Subtracting its mean.

<details><summary><b>Solution</b></summary>

**C**, generally. Additive row constants cancel between numerator and denominator.
Multiplication changes relative logit gaps and sharpens the distribution (unless, for
example, all logits are equal). This is related to temperature: `softmax(z/τ)`.
</details>

### Q64. “BLEU measures whether a translation is factually correct.” True or false?

<details><summary><b>Solution</b></summary>

**False.** BLEU uses modified n-gram precision against references and a brevity penalty.
It can miss meaning changes and penalise valid paraphrases. It is useful for system-level
comparison, but is neither a factual verifier nor a perfect sentence-quality measure.
</details>

### Q65. “Replacing masked attention logits with zero removes those keys.” True or false?

<details><summary><b>Solution</b></summary>

**False.** `exp(0)=1`, so those keys still get weight. Use −∞ or an appropriate large negative
mask before softmax, with an explicit policy for any all-masked query row.
</details>

### Q66. Which pretraining objective best matches each architecture? (Pretraining lecture)

Match GPT, BERT, T5 to: (i) masked-token reconstruction, (ii) causal next-token prediction,
(iii) encoder-decoder span corruption.

<details><summary><b>Solution</b></summary>

GPT→ii; BERT→i; T5→iii. Original BERT also used next-sentence prediction.
The objective controls what context is visible and what the model predicts; an encoder's
bidirectional MLM is not automatically a left-to-right generator.
</details>

### Q67. “Every anaphoric link is coreference.” True or false? (Coref lecture)

<details><summary><b>Solution</b></summary>

**False.** An expression may depend on earlier context without denoting the same entity:
“We attended a concert. The tickets were expensive.” Tickets are related to the concert,
not identical to it (**bridging**). Expletive “it” in “It is raining” has no entity antecedent.
</details>

### Q68. Which metric suits which task?

Match spelling correction, LM, dependency parsing, MT, coreference, extractive QA to suitable
metrics. Name a denominator or evaluation trap for any two.

<details><summary><b>Solution</b></summary>

| Task | Suitable metric |
|---|---|
| Spelling | Correction accuracy, precision/recall of edits |
| LM | Perplexity / mean token NLL |
| Dependency parsing | UAS, LAS |
| MT | Corpus BLEU, with its limitations |
| Coreference | B³; also MUC and CEAF |
| Extractive QA | Normalised EM and token F1 |

Traps: compare LM perplexities only under compatible tokenisation/protocols; exclude padding
from token metrics; UAS ignores relation labels, LAS requires both head and label; multiple
QA golds use the best matching reference, not their mean for each prediction.
</details>

### Q69. “Doubling attention heads doubles projection parameters at fixed d_model.” True or false?

<details><summary><b>Solution</b></summary>

**False** for standard MHA with fixed total projection widths. Wq/Wk/Wv/Wo remain
`d_model × d_model`, roughly `4*d_model²` weights plus biases. More heads split that same
width more finely, so each head is narrower. Attention-weight storage can still change with h.
</details>

### Q70. “MoE always activates all parameters for every token.” True or false?

<details><summary><b>Solution</b></summary>

**False** for sparse top-k MoE. Only k of N experts process a token, plus the shared backbone
and router. All expert weights still need storage, and dispatch/communication can be expensive.
Parameter capacity and active compute are different quantities.
</details>

### Q71. “Balanced hard routing f implies L_lb=1 regardless of P.” True or false? (Lab 12)

Use the lab formula `N*Σ_i f_i*P_i`, where `Σ_i P_i=1`.

<details><summary><b>Solution</b></summary>

**True if f_i=1/N exactly**: `N*Σ_i (1/N)*P_i=1`.
Similarly uniform P gives loss 1 regardless of f. Loss 1 alone therefore does not prove both
hard routing and probabilities are balanced. Inspect actual usage as well as auxiliary loss.
</details>

### Q72. “Transformer generation is fully parallel across unknown output tokens.” True or false?

<details><summary><b>Solution</b></summary>

**False** for ordinary autoregressive generation. Teacher-forced training processes known
target positions in parallel with a causal mask. At inference, the next token depends on
previously generated tokens, so output generation is sequential. KV caching reduces repeated
work but does not remove this dependency.
</details>

---

## Section G — More core-algorithm pseudocode blanks

These deliberately revisit the central algorithms: don't skip them just because the earlier
variants looked familiar. No word banks here; derive each answer.

### Q73. Levenshtein recurrence (Lab 1)

```text
D[i,0] ← ___(1)___; D[0,j] ← ___(2)___
for i=1..m:
    for j=1..n:
        cost ← 0 if a[i−1]==b[j−1] else ___(3)___
        D[i,j] ← ___(4)___(D[i−1,j]+1, D[i,j−1]+1, D[i−1,j−1]+cost)
return D[___(5)___, ___(6)___]
```

What extra operation would make a neighbouring-character swap cost one rather than two?

<details><summary><b>Solution</b></summary>

(1) i; (2) j; (3) 1; (4) min; (5) m; (6) n.
Add a transposition operation under an appropriate Damerau-style distance definition.
Ordinary Levenshtein permits insertion/deletion/substitution only; `ab→ba` costs 2.
Norvig's candidate generator can nevertheless generate transpositions in one generation step:
candidate-generation distance and scoring distance need not be identical.
</details>

### Q74. A complete interpolated-LM perplexity calculation (Lab 2)

```text
tokens ← [BOS,BOS] + real_words + [EOS]
L ← 0; N ← 0
for t=2..len(tokens)−1:
    p ← λ3*P3(tokens[t]|tokens[t−2:t]) + λ2*P2(tokens[t]|tokens[t−1]) + λ1*P1(tokens[t])
    if p==0: return ___(1)___
    L ← L + ___(2)___(p)
    N ← N + 1
return 2 ^ ( ___(3)___ / ___(4)___ )
```

How many predictions are made for three real words? State the conditions on λ.

<details><summary><b>Solution</b></summary>

(1) +∞; (2) log₂; (3) −L; (4) N. Three words give **four** predictions including EOS;
the two BOS tokens provide context only. Require `λi≥0`, `Σλi=1`, and valid component
distributions. With natural logs the matching formula is `exp(−L/N)`.
</details>

### Q75. Second-order HMM Viterbi (GA-1)

Let transitions be `A(u,v,t)=P(t|u,v)` and emissions `B(t,w)=P(w|t)`.
`D_i(v,t)` is the best log score ending with tags v,t at positions i−1,i.

```text
D_0(BOS,BOS) ← 0; all other entries ← −∞
for i=1..n:
    D_i(v,t) ← ___(1)___ over u of:
                 D_(i−1)(u,v) + log ___(2)___ + log ___(3)___
    back_i(v,t) ← ___(4)___ over u of the same expression
final pair ← argmax_(v,t) [D_n(v,t) + log A(v,t,EOS)]
recover tags by following ___(5)___
```

<details><summary><b>Solution</b></summary>

(1) max; (2) A(u,v,t); (3) B(t,w_i); (4) argmax; (5) backpointers.
Initialisation restricts reachable states through the BOS pair. Two previous tags are needed
because the transition is second-order. With K real tags, naive decoding costs `O(nK³)`
and rolling score tables need `O(K²)` space, plus backpointers if reconstructing the path.
</details>

### Q76. CKY in log space (Lab 3)

Use half-open spans `[i,j)`. Lexical scores are already filled.

```text
for length=2..n:
    for i=0..n−length:
        j ← i + length
        for k=i+1..j−1:
            for rule A → B C:
                candidate ← log P(rule) + best[i,___(1)___,B] + best[___(2)___,j,C]
                if candidate ___(3)___ best[i,j,A]:
                    best[i,j,A] ← candidate
                    back[i,j,A] ← (rule,k)
return reconstruct(___(4)___, 0, n)
```

What initial score represents an impossible constituent?

<details><summary><b>Solution</b></summary>

(1) k; (2) k; (3) `>`; (4) S (the start symbol). Impossible constituents start at **−∞**,
not zero, because zero is log(1) and would make impossible constituents look excellent.
If `best[0,n,S]=−∞`, report no parse instead of trying to reconstruct one.
</details>

### Q77. CBOW forward and backward (Lab 5)

W1 has shape `(V,d)` and W2 `(d,V)`. Context has k occurrences, possibly repeated.

```text
h ← ___(1)___(W1[context], axis=0)
p ← softmax(h @ W2)
loss ← −log p[target]
e ← p; e[target] ← e[target] − ___(2)___     # e is a COPY of p
dW2 ← outer(___(3)___, ___(4)___)
dh ← ___(5)___ @ e
for c in context: dW1[c] += dh / ___(6)___
```

<details><summary><b>Solution</b></summary>

(1) mean; (2) 1; (3) h; (4) e; (5) W2; (6) k.
Initialise dW1 to zero and accumulate occurrences. The gradient shortcut is for **softmax
plus categorical cross-entropy**. If h were a sum rather than a mean, the context-gradient
division by k would disappear.
</details>

### Q78. LSTM cell-state logic (Labs 6–7)

```text
f_t ← sigmoid(W_f [h_prev;x_t] + b_f)
i_t ← sigmoid(W_i [h_prev;x_t] + b_i)
o_t ← sigmoid(W_o [h_prev;x_t] + b_o)
candidate ← ___(1)___(W_c [h_prev;x_t] + b_c)
c_t ← ___(2)___ * c_prev + ___(3)___ * candidate
h_t ← ___(4)___ * tanh(___(5)___)
```

If f=1 and i=0, what happens to the cell state?

<details><summary><b>Solution</b></summary>

(1) tanh; (2) f_t; (3) i_t; (4) o_t; (5) c_t. `*` means elementwise multiplication.
The cell state is preserved when f=1 and i=0. This additive path helps gradient flow, but
LSTMs do not guarantee perfect memory or immunity to vanishing/exploding gradients.
</details>

### Q79. A stateful greedy seq2seq decoder (Lab 8)

```text
state ← encoder(source)
token ← ___(1)___; answer ← []
repeat at most max_new_tokens times:
    probabilities, new_h, new_c ← decoder(token, state)
    token ← ___(2)___(probabilities)
    if token == ___(3)___: break
    answer.append(token)
    state ← [___(4)___, ___(5)___]
return answer
```

Which weights should the inference decoder use?

<details><summary><b>Solution</b></summary>

(1) BOS; (2) argmax; (3) EOS; (4) new_h; (5) new_c.
Reuse the **trained decoder layers/weights**, not newly initialised layers. Feed the chosen
token at the next step, with the appropriate id or freshly reset one-hot representation.
Teacher forcing is absent during this inference loop.
</details>

### Q80. Scaled dot-product attention (Lab 10)

```text
scores ← Q @ transpose_last_two_axes(K) / sqrt(___(1)___)
scores[forbidden_positions] ← ___(2)___
A ← softmax(scores, axis=___(3)___)
output ← ___(4)___ @ ___(5)___
```

State two invariants for A in evaluation mode with at least one valid key per query.

<details><summary><b>Solution</b></summary>

(1) d_k; (2) −∞ or suitable large negative value; (3) −1, the key axis; (4) A; (5) V.
Before attention dropout, rows sum to 1 and masked entries have zero/negligible weight.
Rows after training-time dropout need not sum to 1. Check mask shape as well as mask values.
</details>

### Q81. Combined decoder masks (GA-2 / Transformers lecture)

```text
allowed[b,1,q,k] ← (k ___(1)___ q) AND (target_ids[b,k] ___(2)___ PAD)
source_allowed ← (source_ids != PAD) reshaped to (B,1,1,___(3)___)
decoder_self_attention uses ___(4)___
decoder_cross_attention uses ___(5)___ as its KEY mask
```

Why doesn't decoder cross-attention need a future-source causal mask?

<details><summary><b>Solution</b></summary>

(1) `≤`; (2) `!=`; (3) source length; (4) allowed; (5) source_allowed.
The whole source is observed before generation, so every real source position is legal.
Causality restricts future **target** information. Exclude padded query positions from loss
or explicitly zero their output; blocking padded keys alone does not remove padded queries.
</details>

### Q82. B³ implementation (Lab 11)

For this exercise, use the lab's union-of-mentions convention with missing mentions treated
as singletons. Other benchmark scorers may handle missing mentions differently.

```text
mentions ← gold_ids ___(1)___ system_ids
for m in mentions:
    g ← gold_cluster(m) or {m}; s ← system_cluster(m) or {m}
    overlap ← size(g ___(2)___ s)
    P_m ← overlap / size(___(3)___)
    R_m ← overlap / size(___(4)___)
P ← mean(P_m); R ← mean(R_m)
F1 ← ___(5)___ if P+R>0 else 0
```

<details><summary><b>Solution</b></summary>

(1) union; (2) intersection; (3) s; (4) g; (5) `2*P*R/(P+R)`.
Use unique occurrence ids, not ambiguous mention strings. State an explicit convention for
an empty evaluation set rather than taking the mean of an empty list.
</details>

### Q83. Extractive QA with a null decision (Lab 11)

Let L be the maximum answer length. Context indices are half-open `[lo,hi)`.

```text
best ← −∞
for s=lo..hi−1:
    for e=s..min(hi−1, s+L−1):
        score ← ___(1)___[s] + ___(2)___[e]
        if score>best: save score and span
null ← start_logits[CLS] + end_logits[CLS]
if null − best ___(3)___ threshold: return NO_ANSWER
return decode(tokens[s_best : ___(4)___])
```

<details><summary><b>Solution</b></summary>

(1) start_logits; (2) end_logits; (3) `>`; (4) `e_best+1`.
A higher null-minus-span score favours abstention. Tune the threshold on development data;
zero is only a simple default, not a universal calibration rule. Follow the tokenizer's
offset/sequence conventions when mapping tokens back to the original context.
</details>

### Q84. Differentiable load-balancing loss (Lab 12)

```text
f ← mean(one_hot(top1,N), over ___(1)___)
P ← mean(probs, over ___(2)___)         # probs from softmax over ALL experts
L_lb ← ___(3)___ * sum(f * P)
L_total ← L_task + ___(4)___ * L_lb
```

Which factor carries gradients? Why is using detached P a mistake?

<details><summary><b>Solution</b></summary>

(1) tokens; (2) tokens; (3) N; (4) alpha.
P carries the differentiable router path; f uses hard argmax assignments and is treated as
fixed. Detaching P makes this auxiliary term incapable of training the router. With top-2,
the lab defines f using each token's **first choice**, not both choices.
</details>

---

## Section H — Lab 13: in-context learning, instruction tuning, text-to-SQL

These questions use the actual Lab 13 demo and assignment constraints, which are absent from
the older 12-lab study summaries.

### Q85. Does “learning” in ICL imply an optimiser update?

The same base model maps positive reviews to “glorp” in one prompt and to “blick” in another.
Explain what changed and propose a test for permanent learning.

<details><summary><b>Solution</b></summary>

The prompt's demonstrations changed the **conditional context**, not the model weights.
Snapshot/check the parameters before and after inference; no training updates should occur.
Then remove or reverse the demonstrations to see how behaviour changes. Exact output can
still vary under sampling; changed output alone is not proof of changed weights.
</details>

### Q86. Fill in retrieval-based demonstration selection (Task 1)

Pool embeddings are L2-normalised rows of E; the query embedding q is also normalised.

```text
similarities ← E @ ___(1)___
indices ← argsort(similarities, ___(2)___)[:___(3)___]
demos ← examples from ___(4)___ at indices
prompt ← demos followed by the test article and an unfinished label field
prediction ← choose one of ___(5)___ permitted news labels
```

<details><summary><b>Solution</b></summary>

(1) q; (2) descending; (3) 8; (4) ag_pool; (5) four.
Normalised dot products are cosine similarities. Lab 13 uses
`sentence-transformers/all-MiniLM-L6-v2` for retrieval and base `Qwen/Qwen2.5-0.5B` for ICL.
Do not draw labelled demonstrations from ag_test or update the ICL model's weights.
</details>

### Q87. Spot the leakage in a few-shot experiment (Task 1)

```text
demonstrations ← nearest_examples(test_article, ag_pool + ag_test)
evaluate on ag_test
```

Why is excluding only the query itself still insufficient?

<details><summary><b>Solution</b></summary>

It uses **test labels** in other demonstrations, violating the held-out boundary even after
excluding the current query. Retrieve only from ag_pool, as required. Also check duplicates
or near-duplicates across splits. Test text may be used as a query to a fixed pool; test
answers may not be used as demonstrations or to tune prompt choices.
</details>

### Q88. Must retrieval demonstrations beat random demonstrations?

Give a benefit, a failure mode, and a fair comparison design.

<details><summary><b>Solution</b></summary>

Similar examples can clarify vocabulary and decision boundaries. But nearest examples can
all come from one class, contain misleading labels, or be lexically similar but topically
different. Hold model, test set, number of demonstrations, decoding, and prompt format fixed;
repeat random selection with reported seeds and compare accuracy, macro F1, confusion matrix,
and latency. Do not invent which system wins without experimental evidence.
</details>

### Q89. A class name tokenises into several pieces. How should you score it?

Why can taking the first generated token or the probability of only the first label token
misclassify “Sci/Tech”? Give a more reliable closed-label decision rule.

<details><summary><b>Solution</b></summary>

A label can span several tokens or share an initial token with another label. Score the
**whole label continuation**, summing token log probabilities conditional on the prompt and
preceding label tokens. Choose the highest-scoring permitted label, using a consistent
termination/length policy chosen on dev data. Alternatively constrain generation or use
carefully validated single-token label codes. Every prediction must map to one of four classes.
</details>

### Q90. Should the website deploy ICL or TF-IDF + logistic regression? (Task 1)

Both are trained/prompted from the same 200 labelled articles. Name the evidence needed;
don't assume the larger model is better.

<details><summary><b>Solution</b></summary>

Compare held-out accuracy and macro F1, per-class errors, seconds per article, hardware/memory,
and operational cost. Include embedding/retrieval and prompt-processing cost in ICL latency,
and report amortised/offline costs separately. A fast classical model can be preferable if
its quality is sufficient. Justify the recommendation with measured results and requirements.
</details>

### Q91. Why does an instruction model need its chat template? (Task 2 / demo)

The model outputs more questions instead of an answer. Is a base model necessarily broken?

<details><summary><b>Solution</b></summary>

Base models predict document continuations; more questions can be a plausible continuation.
Instruction tuning teaches response behaviour using role/turn delimiters and stopping tokens.
Use the instruction tokenizer's chat template, including a generation prompt where appropriate,
so inference matches training format. Instruction tuning improves behaviour, not guaranteed
truthfulness. A base model can sometimes follow instructions without being instruction-tuned.
</details>

### Q92. Fill in response-only instruction-tuning labels (Task 2)

Assume prompt and response token boundaries have been constructed consistently; prompt length p
is known after tokenisation. The response includes a final EOS.

```text
input_ids ← prompt_ids + response_ids
labels ← ___(1)___(input_ids)
labels[:p] ← ___(2)___
labels[attention_mask==0] ← ___(3)___
loss ← causal_LM(input_ids, labels=labels)
```

Should EOS be masked? Should these labels be manually shifted first for GPT-2's standard API?

<details><summary><b>Solution</b></summary>

(1) copy; (2) −100; (3) −100. Keep the response's **real EOS supervised** so the model learns
to stop. GPT-2's standard causal-LM forward shifts logits and labels internally: don't shift
the labels a second time. The attention mask must still let the model read the prompt;
loss masking is not input-attention masking.
</details>

### Q93. PAD equals EOS: find the masking bug (Task 2)

```python
tokenizer.pad_token = tokenizer.eos_token
labels[input_ids == tokenizer.pad_token_id] = -100
```

Why can this produce endless SQL continuations? Fix it.

<details><summary><b>Solution</b></summary>

The comparison masks **real EOS tokens too**, eliminating their stopping supervision. Identify
padding by `attention_mask==0`, not token id equality, and separately mask prompt positions.
Keep the genuine EOS label. Include EOS before truncation or reserve room for it, and verify
that at least one response token survives truncation in every training example.
</details>

### Q94. Why train on the SQL tokens only? (Task 2)

Does masking prompt labels prevent the model from using or learning from the schema?

<details><summary><b>Solution</b></summary>

Response-only loss focuses supervision on producing SQL rather than reproducing the schema
and question. The prompt remains visible to causal attention, and response-loss gradients
can flow through its contextual representations. Masking prompt **labels** does not remove
prompt inputs or freeze their representations. It changes which predictions contribute loss.
</details>

### Q95. A boundary and truncation error (Task 2)

A student masks the first `len(prompt.split())` label positions, then truncates each example
to 128 tokens. Find two errors and give sanity checks.

<details><summary><b>Solution</b></summary>

1. Word count is not subword token count. Determine the prompt/response boundary in the
   **actual token sequence**, with consistent template/separator handling.
2. Truncation may discard the entire SQL response or EOS. Reserve a response budget or
   filter examples; avoid rows whose labels are all −100.

Decode a few input examples, highlight supervised positions, inspect token boundaries and
padding, count supervised tokens, and verify the EOS label remains supervised.
</details>

### Q96. The generated SQL contains the prompt itself (Task 2)

Decoder-only `generate` returns prompt plus new tokens. The student decodes the entire output
and evaluates it as SQL. Give the fix and a caveat about SQL extraction.

<details><summary><b>Solution</b></summary>

Slice off the **input tensor width** before decoding the generated continuation:
`new_ids=outputs[:,input_ids.shape[1]:]`. This also handles a padded batch's returned prefix.
Use the Instruct model's required chat template. Remove code fences/explanations using a
documented extraction rule, but don't blindly delete text inside SQL string literals.
Evaluate only the extracted query; preserve raw outputs for error analysis.
</details>

### Q97. Exact-match SQL says “wrong.” Is it necessarily wrong? (Task 2)

Gold: `SELECT name FROM players WHERE age > 20;`
Prediction: `select name from players where 20 < age`

How would you distinguish formatting failure from a semantic error?

<details><summary><b>Solution</b></summary>

These express the same simple filter despite case, whitespace, semicolon, and comparison-order
differences. Normalisation can remove superficial differences, but arbitrary SQL rewriting
requires care. Use parsing/semantic inspection and execution on appropriate databases, ideally
multiple test cases. Identical results on one database are not proof of general equivalence.
For untrusted generated SQL, restrict execution to safe read-only evaluation.
</details>

### Q98. Classify text-to-SQL errors (Task 2)

Schema: `sales(region TEXT, amount REAL)`. Intended query: total amount in the East.
Classify each output using the assignment categories; categories need not be mutually exclusive.

1. `SELECT SUM(price) FROM sales WHERE region='East';`
2. `SELECT AVG(amount) FROM sales WHERE region='East';`
3. `SELECT SUM(amount) FROM sales WHERE region='West';`
4. `SELECT SUM(amount FROM sales;`
5. `select sum(amount) from sales where 'East'=region`

<details><summary><b>Solution</b></summary>

1. Wrong column (`price` does not exist); also fails schema validation.
2. Wrong aggregate (AVG instead of SUM).
3. Wrong value (West instead of East).
4. Invalid SQL syntax (missing closing parenthesis; condition also missing).
5. Correct but written differently.

Record a consistent primary-category policy for overlapping failures rather than hiding them.
</details>

### Q99. Is 2,000 versus 500 examples a guaranteed improvement? (Task 2)

The lab keeps fine-tuning hyperparameters the same. With the same epochs and batch size,
what else changes besides data size? How should the comparison be described?

<details><summary><b>Solution</b></summary>

The larger dataset usually yields about **four times as many optimiser steps** at fixed epochs,
as well as broader coverage. It may help, but noisy data, overfitting, or poor training can hurt.
Use the same held-out SQL test, template, optimiser settings, and evaluation procedure; document
compute and steps. This is a practical data-scaling comparison, not a pure data-size effect at
matched training compute. Use validation, not test, to select checkpoints.
</details>

### Q100. Trace an induction-head hypothesis (Lab 13 demo)

A random sequence `A B C D` appears twice. While predicting what follows B in the second
copy, which earlier position would an induction head attend to? Why is a lower second-copy
loss evidence of contextual copying rather than permanent fine-tuning?

<details><summary><b>Solution</b></summary>

It attends to **C in the first copy**, the token following the previous B, to help predict C
again. Compare attention to successor positions and first-copy versus second-copy next-token
loss, with causal alignment handled correctly. No optimiser update occurs, and weights remain
unchanged. This is evidence for a copying mechanism, not a complete explanation of all ICL;
repeated-token ambiguity and pre-existing patterns can complicate an experiment.
</details>

---

## Section I — Harder synthesis and experiment design

### Q101. Can noise rescue the keep-top-1 gradient trap? (Lab 12)

In noisy top-1, selected experts vary between training passes. The gate is still 1 after
keep-top-1 softmax. Does varying the selected expert give an ordinary backpropagation gradient
to the router from task loss? What if auxiliary loss is enabled?

<details><summary><b>Solution</b></summary>

No. Random routing changes **which expert learns**, but hard selection is nondifferentiable
and the selected gate is constant. Ordinary task-loss backpropagation still has no router path.
The differentiable full-softmax P in load-balancing loss can train router weights if that
auxiliary term is enabled. Distinguish changing activations, changing assignments, and
changing learned router parameters.
</details>

### Q102. Does the load-balancing formula have a universal minimum of one? (Lab 12)

N=2. There are ten tokens. Six have router probabilities `[.51,.49]`; four have `[.01,.99]`.
Compute f, P, and L_lb. What claim about this loss does this disprove?

<details><summary><b>Solution</b></summary>

`f=[.6,.4]`, `P=[(.51*6+.01*4)/10, (.49*6+.99*4)/10]=[.31,.69]`.
`L_lb=2*(.6*.31+.4*.69)=.924`, **below 1**.
Thus 1 is the standard balanced reference value, **not a universal lower bound** for all
jointly attainable f and P. Fully concentrated probabilities and assignments give N, but
hard collapse alone need not give N if probabilities remain diffuse. Judge balance with
usage statistics, overflow, and task quality as well as the auxiliary scalar.
</details>

### Q103. Design a fair attention ablation (GA-2 Q1)

Compare English→Hindi LSTM encoder-decoders with and without attention. What must be held
fixed, what should be stratified, and what cannot an attention heatmap prove?

<details><summary><b>Solution</b></summary>

Use the same IIT Bombay parallel-data subset/splits, vocabularies, tokenisation, training
budget/settings, and decoding/evaluation protocol as far as practical. Report unavoidable
parameter-count differences and seed variability. Evaluate both overall and by **source-length
buckets**; inspect missing words, ordering, and OOV errors. Plot generated-target rows against
source-token columns. A bright alignment is not proof of correct translation or a complete
causal explanation of the prediction.
</details>

### Q104. Temperature and top-k sampling are not beam search (GA-2 Q4)

For logits `[log(4),log(2),0]`, compute probabilities at temperature 1 and temperature 0.5.
Then apply top-k with k=2 at temperature 1 and renormalise. What changes if k=1?

<details><summary><b>Solution</b></summary>

At τ=1, probabilities `[4,2,1]/7`. At τ=.5, exponentiating doubled logits yields
`[16,4,1]/21`: a sharper distribution. Top-2 at τ=1 keeps `[4,2,0]/6=[2/3,1/3,0]`.
Sampling with k=1 is greedy (apart from ties). Sampling picks a random next token from the
filtered distribution; beam search retains multiple hypotheses ranked by sequence score.
Higher temperature increases per-step entropy, not guaranteed creativity or story quality.
</details>

### Q105. An all-masked attention row produces NaN. Is −1e9 a complete fix? (Lab 10)

<details><summary><b>Solution</b></summary>

No. Softmax of all −∞ gives undefined `0/0`; replacing every entry with the same finite
negative constant gives a **uniform distribution over forbidden keys**, which is also wrong.
Ensure real queries have valid keys, or explicitly return zero for all-masked rows and
exclude invalid queries from loss/pooling. Mixed precision can make fixed large constants
unsafe, so choose masking and safe-softmax handling for the implementation's dtype/API.
</details>

### Q106. Fill in word-segmentation DP, then explain its limitation (GA-1 Q1)

First use a **unigram** word model and maximum candidate word length M.

```text
best[0] ← 0; all other best entries ← −∞
for end=1..len(text):
    for start=max(0,end−M)..end−1:
        word ← text[start:end]
        candidate ← best[___(1)___] + log P(___(2)___)
        if candidate ___(3)___ best[end]:
            best[end] ← candidate; previous[end] ← ___(4)___
```

Why can't `best[end]` alone implement the assignment's trigram segmentation score exactly?

<details><summary><b>Solution</b></summary>

(1) start; (2) word; (3) `>`; (4) start. Backtrack from the final character boundary.
For a trigram model, future scores depend on the preceding **two words**, not only the
character boundary. Keep states such as `(end,previous_two_words)` with backpointers, or
use a documented approximation/beam. A single best prefix per boundary can discard a
locally weaker segmentation with the history needed for the globally best continuation.
</details>

### Q107. Trace arc-standard parsing and score UAS/LAS (GA-1 Q2)

Tokens: 1=I, 2=run; ROOT=0. Gold arcs: `2→1:nsubj`, `0→2:root`.
Starting stack `[0]`, buffer `[1,2]`, give a complete transition sequence.
Then a prediction gets both heads correct but labels token 1 as `obj`. Compute UAS and LAS,
including both tokens and excluding artificial ROOT from the denominator.

<details><summary><b>Solution</b></summary>

```text
SHIFT             stack [0,1],   buffer [2]
SHIFT             stack [0,1,2], buffer []
LEFT-ARC(nsubj)   add 2→1;       stack [0,2]
RIGHT-ARC(root)   add 0→2;       stack [0]
```

UAS=`2/2=100%`; LAS=`1/2=50%`. LEFT-ARC removes the second stack item, RIGHT-ARC the top.
Define punctuation and ROOT-arc scoring conventions before comparing parser results.
</details>

### Q108. Two rating models have the same accuracy. Which makes worse mistakes? (GA-2 Q2)

Gold star ratings `[1,2,4,5]`. Model A predicts `[2,2,4,4]`; model B predicts `[5,2,4,1]`.
Compute accuracy and MAE. Why also report macro F1? What pooling should the assignment's
RoBERTa model use, and how does its baseline differ?

<details><summary><b>Solution</b></summary>

Both have accuracy `2/4=.5`. A's MAE=`(1+0+0+1)/4=.5`; B's MAE=`(4+0+0+4)/4=2`.
MAE captures **ordinal distance** ignored by accuracy. Macro F1 weights each rating class
equally and exposes class-specific failures hidden by aggregate accuracy.

Use masked mean pooling of RoBERTa's last hidden states, then dropout and a five-class head;
fine-tune end-to-end. The assignment baseline is pretrained static embeddings → two-layer
BiGRU → additive attention pooling → classifier. Concatenate review title and body, and use
each model's appropriate preprocessing/tokenisation. A five-way softmax by itself does not
explicitly model ordered distances between ratings.
</details>

### Q109. Scratch summarisation beats its own teacher-forced ROUGE—what is wrong? (GA-2 Q3)

A report scores argmax outputs with gold summary history, strips all sentence newlines, and
labels the result “ROUGE-Lsum on generated summaries.” Identify the protocol errors and give
a meaningful non-neural baseline.

<details><summary><b>Solution</b></summary>

Generate **without gold target history**: encode each article once, start with BOS, feed back
predictions, stop at EOS/length limit. Decode ids to text. Keep or restore sentence boundaries
for sentence-aware ROUGE-Lsum and distinguish it from sequence-level ROUGE-L. Report
ROUGE-1/2/L/Lsum under the documented scorer/stemming configuration, not teacher-forced scores.

Compare against **Lead-3**, the article's first three sentences; news often puts key facts
first. Also inspect hallucinated names/numbers and repetition: overlap scores alone cannot
establish factual consistency. Use the best validation-selected checkpoint, not whichever
checkpoint gives the highest test ROUGE.
</details>

### Q110. Better perplexity, more diverse stories, worse human ratings (GA-2 Q4)

An LSTM beats an RNN in held-out PP; higher-temperature sampling increases Distinct-2, yet
human raters prefer lower-temperature outputs. Is this contradictory? Design a clean test.

<details><summary><b>Solution</b></summary>

No. PP measures held-out next-token fit; Distinct-2 is unique generated bigrams divided by
total generated bigrams under a stated aggregation rule. Random incoherent text can be very
diverse. Humans also value coherence, relevance, grammar, consistency, and meaningful surprise.

Split **by story before making overlapping training windows**, keep both models' vocabulary
and tokenisation fixed, report test PP with padding ignored, and document decoding settings.
Generate multiple unedited continuations from the same prompts with matched length limits.
Use blinded ratings from multiple raters and report disagreement, repetition, and premature
termination. Distinct scores depend on sample length/count, so keep those comparable.
</details>

---

## Practice plan and source notes

**First pass:** solve one lab/topic at a time using the coverage guide. For error questions,
write **bug → correction → consequence**. For numeric questions, keep the denominator visible.

**A 90-minute mixed practice set:** Q15, Q22, Q29, Q34, Q49, Q53, Q56, Q74, Q76, Q80,
Q92, Q108. Give yourself 0 (wrong), 1 (partly right), or 2 (right with explanation) per question;
this is a self-check rubric, not an official marking scheme. Redo missed questions the next day.

**Quick checks before accepting an answer:**
- Are scores costs to minimise or probabilities/log scores to maximise?
- Does the denominator count tokens, vocabulary types, mentions, or expert assignments?
- Is the mask for attention, labels, or the evaluation metric?
- Is this teacher-forced training or source-only/free-running inference?
- Does the claimed result follow mathematically, or must it be measured?

**Local sources used:** lab/tutorial and solved notebooks in `lab-1/` through `lab13/`;
`Group Assignment 1/question1/`, `question2/`, `question3/` and its report;
`Group_assignment_2/NLP_Group_Assignment_2.pdf` and the accompanying scripts;
`lectures/LECTURE_SUMMARIES.md`; and the existing prep notes in this folder.
In particular, GA-2 covers **English–Hindi attention NMT, review ratings, scratch Transformer
summarisation, and story generation**, not just English–German pretrained translation.
Lab 13 coverage comes directly from `lab13/NLP_LabAssignment_13.ipynb` and
`lab13/ICL_and_Instruction_Finetuning_Demo.ipynb`.

For extra drills, use [pseudocode blanks](03_pseudocode-blanks.md),
[numeric traces](04_trace-exercises.md), and [code blanks](07_code-fill-in-the-blanks.md).
Some older shorthand claims need qualification: beam width 1 matches greedy only with matching
stopping/scoring rules; an RNN is not guaranteed to beat an n-gram; top-1 renormalisation and
Switch gating have different gradients; and balanced MoE loss 1 is not a universal minimum.
