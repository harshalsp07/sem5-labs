# NLP Lecture Summaries — complete folder, one file

Summaries of every PDF in `lectures/`, written for revision: what each lecture argues, the
key concepts/formulas, and **how it connects to the labs**. Read the summary first, then the
slides only if you need the example.

| # | PDF | Topic | Pairs with |
|---|-----|-------|-----------|
| 1 | `cs224n-2022-lecture07-nmt.pdf` | Machine Translation, Seq2Seq, Attention | Lab 8, Lab 9 |
| 2 | `cs224n-2022-lecture09-transformers.pdf` | Transformers (self-attention) | Lab 10, GA-2 |
| 3 | `cs224n-2022-lecture10-pretraining.pdf` | Pretraining: GPT / BERT / T5 | Lab 9–11 |
| 4 | `cs224n-2022-lecture18-coref.pdf` | Coreference Resolution | Lab 11 (Part 1) |
| 5 | `Danqi-QA-slides-2022.pdf` | Question Answering | Lab 11 (Part 2) |
| 6 | `MOE_1.pdf` | Mixture of Experts — intro & motivation | Lab 12 |
| 7 | `MOE_2.pdf` | Mixture of Experts — Switch Transformer & engineering | Lab 12 (Tasks 3–5) |

---

## 1. Machine Translation, Seq2Seq and Attention (cs224n Lecture 7)

**One-line takeaway:** MT is `argmax_y P(y|x)`; seq2seq turns it into encode-then-decode,
and attention fixes the information bottleneck of squeezing the whole source into one vector.

### The story in 3 acts
1. **Rule-based MT (1950s–80s):** hand-written word-substitution rules. Fails because
   languages differ in syntax/idiom, not just vocabulary.
2. **Statistical MT (1990s–2010s):** learn a probabilistic model from data. Bayes rule splits
   the problem in two:
   `argmax_y P(y|x) = argmax_y P(x|y)·P(y)`
   - **Translation model** `P(x|y)` — how words/phrases correspond (fidelity), learned from *parallel* data.
   - **Language model** `P(y)` — how to write fluent target text, learned from *monolingual* data.
   - Alignments (word-level correspondences, incl. many-to-one, one-to-many) are **latent variables** learned with EM.
3. **Neural MT (2014+):** a single differentiable seq2seq (encoder-decoder) model trained end-to-end.

### Seq2seq mechanics (this is exactly Lab 8's LSTM model)
- **Encoder RNN** consumes the source and outputs a final state (h, c).
- **Decoder RNN** is initialized with the encoder state and generates the target **one token at a time**,
  each step conditioning on its own previous output.
- **Training = teacher forcing:** the decoder input is the *gold* target **shifted right** with a start token
  (`\t` in Lab 8); the target is the same sequence **shifted left** (ends with `\n`).
  - Same trick in Lab 9's HF fine-tuning: `labels = input_ids` shifted internally by the model.
- **Inference is a loop:** feed start token → argmax next char → append → feed it back → stop at end token.
  This is **greedy decoding**.
- **Exposure bias:** trained on gold history, tested on its own (possibly wrong) history.

### Attention
- Problem: the final encoder state is a **bottleneck** — sentence length grows, one fixed vector can't hold everything.
- Fix: at decoder step *t*, score every encoder state against the decoder state, softmax the scores into
  **attention weights** α, and use the weighted sum as the context vector:
  `c_t = Σ_i α_ti · h_i`, `α_ti = softmax(score(s_t, h_i))`
- Attention weights are a soft **alignment** — the direct neural successor of SMT alignments.

### Evaluation
- **BLEU:** n-gram precision vs. references with a **brevity penalty** for being too short; higher is better.
  Used in Lab 9 via `sacrebleu`.
- Neural MT outperformed phrase-based SMT, but greedy decoding can still produce fluent nonsense → beam search.

### Lab connections
- Lab 8 = this lecture, at character level, in Keras: `\t`/`\n` = start/end tokens, `return_state=True`,
  separate encoder/decoder models for inference, then beam search.
- Lab 9 = the same task with a pretrained Transformer (`opus-mt-en-de`) fine-tuned with `Seq2SeqTrainer` + BLEU.

---

## 2. Transformers (cs224n Lecture 9)

**One-line takeaway:** "Is attention all we need?" — almost: drop recurrence entirely, stack
(self-)attention + FFN blocks with residual + LayerNorm, and you get parallelizable, better models.

### Why move past RNNs (the two killer arguments)
1. **Linear interaction distance:** in an RNN, information between distant words must travel O(seq len)
   steps → long-range dependencies are hard to learn.
   Self-attention connects any two positions in **O(1)** path length.
2. **Lack of parallelizability:** RNN forward/backward passes are inherently sequential (state t needs t−1).
   Self-attention computes all positions at once → GPUs/TPUs actually used → pretraining at scale becomes possible.

### The architecture (know this cold)
- **Scaled dot-product attention:**
  `Attention(Q, K, V) = softmax(QKᵀ / √d_k) V`
  - Q = queries, K = keys, V = values (linear projections of the same x in self-attention).
  - **√d_k scaling:** unscaled dot products of high-dim vectors have variance ~d_k → huge logits →
    saturated softmax → vanishing gradients. Dividing by √d_k restores variance ≈ 1. (Verified empirically in Lab 10.)
- **Multi-head attention (MHA):** run h attention heads in parallel on projected subspace (d_model → d_k = d_model/h),
  concatenate, project back with W_O. Different heads learn different relations (syntax, coreference…).
- **Positional encoding:** attention is permutation-invariant, so position must be injected.
  Sinusoidal: `PE(pos, 2i) = sin(pos / 10000^(2i/d_model))`, `PE(pos, 2i+1) = cos(·)` — added to token embeddings.
- **Encoder block:** `x = LayerNorm(x + Dropout(MHA(x)))` then `x = LayerNorm(x + Dropout(FFN(x)))`
  (FFN = Linear → GELU/ReLU → Linear, d_model → d_ff → d_model).
- **Decoder block:** same, but self-attention is **masked** (causal — can't see the future) and there's a third
  sublayer: **cross-attention** (queries from decoder, keys/values from encoder outputs).
- Original paper: 6 layers, 8 heads, WMT'14 En-De SOTA with less training compute.

### Drawbacks & variants (good exam fodder)
- **Cost:** attention is O(T²) in sequence length.
- **Permutation invariance** → position info must be added explicitly.
- Variants: sparse/local attention, efficient attention; Transformers spread to vision (ViT), protein folding (AlphaFold2), ML for systems.
- **Scaling laws (Kaplan et al. 2020):** loss falls smoothly (power law) with model size, data, compute —
  the motivation for everything in Lecture 10 and the MoE lectures.

### Lab connections
- Lab 10 implements **all of it from scratch**: `scaled_dot_product_attention` (matches PyTorch's), `MultiHeadAttention`
  (matches `nn.MultiheadAttention`), `PositionalEncoding`, `EncoderBlock`, and a 2-layer mini-Transformer classifier on SST-2.
- GA-2 visualizes encoder self-attention and **cross-attention** of a fine-tuned translation model with BertViz.

---

## 3. Pretraining (cs224n Lecture 10)

**One-line takeaway:** word2vec-style embeddings gave one vector per word; pretraining trains
whole models on unlabeled text with a self-supervised objective, then adapts to tasks —
the recipe behind GPT (decoder), BERT (encoder), T5 (encoder-decoder).

### From embeddings to pretraining
- Problem with word2vec: one static vector per type; no context (bank₁ vs bank₂), no subwords.
- **Subword modeling:** fixed vocab + UNK is brittle (misspellings, morphology). Solution: BPE / WordPiece —
  split rare words into reusable pieces. This is why BERT has `##ing` tokens and why tokenizer vocab ≈ 30k pieces.

### Three pretraining paradigms (memorize this table)

| Family | Objective | Attention masking | Best at | Examples |
|---|---|---|---|---|
| **Decoder (GPT-style)** | Predict next token (causal LM) | causal mask | generation, in-context learning | GPT-2, GPT-3 |
| **Encoder (BERT-style)** | Masked LM + Next Sentence Prediction | bidirectional | understanding tasks (NLI, QA, classification) | BERT, RoBERTa |
| **Encoder-Decoder (T5-style)** | span corruption: mask spans → generate them | enc bidirectional, dec causal | seq2seq (translation, summarization) | T5, BART |

- BERT: `[CLS]` aggregates for classification; MLM masks ~15% of tokens (80% replace with `[MASK]`, 10% random, 10% keep).
- In **very large decoders** (GPT-3, 175B), **in-context learning** emerges: few-shot prompting with no weight updates.

### Lab connections
- Labs 9–11 are all "pretrain, then fine-tune": `opus-mt-en-de` (pretrained encoder-decoder) for MT,
  `bert-base-uncased` for SST-2 classification, `deepset/bert-base-cased-squad2` for QA.
- Lab 10's mini-Transformer (2 layers, trained on 5k examples, ~75% acc) vs BERT-base (110M params, pretrained,
  ~92% acc) is exactly this lecture's point: **pretraining is where the power comes from**, not the architecture alone.

---

## 4. Coreference Resolution (cs224n Lecture 18)

**One-line takeaway:** find all mentions that refer to the same real-world entity — mention
detection is easy, clustering mentions is hard; three model families: rule-based, mention-pair/ranking, end-to-end neural.

### Definitions that get confused (exam favorite)
- **Coreference:** two mentions refer to the same entity in the world.
- **Anaphora:** an expression (anaphor) is interpreted via a previous expression (antecedent).
  - Coreference ⊃ pronominal anaphora, but **not all anaphora is coreferential**:
    - *Bridging anaphora:* "We went to a concert. **The tickets** were expensive" (tickets ≠ concert).
    - **Bound pronouns:** "Every dancer twisted **her** knee" — her doesn't refer to a specific dancer.
  - **Cataphora:** antecedent *after* the anaphor (rare).
- Why it matters: MT (gender/number), dialogue ("book two tickets" — which showing?), QA, summarization.

### The two steps
1. **Mention detection** (easy-ish): three mention kinds — pronouns (POS tagger), named entities (NER),
   noun phrases (parser). Over-generation is fine; discard singletons at the end.
2. **Clustering mentions** (hard): group mentions into entities.

### Three model families
1. **Rule-based — Hobbs' naive algorithm (1978):** walk the parse tree from the pronoun, BFS over branches
   to the left, then previous sentences in recency order, proposing NPs as antecedents. Simple, surprisingly strong baseline.
2. **Mention-pair / mention-ranking:** train a binary classifier "do mentions m₁, m₂ corefer?" —
   deterministic processing, closest-first / best-first linking.
3. **End-to-end neural (e.g. Lee et al. 2017):** enumerate **all spans**, learn span embeddings jointly with
   mention detection + antecedent scoring — no pipeline. This is the family `fastcoref` (Lab 11) belongs to.
- **Winograd schemas** ("the trophy doesn't fit in the suitcase because **it** is too big/small") show why
  coref needs real reasoning; used as an AI-completeness test.

### Evaluation: B³ (this is Lab 11 Task 1's `bcubed()`)
For every mention m (gold and system mentions unioned; missing mentions get singleton clusters):
- `overlap = |gold_cluster(m) ∩ system_cluster(m)|`
- `P_m = overlap / |system_cluster(m)|`, `R_m = overlap / |gold_cluster(m)|`
- Average P_m and R_m over all mentions, then `F1 = 2PR/(P+R)`.
- Intuition: per-mention precision/recall of cluster membership, averaged. Lenient to near-misses, unlike MUC.

### Lab connection
Lab 11 Part 1 runs `FCoref` on the same Vanaja/Akhila text family from the slides, counts mention types with spaCy
(pronouns / NER / noun chunks — exactly the lecture's taxonomy), and computes B³ by hand against gold clusters.

---

## 5. Question Answering (Danqi Chen / cs224n Lecture 11 slides)

**One-line takeaway:** two settings — **reading comprehension** (answer from one given passage,
span extraction) and **open-domain QA** (retrieve from a big corpus, then read); SQuAD made both trainable at scale.

### Taxonomy (how questions differ)
- Source: passage vs. web corpus vs. knowledge base vs. tables vs. images.
- Question type: factoid vs. non-factoid; open-domain vs. closed-domain.
- Answer type: a span, a paragraph, a list, yes/no, unanswerable.
- History: rule-based QA since the 1960s → IBM Watson (2011, Jeopardy!) → deep learning era = pretrained LMs (BERT).

### Reading comprehension
- Task: `(Passage P, Question Q) → A`. On **SQuAD**, A must be a **span of P**.
- **SQuAD:** 100k+ crowdsourced (passage, question, answer) triples from Wikipedia; ~100–150-word passages.
  - Evaluation (memorize the formulas):
    - **EM (exact match):** 1 iff normalized prediction equals a normalized gold answer.
      Normalization: lowercase, strip articles (a/an/the), strip punctuation, collapse whitespace.
    - **F1:** token-overlap (bag of words) precision/recall F1 between prediction and gold.
    - For dev/test there are **3 gold answers** per question → take the **max** over golds, then average over examples.
    - Human performance ≈ EM 82.3 / F1 91.2 — SQuAD v1.1 is essentially solved.
  - Related datasets: TriviaQA (trivia + distant supervision), Natural Questions (real Google queries; answers may be
    absent), **HotpotQA** (multi-hop, needs two Wikipedia pages).
- **BERT for extractive QA (Lab 11's `extract_answer`):**
  - Input: `[CLS] question [SEP] passage [SEP]`.
  - The model outputs a **start logit and an end logit per token**; the best span maximizes `start_logit[s] + end_logit[e]`
    subject to `e ≥ s` and `e − s < max_answer_len`, with (s, e) restricted to the **context** portion (not the question).
  - **SQuAD 2.0 / unanswerable questions:** the `[CLS]` position has its own start+end logits — a high `[CLS]` score
    vs. the best span score is the "no answer" signal.
- **Open-domain QA = retriever + reader:**
  1. **Retrieve** top-k passages (TF-IDF/BM25 classically; dense embeddings in modern systems) — Lab 11 uses
     `TfidfVectorizer` + cosine similarity.
  2. **Read** each retrieved passage with the extractive model; pick the answer with the **highest reader score** across
     all passages.

### Lab connection
Lab 11 Part 2 = this lecture verbatim: `deepset/bert-base-cased-squad2` span extraction with logit heatmap plots,
CLS-based unanswerable detection, hand-written `normalize_answer` / `exact_match` / `token_f1`, and a small
retrieve-then-read pipeline.

---

## 6. Mixture of Experts — Part 1 (MOE_1.pdf)

**One-line takeaway:** scaling laws say bigger is better, but dense models scale compute per token linearly
with parameters; MoE adds parameters (experts) while activating only a few per token — more capacity, ~same FLOPs.

### Motivation
- Model sizes: VGG-144M → RoBERTa-L 355M → GPT-2XL 1.5B → GPT-3 175B → **Switch Transformer 1.6T**.
- Training cost reality: GPT-3 ≈ 60k A100-days; Switch ≈ 540k A100-days.
- **Neural scaling laws:** loss improves smoothly (power law) with model size / data / compute —
  so we want huge models, if we can afford them.
- MoE idea: **sparsely activated** layers — conditionally route each token through a small subset of "experts".

### Core formulation (know this)
- MoE layer: `y = Σ_i G(x)_i · E_i(x)` where `E_i` are experts (FFNs) and `G(x)` is the **gating network** (router).
- **Sparse MoE as a layer:** in a Transformer block, replace the dense FFN with an MoE layer.
- Pros: more parameters without proportional FLOPs; efficient pretraining; faster inference per token.
- Cons: **training instability**, **router collapse** (all tokens → one expert), possible divergence,
  **memory** — all experts must sit in GPU memory even though only a few run.

### Key vocabulary
- Router / gating network, top-k routing, sparse activation, conditional computation,
  router collapse, expert specialization, expert capacity.

---

## 7. Mixture of Experts — Part 2 (MOE_2.pdf)

**One-line takeaway:** the Switch Transformer makes routing dead simple (top-1), shows MoE scaling beats
dense scaling at matched FLOPs, and engineering (capacity factor, load-balancing loss, expert parallelism)
is what makes it actually train.

### Switch Transformer
- **Top-1 greedy routing:** each token goes to exactly ONE expert (the argmax of the router softmax).
  Simpler than top-k; T5 MoE-ified: base 223M params → 256 experts, 14.7B params.
- **Sparse scaling laws:** at **matched FLOPs per token**, MoE models beat dense models on both asymptotic
  performance and sample efficiency; returns diminish as #experts grows.
- Wall-clock caveat: matched FLOPs ≠ matched time — router compute and **all-to-all communication** (expert parallelism)
  cost extra clock time; still ~7× faster pretraining than T5-base at equal quality.

### Load balancing (directly = Lab 12 Task 3)
- **Router collapse** is the failure mode: without help, the router keeps sending everything to one expert.
- **Auxiliary load-balancing loss** (added with weight α):
  `L_aux = N · Σ_i f_i · P_i`
  - `f_i` = fraction of tokens whose top-1 expert is i (actual routing, non-differentiable — hence the dot product).
  - `P_i` = mean router probability for expert i (differentiable).
  - **N experts, uniform ⇒ loss = 1** (minimum); **all tokens to one expert ⇒ loss = N** (maximum).
  - Lab 12 sanity checks: balanced → 1.000, all-to-expert-0 → 8.000 (N=8). α ∈ {0.01, 0.1} tested; α=0.1 gives
    visibly flatter expert usage (lower usage CV) at a small accuracy cost.
- **Expert capacity & dropping:**
  `capacity = capacity_factor × tokens_per_batch × k / N_experts`
  Tokens routed to a full expert are **dropped** (pass through with residual only). Lab 12 Task 4 measures
  `dropped_fraction` for capacity factors 1.0–2.0: higher α (balancing) → fewer drops.

### Also covered
- **Expert parallelism:** experts live on different devices; tokens are all-to-all routed to wherever their expert sits.
- Takeaway for the lab exam: MoE = capacity for free-ish, but you pay with balancing losses, capacity factors,
  and communication overhead.

### Lab connection
Lab 12 implements `NoisyTopKRouter` (k=2 / k=1), `SwitchRouter` (k=1, no noise), the `MoELayer` that runs only
selected tokens through each expert, `load_balancing_loss`, `usage()`, and `dropped_fraction` — i.e., this lecture,
end to end, on AG News topic classification.

---

## Cross-lecture thread (how it all fits)

```
n-gram LMs  ──►  word embeddings (word2vec/GloVe)  ──►  RNNs (LM, tagging, sentiment)
     │                                                    │
     │                                          seq2seq + attention (Lab 8)
     │                                                    │
     └── SMT noisy channel ─── BLEU ──────────────────────┼── Transformers (Lab 10, GA-2)
                                                          ├── Pretraining: GPT/BERT/T5 (Labs 9-11)
                                                          ├── Coreference + QA (Lab 11)
                                                          └── Scale it up ──► Mixture of Experts (Lab 12)
```

- Lectures 7–10 build the architecture; Labs 8–10 build the architecture by hand and by API.
- Lectures on QA/coref are task lectures; Lab 11 is their practical counterpart.
- MOE lectures answer "what next after Transformers get huge"; Lab 12 is the experiment.
