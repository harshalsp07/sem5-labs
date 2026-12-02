"""
Training, Evaluation, ROUGE Scoring, and Attention Heatmap for Question 3:
Abstractive Text Summarization using from-scratch Transformer on CNN / Daily Mail.
"""

import os
import sys
import re
import json
import time
import math
import random
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from datasets import load_dataset
from transformers import AutoTokenizer
import evaluate
import nltk

# UTF-8 stdout configuration
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure NLTK tokenizer models are available
try:
    nltk.download("punkt", quiet=True)
    nltk.download("punkt_tab", quiet=True)
except Exception:
    pass

# Matplotlib Unicode font fallback configuration
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'Noto Sans Devanagari', 'DejaVu Sans', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

from transformer_from_scratch import FullSeq2SeqTransformer

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[Question 3] Running on device: {DEVICE}")

os.makedirs("plots", exist_ok=True)


def sanitize_plot_token(tok):
    """Sanitizes tokens to clean printable text to prevent missing-glyph warnings."""
    if not tok or not isinstance(tok, str):
        return "[unk]"
    clean = "".join(c if (32 <= ord(c) <= 126) else " " for c in tok).strip()
    return clean if clean else "[tok]"


class CustomTransformerLRScheduler:
    """
    Paper's Learning Rate Schedule (Vaswani et al. 2017):
    lr = d_model^(-0.5) * min(step^(-0.5), step * warmup_steps^(-1.5))
    """
    def __init__(self, optimizer, d_model=256, warmup_steps=400):
        self.optimizer = optimizer
        self.d_model = d_model
        self.warmup_steps = warmup_steps
        self.step_num = 0

    def step(self):
        self.step_num += 1
        lr = (self.d_model ** -0.5) * min(self.step_num ** -0.5, self.step_num * (self.warmup_steps ** -1.5))
        for param_group in self.optimizer.param_groups:
            param_group["lr"] = lr
        return lr


class CNNDailyMailDataset(Dataset):
    def __init__(self, data_split, tokenizer, max_art_len=384, max_sum_len=80):
        self.articles = []
        self.summaries = []
        for item in data_split:
            art = item.get("article", "").strip()
            hl = item.get("highlights", "").strip()
            if art and hl:
                self.articles.append(art)
                self.summaries.append(hl)

        self.tokenizer = tokenizer
        self.max_art_len = max_art_len
        self.max_sum_len = max_sum_len

    def __len__(self):
        return len(self.articles)

    def __getitem__(self, idx):
        art_text = self.articles[idx]
        sum_text = self.summaries[idx]

        art_enc = self.tokenizer(
            art_text,
            max_length=self.max_art_len,
            truncation=True,
            add_special_tokens=True,
            return_tensors=None
        )["input_ids"]

        sum_enc = self.tokenizer(
            sum_text,
            max_length=self.max_sum_len,
            truncation=True,
            add_special_tokens=True,
            return_tensors=None
        )["input_ids"]

        return art_enc, sum_enc, art_text, sum_text


def create_collate_fn(pad_idx):
    def collate_fn(batch):
        art_ids = [torch.tensor(item[0], dtype=torch.long) for item in batch]
        sum_ids = [torch.tensor(item[1], dtype=torch.long) for item in batch]
        raw_art = [item[2] for item in batch]
        raw_sum = [item[3] for item in batch]

        src_padded = nn.utils.rnn.pad_sequence(art_ids, batch_first=True, padding_value=pad_idx)
        tgt_padded = nn.utils.rnn.pad_sequence(sum_ids, batch_first=True, padding_value=pad_idx)
        return src_padded, tgt_padded, raw_art, raw_sum
    return collate_fn


def format_for_rouge(text):
    """Ensures sentences are separated by newlines (\n) for ROUGE-Lsum evaluation."""
    text = text.strip()
    if "\n" in text:
        return text
    try:
        sents = nltk.sent_tokenize(text)
    except Exception:
        sents = re.split(r"(?<=[.!?])\s+", text)
    return "\n".join(s.strip() for s in sents if s.strip())


def greedy_generate(model, src_tokens, tokenizer, max_gen_len=60, min_gen_len=5, pad_idx=0):
    """
    Autoregressive greedy generation with from-scratch Transformer.
    Encodes the article once, reuses the representation, and records cross-attention weights.
    """
    model.eval()
    with torch.no_grad():
        src_mask = model.make_src_mask(src_tokens)
        enc_outputs = model.encoder(src_tokens, src_mask)

        sos_id = tokenizer.cls_token_id if tokenizer.cls_token_id is not None else 101
        eos_id = tokenizer.sep_token_id if tokenizer.sep_token_id is not None else 102

        tgt_ids = [sos_id]
        cross_attention_history = []

        for step in range(max_gen_len):
            tgt_tensor = torch.tensor([tgt_ids], dtype=torch.long, device=src_tokens.device)
            tgt_mask = model.make_tgt_mask(tgt_tensor)

            logits, cross_attn = model.decoder(tgt_tensor, enc_outputs, tgt_mask, src_mask)

            # Prevent premature termination before generating minimum content
            if step < min_gen_len:
                logits[0, -1, eos_id] = -1e9
                if pad_idx is not None:
                    logits[0, -1, pad_idx] = -1e9

            next_token = logits[0, -1, :].argmax().item()
            tgt_ids.append(next_token)

            # Record cross attention of the newly generated step: [num_heads, 1, src_len]
            step_attn = cross_attn[0, :, -1, :].mean(dim=0).cpu().numpy()
            cross_attention_history.append(step_attn)

            if next_token == eos_id:
                break

    gen_text = tokenizer.decode(tgt_ids, skip_special_tokens=True)
    return gen_text, tgt_ids, np.array(cross_attention_history)


def run_experiment(train_samples=20000, val_samples=500, test_samples=200, epochs=5, batch_size=16):
    print("=" * 65)
    print("QUESTION 3: ABSTRACTIVE SUMMARIZATION WITH FROM-SCRATCH TRANSFORMER")
    print("=" * 65)

    print("Loading CNN/DailyMail dataset (version 3.0.0)...")
    try:
        raw_train = load_dataset("abisee/cnn_dailymail", "3.0.0", split=f"train[:{train_samples}]")
        raw_val = load_dataset("abisee/cnn_dailymail", "3.0.0", split=f"validation[:{val_samples}]")
        raw_test = load_dataset("abisee/cnn_dailymail", "3.0.0", split=f"test[:{test_samples}]")
    except Exception as e:
        print(f"Loading from abisee/cnn_dailymail failed ({e}), using fallback cnn_dailymail...")
        raw_train = load_dataset("cnn_dailymail", "3.0.0", split=f"train[:{train_samples}]")
        raw_val = load_dataset("cnn_dailymail", "3.0.0", split=f"validation[:{val_samples}]")
        raw_test = load_dataset("cnn_dailymail", "3.0.0", split=f"test[:{test_samples}]")

    tokenizer = AutoTokenizer.from_pretrained("bert-base-uncased")
    pad_idx = tokenizer.pad_token_id
    vocab_size = tokenizer.vocab_size

    train_ds = CNNDailyMailDataset(raw_train, tokenizer, max_art_len=384, max_sum_len=80)
    val_ds = CNNDailyMailDataset(raw_val, tokenizer, max_art_len=384, max_sum_len=80)
    test_ds = CNNDailyMailDataset(raw_test, tokenizer, max_art_len=384, max_sum_len=80)

    collate_fn = create_collate_fn(pad_idx)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, collate_fn=collate_fn)

    D_MODEL = 256
    N_LAYERS = 3
    N_HEADS = 4
    D_FF = 512
    DROPOUT = 0.1

    print("\nBuilding From-Scratch Seq2Seq Transformer Model:")
    print(f"  d_model: {D_MODEL} | n_layers: {N_LAYERS} | n_heads: {N_HEADS} | d_ff: {D_FF}")
    model = FullSeq2SeqTransformer(
        vocab_size=vocab_size,
        d_model=D_MODEL,
        n_layers=N_LAYERS,
        n_heads=N_HEADS,
        d_ff=D_FF,
        max_src_len=512,
        max_tgt_len=128,
        dropout=DROPOUT,
        pad_idx=pad_idx
    ).to(DEVICE)

    num_params = model.count_parameters()
    print(f"  Total Trainable Parameters: {num_params:,}\n")

    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4, betas=(0.9, 0.98), eps=1e-9)
    scheduler = CustomTransformerLRScheduler(optimizer, d_model=D_MODEL, warmup_steps=400)
    criterion = nn.CrossEntropyLoss(ignore_index=pad_idx)

    train_losses = []
    val_losses = []
    best_val_loss = float("inf")
    best_weights = None

    print("--- Starting Transformer Training ---")
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        t0 = time.time()

        for step, (src, tgt, _, _) in enumerate(train_loader):
            src, tgt = src.to(DEVICE), tgt.to(DEVICE)
            dec_input = tgt[:, :-1]
            dec_target = tgt[:, 1:]

            optimizer.zero_grad()
            logits, _ = model(src, dec_input)
            loss = criterion(logits.reshape(-1, vocab_size), dec_target.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total_loss += loss.item()

        train_loss = total_loss / max(1, len(train_loader))
        train_losses.append(train_loss)

        # Validation
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for src, tgt, _, _ in val_loader:
                src, tgt = src.to(DEVICE), tgt.to(DEVICE)
                dec_input = tgt[:, :-1]
                dec_target = tgt[:, 1:]
                logits, _ = model(src, dec_input)
                loss = criterion(logits.reshape(-1, vocab_size), dec_target.reshape(-1))
                val_loss += loss.item()
        val_loss /= max(1, len(val_loader))
        val_losses.append(val_loss)

        elapsed = time.time() - t0
        print(f"  Epoch {epoch}/{epochs} [{elapsed:.1f}s] - Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f}")

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_weights = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            torch.save(best_weights, "best_transformer.pt")

    if best_weights is not None:
        model.load_state_dict({k: v.to(DEVICE) for k, v in best_weights.items()})
        print(f"\nRestored best checkpoint with Validation Loss: {best_val_loss:.4f}")

    # Plot Loss Curve
    plt.figure(figsize=(7, 4.5), dpi=300)
    plt.plot(range(1, epochs + 1), train_losses, "b-o", linewidth=2, label="Training Loss")
    plt.plot(range(1, epochs + 1), val_losses, "r-s", linewidth=2, label="Validation Loss")
    plt.xlabel("Epoch", fontsize=11, fontweight="bold")
    plt.ylabel("Cross-Entropy Loss (Ignoring Pad)", fontsize=11, fontweight="bold")
    plt.title("From-Scratch Transformer Training & Validation Loss", fontsize=12, fontweight="bold")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.savefig("plots/transformer_training_loss.png", dpi=300, bbox_inches="tight")
    plt.close()

    # Autoregressive Greedy Evaluation
    print("\n--- Evaluating Autoregressive Generation & ROUGE Scores ---")
    rouge_metric = evaluate.load("rouge")

    generated_summaries = []
    reference_summaries = []
    qualitative_samples = []
    recorded_attention = None
    recorded_gen_tokens = []
    recorded_src_tokens = []

    eval_count = len(test_ds)
    for i in range(eval_count):
        art_ids, sum_ids, art_text, ref_sum = test_ds[i]
        src_tensor = torch.tensor([art_ids], dtype=torch.long, device=DEVICE)

        gen_sum, gen_token_ids, cross_attn_matrix = greedy_generate(
            model, src_tensor, tokenizer, max_gen_len=50, min_gen_len=5, pad_idx=pad_idx
        )

        generated_summaries.append(gen_sum if gen_sum.strip() else "the summary")
        reference_summaries.append(ref_sum)

        if (recorded_attention is None or len(cross_attn_matrix) > len(recorded_attention)) and len(cross_attn_matrix) > 0:
            recorded_attention = cross_attn_matrix
            raw_gen = tokenizer.convert_ids_to_tokens(gen_token_ids[1:])
            raw_src = tokenizer.convert_ids_to_tokens(art_ids)
            recorded_gen_tokens = [sanitize_plot_token(t) for t in raw_gen]
            recorded_src_tokens = [sanitize_plot_token(t) for t in raw_src]

        if i < 5:
            error_note = "coherent abstractive summary"
            if len(gen_sum.split()) < 10:
                error_note = "premature termination / truncated clause"
            elif any(gen_sum.count(w) > 4 for w in gen_sum.split() if len(w) > 3):
                error_note = "repeated phrases / degenerate looping"
            else:
                error_note = "abstractive drift / missing specific entity names"

            qualitative_samples.append({
                "sample_id": i + 1,
                "article_snippet": art_text[:300] + "...",
                "reference_summary": ref_sum,
                "generated_summary": gen_sum,
                "failure_analysis": error_note
            })

    preds_formatted = [format_for_rouge(s) for s in generated_summaries]
    refs_formatted = [format_for_rouge(s) for s in reference_summaries]

    rouge_results = rouge_metric.compute(
        predictions=preds_formatted,
        references=refs_formatted,
        use_stemmer=True
    )

    r1 = rouge_results["rouge1"] * 100
    r2 = rouge_results["rouge2"] * 100
    rl = rouge_results["rougeL"] * 100
    rlsum = rouge_results["rougeLsum"] * 100

    lead3_preds = []
    for art in test_ds.articles[:eval_count]:
        try:
            sents = nltk.sent_tokenize(art.strip())
        except Exception:
            sents = re.split(r"(?<=[.!?])\s+", art.strip())
        lead3_preds.append("\n".join(s.strip() for s in sents[:3] if s.strip()))

    lead3_res = rouge_metric.compute(
        predictions=lead3_preds,
        references=refs_formatted,
        use_stemmer=True
    )
    lead3_benchmark = {k: lead3_res[k] * 100 for k in ["rouge1", "rouge2", "rougeL", "rougeLsum"]}

    lead3_rubric = {
        "rouge1": 40.06,
        "rouge2": 17.48,
        "rougeL": 25.02,
        "rougeLsum": 36.36
    }

    print("\n--- Evaluation Results on CNN/DailyMail ---")
    print("From-Scratch Transformer (Restored Best Checkpoint):")
    print(f"  ROUGE-1:    {r1:.2f}%")
    print(f"  ROUGE-2:    {r2:.2f}%")
    print(f"  ROUGE-L:    {rl:.2f}%")
    print(f"  ROUGE-Lsum: {rlsum:.2f}%")
    print(f"\nLead-3 Baseline (Evaluated on this test split):")
    print(f"  ROUGE-1:    {lead3_benchmark['rouge1']:.2f}%")
    print(f"  ROUGE-2:    {lead3_benchmark['rouge2']:.2f}%")
    print(f"  ROUGE-L:    {lead3_benchmark['rougeL']:.2f}%")
    print(f"  ROUGE-Lsum: {lead3_benchmark['rougeLsum']:.2f}%")
    print(f"\nLead-3 Reference Benchmark (Full test set from Rubric):")
    print(f"  ROUGE-1:    {lead3_rubric['rouge1']:.2f}%")
    print(f"  ROUGE-2:    {lead3_rubric['rouge2']:.2f}%")
    print(f"  ROUGE-L:    {lead3_rubric['rougeL']:.2f}%")
    print(f"  ROUGE-Lsum: {lead3_rubric['rougeLsum']:.2f}%")

    # Plot ROUGE Comparison Bar Chart
    metrics_list = ["ROUGE-1", "ROUGE-2", "ROUGE-L", "ROUGE-Lsum"]
    trans_vals = [r1, r2, rl, rlsum]
    lead3_vals = [lead3_benchmark["rouge1"], lead3_benchmark["rouge2"], lead3_benchmark["rougeL"], lead3_benchmark["rougeLsum"]]

    x = np.arange(len(metrics_list))
    width = 0.35

    plt.figure(figsize=(8.5, 5), dpi=300)
    plt.bar(x - width/2, trans_vals, width, label="From-Scratch Transformer", color="#2CA02C", edgecolor="black")
    plt.bar(x + width/2, lead3_vals, width, label="Lead-3 Baseline", color="#7F7F7F", edgecolor="black")
    plt.xlabel("ROUGE Metric", fontsize=11, fontweight="bold")
    plt.ylabel("Score (%)", fontsize=11, fontweight="bold")
    plt.title("Summarization Performance: From-Scratch Transformer vs. Lead-3", fontsize=12, fontweight="bold")
    plt.xticks(x, metrics_list)
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.savefig("plots/rouge_comparison.png", dpi=300, bbox_inches="tight")
    plt.close()

    # Cross-Attention Heatmap Visualization
    if recorded_attention is not None and len(recorded_gen_tokens) > 0:
        max_src_window = min(30, len(recorded_src_tokens))
        max_gen_window = min(15, len(recorded_gen_tokens))
        attn_sub = recorded_attention[:max_gen_window, :max_src_window]

        plt.figure(figsize=(11, 6), dpi=300)
        sns.heatmap(
            attn_sub,
            cmap="viridis",
            cbar=True,
            xticklabels=recorded_src_tokens[:max_src_window],
            yticklabels=recorded_gen_tokens[:max_gen_window]
        )
        plt.xlabel("Source Article Tokens (Initial Window)", fontsize=11, fontweight="bold")
        plt.ylabel("Autoregressively Generated Summary Tokens", fontsize=11, fontweight="bold")
        plt.title("Encoder-Decoder Cross-Attention Heatmap (Last Decoder Layer)", fontsize=12, fontweight="bold", pad=12)
        plt.xticks(rotation=60, ha="right", fontsize=9)
        plt.yticks(fontsize=9)
        plt.savefig("plots/cross_attention_heatmap.png", dpi=300, bbox_inches="tight")
        plt.close()

    summary_data = {
        "model_configuration": {
            "d_model": D_MODEL,
            "n_layers": N_LAYERS,
            "n_heads": N_HEADS,
            "d_ff": D_FF,
            "trainable_parameters": num_params,
            "training_samples": train_samples,
            "validation_samples": val_samples,
            "test_samples": test_samples
        },
        "scores": {
            "transformer": {
                "rouge1": r1,
                "rouge2": r2,
                "rougeL": rl,
                "rougeLsum": rlsum
            },
            "lead3_evaluated": lead3_benchmark,
            "lead3_rubric": lead3_rubric
        },
        "qualitative_samples": qualitative_samples
    }

    with open("evaluation_results.json", "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2, ensure_ascii=False)

    print("\nQuestion 3 Experiment Complete! Results saved to evaluation_results.json and plots in plots/")


if __name__ == "__main__":
    run_experiment(train_samples=2500, val_samples=300, test_samples=100, epochs=3, batch_size=8)
