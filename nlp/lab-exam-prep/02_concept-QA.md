# Conceptual Q&A, lab-by-lab

Read the question, pause, commit to an answer, then read the **A:** and any ▸ **Trap**.

---

## Lab 1 — Spelling correction, noisy channel, edit distance

**Q1. Write the noisy channel objective for spelling correction and explain what each piece does.**
A: `argmax_c P(c) · P(w|c)`. `P(c)` = language model (is this a real English sentence?), `P(w|c)` = error model (how likely did `c` become the typo `w`?). The LM prevents picking a weird word; the error model prevents picking a correct-but-random word.

**Q2. In the lab, the error model was `P(w|c) = 0.95^(d²)`. What is this doing logically?**
A: It decays fast with edit distance: 1 typo → 0.95, 2 typos → ~0.90. So a 1-edit candidate almost always beats a 2-edit candidate *unless the LM strongly prefers it*. It encodes "typos are usually small".

**Q3. Why do we smooth the unigram LM with add-1? What breaks without it?**
A: A candidate word that never occurs in the corpus gets P = 0, and multiplying by 0 eliminates the whole candidate regardless of the error model. Add-1 moves a tiny mass to unseen words.

**Q4. Difference between non-word and real-word errors?**
A: Non-word: the token is not a dictionary word (`teh`) → find candidates by edit distance. Real-word: the token IS a word (`their` for `there`) → edit distance alone can't help; need **context** (e.g. bigram probability ratio vs threshold). GA1 did exactly this.

**Q5. What do the base cases of the edit-distance DP table mean?**
A: `D[i][0] = i` = transform first i characters into empty string = delete i times; `D[0][j] = j` = insert j times. Everything is caught by a deletion/insertion.

**Q6. Complexity of edit distance? Space too?**
A: Time O(mn), space O(mn) (reducible to O(min row) since only the previous row is needed).

**Q7. Why generate candidates first instead of scoring every word in the vocabulary?**
A: Vocab is huge (10⁵–10⁷); candidates with edit distance ≤ 2 are few. Candidate generation (edit-1 operations, or SymSpell's precomputed deletions) prunes the search, then the argmax scores only the shortlist.

**Q8. Why is SymSpell (precomputed 1-deletes) faster than Norvig's edit-1-on-the-fly?**
A: Norvig recomputes candidates from the query each time (~30-ish edit variants each), SymSpell does ONE delete per query and looks them up, because any edit-1 match is a common 1-deletion of query and dictionary word. Both trade memory for time.

---

## Lab 2 — N-gram LMs, smoothing, perplexity

**Q9. Why is raw MLE unusable for n-gram probabilities?**
A: Any unseen bigram/trigram gets probability 0, so a whole sentence gets 0. Probability mass is "spent" only on observed events. Smoothing redistributes mass from frequent events to unseen ones.

**Q10. Add-k smoothing formula — and what does the k do when k = 0? k very large?**
A: `(C(h,w)+k)/(C(h)+kV)`. k=0 → back to MLE (no smoothing). k→very large → distribution flattens toward uniform 1/V, which destroys frequency information. That's why k is tuned on held-out data.

**Q11. Why do trigram models pad with **two** start tokens?**
A: The first real word has a trigram context `<s> <s>`; the second has `<s> w1`. One start token would leave the first word with a degenerate bigram-only context; padding makes contexts uniform.

**Q12. Interpolation (Jelinek–Mercer): why combine 3 models, and why must λ's sum to 1?**
A: Trigram is precise but sparse; unigram is robust but context-free; bigram is the middle ground. Weighted mixture keeps it a proper probability distribution (sums to 1 over the vocab) and lets data smoothness decide the mix — weights are tuned on held-out data.

**Q13. Why compute probabilities in log-space?**
A: A 10-word sentence's probability is ~1e−12; a 40-word one underflows float. Also turns products into sums (cheaper, more numerically stable, and the derivative is simpler).

**Q14. Give the perplexity formula and interpret it as an English sentence.**
A: `PP = P(w1..wN)^(−1/N) = 2^(−(1/N)Σ log₂ P(wi|ctx))`. "The model is, on average, as confused as choosing uniformly among PP words at each next word." PP = 10 on news text ≈ branching factor of 10.

**Q15. Two models: A gives avg log₂-likelihood per word −3.1, B gives −4.0. Which is better and what are the perplexities?**
A: A. PP_A = 2^3.1 ≈ 8.6, PP_B = 2^4.0 = 16. Lower PP = less surprised.

**Q16. Can you compare perplexity of a word-level model vs char-level model? Why not?**
A: Not directly — N and tokens differ (chars are ~4× words); the averaging unit differs. Only compare models on the identical test set/tokenization.

**Q17. Why tune k and λ on a held-out set rather than the training set?**
A: On training data the optimum tends toward k→0/λ→trigram (overfits because training counts are seen); held-out data reflects generalization to unseen events, which is what smoothing is for.

---

## Lab 3 — CFG, CKY, PCFG, Viterbi, dependency parsing

**Q18. Why must CKY take a CFG in Chomsky Normal Form?**
A: CKY's power comes from **splitting each span into two parts** at every position k. That requires every rule to be binary (`A→B C`) or preterminal (`A→word`). Unit rules (A→B) would make span sizes disagree with the chart and can loop; 3+ children need binarization (e.g. `VP→V NP PP` → `VP→V X`, `X→NP PP`).

**Q19. Complexity of CKY vs naive enumeration of trees?**
A: Naive parsing of a length-n sentence can be exponential in n (Catalan number of trees). CKY = O(n³) chart cells × grammar constant — shared subtrees are computed once (DP).

**Q20. What does one chart cell hold, and what does a successful parse look like in the chart?**
A: Cell (i, j) holds the set of non-terminals that can span words i..j (with backpointers). Parse succeeds if `S ∈ chart[0][n]`.

**Q21. In a PCFG, what is the probability of a whole parse tree? Where do the per-rule probabilities come from?**
A: Product of the probabilities of every rule application used. Rule probabilities are estimated from a treebank as `count(A→β)/count(A)`, normalized so Σ over expansions of A = 1.

**Q22. "saw the man with a telescope" — what are the two parses and what decides them in a PCFG?**
A: PP attaches to VP (saw...with telescope) or to NP (man with telescope); both are grammatical. A PCFG picks the argument with the **higher product of rule probabilities** — probability handles ambiguity the grammar alone can't.

**Q23. When binarizing `VP → V NP PP` in a PCFG, why introduce an intermediate non-terminal (e.g. VP@/VP_PP) instead of a fresh arbitrary symbol?**
A: The intermediate must carry probability mass: splitting differently can change the total probability of derivations if you merge/rename without care; introducing `VP@ → NP PP`, `VP → V VP@` preserves the tree probability decomposition.

**Q24. ViterbiPCFG vs the CKY enumerator — same chart, what changes?**
A: Instead of storing **all** derivations, each cell keeps the **max-probability** derivation per non-terminal (max over splits). Same O(n³), deterministic best parse.

**Q25. Constituency vs dependency parsing — one-line difference?**
A: Constituency = phrase-internal bracketing (tree spans over words); dependency = word-to-word head→dependent arcs (lexical, robust to word order). Lab 3 used spaCy's dependency trees as an undirected graph (BFS for shortest path between tokens).

**Q26. Why was the lab's "shortest path between two tokens in the dep tree" an undirected BFS?**
A: A dependency tree is a rooted tree with directed arcs, but "relation path distance" between any two words in a sentence typically goes up to a shared ancestor and down — a directed walk would not always exist; DFS/BFS on the undirected version finds the minimal hop path.

---

## Lab 4 — MST parsing, Chu-Liu/Edmonds, structured perceptron

**Q27. List the validity conditions for a dependency tree.**
A: every non-root word has exactly ONE head; ROOT has no incoming arc; no self-loops; no cycles; all words reachable from ROOT (connected); arcs from the real ROOT = 1; total arcs = #words.

**Q28. Why can't we just pick the best incoming arc for every dependent (greedy)? Give the failure sketch.**
A: Greedy-by-node ignores global structure: it can produce **cycles** among words (a→b, b→a) and leave other nodes disconnected from ROOT. Edmonds fixes this: after greedy, contract each cycle into a supernode and re-choose the best arcs, **adjusting** scores, then expand.

**Q29. State the contraction score adjustment for Chu-Liu/Edmonds.**
A: When contracting a cycle C, a candidate arc `u → v` (v inside C, u outside) gets a blended score
`score′(u→C) = score(u→v) + CycleScore − score(previous best arc INTO v within C)`.
Logically: "you gain the whole cycle, minus the arc you'd have to displace."

**Q30. Why does structured perceptron need inference inside the training loop (unlike ordinary perceptron/SGD on a classifier)?**
A: The output space is structured (thousands of whole trees, not one class): prediction = the best TREE under the current weights, which requires running an inference algorithm (Chu-Liu/Edmonds) — not a softmax over a fixed label list. Only after predicting can you compare ŷ to gold and update `w += φ(gold) − φ(ŷ)` on mistakes.

**Q31. Why does the arc-eager/transition-based parser (a logistic classifier over local decisions) not guarantee the MST-optimal tree?**
A: It makes a sequences of LOCALLY-scored decisions (stack/buffer states) with no global objective — greedy decoding can be locally optimal but globally suboptimal (it also enforces projectivity by restricting the transition set).

**Q32. UAS vs LAS?**
A: UAS counts a word right if the head is right; LAS requires head AND dependency label right. LAS < UAS always.

---

## Lab 5 — Embeddings: BoW, cosine, CBOW, Skip-gram

**Q33. Why do one-hot vectors give zero similarity for every distinct word?**
A: Any two different one-hots are orthogonal: dot product = 0 always, so the representation carries NO similarity information at all — cosine is constant. Dense learned vectors remove orthogonality so that geometry carries meaning.

**Q34. What limitation does BoW (count) fix over one-hot, and what does it still miss?**
A: It captures word overlap between documents (nonzero cosine for shared vocab) but (a) loses word order, (b) is sparse and high-dim, and (c) treats "king" and "monarch" as completely unrelated — no synonyms, no geometry.

**Q35. Why is cosine usually preferred over dot-product for embeddings?**
A: Dot product rewards vector magnitude (frequency), cosine normalizes to angle only ∈ [−1, 1] — direction is the learned meaning; magnitude is raw counts/frequency artifacts.

**Q36. CBOW vs Skip-gram: the data-pair difference and the gradient difference?**
A: CBOW: (avg of context embeddings) → predict the single target; one update spreads across all context rows. Skip-gram: for each context word c, pair (target, c) — one hot context; the gradient goes to ONE input row per pair. Skip-gram treats rare words better; CBOW is faster.

**Q37. Why does the backward pass use `e = ŷ − y`?**
A: Because the gradient of softmax + cross-entropy w.r.t. logits has the simple form `∂L/∂u = ŷ − y` — one clean expression instead of separate softmax and log terms.

**Q38. Why is `dW2 = outer(h, e)` correct?**
A: `u = h·W2`; `∂L/∂W2 = hᵀ · ∂L/∂u` = outer product of the hidden state and the error vector — the gradient row for output class j = hidden vector h scaled by the error of class j.

**Q39. Why must the gradient update to `W1` be split across the context rows?**
A: `h` is the AVERAGE of several embedding rows; the chain rule back to h must then be divided by the number of context words and added to each contributing row (they share credit, additively).

**Q40. Why is the softmax computed *unstable* by default, and what's the fix?**
A: `exp(x)` overflows for large x, giving inf/inf = NaN. Fix: subtract the max logit first — mathematically identical softmax, numerically safe: `exp(z−max)/Σexp(z−max)`.

**Q41. Why 2 matrices (W1 input embeddings, W2 output embeddings) instead of one?**
A: The same word plays two roles: "as an input context/target identity" (direction into hidden space) vs "as an output candidate to be scored". Tying them is possible but restricts capacity.

**Q42. King − man + woman ≈ queen — why does vector arithmetic work at all?**
A: When trained on lots of text, relation directions (gender, tense, capital↔country) end up roughly LINEAR in the space, so a parallel displacement acts as the analogy. That's why PCA on king/man/woman/queen looks like a parallelogram.

**Q43. How do you evaluate embedding quality without labels?**
A: Nearest neighbors (does "dog"'s neighbors = another canine?), analogies (syntactic/semantic), cosine similarity of known pairs; (lab also used PCA to eyeball cluster structure).

---

## Lab 6 — n-gram vs neural LM comparison (only the *plan* was given)

**Q44. What is the fair experimental design when comparing 3 LMs?**
A: Same corpus/split (train/dev/test), same tokenization, same vocab handling, and the SAME metric on the SAME held-out test set — perplexity. Tune each model on dev.

**Q45. Fixed-window neural LM vs n-gram LM: what does the former gain, what stays missing?**
A: Gains learned word representations, generalization to similar words (no strict sparsity), can interpolate context with weights. Still cannot condition beyond the last few words — context is a FIXED window. RNN fixes the length part but introduces vanishing gradients.

---

## Lab 7 — RNNs for classification and tagging

**Q46. Explain the vanishing gradient in a plain SimpleRNN intuitively.**
A: `h_t = tanh(W…)`: backprop multiplies the same Jacobian over and over through timesteps; its spectral norm < 1 → the signal decays geometrically → by token 1, gradients are ~0. So the network remembers the last ±5 tokens, and accuracy degrades as sentence length grows (which the lab plotted).

**Q47. Why does the LSTM's cell state fix this?**
A: The cell state is updated **additively**: `c_t = f_t ∗ c_{t−1} + i_t ∗ c̃_t`. The additive "conveyor belt" gives gradients a path that doesn't repeatedly multiply by tanh(W) — when the forget gate ≈ 1 the gradient flows ~unchanged for many steps.

**Q48. What does each gate upload/output, and why sigmoid for gates but tanh for the candidate?**
A: i (what new info to write), f (what old info to erase), o (what part to expose). Sigmoid squashes to (0,1) = a *proportion* of keep/erase — exactly a gate; tanh squashes to (−1, 1) = *candidate content value* (can be negative).

**Q49. POS tagging is many-to-many. Which shape-related settings change vs sentiment classification?**
A: `return_sequences=True` so LSTM emits a hidden state per timestep; a `TimeDistributed(Dense(num_tags, softmax))` to classify EACH position; LOSS = sparse categorical cross-entropy over ALL positions; padding masked.

**Q50. Why masked accuracy instead of plain accuracy in tagging?**
A: Padded positions are most of the tensor in batched sequences; raw accuracy is dominated by predicting anything (or zero) at pads, inflating/ deflating metrics. Masked accuracy counts only real tokens.

**Q51. What can a Bidirectional LSTM see that a unidirectional one can't — and when is bi-allowed/banned?**
A: The right/future context (the final state sees both directions) — great for POS tagging ("book" vs "bank" need right context). Banned for streaming/real-time generation, where the future doesn't exist yet.

**Q52. In the lab's sentiment model (Embedding(5000,32) → SimpleRNN(32) → Dense(1, sigmoid)), what loss and what does the sigmoid do?**
A: Binary cross-entropy; sigmoid maps the last hidden state to P(positive), thresholded at 0.5. One output unit = probability (vs 2-softmax equivalent).

---

## Lab 8 — Encoder–decoder seq2seq

**Q53. Why shift the decoder targets by one (teacher forcing)?**
A: So position t's input is the GOLD previous character and the target is the correct NEXT character — the model learns `p(next | correct history)` instead of chasing its own early mistakes (much easier optimization). At inference there is no gold — you feed your own output (mismatch = exposure bias).

**Q54. Why `\t` (start) and `\n` (end) markers?**
A: They teach the decoder when to begin and STOP; inference loop runs until the END marker is emitted; without an end token the model has no natural stopping signal.

**Q55. What is the "thought vector"?**
A: The encoder's final `[state_h, state_c]` — a fixed-size latent that the whole source sentence must fit into. It's the bottleneck that attention later fixes (GA2).

**Q56. Why one-hot characters instead of embeddings in the lab's model?**
A: Char-level vocab is tiny (~100), so one-hot to an Embedding is nearly equivalent and dead simple; the seq length is long but the model is small.

**Q57. Why keep the trained encoder/decoder layer objects at inference (build encoder_model/decoder_model reusing layers)?**
A: The weights from training live IN those layer objects; recreating new layers would give random (untrained) weights. Inference models re-wire the same weights into per-step callable graphs.

**Q58. Beam search pseudocode logic + the two classic fixes?**
A: Start with 1 hypothesis (start token, score 0); each step expand every beam with the top-k next tokens; extend scores in **log space by ADDITION**; keep the global top-k; collect finished beams separately. Fixes: (1) length normalization `score / len^α` so long sentences aren't unfairly punished... actually so SHORT aren't automatically favored (sum of log-probs grows more negative with length); (2) compare only same-length hypotheses or normalized scores.

**Q59. Why does beam search output tend to be shorter and "safer" than the reference?**
A: Summing log-probs penalizes extra tokens (each adds a ~negative number); without normalization the 1-2-word sentence wins. Length normalization (α) counterbalances.

---

## Lab 9 — Fine-tuning a pretrained Transformer

**Q60. Why fine-tune a pretrained MT model instead of training from scratch on our small parallel corpus?**
A: Pre-training saw huge multilingual parallel data; fine-tuning adapts grammar/phrase curves/idioms to the domain with a small dataset, few steps, and less overfitting — the model only has to shift style/vocab rather than learn translation as a task.

**Q61. What does label id = −100 do in HF Seq2Seq fine-tuning?**
A: It is the `ignore_index` for cross-entropy: padded label positions contribute no loss (and no gradient). Equivalent to the lab-mask trick, at the label level.

**Q62. BLEU: what does it actually reward, and give 2 known weaknesses.**
A: Geometric mean of CLIPPED n-gram precisions × brevity penalty. Reward: n-gram overlap. Weaknesses: (1) ignores meaning/synonyms ("great" vs "good" = miss), (2) is precision-driven (needs brevity penalty band-aid), (3) needs references; same-gold translations judged poor if they rephrase.

**Q63. Why does a variant like sacreBLEU exist?**
A: Tokenization choice changes BLEU by points; sacreBLEU standardizes preprocessing so numbers are comparable across papers.

**Q64. Cross-attention visualization (encoder–decoder) shows what?**
A: Word alignment: which SOURCE tokens each GENERATED token attends to — the soft copy of classic word alignment.

---

## Lab 10 — Attention math, multi-head, positional encoding, BERT

**Q65. Write scaled dot-product attention and explain the √d_k.**
A: `softmax(QKᵀ/√d_k) V`. Dot products grow like d_k (variance ∝ d_k) → big scores → softmax saturates to one-hot → gradients ~0 (vanishing). Dividing by √d_k keeps the score variance ≈ 1 so softmax stays soft and trainable. The lab MEASURED this experimentally.

**Q66. Why the mask −1e9 specifically BEFORE the softmax (not after)?**
A: Softmax is a competition — after softmax you can't remove winners. Adding −1e9 before makes `exp(−1e9) ≈ 0`, so padded positions get literally zero attention weight, and renormalization happens correctly over the unmasked tokens.

**Q67. Why do Q, K, V need three DIFFERENT projections — why not the same matrix for all?**
A: Different roles: Q = what I'm looking for; K = what I advertise; V = the content I'll aggregate. With one matrix self-attention becomes x·xᵀ and heads are forced to be symmetric — can't both "retrieve by relevance" and "deliver content" independently.

**Q68. What does Multi-Head buy you, and why is per-head d_k = d_model/h?**
A: Several "relation types" in parallel subspaces (syntax head, position head, next-token head, etc.) — the lab's heatmaps showed different heads specializing (attend to [SEP]/[CLS]/next token). Per-head dim reduced to d_model/h so the TOTAL compute and parameter count stays the same as single-head full-dim attention.

**Q69. Why is positional encoding necessary?**
A: Attention + pooling are **permutation-equivariant** — shuffle the input words, the outputs (before position info) shuffle identically; there is NO inherent order. Positional encodings inject position into the token vector; sinusoidal ones are deterministic, unbounded (extrapolate), and let the model learn RELATIVE offsets cheaply.

**Q70. Why residual connections + LayerNorm?**
A: Residuals: gradient highway (identity path) through depth — otherwise deep stacks degrade to shallow ones. LayerNorm: keeps per-token activation scale consistent so optimization is stable (also normalizes magnitudes across heads/layers).

**Q71. Fine-tune-full vs freeze-BERT — what did the lab compare and what did numbers say?**
A: Full fine-tune (109M params adapted): ~0.92 acc. Frozen (only classifier head ~1.5K params trained): ~0.85 acc. Tradeoff: full = accuracy vs cost/overfit/data need; frozen = cheap, safe, useful when data is small or compute is scarce; middle ground = freeze lower layers.

**Q72. Why is [CLS]'s final hidden state used as the sentence representation for classification (BERT)?**
A: It's bidirectionally contextualized and was pre-trained (MLM + NSP-era practice) to aggregate the whole sequence; with a classification head on top it becomes the pooled summary vector.

---

## Lab 11 — Coreference + QA

**Q73. Mention, antecedent, anaphor, coreference cluster — define in 1 line each.**
A: Mention = any span referring to an entity; antecedent = earlier mention of the same entity; anaphor = a later mention (esp. pronoun) pointing back; coreference cluster = mentions of the SAME real-world entity.

**Q74. Why is coreference NOT the same as anaphora?**
A: Anaphora is directional (later refers to earlier). Coreference is symmetric grouping. Non-anaphoric coreference exists (two mentions of the same name), and not all pronouns are anaphoric (e.g., "It rains" — no antecedent).

**Q75. In B³, compute per-mention precision in words.**
A: For each system mention m: `(# of gold mentions in m's gold cluster that m's system cluster overlaps)/(|m's system cluster|)` — precision = how much of MY cluster is correct; recall = how much of the GOLD cluster did I find. Micro-averaged (all mentions weighted equally over the corpus).

**Q76. Why is B³ friendlier than exact-cluster-match accuracy?**
A: It gives PARTIAL credit: getting 7 of 8 mentions right in a cluster scores ~0.875 instead of 0; ambiguity of "the entire corpus is a giant cluster" or singleton correctness is handled smoothly.

**Q77. What extra information does text like "the city where the company was founded" need for coref that SpanBERT-era e2e systems still fail on?**
A: World knowledge / inference (population, geography, events) — systems are pattern-driven; knowledge-dependent coreference fails (that was the lab's "failure cases" discussion).

**Q78. BERT extractive QA — how is the answer produced?**
A: Encode (question, context) as one pair; take start_logit and end_logit vectors over context tokens; the answer is the span (i, j) with i ≤ j, length ≤ max, maximizing `logit_start[i] + logit_end[j]` (often in log space with the DP trick or a double loop).

**Q79. SQuAD 2.0's "no answer" trick — state it precisely.**
A: Compare the CLS/`no-answer` score (= start_logit[CLS] + end_logit[CLS]) against the best REAL span score; predict "unanswerable" iff CLS score is higher. CLS is trained as a valid start/end target for no-answer questions.

**Q80. Difference EM vs F1 and when are they (nearly) equal?**
A: EM = 1 only if the normalized strings are IDENTICAL; F1 = token-overlap recall-precision, lenient (give partial credit). They coincide at 1 or 0 when the answer is a single word or completely wrong; differ on partial overlaps.

**Q81. Why does SQuAD-style normalization lowercase, drop articles and punctuation?**
A: Those differences are meaningless for "did you find the answer" (e.g., "The the" vs "the"), so removing them reduces noise in both metrics. But it can be too aggressive for some languages/cases (lab discussed F1 nuances).

**Q82. Retriever–Reader open-domain QA: what does the retriever do, and what's the sparse-vs-dense difference?**
A: Retriever picks top-k passages out of millions (reader then extracts spans within those). Sparse (TF-IDF/BM25) = lexical overlap — fails on synonyms; Dense (DPR: embeddings of question and passage, nearest-neighbor) = semantic matching, trained on QA supervision.

**Q83. Why does resolving coreference first help QA?
A: QA passages often contain pronouns with referents in another sentence; the reader may retrieve the answer sentence but not "understand" that "he" = the question's entity. Resolving pronouns in the context makes spans self-contained, improving both retrieval and span extraction.

---

## Lab 12 — Mixture of Experts

**Q84. What problem does MoE solve vs one dense network?**
A: Decouple capacity from compute: many parameters (specialists), but each token uses only a FEW of them (sparse activation). A single dense net's capacity and per-token cost are coupled.

**Q85. Write MoE mathematically; what are G and E?**
A: `y = Σ_i G_i(x) · E_i(x)`. G = router/gate (softmax over expert scores, or 1/0 under top-k with renormalization); E = expert networks (weights, layers).

**Q86. Soft mixture vs top-1 routing — what changes, and what did the lab see when forcing top-1 from the start?**
A: Soft: all experts contribute, differentiation is gradual; top-1 (Switch style) forces a hard choice → strong specialization but unstable early. Forcing top-1 immediately can collapse: the router locks onto one expert due to unlucky initialization and never explores — hence noise/annealing and load-balancing.

**Q87. Why NOISE in the router during training?**
A: Exploration + tie-breaking + balance: noisy logits prevent the same expert always winning, and give stochasticity so all experts get gradient. (Also similar to dropout-like regularization.)

**Q88. Derive/convince yourself that L_lb = N·Σ f_i·P_i equals 1 when balanced and N when collapsed.**
A: Balanced: every f_i = P_i = 1/N → Σ f_i P_i = N · (1/N²) = 1/N → L = N·(1/N) = 1. Collapsed (all tokens, and all router probs = 1, on expert j): f_j = P_j = 1 → Σ = 1 → L = N. So minimizing pushes routing mass toward uniform.

**Q89. What is expert capacity, the formula, and what happens on overflow?**
A: `C = capacity_factor × tokens × k / N` (tokens per batch, k experts per token, N experts). Tokens routed to an expert beyond C are DROPPED (pass through residual/no expert for those) — wasted compute and degraded quality; visible as non-zero dropped-token counts. Increasing the capacity factor or better LB loss reduces dropping.

**Q90. Why does MoE need a LOAD-BALANCING loss at all if routing is top-k?**
A: Top-k per token gives no global fairness — nothing stops all tokens from choosing expert 1 (rich-get-richer: that expert trains, gets better, wins more). The LB auxiliary loss is the only thing explicitly penalizing collapse.

---

## Group assignments (frequently examined synthesis)

**Q91. Word segmentation via DP (no spaces): what does DP store at each position, and what scores candidates?**
A: `best[i]` = best score for the prefix ending at i; for each end j > i, candidate word = text[i:j] scored with a trigram LM (JM interpolation of char/word probabilities) — pick the max. Equivalent to a mini-Viterbi over boundary positions.

**Q92. HMM POS tagger components (GA1) — what were transition, emission, smoothing, unknowns?**
A: Transition `P(t_i|t_{i−1})` (add-α smoothed), emission `P(w_i|t_i)` (add-α), Viterbi decode, unknown words: suffix-based emission backoff (`-ing` → VBG-style guess); baseline = most frequent tag.

**Q93. Arc-standard transitions — what does each do (the stack/buffer picture)?**
A: SHIFT: buffer front → stack. LEFT-ARC(label): the TOP of the stack s₀ becomes the HEAD of the item below s₁; pop s₁ (precondition: s₁ ≠ ROOT, and all of s₁'s own dependents are already attached). RIGHT-ARC(label): s₁ (below top) becomes the HEAD of the top s₀; pop s₀ (precondition: all of s₀'s dependents attached). Subtrees are therefore built bottom-up. The oracle emits the gold action per configuration; the classifier picks among LEGAL actions only — invalid predicted transitions are masked, otherwise the parser deadlocks (that's why the lab used a validity filter).

**Q94. Why greedy left-to-right generation repeats itself (lab GA2 RNN LM) — and the 3 standard fixes?**
A: Argmax is deterministic → once it emits "the king", similar states → same continuation loops. Fixes: temperature sampling, top-k/nucleus sampling, beam search with diversity.

**Q95. ROUGE vs BLEU in one line each.**
A: ROUGE = recall-oriented overlap vs references (ROUGE-N, ROUGE-L LCS) — fits summarization (want the reference content covered); BLEU = precision-oriented overlap for MT; for summarization Lead-3 baseline is strong because news is inverted-pyramid.

**Q96. Attention-based seq2seq (GA2 Q1): what problem of the plain encoder–decoder does attention fix?**
A: The FIXED thought-vector bottleneck: long sentences don't fit; attention lets the decoder look up relevant encoder states per output step (and provides interpretable soft alignment). The lab's analysis: quality degrades with length more without attention.

**Q97. From-scratch Transformer (GA2 Q3): what tells you the model didn't just copy the tutorial? (concept-level self-checks)**
A: Masks: decoder self-attention must be CAUSAL (future positions masked), cross-attention attends to encoder outputs; sinusoidal PE formula without a learned table; check attention heatmaps show cross-attention alignment; verify the output stops at EOS; compare against Lead-3.
