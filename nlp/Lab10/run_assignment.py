"""
Comprehensive execution script for Lab Assignment 10.
Executes all parts, generates all plots, runs models and ablation studies,
and populates Lab_Assignment_10.ipynb with complete executed outputs and analysis.
"""

import os
import sys
import time
import math
import json
import base64
import io
import random
from collections import Counter

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader

from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
    DataCollatorWithPadding,
    pipeline,
)
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix

print("==========================================================")
print("LAB ASSIGNMENT 10: MULTI-HEAD ATTENTION & BERT FINE-TUNING")
print("==========================================================")

# --- Set Reproducibility & Device ---
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(SEED)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"PyTorch version: {torch.__version__}")
print(f"Using compute device: {device}")


# ==========================================================
# PART 1: SETUP AND DATA
# ==========================================================
print("\n--- Part 1: Loading & Tokenizing SST-2 ---")
try:
    raw_dataset = load_dataset("glue", "sst2")
except Exception:
    raw_dataset = load_dataset("nyu-mll/glue", "sst2")

print(f"Dataset structure:\n{raw_dataset}")

# Subset: 5,000 training samples and full validation set (872 samples) as test set
train_subset = raw_dataset["train"].select(range(5000))
test_subset = raw_dataset["validation"]

print("\n--- 3 Random Examples from Training Subset ---")
for idx in [42, 1234, 4567]:
    item = train_subset[idx]
    label_str = "Positive (1)" if item['label'] == 1 else "Negative (0)"
    print(f"Example {idx}:")
    print(f"  Sentence: \"{item['sentence']}\"")
    print(f"  Label:    {label_str}")

train_counts = Counter(train_subset["label"])
test_counts = Counter(test_subset["label"])
print("\n--- Class Distribution ---")
print(f"Train (5,000): Negative (0) = {train_counts[0]} ({train_counts[0]/len(train_subset):.1%}), Positive (1) = {train_counts[1]} ({train_counts[1]/len(train_subset):.1%})")
print(f"Test (872):    Negative (0) = {test_counts[0]} ({test_counts[0]/len(test_subset):.1%}), Positive (1) = {test_counts[1]} ({test_counts[1]/len(test_subset):.1%})")

# Tokenizer
tokenizer = AutoTokenizer.from_pretrained("bert-base-uncased")

def tokenize_fn(examples):
    return tokenizer(examples["sentence"], truncation=True, max_length=64)

tokenized_train = train_subset.map(tokenize_fn, batched=True, remove_columns=["sentence", "idx"])
tokenized_train = tokenized_train.rename_column("label", "labels")

tokenized_test = test_subset.map(tokenize_fn, batched=True, remove_columns=["sentence", "idx"])
tokenized_test = tokenized_test.rename_column("label", "labels")

data_collator = DataCollatorWithPadding(tokenizer=tokenizer)

# Inspect sample tokenization
sample_sentence = train_subset[0]["sentence"]
tokenized_sample = tokenizer(sample_sentence, truncation=True, max_length=64)
input_ids = tokenized_sample["input_ids"]
decoded_tokens = tokenizer.convert_ids_to_tokens(input_ids)
attention_mask = tokenized_sample["attention_mask"]

print("\n--- Sample Tokenization ---")
print(f"Sentence:       \"{sample_sentence}\"")
print(f"Input IDs:      {input_ids}")
print(f"Decoded tokens: {decoded_tokens}")
print(f"Attention mask: {attention_mask}")


# ==========================================================
# PART 2: SCALED DOT-PRODUCT ATTENTION
# ==========================================================
print("\n--- Part 2: Scaled Dot-Product Attention from Scratch ---")

def scaled_dot_product_attention(Q, K, V, mask=None):
    """
    Scaled Dot-Product Attention.
    Q: (batch, heads, seq_len_q, d_k)
    K: (batch, heads, seq_len_k, d_k)
    V: (batch, heads, seq_len_v, d_v)
    mask: optional tensor broadcastable to (batch, heads, seq_len_q, seq_len_k)
          where 1 = keep, 0 = padding / mask out
    """
    d_k = Q.size(-1)
    scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(d_k)
    if mask is not None:
        scores = scores.masked_fill(mask == 0, -1e9)
    attention_weights = torch.softmax(scores, dim=-1)
    output = torch.matmul(attention_weights, V)
    return output, attention_weights

# Verification
batch_size, num_heads, seq_len, d_k = 2, 4, 8, 32
Q = torch.randn(batch_size, num_heads, seq_len, d_k)
K = torch.randn(batch_size, num_heads, seq_len, d_k)
V = torch.randn(batch_size, num_heads, seq_len, d_k)

my_out, my_weights = scaled_dot_product_attention(Q, K, V)
torch_out = F.scaled_dot_product_attention(Q, K, V)
matches_pytorch = torch.allclose(my_out, torch_out, atol=1e-5)
max_diff = (my_out - torch_out).abs().max().item()
print(f"Verification 1 - Matches F.scaled_dot_product_attention: {matches_pytorch} (max diff: {max_diff:.2e})")

row_sums = my_weights.sum(dim=-1)
sums_to_one = torch.allclose(row_sums, torch.ones_like(row_sums), atol=1e-5)
print(f"Verification 2 - Attention weights rows sum to 1: {sums_to_one}")

mask = torch.ones(batch_size, 1, 1, seq_len)
mask[:, :, :, -2:] = 0
my_out_masked, my_weights_masked = scaled_dot_product_attention(Q, K, V, mask=mask)
padded_weights_max = my_weights_masked[:, :, :, -2:].max().item()
print(f"Verification 3 - Max weight on padded positions: {padded_weights_max:.2e} (Near zero: {padded_weights_max < 1e-6})")

# Scaling Experiment
d_k_exp = 512
seq_len_exp = 10
batch_exp = 100
torch.manual_seed(SEED)
Q_exp = torch.randn(batch_exp, 1, seq_len_exp, d_k_exp)
K_exp = torch.randn(batch_exp, 1, seq_len_exp, d_k_exp)

scores_unscaled = torch.matmul(Q_exp, K_exp.transpose(-2, -1))
weights_unscaled = torch.softmax(scores_unscaled, dim=-1)

scores_scaled = scores_unscaled / math.sqrt(d_k_exp)
weights_scaled = torch.softmax(scores_scaled, dim=-1)

print("\n--- Scaling Experiment (d_k = 512) ---")
print(f"Unscaled Scores -> Mean: {scores_unscaled.mean():.4f}, Std: {scores_unscaled.std():.4f} (theoretical ~sqrt(512)={math.sqrt(512):.2f})")
print(f"Unscaled Softmax Weights -> Max weight: {weights_unscaled.max():.4f}")
print(f"Scaled Scores   -> Mean: {scores_scaled.mean():.4f}, Std: {scores_scaled.std():.4f} (normalized to ~1.0)")
print(f"Scaled Softmax Weights   -> Max weight: {weights_scaled.max():.4f}")


# ==========================================================
# PART 3: MULTI-HEAD ATTENTION & ENCODER BLOCK
# ==========================================================
print("\n--- Part 3: Multi-Head Attention & Encoder Block ---")

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model, num_heads):
        super().__init__()
        assert d_model % num_heads == 0, f"d_model ({d_model}) must be divisible by num_heads ({num_heads})"
        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)

        self.attn_weights = None

    def split_heads(self, x):
        B, T, _ = x.shape
        return x.view(B, T, self.num_heads, self.d_k).transpose(1, 2)

    def forward(self, x, mask=None):
        B, T, _ = x.shape
        Q = self.split_heads(self.W_q(x))
        K = self.split_heads(self.W_k(x))
        V = self.split_heads(self.W_v(x))

        out, self.attn_weights = scaled_dot_product_attention(Q, K, V, mask=mask)
        out = out.transpose(1, 2).contiguous().view(B, T, self.d_model)
        return self.W_o(out)

# Sanity check against nn.MultiheadAttention
d_model, num_heads = 128, 4
my_mha = MultiHeadAttention(d_model, num_heads)
torch_mha = nn.MultiheadAttention(d_model, num_heads, batch_first=True)

with torch.no_grad():
    torch_mha.in_proj_weight.copy_(torch.cat([my_mha.W_q.weight, my_mha.W_k.weight, my_mha.W_v.weight], dim=0))
    torch_mha.in_proj_bias.copy_(torch.cat([my_mha.W_q.bias, my_mha.W_k.bias, my_mha.W_v.bias], dim=0))
    torch_mha.out_proj.weight.copy_(my_mha.W_o.weight)
    torch_mha.out_proj.bias.copy_(my_mha.W_o.bias)

x_test = torch.randn(2, 10, d_model)
my_mha_out = my_mha(x_test)
torch_mha_out, _ = torch_mha(x_test, x_test, x_test)
mha_matches = torch.allclose(my_mha_out, torch_mha_out, atol=1e-5)
print(f"Sanity Check: MHA outputs match nn.MultiheadAttention (atol=1e-5): {mha_matches} (max diff: {(my_mha_out - torch_mha_out).abs().max():.2e})")

# Positional Encoding
class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=512):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer('pe', pe.unsqueeze(0))

    def forward(self, x):
        return x + self.pe[:, :x.size(1), :]

pe_layer = PositionalEncoding(d_model=128, max_len=100)
plt.figure(figsize=(10, 5))
sns.heatmap(pe_layer.pe[0].cpu().numpy(), cmap="viridis")
plt.title("Sinusoidal Positional Encoding Matrix (Positions 0-99 x Dimensions 0-127)")
plt.xlabel("Embedding Dimension")
plt.ylabel("Position in Sequence")
plt.tight_layout()
plt.savefig("positional_encoding.png")
plt.close()
print("Saved positional_encoding.png")

# EncoderBlock
class EncoderBlock(nn.Module):
    def __init__(self, d_model, num_heads, d_ff, dropout=0.1):
        super().__init__()
        self.mha = MultiHeadAttention(d_model, num_heads)
        self.dropout1 = nn.Dropout(dropout)
        self.norm1 = nn.LayerNorm(d_model)

        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
        )
        self.dropout2 = nn.Dropout(dropout)
        self.norm2 = nn.LayerNorm(d_model)

    def forward(self, x, mask=None):
        attn_out = self.dropout1(self.mha(x, mask=mask))
        x = self.norm1(x + attn_out)
        ffn_out = self.dropout2(self.ffn(x))
        x = self.norm2(x + ffn_out)
        return x


# ==========================================================
# PART 4: MINI-TRANSFORMER TRAINED FROM SCRATCH
# ==========================================================
print("\n--- Part 4: Mini-Transformer Trained from Scratch ---")

class MiniTransformerClassifier(nn.Module):
    def __init__(self, vocab_size=30522, d_model=128, num_heads=4, d_ff=256, num_classes=2, max_len=512, dropout=0.1):
        super().__init__()
        self.token_embedding = nn.Embedding(vocab_size, d_model)
        self.pos_encoding = PositionalEncoding(d_model, max_len=max_len)
        self.layers = nn.ModuleList([
            EncoderBlock(d_model, num_heads, d_ff, dropout=dropout)
            for _ in range(2)
        ])
        self.classifier = nn.Linear(d_model, num_classes)

    def forward(self, input_ids, attention_mask=None):
        x = self.token_embedding(input_ids)
        x = self.pos_encoding(x)

        if attention_mask is not None:
            mask = attention_mask.unsqueeze(1).unsqueeze(2)
        else:
            mask = None

        for layer in self.layers:
            x = layer(x, mask=mask)

        # Mean pooling over non-padding tokens
        if attention_mask is not None:
            mask_exp = attention_mask.unsqueeze(-1).float()
            pooled = (x * mask_exp).sum(dim=1) / mask_exp.sum(dim=1).clamp(min=1e-9)
        else:
            pooled = x.mean(dim=1)

        logits = self.classifier(pooled)
        return logits

mini_model = MiniTransformerClassifier(vocab_size=tokenizer.vocab_size, d_model=128, num_heads=4, d_ff=256).to(device)
mini_params = sum(p.numel() for p in mini_model.parameters() if p.requires_grad)
print(f"Mini-Transformer Trainable Parameters: {mini_params:,}")

# Training Loop
train_loader = DataLoader(tokenized_train, batch_size=32, shuffle=True, collate_fn=data_collator)
test_loader = DataLoader(tokenized_test, batch_size=64, shuffle=False, collate_fn=data_collator)

optimizer = torch.optim.AdamW(mini_model.parameters(), lr=1e-3)
criterion = nn.CrossEntropyLoss()

epochs = 5
train_losses = []
val_accuracies = []

start_train_time = time.time()
print("Training Mini-Transformer (5 epochs)...")
for epoch in range(epochs):
    mini_model.train()
    total_loss = 0.0
    for batch in train_loader:
        optimizer.zero_grad()
        b_input_ids = batch["input_ids"].to(device)
        b_attn_mask = batch["attention_mask"].to(device)
        b_labels = batch["labels"].to(device)

        logits = mini_model(b_input_ids, attention_mask=b_attn_mask)
        loss = criterion(logits, b_labels)
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * len(b_labels)

    avg_loss = total_loss / len(tokenized_train)
    train_losses.append(avg_loss)

    # Validation
    mini_model.eval()
    correct = 0
    with torch.no_grad():
        for batch in test_loader:
            b_input_ids = batch["input_ids"].to(device)
            b_attn_mask = batch["attention_mask"].to(device)
            b_labels = batch["labels"].to(device)
            preds = mini_model(b_input_ids, attention_mask=b_attn_mask).argmax(dim=-1)
            correct += (preds == b_labels).sum().item()

    val_acc = correct / len(tokenized_test)
    val_accuracies.append(val_acc)
    print(f"  Epoch {epoch+1}/{epochs} | Train Loss: {avg_loss:.4f} | Val Accuracy: {val_acc:.4f}")

mini_train_time = time.time() - start_train_time
print(f"Mini-Transformer Training Completed in {mini_train_time:.2f}s")

# Plot training curves
fig, ax1 = plt.subplots(figsize=(7.5, 4.2))
ax2 = ax1.twinx()
ax1.plot(range(1, epochs + 1), train_losses, 'b-o', label='Train Loss', linewidth=2)
ax2.plot(range(1, epochs + 1), val_accuracies, 'r-s', label='Val Accuracy', linewidth=2)
ax1.set_xlabel('Epoch')
ax1.set_ylabel('Train Loss (Cross Entropy)', color='b')
ax2.set_ylabel('Validation Accuracy', color='r')
plt.title('Mini-Transformer Training Loss & Validation Accuracy')
plt.tight_layout()
plt.savefig("mini_transformer_curves.png")
plt.close()
print("Saved mini_transformer_curves.png")

# Evaluate Mini-Transformer
mini_model.eval()
all_preds = []
all_labels = []
with torch.no_grad():
    for batch in test_loader:
        b_input_ids = batch["input_ids"].to(device)
        b_attn_mask = batch["attention_mask"].to(device)
        preds = mini_model(b_input_ids, attention_mask=b_attn_mask).argmax(dim=-1).cpu().numpy()
        all_preds.extend(preds)
        all_labels.extend(batch["labels"].cpu().numpy())

mini_acc = accuracy_score(all_labels, all_preds)
mini_f1 = f1_score(all_labels, all_preds, average="binary")
cm_mini = confusion_matrix(all_labels, all_preds)

print(f"Mini-Transformer Test Accuracy: {mini_acc:.4f}")
print(f"Mini-Transformer Test F1 Score: {mini_f1:.4f}")
print(f"Mini-Transformer Total Time:   {mini_train_time:.2f}s")

plt.figure(figsize=(4.8, 4.0))
sns.heatmap(cm_mini, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Negative (0)', 'Positive (1)'],
            yticklabels=['Negative (0)', 'Positive (1)'])
plt.title('Mini-Transformer Confusion Matrix (Test Set)')
plt.xlabel('Predicted Label')
plt.ylabel('True Label')
plt.tight_layout()
plt.savefig("mini_transformer_confusion_matrix.png")
plt.close()
print("Saved mini_transformer_confusion_matrix.png")


# ==========================================================
# PART 5: FINE-TUNING BERT
# ==========================================================
print("\n--- Part 5: Fine-Tuning BERT ---")

bert_model = AutoModelForSequenceClassification.from_pretrained("bert-base-uncased", num_labels=2).to(device)
bert_params = sum(p.numel() for p in bert_model.parameters() if p.requires_grad)
print(f"BERT-base Total / Trainable Parameters: {bert_params:,}")
print(f"Comparison: BERT has {bert_params / mini_params:.1f}x more parameters than Mini-Transformer")

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    acc = accuracy_score(labels, preds)
    f1 = f1_score(labels, preds, average="binary")
    return {"accuracy": acc, "f1": f1}

training_args_full = TrainingArguments(
    output_dir="./results_bert_full",
    learning_rate=2e-5,
    num_train_epochs=3,
    per_device_train_batch_size=32,
    per_device_eval_batch_size=64,
    weight_decay=0.01,
    eval_strategy="epoch",
    save_strategy="epoch",
    fp16=(device.type == "cuda"),
    report_to="none",
    logging_steps=50,
)

trainer_full = Trainer(
    model=bert_model,
    args=training_args_full,
    train_dataset=tokenized_train,
    eval_dataset=tokenized_test,
    processing_class=tokenizer,
    data_collator=data_collator,
    compute_metrics=compute_metrics,
)

print("Fine-tuning Full BERT (3 epochs)...")
start_time = time.time()
trainer_full.train()
bert_full_train_time = time.time() - start_time
full_eval = trainer_full.evaluate()
bert_full_acc = full_eval["eval_accuracy"]
bert_full_f1 = full_eval["eval_f1"]
print(f"Full BERT Training Completed in {bert_full_train_time:.2f}s")
print(f"Full BERT Test Accuracy: {bert_full_acc:.4f}")
print(f"Full BERT Test F1 Score: {bert_full_f1:.4f}")

# 5.4 Ablation: Frozen BERT
print("\n--- Part 5.4 Ablation: Frozen BERT vs Full Fine-Tuning ---")
bert_frozen = AutoModelForSequenceClassification.from_pretrained("bert-base-uncased", num_labels=2).to(device)
for p in bert_frozen.bert.parameters():
    p.requires_grad = False

frozen_trainable = sum(p.numel() for p in bert_frozen.parameters() if p.requires_grad)
frozen_total = sum(p.numel() for p in bert_frozen.parameters())
print(f"Frozen BERT Trainable Parameters: {frozen_trainable:,} (Total: {frozen_total:,})")

training_args_frozen = TrainingArguments(
    output_dir="./results_bert_frozen",
    learning_rate=1e-3,
    num_train_epochs=3,
    per_device_train_batch_size=32,
    per_device_eval_batch_size=64,
    weight_decay=0.01,
    eval_strategy="epoch",
    save_strategy="epoch",
    fp16=(device.type == "cuda"),
    report_to="none",
    logging_steps=50,
)

trainer_frozen = Trainer(
    model=bert_frozen,
    args=training_args_frozen,
    train_dataset=tokenized_train,
    eval_dataset=tokenized_test,
    processing_class=tokenizer,
    data_collator=data_collator,
    compute_metrics=compute_metrics,
)

print("Training Frozen BERT Head (3 epochs)...")
start_time = time.time()
trainer_frozen.train()
bert_frozen_train_time = time.time() - start_time
frozen_eval = trainer_frozen.evaluate()
bert_frozen_acc = frozen_eval["eval_accuracy"]
bert_frozen_f1 = frozen_eval["eval_f1"]
print(f"Frozen BERT Training Completed in {bert_frozen_train_time:.2f}s")
print(f"Frozen BERT Test Accuracy: {bert_frozen_acc:.4f}")
print(f"Frozen BERT Test F1 Score: {bert_frozen_f1:.4f}")

ablation_df = pd.DataFrame([
    {
        "Model": "BERT (frozen, head only)",
        "Trainable Params": f"{frozen_trainable:,}",
        "Total Params": f"{frozen_total:,}",
        "Accuracy": f"{bert_frozen_acc:.4f}",
        "F1": f"{bert_frozen_f1:.4f}",
        "Train Time (s)": f"{bert_frozen_train_time:.2f}"
    },
    {
        "Model": "BERT (full fine-tune)",
        "Trainable Params": f"{bert_params:,}",
        "Total Params": f"{bert_params:,}",
        "Accuracy": f"{bert_full_acc:.4f}",
        "F1": f"{bert_full_f1:.4f}",
        "Train Time (s)": f"{bert_full_train_time:.2f}"
    }
])
print("\nAblation Comparison:")
print(ablation_df.to_string(index=False))

# 5.5 Inference
print("\n--- Part 5.5 Inference on Test Sentences ---")
pipe = pipeline("text-classification", model=bert_model, tokenizer=tokenizer)

tests = [
    "This movie was an absolute masterpiece.",
    "I wasted two hours of my life on this film.",
    "The acting was not bad at all.",
    "The plot was predictable, but the visuals were stunning.",
    "Oh wonderful, another two hours of mind-numbing dialogue and wooden acting.", # Sarcastic (negative)
    "It was not terrible, but definitely far from good.", # Negated sentiment (negative)
    "I loved how the film ended, primarily because it meant I could finally leave.", # Nuanced / sarcastic (negative)
]

preds = pipe(tests)
print("Classification Results:")
for sent, pred in zip(tests, preds):
    label_str = "POSITIVE" if pred['label'] in ['LABEL_1', 'POSITIVE'] else "NEGATIVE"
    print(f"  [{label_str} | conf={pred['score']:.4f}] {sent}")


# ==========================================================
# PART 6: ATTENTION HEAD VISUALISATION
# ==========================================================
print("\n--- Part 6: Attention Head Visualisation ---")

bert_model.eval()
test_sentence = "The acting was not bad at all."
inputs = tokenizer(test_sentence, return_tensors="pt").to(device)
tokens = tokenizer.convert_ids_to_tokens(inputs["input_ids"][0])

with torch.no_grad():
    outputs = bert_model(**inputs, output_attentions=True)

attentions = outputs.attentions
print(f"Extracted attentions: {len(attentions)} layers, shape per layer: {attentions[0].shape}")
print(f"Tokens: {tokens}")

# Plot 2x2 grid of 4 heads
fig, axes = plt.subplots(2, 2, figsize=(13, 10.5))
heads_to_plot = [(0, 0), (0, 5), (11, 2), (11, 8)]

for ax, (layer_idx, head_idx) in zip(axes.flat, heads_to_plot):
    attn_matrix = attentions[layer_idx][0, head_idx].cpu().numpy()
    sns.heatmap(attn_matrix, xticklabels=tokens, yticklabels=tokens,
                cmap="Blues", annot=True, fmt=".2f", ax=ax, cbar=False)
    ax.set_title(f"Layer {layer_idx + 1}, Head {head_idx + 1}", fontsize=12)
    ax.set_xlabel("Key Tokens")
    ax.set_ylabel("Query Tokens")

plt.tight_layout()
plt.savefig("bert_attention_heatmaps.png")
plt.close()
print("Saved bert_attention_heatmaps.png")

# Mini-Transformer Attention for same sentence
mini_model.eval()
with torch.no_grad():
    _ = mini_model(inputs["input_ids"], attention_mask=inputs["attention_mask"])
    mini_attn_weights = mini_model.layers[-1].mha.attn_weights[0].cpu().numpy() # (heads, T, T)

fig, axes = plt.subplots(1, 4, figsize=(16, 3.8))
for h in range(4):
    sns.heatmap(mini_attn_weights[h], xticklabels=tokens, yticklabels=tokens,
                cmap="Purples", annot=True, fmt=".2f", ax=axes[h], cbar=False)
    axes[h].set_title(f"Mini-Transformer Head {h+1}")
    axes[h].set_xlabel("Key Tokens")
    axes[h].set_ylabel("Query Tokens")
plt.tight_layout()
plt.savefig("mini_transformer_attention_heatmaps.png")
plt.close()
print("Saved mini_transformer_attention_heatmaps.png")


# ==========================================================
# BONUS: DISTILBERT FINE-TUNING
# ==========================================================
print("\n--- Bonus: Fine-Tuning DistilBERT ---")
distil_tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")
distil_model = AutoModelForSequenceClassification.from_pretrained("distilbert-base-uncased", num_labels=2).to(device)
distil_params = sum(p.numel() for p in distil_model.parameters() if p.requires_grad)

tokenized_train_distil = train_subset.map(lambda ex: distil_tokenizer(ex["sentence"], truncation=True, max_length=64), batched=True, remove_columns=["sentence", "idx"])
tokenized_train_distil = tokenized_train_distil.rename_column("label", "labels")

tokenized_test_distil = test_subset.map(lambda ex: distil_tokenizer(ex["sentence"], truncation=True, max_length=64), batched=True, remove_columns=["sentence", "idx"])
tokenized_test_distil = tokenized_test_distil.rename_column("label", "labels")

distil_collator = DataCollatorWithPadding(tokenizer=distil_tokenizer)

distil_args = TrainingArguments(
    output_dir="./results_distilbert",
    learning_rate=2e-5,
    num_train_epochs=3,
    per_device_train_batch_size=32,
    per_device_eval_batch_size=64,
    weight_decay=0.01,
    eval_strategy="epoch",
    save_strategy="epoch",
    fp16=(device.type == "cuda"),
    report_to="none",
    logging_steps=50,
)

trainer_distil = Trainer(
    model=distil_model,
    args=distil_args,
    train_dataset=tokenized_train_distil,
    eval_dataset=tokenized_test_distil,
    processing_class=distil_tokenizer,
    data_collator=distil_collator,
    compute_metrics=compute_metrics,
)

print("Fine-tuning DistilBERT (3 epochs)...")
start_time = time.time()
trainer_distil.train()
distil_train_time = time.time() - start_time
distil_eval = trainer_distil.evaluate()
distil_acc = distil_eval["eval_accuracy"]
distil_f1 = distil_eval["eval_f1"]
print(f"DistilBERT Training Completed in {distil_train_time:.2f}s")
print(f"DistilBERT Test Accuracy: {distil_acc:.4f}")
print(f"DistilBERT Test F1 Score: {distil_f1:.4f}")


# ==========================================================
# PART 7: COMPARATIVE ANALYSIS
# ==========================================================
print("\n--- Part 7: Final Comparative Analysis ---")
comparison_df = pd.DataFrame([
    {
        "Model": "Mini-Transformer (scratch)",
        "Params": f"{mini_params:,}",
        "Pre-trained": "No",
        "Test Acc": f"{mini_acc:.4f}",
        "Test F1": f"{mini_f1:.4f}",
        "Train time": f"{mini_train_time:.2f}s"
    },
    {
        "Model": "BERT (frozen, head only)",
        "Params": f"{frozen_total:,} ({frozen_trainable:,} train)",
        "Pre-trained": "Yes",
        "Test Acc": f"{bert_frozen_acc:.4f}",
        "Test F1": f"{bert_frozen_f1:.4f}",
        "Train time": f"{bert_frozen_train_time:.2f}s"
    },
    {
        "Model": "BERT (full fine-tune)",
        "Params": f"{bert_params:,}",
        "Pre-trained": "Yes",
        "Test Acc": f"{bert_full_acc:.4f}",
        "Test F1": f"{bert_full_f1:.4f}",
        "Train time": f"{bert_full_train_time:.2f}s"
    },
    {
        "Model": "DistilBERT (bonus)",
        "Params": f"{distil_params:,}",
        "Pre-trained": "Yes",
        "Test Acc": f"{distil_acc:.4f}",
        "Test F1": f"{distil_f1:.4f}",
        "Train time": f"{distil_train_time:.2f}s"
    }
])
print(comparison_df.to_string(index=False))

# Save metrics dictionary for notebook builder
metrics_summary = {
    "mini_params": mini_params,
    "mini_train_time": mini_train_time,
    "mini_acc": mini_acc,
    "mini_f1": mini_f1,
    "train_losses": train_losses,
    "val_accuracies": val_accuracies,
    "cm_mini": cm_mini.tolist(),
    "bert_params": bert_params,
    "bert_full_train_time": bert_full_train_time,
    "bert_full_acc": bert_full_acc,
    "bert_full_f1": bert_full_f1,
    "frozen_trainable": frozen_trainable,
    "frozen_total": frozen_total,
    "bert_frozen_train_time": bert_frozen_train_time,
    "bert_frozen_acc": bert_frozen_acc,
    "bert_frozen_f1": bert_frozen_f1,
    "distil_params": distil_params,
    "distil_train_time": distil_train_time,
    "distil_acc": distil_acc,
    "distil_f1": distil_f1,
}

with open("metrics_summary.json", "w") as f:
    json.dump(metrics_summary, f, indent=2)
print("Saved metrics_summary.json")

# Update notebook
import populate_lab10
populate_lab10.update_notebook()

print("\n==========================================================")
print("LAB 10 FULL EXECUTION & NOTEBOOK GENERATION COMPLETE!")
print("==========================================================")
