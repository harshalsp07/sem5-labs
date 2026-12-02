# Lab Study Notes — understand every lab, not just memorize it

This file is the **reading/study** companion to the folder. The other files drill you;
this one explains. Each lab gets:

- **The idea** — what problem it solves, in plain language
- **How it works** — the mechanics, step by step, matching the code you wrote
- **Be able to explain** — the concepts an examiner can reasonably ask about
- **How the exam asks it** — typical question phrasings, so nothing feels new on the day

Read one lab section at a time; after each, go attempt the matching questions in
`02_concept-QA.md`. If a "why" question stumps you here, that's exactly your revision list.

---

## 0. Concepts that repeat across labs (read this first)

Seven ideas keep re-appearing in different costumes. If you understand these seven,
three-quarters of the conceptual questions are already answered.

### 1. Sparse counts vs probability mass
Raw counts can't be probabilities. If a word/sequence never appeared in training,
its probability is 0 — and one zero makes the probability of a whole sentence 0
(log = −∞, perplexity = ∞). **Every lab that estimates probabilities from data has to fix
this**: add-k (Lab 2), add-1 in the language model of the noisy channel (Lab 1),
Lidstone smoothing in the HMM (GA-1), interpolation (Lab 2), neural softmax (Lab 6 —
never exactly 0 for any vocab word). The exam loves: *"why does the unsmoothed model
assign the test sentence infinite perplexity?"*

### 2. Log space
Products of many small numbers underflow to 0.0 in floating point. Taking logs turns
multiplication into addition: `log(p1·p2) = log p1 + log p2`. You saw it in every
probabilistic lab (sentence log-probability, Viterbi scores, beam search scores).
Exam angle: *"why accumulate Σ log₂ p instead of Π p?"* — answer: numerical stability,
and comparisons (argmax) are unchanged because log is monotonic.

### 3. Dynamic programming
Any problem where "the best answer up to step i" can be extended to step i+1 is a DP:
- **Edit distance** — `D[i][j]` = best (cheapest) edit of prefixes, extended from 3 neighbours (min).
- **Viterbi** — `V[i][t]` = best score of a path ending in tag t, extended from the best previous tag (max + backpointers).
- **CKY** — `chart[i][j]` = best parse of span (i, j), built from two smaller spans (max over splits).
The exam asks *why greedy fails*: greedy makes the locally best choice and can never undo it;
DP remembers all candidates. Your Lab 4 parser is the perfect example — greedy best-incoming
edges can form cycles.

### 4. Training ≠ inference (two different code paths)
- Seq2seq (Lab 8): trains on gold-shifted inputs (teacher forcing), but infers by feeding back
  its own predictions one character at a time. **Exposure bias** is the mismatch.
- Lab 4's parser: trains the perceptron on gold vs predicted trees; at test time it just runs
  the same inference with learned weights.
- Coref/QA (Lab 11): the reader model is trained end-to-end, but your `extract_answer` adds
  the span-length constraint at inference.
Exam angle: *"why does the decoder input start with \t but the target ends with \n?"*

### 5. Masks — three ways to say "ignore this"
- **Attention mask** → −1e9 added to scores *before* softmax so exp ≈ 0 (Lab 10).
- **Keras `mask_zero=True`** → padded timesteps are dropped from loss and metrics (Lab 7).
- **Label −100** in HuggingFace → cross-entropy ignores those positions (Labs 9–10).
Exam angle: *"what breaks if you put 0 instead of −1e9?"* — exp(0) = 1, so padded positions
would still get real attention weight.

### 6. Evaluation metrics have opinions
Every metric encodes a preference: perplexity (lower = less "confused"), BLEU (n-gram
precision + brevity penalty), EM (strict string equality), token F1 (partial credit for overlap),
B³ (per-mention cluster agreement), UAS/LAS (head correctness with/without labels),
masked accuracy (only real tokens). Exam angle: *"why can F1 be high when EM is 0?"* —
partial overlap. *"why does BLEU punish short outputs?"* — precision is trivially high for few words.

### 7. Pretraining vs training from scratch
Your mini-Transformer (Lab 10) and your char-LSTM (Lab 8) learn language from 10k examples
and it shows. `opus-mt`, `bert-base`, `deepset/squad2` learned from millions/billions of tokens
first. The architecture matters less than the pretraining. Exam angle: *"why does the
fine-tuned Transformer translate fluent German while the LSTM trained on the same data doesn't?"*

---

## Lab 1 — Spelling correction (noisy channel)

### The idea
Given a typo `w`, find the intended word `c`. Two sources of evidence fight for the decision:
what English words are common (language model), and what typos are plausible (error model).
Bayes rule splits the posterior exactly that way:

```
argmax_c P(c | w) = argmax_c P(w | c) · P(c)      (P(w) is constant, drop it)
```

### How it works
1. Parse Holbrook `<ERR targ=correct>wrong</ERR>` to get (correct, wrong) pairs → error examples.
2. Build a big vocabulary Counter from Holbrook + Brown + Gutenberg + Reuters — realistic frequencies.
3. Candidates: Norvig-style generation — all strings 1 edit away (delete/transpose/replace/insert),
   then 2 edits, filtered to known words. Generation is O(26·len), not O(|vocab|) — that's the point.
4. Score each candidate `c`: `P(c) · P(w|c)` where `P(c) = (count+1)/(TOTAL+V)` (add-1)
   and `P(w|c) = 0.95^(d²)` (d = edit distance).
5. Argmax → corrected word. Punctuation stripped and re-attached around the core.

### Be able to explain
- **Why the LM term matters.** Error model alone prefers tiny edit distance; the LM prefers
  frequent real words. `teh → the` beats `teh → tech` only because of `P(c)`.
- **Why add-1 in P(c).** A candidate not in the corpus would otherwise have P(c) = 0 and can
  never win — even if it's obviously the intended word.
- **Why `0.95^(d²)` and not `0.95^d`.** Squaring makes distance-2 candidates *much* less likely
  (0.81 vs 0.9025) — stronger separation between one-edit and two-edit corrections.
- **Candidate generation vs edit distance.** Generation *creates* strings then checks the
  dictionary; edit distance *compares* two given strings. Lab 1 uses both: generation for speed, DP for scoring.

### How the exam asks it
- "State the noisy channel model and identify each term." (classic)
- "Your corrector always picks edit-distance-1 words even when they're rare. What's missing?"
- "Why can't the candidate set just be 'all vocabulary words within edit distance 2'?" — because
  scanning the whole vocab per typo is too slow; generate-and-filter is O(alphabet·len).
- "What happens if you remove smoothing from P(c)?"

---

## Lab 2 — n-gram language models

### The idea
A language model assigns a probability to a sentence by factorizing it with the chain rule and
approximating each conditional with counts of short histories (1–3 words). The whole lab is
about making that approximation work: smoothing, combining orders, and measuring with perplexity.

### How it works
1. **Preprocess:** lowercase, strip punctuation, wrap with `<s> <s> … </s>` (two starts for trigrams
   because a trigram needs two history tokens; one end, because it *is* predicted).
2. **Count:** Counter of uni/bi/trigrams as tuples via a sliding window.
3. **Add-k probability:** `(C(h,w) + k) / (C(h) + k·V)`. k=0 → MLE. k→∞ → uniform.
   Small k (≈0.01–0.5 tuned) usually wins: big k over-flattens the distribution.
4. **Sentence probability:** Σ log₂ of each conditional (log space).
5. **Perplexity:** `PP = 2^(−L/N)`, L = total log-prob, N = real words + 1 (`</s>`).
   Intuition: "the model is as confused as if it were choosing uniformly among PP words."
6. **Interpolation:** `λ₃P₃ + λ₂P₂ + λ₁P₁`, Σλ = 1 — the trigram's knowledge, backed up by
   bigram, backed up by unigram. Grid-search λ on held-out data; the most specific model
   gets the biggest λ.
7. **Tuning:** both k and λ are tuned on data **not in the training corpus** — that's the whole
   point of held-out/dev data.

### Be able to explain
- **Why interpolation beats plain add-k here.** Add-k treats an unseen trigram the same no matter
  how good its bigram/unigram evidence is; interpolation re-uses that evidence.
- **Why PP can be infinite.** One zero-probability conditional → log = −∞ → 2^(+∞).
- **Why the two `<s>` don't count in N.** We never predict them; we do predict `</s>`
  (the model must learn when to stop).
- **What V is.** Vocabulary size (types), NOT total tokens. The denominator `k·V` is the mass
  redistributed to unseen words.
- **Comparable perplexity rule.** Only comparable across models on the SAME test set.

### How the exam asks it
- "Compute the add-k probability for …" (arithmetic drill)
- "Explain why the interpolated model has lower perplexity than add-k with any single k."
- "Sentence A has PP 50, sentence B has PP 500. What does that tell you?"
- "Where should hyperparameters k and λ come from — the training set? the test set?" → dev/held-out.
- "Why log₂ and not ln?" — PP = 2^(−L/N) falls out cleanly; any base works if consistent.

---

## Lab 3 — Probabilistic parsing (PCFG) + dependency paths

### The idea
A PCFG assigns a probability to a whole parse tree: the product of the probabilities of the
rules used. Ambiguity ("saw a man with a telescope") is resolved by comparing tree probabilities.
CKY/Viterbi parsing finds the most probable tree efficiently — but only if the grammar is in CNF.

### How it works
1. Grammar rules carry probabilities (S → NP VP [1.0], NP → Det N [0.3] …). For each LHS the
   RHS probabilities sum to 1.
2. **CNF conversion:** `VP -> V NP PP` → `VP -> V VP_PP [0.3]` + `VP_PP -> NP PP [1.0]`.
   The product is unchanged — the intermediate symbol just carries the split.
3. Viterbi parser = CKY chart + probabilities: cell (i, j) stores, for each non-terminal, the
   best (max) probability derivation over all split points k and all binary rules.
4. **Attachment ambiguity in numbers:** NP-attachment `0.7 · 0.6 = 0.42` vs VP-attachment
   `0.3 · 1.0 = 0.30` → "I saw [the man with a telescope]" wins.
5. **Dependency side (spaCy):** `dep_ == "ROOT"` finds the root verb; `nsubj` child gives the
   subject; BFS over the *undirected* tree (each token's head + children are neighbours) gives
   the shortest dependency path between any two tokens — a classic feature for relation
   extraction and QA.

### Be able to explain
- **Why CNF is required.** CKY combines exactly two children per span. Ternary rules need an
  intermediate symbol; unit productions (X → Y) can loop forever.
- **Why Viterbi and not enumerate all parses.** Number of binary trees over n words is
  exponential (Catalan numbers); the chart reuses sub-span results.
- **Tree probability = product of rule probabilities** — and each choice is locally normalized.
- **Dependency path features** capture "who did what to whom" without deep semantics.

### How the exam asks it
- "Convert this rule to CNF and keep the probability consistent."
- "Two parses have probabilities 0.42 and 0.30 — which attachment wins and why?"
- "Why does CKY fail on a grammar with X → Y rules?"
- "Give the shortest dependency path from X to Y in this sentence" (small trace exercise — see `04_trace-exercises.md`).

---

## Lab 4 — MST dependency parsing (Chu-Liu/Edmonds) + structured perceptron

### The idea
A dependency tree is a spanning arborescence: every word (except ROOT) has exactly one head,
no cycles, everything reachable from ROOT. If each candidate arc has a score, the parser's job
is: **find the maximum-scoring valid tree**. Greedy edge selection can fail (cycles), so the
correct algorithm contracts cycles and recurses. And those arc scores have to come from
somewhere — a structured perceptron learns them.

### How it works
1. **Validity checker** — 6 conditions: no arc into ROOT; every non-root word exactly one head;
   no self-loop; no directed cycle; all reachable from ROOT; #arcs = #tokens − 1.
2. **Exhaustive reference:** try every head combination, filter valid, max total score. Only
   feasible tiny — but it *proves* CLE finds the same optimum.
3. **Greedy best-incoming:** each word takes its best incoming arc. Fails exactly when those
   choices create a cycle (A→B, B→A both win locally).
4. **Chu-Liu/Edmonds:**
   greedy → detect cycle (follow head pointers until you revisit) → **contract** the cycle into
   a supernode → recurse on the smaller graph → **expand** back.
   Contraction score for an outside edge (u → v):
   ```
   adjusted = score(u→v) + cycle_total − score(old_incoming_arc_to_v)
   ```
   Intuition: we're swapping which edge feeds v; the rest of the cycle must not be lost, so we
   *keep* its total and only replace the one incoming arc.
5. **Learning the scores:** features per arc (head word, dep word, head POS, dep POS, direction,
   distance, word-pair). `score(arc) = w · f(arc)`. Train: parse with current weights (CLE),
   compare with gold tree, if different:
   ```
   w += η · Φ(gold_tree)  −  η · Φ(predicted_tree)
   ```
   Features that gold has and prediction lacks get positive weight; vice versa. Mistakes per
   epoch → 0 on small data.

### Be able to explain
- **Why `+ cycle_total − old_incoming` and not just `s`.** Replacing v's incoming edge with the
  outside edge *removes* the old arc from the tree — but keeps every other cycle arc. The adjusted
  score is the score of the tree you'd actually get.
- **Why greedy fails but CLE doesn't.** A locally-best edge set may be unbuildable (cycle);
  contraction lets the algorithm "pay" for the swap optimally.
- **Why a perceptron and not logistic regression.** Output is a whole tree (structured), not one
  label; the update compares *feature vectors of two trees*.
- **Direction/distance features** — languages prefer certain head directions (e.g. adjectives
  left of nouns); the feature lets the model learn that bias.

### How the exam asks it
- "Run one Chu-Liu/Edmonds contraction by hand on this 4-node graph" (trace — see `04_trace-exercises.md`).
- "The greedy parser returns a cycle. What happens next in the algorithm?"
- "Write the perceptron update rule and explain each term's sign."
- "How many arcs does a valid dependency tree over n tokens have, and why?" → n−1 (every non-root word has exactly one head; ROOT has none).

---

## Group Assignment 1 — the classic trio (read alongside Labs 1–4)

- **Q1 Word segmentation + POS:** segmentation via a trigram LM (boundary decisions scored by
  language model); tagging via a 2nd-order HMM with Lidstone (add-δ) smoothing and suffix backoff
  for unknown words. Concepts: DP over the sentence (segmentation), Viterbi (tagging),
  backoff for sparsity. Metrics: segmentation F1, tag accuracy.
- **Q2 Arc-standard parser:** a *transition system* — a stack + buffer, three actions
  (SHIFT, LEFT-ARC, RIGHT-ARC) with preconditions (e.g. can't reduce a word with no head yet).
  Oracle generates gold action sequences; a multiclass classifier learns to imitate.
  Metrics: UAS (unlabeled attachment score = % correct heads), LAS (with relation labels).
  The "deadlock" case: nothing actionable → the preconditions exist to prevent it.
- **Q3 SymSpell corrector:** precompute an index of every *deletion sequence* of every vocab
  word; lookup by deleting from the typo and intersecting. Same noisy-channel scoring as Lab 1
  but candidate generation is O(1)-ish per typo instead of O(alphabet·len) — 8–12× speedup.
  Contrast with Lab 1's generate-and-check.

Exam angle: compare **transition-based vs graph-based parsing** (fast, local, greedy-ish vs
global optimum, exact); compare **Lab 1 vs SymSpell** candidate generation.

---

## Lab 5 — Word embeddings (BoW → GloVe → CBOW/Skip-gram)

### The idea
Bag-of-words vectors are sparse and *orthogonal by construction*: "cat" and "dog" share no
dimensions, so similarity is always 0 no matter how related the words are. Embeddings fix this
by placing words in a dense space where **geometry = meaning**: cosine similarity measures
relatedness, and vector offsets encode relations (king − man + woman ≈ queen).

### How it works
1. **BoW demo:** count vectors per sentence, cosine similarity — high for the king/queen
   sentences mostly because they share function words. Motivates the problem.
2. **GloVe (pretrained):** `similarity("king","queen")` high; `most_similar(positive=["king","woman"],
   negative=["man"])` ≈ queen; PCA projection shows the analogy arrows parallel.
3. **CBOW from scratch (NumPy):** predict the center word from the average of its context.
   - pairs: `(context_list, target)` per position, window 2, clipped at boundaries.
   - `W1` (V×d) input embeddings, `W2` (d×V) output matrix.
   - forward: `h = mean(W1[context], axis=0)` → `u = h @ W2` → `ŷ = softmax(u)`.
   - loss: `−log ŷ[target]` (cross-entropy).
   - backward: `e = ŷ − y`; `dW2 = outer(h, e)`; `dh = W2 @ e`; `dW1[ctx] += dh/k`.
   - SGD step; loss curve falls; nearest neighbours (cosine on W1 rows) look sensible.
4. **Skip-gram:** the mirror — each (center, one-context-word) pair is a separate example.
   `h = W1[input_idx]` (no averaging), `dW1[input_idx] = dh` (one row). More pairs per position
   → more training signal for rare words; CBOW trains faster per epoch.

### Be able to explain
- **Why `e = ŷ − y`.** Softmax + cross-entropy → the gradient w.r.t. the logits is exactly
  (predicted − true). Memorize: it drives dW2 = outer(h, e) and dh = W2 @ e.
- **Why dW2 = outer(h, e).** u = h·W2 → ∂u/∂W2[i,j] = h[i]·e[j]. Shapes (d,) ⊗ (V,) = (d, V).
- **Why only context rows of dW1 are non-zero.** Only W1[ctx] affected the forward pass; the
  gradient of an unused row is 0. And ÷k because h averaged k rows.
- **Stable softmax.** Subtract max before exp: probabilities identical, no overflow. (±1000 test.)
- **CBOW vs skip-gram in one line.** CBOW: many→one (fast, smooths rare words away);
  skip-gram: one→many (slower, better rare words).

### How the exam asks it
- "Write the CBOW forward pass equations and name every matrix's shape."
- "Given ŷ and target, compute e, dW2, dh." (small numeric trace)
- "Why does skip-gram produce ~2w pairs per position while CBOW produces 1?"
- "Why are two one-hot vectors' cosine similarity always 0?"
- "king − man + woman = ? and which library call implements it?"

---

## Lab 6 — Three language models, one perplexity

### The idea
Same data, three ways to model "next word": count histories (n-gram), a fixed-size neural
window, and an RNN that can, in principle, use *all* previous words. Perplexity on the same
test set is the fair comparison — and the RNN wins.

### How it works
- **n-gram:** counts + smoothing (as Lab 2).
- **Fixed-window NN:** embed the last k words, concatenate/flatten, linear layers → softmax over vocab.
- **RNN LM:** embed → RNN → linear at each step; hidden state carries (compressed) full history.
- All trained to predict the next token; all evaluated with **perplexity** on the same held-out text.

### Be able to explain
- **Why the RNN has lower perplexity.** Unbounded context (no truncation), shared parameters
  across positions (no sparsity explosion), and the hidden state can encode arbitrary history.
- **Why fixed-window beats n-gram but loses to RNN.** Neural smoothing helps over counts, but
  the window still throws away older context.
- **Parameter story.** n-gram parameters ≈ V^n (explodes, sparse); neural models share one
  parameter set across all positions.
- **Perplexity connects to cross-entropy:** PP = 2^(cross-entropy in bits).

### How the exam asks it
- "Rank the three models by perplexity and justify the ordering."
- "An RNN's hidden state after 100 words still influences the 101st prediction — what problem
  makes that hard in practice?" → vanishing gradient (→ Lab 7's LSTM).
- "What's the equivalent of 'smoothing' in a neural LM?" → the softmax always assigns > 0 to
  every vocab word; there's no literal zero-count problem.

---

## Lab 7 — RNNs for tagging and sentiment (Keras)

### The idea
Same recurrence, two task shapes: classification (one label per sequence → sentiment) and
tagging (one label per token → POS). Tagging needs `return_sequences=True` and per-timestep
outputs; padding must be invisible; and context *to the right* matters, hence BiLSTM.

### How it works
- **Sentiment:** texts → word ids (`<pad>`=0, `<unk>`=1) → `pad_sequences(SENT_LEN)` →
  `Embedding → LSTM(32) → Dense(1, sigmoid)` → binary cross-entropy. Scored in length buckets:
  SimpleRNN degrades on long reviews; LSTM holds up — memory.
- **Tagging (Treebank/universal):**
  - ids: words from 2 (`<PAD>`=0, `<UNK>`=1); tags from 1 (`<PAD>`=0); pad post to MAX_LEN.
  - model: `Embedding(len(words)+2, mask_zero=True) → LSTM(RNN_UNITS, return_sequences=True) →
    TimeDistributed(Dense(len(tags)+1, softmax))`.
  - loss `sparse_categorical_crossentropy` (integer tags, not one-hot).
  - `masked_accuracy`: accuracy over positions where `y != 0`.
  - per-tag accuracy sorted worst-first — rare tags are hardest.
  - **BiLSTM:** wraps the LSTM in `Bidirectional(...)` → 2× params, uses left AND right context.
    "book" is NOUN or VERB depending on the *following* words — only right-context resolves it.

### Be able to explain
- **What `mask_zero=True` does.** Tells every downstream layer that id 0 is padding; loss and
  metrics skip those steps; that's why `evaluate()` accuracy ≈ masked accuracy.
- **Why `TimeDistributed`.** The Dense must be applied at every timestep (shared weights),
  producing (batch, T, tags) — not one vector for the whole sentence.
- **Why `sparse_` categorical cross-entropy.** Targets are integer ids; categorical would demand one-hot.
- **SimpleRNN vs LSTM.** SimpleRNN multiplies the same small matrix over and over → gradients
  vanish/explode → memory of recent tokens only. LSTM's cell state adds (highway) instead of
  multiplying → long-range memory survives.
- **Why BiLSTM pays off for tagging but is useless for language modeling.** LM predicts the next
  word — you can't peek at the future.

### How the exam asks it
- "Write the Keras model for token-level tagging and justify each layer choice."
- "Masked accuracy vs evaluate() accuracy — why do they agree here, when would they not?"
- "Explain the vanishing gradient problem and how LSTM mitigates it."
- "A tagger sees 'book' and predicts NOUN; the BiLSTM predicts VERB. Explain."

---

## Lab 8 — Seq2seq machine translation (char-level LSTM)

### The idea
Translation is a sequence-to-sequence task: read the whole English sentence (encoder),
then generate German one character at a time (decoder), starting from the encoder's final state.
Training uses the gold target shifted right; inference is a loop feeding back each prediction.

### How it works
1. **Data:** deu.txt lines "english\tgerman". German side wrapped `'\t' + text + '\n'` —
   start/end markers as characters. Char-level: tiny vocab (~70), long sequences.
2. **One-hot tensors:** encoder input, decoder input, decoder target. **Target = input shifted
   left by one**: position t's input predicts position t's target (which is input t+1). Ends at `\n`.
   Unfilled positions padded with the space character.
3. **Training model:** encoder `LSTM(latent_dim, return_state=True)` → `[state_h, state_c]`;
   decoder LSTM gets `initial_state=encoder_states`; `Dense(num_decoder_tokens, softmax)`;
   `Model([enc_in, dec_in], dec_out)`; loss categorical cross-entropy; rmsprop.
4. **Inference models** (built from the SAME layer objects):
   encoder_model: English → [h, c]. decoder_model: `[one char] + [h, c]` → `[probs, new h, new c]`.
5. **Greedy loop:** encode once → feed `\t` → argmax → stop at `\n` → append char, feed it back,
   carry `[h, c]` forward.
6. **Beam search:** keep k live hypotheses `(score, text, seq, states)`; per step expand each
   beam's top-k chars; `new_score = score + log(p)`; finished beams (`\n`) parked; keep k best
   candidates; final ranking length-normalized: `score / max(len,1)^α` (α ≈ 0.7).
   k=1 must reproduce greedy exactly — a built-in correctness check.

### Be able to explain
- **Teacher forcing.** During training the decoder always sees the *gold* previous character;
  at inference it sees its own (possibly wrong) one. That mismatch = exposure bias.
- **Why shift.** Position t's decoder input must be the character *before* the one it predicts.
  `\t` seeds the first prediction; `\n` is the last prediction (the stop signal).
- **Why two inference models.** In training the decoder runs over the full target sequence at
  once; at inference we need step-by-step with state reuse — same weights, different graph plumbing.
- **Why beam search helps and why raw scores lie.** Larger beam → more globally probable
  sequences than greedy's myopia. But log-probability systematically favours short outputs →
  length normalization (divide by len^α) restores fairness.
- **Why `log(p + 1e-12)`.** A single p = 0 beam would score −∞ and die; eps keeps it finite.

### How the exam asks it
- "Draw/compose the training model and the inference models — what's shared, what differs?"
- "decoder_input vs decoder_target: which is shifted, which direction?"
- "Why does beam search with k=1 equal greedy?"
- "Hypothesis A: log-prob −6, len 4. B: −7, len 6. α=1 — which wins after normalization?" → B (−1.17 > −1.5).
- "Why is the German text wrapped with \t and \n, and what breaks without them?"

---

## Lab 9 / GA-2 — Fine-tuning a pretrained translation model (HuggingFace)

### The idea
Same translation task as Lab 8, but start from `opus-mt-en-de` — a pretrained Transformer —
and fine-tune on your 10k pairs. The Trainer API handles batching, padding, optimization,
and generation-based evaluation. The comparison with Lab 8's LSTM is the whole point:
pretraining + subwords ≫ same-data-from-scratch.

### How it works
1. Dataset from deu.txt → `Dataset.from_dict` → train/test split (90/10).
2. `preprocess_function`: tokenize English (`max_length=128, truncation=True`) as model inputs;
   tokenize German with `text_target=...` into `model_inputs["labels"]`.
3. `DataCollatorForSeq2Seq` pads each batch dynamically; labels padded with **−100** so
   cross-entropy ignores them.
4. `compute_metrics`: decode preds (`skip_special_tokens=True`); fix −100 → `pad_token_id`
   before decoding labels; strip; compute **sacrebleu** with references as `[[label]]`;
   also `gen_len` (generation length diagnostic).
5. `Seq2SeqTrainingArguments` (lr 2e-5, 3 epochs, batch 16, `predict_with_generate=True`) +
   `Seq2SeqTrainer` → train → evaluate → save → `model.generate()` for new sentences.
6. **BertViz** attention: encoder self-attention (English tokens attending to each other —
   syntax/relations) vs **cross-attention** (each German token's alignment to English tokens —
   the modern version of SMT word alignments).

### Be able to explain
- **Why labels ≠ one-hot targets here.** `AutoModelForSeq2SeqLM` shifts labels internally and
  builds its own decoder inputs — you only supply target ids.
- **The −100 convention.** Cross-entropy's `ignore_index`; must be replaced with a real token id
  before decoding.
- **Why BLEU references are a list of lists.** Multiple valid references per sentence;
  BLEU scores against the best match.
- **Why the fine-tuned model crushes the Lab 8 LSTM on the same 10k pairs.** Pretrained on
  massive parallel data, subword vocabulary (no UNK), Transformer attention. The LSTM learns
  everything from scratch and produces word salad on unseen input.
- **Encoder vs cross attention in the visualization** — which one shows translation alignment?

### How the exam asks it
- "Where do the decoder's inputs come from during fine-tuning?" → internally shifted labels.
- "Why replace −100 with pad_token_id in compute_metrics?"
- "Write the tokenization function for seq2seq fine-tuning."
- "Compare attention patterns: encoder self-attn vs cross-attn — what does each tell you?"

---

## Lab 10 — Transformers, built from scratch

### The idea
The Transformer replaces recurrence with attention. Every position can look at every other
position in one hop (O(1) path length instead of O(n)), and all positions compute in parallel.
The lab builds the full attention stack by hand and validates each piece against PyTorch's own
implementations.

### How it works
1. **Scaled dot-product attention:** `softmax(QKᵀ/√d_k) · V`.
   - scores (B, h, T_q, T_k); mask → `masked_fill(mask==0, −1e9)` *before* softmax; softmax over
     the last (keys) axis; output = weighted sum of V.
   - validated: matches `F.scaled_dot_product_attention`; rows sum to 1; masked positions ≈ 0.
2. **The √d_k experiment:** with d_k = 512, unscaled score std ≈ √512 ≈ 22.6 → softmax saturates
   (max weight ≈ 1.0) → gradients ≈ 0. Scaled: weights spread, gradients healthy.
3. **Multi-head:** project x to Q, K, V (three separate linears); reshape (B, T, d_model) →
   (B, h, T, d_k); run attention per head; `transpose(1,2).contiguous().view(B, T, d_model)`;
   final `W_o`. Matches `nn.MultiheadAttention` when weights are copied in.
4. **Positional encoding:** attention is permutation-invariant → positions must be added.
   Even dims: `sin(pos/10000^(2i/d))`; odd dims: cos. `forward = x + pe[:, :T, :]`.
5. **Encoder block:** `x = LN(x + Dropout(MHA(x)))` then `x = LN(x + Dropout(FFN(x)))`;
   FFN = Linear(d→d_ff) → GELU → Linear(d_ff→d).
6. **Mini classifier:** embeddings + PE → 2 encoder blocks → masked mean pooling
   (`(x·mask).sum(1)/mask.sum(1)`) → Linear(2). Trained on 5k SST-2 → ~75–78%.
   Fine-tuned BERT-base on the same data → ~92%. **That gap is pretraining.**

### Be able to explain
- **Why scale by √d_k.** Dot products of d_k-dim random vectors have std √d_k; unscaled big
  logits saturate softmax → vanishing gradients. (It appears ONLY on QKᵀ, never on V.)
- **Why −1e9 before softmax, not 0.** exp(0)=1 still gets weight; −1e9 → exp ≈ 0 exactly.
- **Why softmax over the last axis.** Each query distributes 1.0 across the keys it attends to.
- **Why multi-head.** Different heads learn different relations (one may track syntax, another
  coreference); at d_model total width, h heads cost the same as one big head.
- **Why add positional encodings (not concatenate).** Addition keeps d_model fixed and lets the
  model learn to use position as just another feature; sinusoids let the model attend by
  *relative* position at any length.
- **Residual + LayerNorm.** Residual keeps gradients flowing; LN stabilizes activations.
- **Masked mean pooling vs plain mean.** Plain mean dilutes real tokens with pad vectors.

### How the exam asks it
- "Write the attention equation and explain √d_k with the variance argument."
- "Apply a mask: which positions get what value, and where in the pipeline?"
- "Given shapes, compute the output shape of MHA" (B, T, d_model, heads h, d_k = d_model/h).
- "Why does attention need positional encoding when an RNN doesn't?"
- "Mini-Transformer 76% vs BERT 92% on the same data — explain the gap."

---

## Lab 11 — Coreference + Question Answering

### The idea (coref)
"He", "Obama", "Barack Obama" may all denote one person. Coreference resolution finds all
mentions referring to the same entity and clusters them — a prerequisite for QA ("who won?"),
translation (gender/number), and summarization.

### How it works (coref)
1. `fastcoref.FCoref.predict(texts)` → clusters of mention strings.
2. Mention taxonomy (spaCy): pronouns (`pos_ == 'PRON'`), named entities (`doc.ents`),
   noun phrases (`doc.noun_chunks`) — detection is the easy step; clustering is the hard one.
3. **B³ by hand:** for each mention m (union of gold and system mentions; missing → singleton):
   `P_m = |gold(m) ∩ sys(m)| / |sys(m)|`, `R_m = |gold(m) ∩ sys(m)| / |gold(m)|`;
   average both over all mentions; `F1 = 2PR/(P+R)`.
   Intuition: precision = how pure is the system cluster around me; recall = how complete is
   my gold cluster's coverage.

### The idea (QA)
Two settings: **reading comprehension** (answer a question from one given passage — extract a
span) and **open-domain QA** (find the right document in a corpus first, then read it).

### How it works (QA)
1. `deepset/bert-base-cased-squad2`: input `[CLS] question [SEP] context [SEP]`.
2. The model emits a **start logit and an end logit for every token**.
3. `extract_answer`: locate `[SEP]` positions → the context region; for s in context, for e in
   [s, s+max_len): `score = start_logits[s] + end_logits[e]`; argmax; skip `##` subword starts;
   decode `tokens[s:e+1]`.
4. **Unanswerable questions (SQuAD 2.0):** the `[CLS]` position has its own start+end logits;
   if `cls_score > best_span_score` → "no answer".
5. Metrics: `normalize_answer` (lowercase, drop a/an/the, punctuation → space, collapse spaces);
   **EM** = normalized string equality (0/1); **token F1** = bag-of-words overlap P, R, F1;
   max over gold answers, average over questions.
6. **Open-domain:** TF-IDF retriever (fit on corpus, transform query, cosine similarity, top-k)
   → run the reader on each retrieved passage → keep the highest reader score.
   Retriever narrows 8 documents to 3; reader decides among them.

### Be able to explain
- **Why span scores add start and end logits.** The span's score is the (log-space-ish) joint
  preference for starting at s and ending at e; the model learned both independently per token.
- **Why search only the context region.** Question tokens have high start logits too ("Where")
  — without the boundary you'd extract from the question.
- **Why the `##` skip and the length cap.** Spans must start at whole words; unbounded spans
  would just return whole paragraphs.
- **EM vs F1 gap.** "left Graz" vs gold "left Graz and severed ties": EM 0, F1 ≈ 0.57. F1 gives
  partial credit; EM is all-or-nothing.
- **B³ leniency.** Near-miss clustering still gets partial credit per mention.
- **Why retrieve-then-read.** Reading every document is too slow/expensive; retrieval localizes
  evidence first.
- **Coref helps QA.** Resolving "She" → "Maria" before reading lets the reader find the answer —
  your last task demonstrated exactly this score improvement.

### How the exam asks it
- "Compute B³ precision/recall for this tiny clustering" (trace).
- "Given start/end logits for 6 tokens, find the best span under max_len 3."
- "Explain EM and F1 and compute both for a given prediction/gold pair."
- "Why is [CLS] the unanswerable signal?"
- "Describe the two-stage open-domain QA architecture and what each stage optimizes."

---

## Lab 12 — Mixture of Experts

### The idea
Scaling laws say bigger models are better, but a dense model pays full compute for every token.
A Mixture-of-Experts layer adds capacity (many expert FFNs) while activating only k of them per
token — a router decides. More parameters, (nearly) the same FLOPs per token. The catch:
the router must not collapse onto one expert, and busy experts overflow their capacity.

### How it works
1. **Backbone** (`TinyTransformerClassifier`, AG News, 4 topics): embedding + learned positions →
   `nn.MultiheadAttention` (pre-LN) → the FFN slot → masked mean pool → classifier.
   The FFN slot holds either ONE dense `Expert` (baseline) or an `MoELayer` (with a residual
   around it). Only real (non-pad) tokens flow through the FFN.
2. **`NoisyTopKRouter`:**
   - `clean_logits = w_gate(x)` (Linear, `bias=False`).
   - training only: `logits = clean + randn_like · softplus(w_noise(x))` — noise forces
     exploration, prevents early hard commitments.
   - **KeepTopK:** `topk(k)` → start from all −inf → scatter the top values back →
     `gates = softmax(kept)` — exactly k non-zero gates per row, summing to 1.
   - `probs = softmax(all logits)` — kept *separately* for the load-balancing loss.
3. **`MoELayer.forward`:** for each expert i, pick rows where `gates[:, i] > 0`, run ONLY those
   through expert i, `y[idx] += gates[idx, i:i+1] * expert(x[idx])`. Each token's output row
   accumulates exactly k weighted expert outputs; unrouted experts do zero work.
4. **SwitchRouter:** k=1, no noise — `softmax(w_gate(x))` → `max(dim=-1, keepdim=True)` → scatter.
   Simplest possible routing (Switch Transformer).
5. **Load-balancing loss:** `f = one_hot(top1, N).float().mean(0)` (the *hard* fraction routed to
   each expert), `P = probs.mean(0)` (the *soft* mean probability), `L = N · Σ fᵢ·Pᵢ`.
   Balanced (uniform) → **1.0**; everything to one expert → **N**. Differentiable through P.
   Added to CE loss with weight α ∈ {0.01, 0.1}: higher α → flatter expert usage (lower CV),
   small accuracy cost.
6. **Capacity:** per batch `capacity = int(cf · T · k / N)`. Tokens assigned to a full expert are
   **dropped** (residual only). `dropped_fraction = overflow / total_assignments`; toy check:
   6 tokens, 3 experts, routing [0,0,0,1,2,2], cf=1.0 → capacity 2, expert 0 overflows by 1 → 1/6 ≈ 0.167.
   Higher cf or higher α → fewer drops.
7. **Interpretability:** topic × expert table (does the router specialize by topic?), top tokens
   per expert, consecutive-token same-expert rate vs chance (Σ uᵢ²).

### Be able to explain
- **Why two softmaxes (`gates` and `probs`).** Gates implement sparse top-k execution (hard,
  non-differentiable selection); probs over ALL experts is the smooth, differentiable signal the
  load-balancing loss needs.
- **Why the noise.** Early in training the router commits to one expert; noise keeps alternatives
  alive so specialization can emerge. (Removed at eval — deterministic routing.)
- **Why the `N·` factor in the LB loss.** It sets the scale: uniform = 1, collapsed = N — the loss
  is interpretable and its gradient is meaningful regardless of N.
- **Why f and P are multiplied.** f is what actually happened (hard), P is what the router
  believed (soft, differentiable). Their product pulls P toward uniform *where tokens actually flow*.
- **What expert capacity is for.** Real deployments batch tokens; an expert that gets 5× its
  share would blow memory/latency — overflow tokens are dropped instead.
- **Dense vs MoE parameter story.** MoE has more total parameters (8 experts) but similar active
  parameters per token (router + k experts) — capacity without proportional compute.

### How the exam asks it
- "Compute the load-balancing loss for a given routing/probability matrix." (the two sanity checks)
- "Why does the router need noise, and why only during training?"
- "A batch routes 90% of tokens to expert 3. What does the LB loss look like and what fixes it?"
- "Given T, k, N, cf — compute expert capacity and the dropped fraction." (trace)
- "Why is MoE 'more parameters, same FLOPs' — where exactly is the compute saved?"

---

## Group Assignment 2 — Transformer from scratch (sketch)

GA-2 trains/evaluates a Transformer translation model of your own (`transformer_from_scratch.py`,
`best_transformer.pt`) on the same En→De data, plus plots and evaluation JSONs. Conceptually it
fuses Lab 8 (task), Lab 10 (architecture), Lab 9 (tooling): teacher forcing, causal masks,
cross-attention, BLEU evaluation, attention visualization.

Exam angle: "your from-scratch Transformer vs the fine-tuned pretrained one — explain the
quality gap with three concrete reasons" (data scale, subword vocab, initialization/optimization
maturity).

---

## How to study from this file (suggested loop)

1. Read a lab section here (~5 min).
2. Immediately answer that lab's questions in `02_concept-QA.md` without looking.
3. Wrong or slow answers → back to this section, then to the lab notebook itself.
4. When the whole course feels narrated, switch to drill mode:
   `03` + `07` (blanks) → `04` (traces) → `06` (mock) → `08` (rapid-fire) → `01` (cheatsheet).

You know you're ready when you can answer every "How the exam asks it" bullet in this file
out loud, in one or two sentences, without notes.
