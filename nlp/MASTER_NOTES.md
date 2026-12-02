# NLP Course — Master Notes

One file for the whole course: **12 labs + 2 group assignments + 7 lectures**.
Read it top to bottom once, then use it as a lookup. For exam practice, pair it with
[`lab-exam-prep/`](lab-exam-prep/) — especially `02_concept-QA.md`, `07_code-fill-in-the-blanks.md`
and `08_rapid-fire-revision.md`. Lecture-level detail lives in
[`lectures/LECTURE_SUMMARIES.md`](lectures/LECTURE_SUMMARIES.md).

---

## Course map

| Lab | Topic | What you built | Core idea |
|-----|-------|----------------|-----------|
| 1 | Spelling correction | Noisy-channel corrector on Holbrook errors + edit distance | `argmax_c P(c)·P(w\|c)` |
| 2 | n-gram LMs | Trigram LM: counts → add-k → interpolation → perplexity → tuning on dev | Smoothing redistributes mass |
| 3 | Parsing | PCFG in CNF + Viterbi parse; spaCy dependency path (BFS) | CKY needs binary rules |
| 4 | Dependency parsing | MST parser from scratch: Chu-Liu/Edmonds + structured perceptron training | Greedy fails on cycles → contract |
| GA-1 | Classic pipeline trio | Word segmentation + HMM POS tagging · arc-standard parser · SymSpell corrector | DP, transitions, noisy channel |
| 5 | Word embeddings | BoW → GloVe → CBOW & skip-gram trained from scratch in NumPy | Dense geometry carries meaning |
| 6 | Language models II | n-gram vs fixed-window NN vs RNN LM, compared by perplexity | Recurrence beats fixed windows |
| 7 | RNNs for tasks | Sentiment (LSTM) + POS tagging (LSTM vs BiLSTM, masked accuracy) | Right context matters |
| 8 | Seq2Seq MT | Char-level LSTM encoder-decoder En→De + greedy + beam search | Shift-right inputs; add logs |
| 9 | Pretrained MT | Fine-tune `opus-mt-en-de` with HF Trainer; BLEU; BertViz attention | Pretraining + transfer |
| GA-2 | Transformer MT | Same task, Transformer, comparison vs Lab 8's LSTM + attention plots | Transformers dominate |
| 10 | Transformers | SDPA, MHA, positional encoding from scratch; mini-Transformer vs BERT on SST-2 | √d_k, masks, residuals |
| 11 | Coref + QA | fastcoref + B³ · BERT SQuAD2 span QA + EM/F1 · retrieve-then-read | Mentions, spans, retrieval |
| 12 | Mixture of Experts | NoisyTopKRouter / Switch / load-balancing / capacity on AG News | Sparsity needs balancing |

Lecture ↔ lab pairing: L7↔Lab 8, L9↔Lab 10/GA-2, L10↔Labs 9–11, L18↔Lab 11, QA slides↔Lab 11, MOE 1–2↔Lab 12.

---

## Part A — Classical NLP (Labs 1–4, GA-1)

### Lab 1 — Noisy-channel spelling correction
- Data: Holbrook `<ERR targ=correct>wrong</ERR>` pairs → `error_pairs` dict + big Counter vocab
  (Holbrook + Brown + Gutenberg + Reuters + NLTK words).
- **Language model:** `P(c) = (count(c)+1)/(TOTAL+V)` — add-1 so unseen words aren't impossible.
- **Error model:** `P(w|c) = 0.95^(d²)` — d=1 → 0.95, d=2 → 0.81. Squaring punishes distance-2 hard.
- **Score:** `P(c)·P(w|c)`, argmax over candidates.
- **Candidates, Norvig-style:** `_edits1` = deletes/transposes/replaces/inserts (O(26·len), not O(V));
  `_edits2` filters to known words. Fallback chain: known(w) → edits1 → edits2 → {w}.
- Handles punctuation by stripping and re-attaching around the corrected core.
- Compared against `pyspellchecker`.
- **Trap:** forgetting `P(c)` makes "teh → tech" style wrong — the LM term is what prefers common words.
- **Trap:** candidate generation is *generative* (build strings, check vocab); edit distance is *comparative*
  (score two given strings). Lab 1 uses generation for speed, exact DP for scoring.

### Lab 2 — n-gram language models
- Pipeline: clean (lowercase, strip punct) → `[<s> <s>] words [</s>]` → Counter of uni/bi/trigrams → V = distinct types.
- `calculate_trigram_prob`: `(tri_count + k)/(hist_count + k·V)`; k=0 → MLE (0.0 when history unseen).
- Sentence score: Σ log₂ P — **log space**; any P=0 ⇒ logprob = −inf ⇒ PP = inf.
- `PP = 2^(−L/N)`, N = real words + 1 (`</s>` predicted, `<s>` not).
- Interpolation: `λ₃P₃ + λ₂P₂ + λ₁P₁` with Σλ=1; each component computed as *unsmoothed MLE* —
  interpolation IS the smoothing, so a zero component only kills the sentence if its own λ doesn't save it…
  actually if `p_tri = 0` the sum can still be positive via `p_bi`/`p_uni`. Add-k with any P=0 in the
  numerator→0 path is fatal; interpolation is more forgiving (that's why its best λ mix beats best k).
- Tuning on the **held-out test/dev set**: best k ∈ {0.01…10} → small k; grid-search λ in 0.1 steps.
- **Trap:** `V` is vocabulary size (types), not token count; `total_tokens = Σ unigram counts`.

### Lab 3 — Probabilistic parsing + dependency paths
- PCFG must be **CNF** for Viterbi/CKY: `VP -> V NP PP` becomes `VP -> V VP_PP[0.3]`, `VP_PP -> NP PP[1.0]`
  — probability preserved by the product.
- ViterbiParser returns the single **max-probability** tree; ties broken by rule products:
  NP-attachment wins here (`0.7·0.6 = 0.42 > 0.3·1.0 = 0.30`).
- spaCy: `dep_ == "ROOT"` finds the root; `nsubj` child = subject; BFS over **undirected** dependency
  edges (head + children) gives the shortest path; print word/POS/head/dep for each path token.

### Lab 4 — MST parser (Chu-Liu/Edmonds) + structured perceptron
- Tree validity checker: no arc into ROOT, one head each, no self-loop, no cycle, all reachable, n−1 arcs.
- **Greedy best-incoming** fails when cycles appear (A→B and B→A both top-scored).
- **Chu-Liu/Edmonds:** greedy → `detect_cycle` (follow head pointers) → `contract_cycle` into a supernode →
  recurse → `expand_cycle`.
  - Contraction math: for outside edge (u→v), `adjusted = s + cycle_total − old_incoming_score(v)`.
    Intuition: swapping the incoming edge must not lose the rest of the cycle.
  - Keep the **max** adjusted entering edge and **max** leaving edge per (super)node.
- **Learned parser:** `arc_features` (head word, dep word, head POS, dep POS, direction, distance, word pair)
  → `score = w·f` → build dense score graph → CLE inference → if predicted ≠ gold:
  `w += η·Φ(gold) − η·Φ(predicted)` (structured perceptron). Mistakes per epoch drop to 0.
- **Trap:** exhaustive MST = product of head choices, filter valid trees, max total — only feasible tiny;
  CLE is the polynomial algorithm that provably matches it.

### GA-1 (summary already in `Group Assignment 1/QUESTIONS_1_TO_3_SUMMARY.md`)
- Q1 word segmentation + POS: trigram LM (Jelinek-Mercer) + 2nd-order HMM with Lidstone smoothing + suffix backoff.
- Q2 arc-standard transition parser: SHIFT/LEFT-ARC/RIGHT-ARC with precondition guards, logistic-regression classifier, UAS/LAS.
- Q3 SymSpell corrector: symmetric-delete index (~280k keys) — 8–12× faster than standard edit-1 generation.

---

## Part B — Embeddings & RNNs (Labs 5–7)

### Lab 5 — From BoW to CBOW/Skip-gram
- **BoW:** count vectors; cosine similarity. king-sentence vs queen-sentence highly similar —
  but the similarity comes from shared function words, not meaning.
- **GloVe:** pretrained 50-d vectors; `similarity`, `most_similar(positive=…, negative=…)` analogies;
  PCA 2-D plots; the man→king / woman→queen arrows are nearly parallel (cos ≈ 1 in 2-D space).
- **CBOW from scratch (NumPy):**
  - pairs: `(context_list, target)` per position, window 2, boundaries clipped (`max(0, i−w)`, `min(n, i+1+w)`).
  - `stable_softmax`: subtract max first — verified with inputs ±1000 → no NaN.
  - init: `randn(V, d)·0.01` for W1 (input embeddings), `randn(d, V)·0.01` for W2 (output).
  - forward: `h = mean(W1[context], axis=0)`, `u = h@W2`, `ŷ = softmax(u)`.
  - loss: `−log(ŷ[target]+eps)`.
  - backward: `e = ŷ − y`; `dW2 = outer(h, e)`; `dh = W2@e`; `dW1[ctx] += dh/k` (k context words).
  - SGD: `W -= lr·dW`. Loss falls; nearest neighbours via cosine on W1 rows.
- **Skip-gram:** pairs `(center, one_context)` — up to 2w pairs per position; `h = W1[input_idx]`
  (no average); `dW1[input_idx] = dh` (single row). Trains slower per epoch (more pairs), better rare words.
- **Trap:** the *input* embedding is `W1[target]` when W1 is used as output lookup — but in this
  implementation the softmax weight for class t is `W2[:, t]`. Know which matrix is which.
- **Trap:** `dW1` is zero everywhere except context rows — the test asserts untouched rows are exactly 0.

### Lab 6 — Three LMs by perplexity
- Same corpus, three models: **n-gram**, **fixed-window neural** (embed + flatten + linear), **RNN LM**
  (embedding → RNN → linear to vocab).
- Training loop: sequences of ids → next-token targets; cross-entropy; report test **perplexity**.
- Expected ordering: RNN < fixed-window < n-gram. Why: RNN keeps unbounded-length history with shared
  parameters; fixed window truncates context; n-grams explode in parameter space and stay sparse.

### Lab 7 — RNNs for tagging & sentiment (Keras)
- Sentiment: `mini_sentiment.tsv` → vocab (pad/unk first) → `pad_sequences(SENT_LEN)` →
  `Embedding → LSTM(32) → Dense(1, sigmoid)` → binary cross-entropy; score by length bucket —
  **LSTM beats SimpleRNN on long reviews** (memory of distant words).
- Tagging (Treebank, universal tagset):
  - ids start at 2 for words (`<PAD>`=0, `<UNK>`=1), 1 for tags (`<PAD>`=0); pad **post**.
  - model: `Embedding(len(words)+2, mask_zero=True) → LSTM(RNN_UNITS, return_sequences=True) →
    TimeDistributed(Dense(len(tags)+1, softmax))`; loss `sparse_categorical_crossentropy`.
  - `masked_accuracy`: `y != 0` mask, argmax over last axis; agrees with `evaluate()` because the mask propagates.
  - per-tag accuracy, worst first (rare tags suffer).
  - BiLSTM: `Bidirectional(LSTM(...))` — ~2× params, better accuracy; disagreement list on ambiguous words
    ("book" NOUN vs VERB) — right context resolves it.

---

## Part C — Seq2Seq & Transformers (Labs 8–10, GA-2)

### Lab 8 — Char-level LSTM seq2seq En→De
- Data: `deu.txt` tab-separated; 10k pairs; German wrapped `'\t' + text + '\n'` (start/end markers).
- Three one-hot tensors: encoder input, decoder input, decoder **target** = input **shifted left**
  (`if t > 0: target[i, t−1] = char`), padded with the space character.
- Training model: encoder `LSTM(latent_dim, return_state=True)` → `[h, c]`;
  decoder `LSTM(latent_dim, return_sequences=True, return_state=True)` with `initial_state=encoder_states`
  → `Dense(num_decoder_tokens, softmax)`. `Model([enc_in, dec_in], dec_out)`, rmsprop, categorical CE.
- **Inference models** reuse the SAME layer objects: encoder_model = enc_in → states;
  decoder_model = `[char] + [h, c]` → `[probs, new_h, new_c]`.
- Greedy loop: encode once → feed `\t` → argmax → stop at `\n` → feed back sampled char, carry `[h, c]`.
- **Beam search:** keep k live beams `(score, text, seq, states)`; expand top-k chars per beam;
  `new_score = score + log(p+1e-12)`; finished beams (`\n`) set aside; keep k best; finally
  length-normalize `score / max(len,1)^α` (α=0.7); k=1 must equal greedy exactly.
- **Trap:** one-hot rows are per-timestep 3-D arrays; `output_tokens[0, -1, :]` is the LAST step's distribution.

### Lab 9 / GA-2 — Pretrained Transformer MT (HuggingFace)
- `opus-mt-en-de` tokenizer + `AutoModelForSeq2SeqLM`; `preprocess_function` tokenizes English and
  sets `model_inputs["labels"] = tokenizer(text_target=German).input_ids`.
- `DataCollatorForSeq2Seq` pads dynamically; labels padded with **−100** (ignored in loss) —
  in `compute_metrics` you must replace −100 with `pad_token_id` before decoding.
- BLEU via `sacrebleu`; references must be a **list of lists** (`[[ref]]`); `predict_with_generate=True`.
- `Seq2SeqTrainer` + `Seq2SeqTrainingArguments` (lr 2e-5, 3 epochs, batch 16); save + `generate()` inference.
- Attention visualization with **BertViz**: encoder self-attention (input↔input) and cross-attention
  (German token ↔ English token alignment) — `output_attentions=True` and eager attention implementation.
- GA-2 = same task with from-scratch-style transformer training (`transformer_from_scratch.py`) and comparisons.
- **Trap:** LSTM (Lab 8) produces word salad on unseen sentences; the pretrained Transformer is fluent —
  pretraining + subword vocabulary, not architecture, is the difference.

### Lab 10 — Transformers from scratch
- `scaled_dot_product_attention(Q,K,V,mask)`: `scores = QKᵀ/√d_k` → `masked_fill(mask==0, -1e9)` →
  softmax(dim=-1) → `@V`. Validated against `F.scaled_dot_product_attention`; weights rows sum to 1;
  masked positions get ≈0 weight.
- Scaling experiment (d_k=512): unscaled softmax max ≈ 1.0 (saturated); scaled weights spread out —
  healthy gradients. Theory: score std ≈ √d_k.
- `MultiHeadAttention`: 4 linears (W_q, W_k, W_v, W_o); `split_heads` = view + transpose(1,2);
  concat heads = transpose(1,2).contiguous().view(B, T, d_model). Matches `nn.MultiheadAttention` bit-for-bit.
- `PositionalEncoding`: pe zeros (max_len, d_model); even dims `sin(pos·div)`, odd `cos`;
  `div_term = exp(arange(0,d,2)·(−log(10000)/d))`; forward = `x + pe[:, :T]`.
- `EncoderBlock`: `x = LN(x + Drop(MHA(x)))` then `x = LN(x + Drop(FFN(x)))`, FFN = Linear(d→d_ff)→GELU→Drop→Linear.
- `MiniTransformerClassifier`: embeddings + PE → 2 encoder blocks → masked mean pooling → Linear(2). Trained
  on 5k SST-2 with AdamW; ~75–78% test accuracy.
- BERT-base fine-tuned (`AutoModelForSequenceClassification`): ~92%, 110M params vs mini's ~few-M
  — the lesson of pretraining (Lecture 10).
- **Traps:** √d_k only on QKᵀ; −1e9 **before** softmax (0 would still weight exp(0)=1); softmax over last
  axis; attention mask must become (B,1,1,T) to broadcast over heads.

---

## Part D — Pretrained models for language tasks (Lab 11)

### Coreference (Part 1)
- `fastcoref.FCoref`: `predict(texts=…)` → `get_clusters(as_strings=True)` — clusters of mention strings
  (e.g. `Barack Obama → He → Obama → His`).
- Mention types via spaCy: `token.pos_ == 'PRON'`, `doc.ents`, `doc.noun_chunks` — the lecture's three kinds.
- **B³ by hand** (`bcubed(gold, system)`): mention→cluster maps (missing mentions = singletons);
  per mention `P_m = |g∩s|/|s|`, `R_m = |g∩s|/|g|`; average over the union of mentions; `F1 = 2PR/(P+R)`.

### Extractive QA (Part 2)
- `deepset/bert-base-cased-squad2`; input `[CLS] question [SEP] context [SEP]`.
- `extract_answer`: find `sep_token_id` positions → context span = between the first and second `[SEP]`;
  double loop over (s, e) with `e < s + max_answer_len`, skip `##` subword starts;
  **score = start_logits[s] + end_logits[e]**; decode `tokens[s:e+1]`.
- Logit plots: bar charts of start/end logits with the predicted positions highlighted — the start logit
  spikes at the answer's first token.
- **Unanswerable (SQuAD 2.0):** `cls_score = start_logits[0] + end_logits[0]`; if `cls_score > span_score`
  → no answer.
- Metrics: `normalize_answer` (lowercase, drop a/an/the, punctuation→space, collapse whitespace);
  `exact_match` = normalized string equality (1/0); `token_f1` = Counter-intersection precision/recall
  with `2pr/(p+r)`, max over golds.
- **Open-domain QA:** `TfidfVectorizer` + cosine similarity retriever (top-k) → run the reader on each
  passage → answer with the highest reader score.

---

## Part E — Mixture of Experts (Lab 12 + MOE lectures)

- Backbone: `TinyTransformerClassifier` on AG News (4 topics): embedding + learned positional embedding →
  `nn.MultiheadAttention` (pre-LN) → **FFN slot** = one dense `Expert` OR an `MoELayer` (with residual
  around it) → masked mean pooling → 4-way softmax. Real tokens only are fed to the FFN.
- `Expert` = Linear(d_model→d_hidden) → ReLU → Linear(→d_model).
- **NoisyTopKRouter:** `w_gate`, `w_noise` (both `bias=False`); training-only noise
  `randn_like·softplus(w_noise(x))`; **KeepTopK** = topk → full −inf tensor → scatter top values →
  `gates = softmax(kept)` (exactly k non-zeros, row sums 1); `probs = softmax(all logits)` for the LB loss.
- **MoELayer:** for each expert i, select rows with `gates[:, i] > 0`, run **only those** through the expert,
  `y[idx] += gates[idx, i:i+1] * expert(x[idx])`. Store `probs`, `top_idx`, `top1`.
- **SwitchRouter:** k=1, no noise — `softmax(w_gate)` → `max(dim=-1, keepdim=True)` → scatter.
- Router movement metric: `‖w_gate_after − w_gate_before‖` — top-2 moves most, switch least.
- **Load-balancing loss:** `f = one_hot(top1, N).float().mean(0)` (hard shares),
  `P = probs.mean(0)` (soft probs), `loss = N · Σ fᵢ·Pᵢ`.
  Sanity: uniform balanced → **1.000**; all→expert 0 → **8.000** (N=8). α ∈ {0.01, 0.1}: higher α →
  flatter usage (lower CV), tiny accuracy cost.
- **Capacity:** `capacity = int(cf · T · k / N)` per batch; overflow = Σ max(0, count−capacity);
  `dropped_fraction = overflow / (T·k summed over batches)`. Toy check: 6 tokens, 3 experts,
  routing [0,0,0,1,2,2], cf=1.0 → 1/6 ≈ **0.167**.
- Interpretability: topic × expert table (favourite experts), top tokens per expert,
  consecutive-token same-expert rate vs chance (`Σ uᵢ²`).
- **Traps:** `probs` is over ALL logits (needed for a differentiable LB loss); noise only in
  `self.training`; scatter dim = −1; LB loss has the `N·` factor; capacity scales with k and shrinks with N.

---

## Part F — Lectures in one breath

- **L7 NMT:** SMT decomposes with Bayes (translation model + LM, latent alignments via EM); seq2seq
  replaces it; attention removes the bottleneck; BLEU grades it.
- **L9 Transformers:** RNNs = O(n) interaction path + unparallelizable; self-attention = O(1) path,
  fully parallel; stack MHA + FFN with residual+LN; sinusoidal positions; O(n²) cost; scaling laws.
- **L10 Pretraining:** subwords fix UNK; decoder=next-token, encoder=MLM, encoder-decoder=span corruption;
  GPT-3's in-context learning; BERT `[CLS]`.
- **L18 Coref:** mentions vs entities; anaphora ≠ coreference (bridging, bound pronouns); Hobbs' algorithm;
  mention-pair/ranking; end-to-end span enumeration; B³ evaluation.
- **QA slides:** SQuAD (spans, EM/F1 with 3 golds, max); BERT start/end logits; unanswerable `[CLS]`;
  open-domain = retrieve → read.
- **MOE 1–2:** scaling laws → sparsity; `y = ΣGᵢEᵢ`; Switch = top-1; sparse scaling beats dense at matched
  FLOPs; load balancing, capacity, expert parallelism; T5-base → 14.7B at 7× pretraining speed.

---

## The 12 ideas the course keeps testing

1. Smoothing (add-k / interpolation / backoff) turns zero probabilities into small ones.
2. Log-space arithmetic everywhere probabilities multiply.
3. Perplexity = 2^(−avg log₂ likelihood); lower better; comparable only on the same test set.
4. Noisy channel = LM (what words are likely) × error model (what typos are likely).
5. DP fills tables: edit distance (min), Viterbi (max + backpointers), CKY (max over splits, CNF).
6. Global structure needs global algorithms: Chu-Liu contraction beats greedy; Viterbi beats per-step greedy.
7. Sparse counts → dense embeddings: geometry (cosine) carries semantics; analogies are vector offsets.
8. CBOW/skip-gram are two matrices and a softmax; gradients: `e = ŷ−y`, `outer(h,e)`, context rows ÷ k.
9. RNNs remember locally; LSTMs gate memory; BiLSTMs see the future; masks make padding invisible.
10. Seq2seq = shift-right teacher forcing, greedy/beam inference, length-normalized log scores.
11. Attention with √d_k, −1e9 masks before softmax, multi-head splits, additive positions, residual+LN.
12. Scale needs conditionals: top-k routing + load balancing + capacity — otherwise the router collapses.
