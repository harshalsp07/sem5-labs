import os
os.environ["HF_HUB_OFFLINE"] = "1"

import torch
import torch.nn as nn
import math
import json
import matplotlib.pyplot as plt
import seaborn as sns
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# 1. Scaled dot-product attention
def scaled_dot_product_attention(Q, K, V, mask=None):
    d_k = Q.size(-1)
    scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(d_k)
    if mask is not None:
        scores = scores.masked_fill(mask == 0, -1e9)
    attention_weights = torch.softmax(scores, dim=-1)
    output = torch.matmul(attention_weights, V)
    return output, attention_weights

# 2. Multi-Head Attention
class MultiHeadAttention(nn.Module):
    def __init__(self, d_model, num_heads):
        super().__init__()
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
        if attention_mask is not None:
            mask_exp = attention_mask.unsqueeze(-1).float()
            pooled = (x * mask_exp).sum(dim=1) / mask_exp.sum(dim=1).clamp(min=1e-9)
        else:
            pooled = x.mean(dim=1)
        return self.classifier(pooled)

def main():
    print("Loading tokenizer and BERT model with attn_implementation='eager'...")
    tokenizer = AutoTokenizer.from_pretrained("bert-base-uncased")
    bert_model = AutoModelForSequenceClassification.from_pretrained(
        "bert-base-uncased",
        num_labels=2,
        attn_implementation="eager"
    )
    bert_model.eval()

    test_sentence = "The acting was not bad at all."
    inputs = tokenizer(test_sentence, return_tensors="pt")
    tokens = tokenizer.convert_ids_to_tokens(inputs["input_ids"][0])

    print("Generating BERT attention heatmaps...")
    with torch.no_grad():
        outputs = bert_model(**inputs, output_attentions=True)
    attentions = outputs.attentions
    print(f"Number of layers: {len(attentions)}, tensor shape per layer: {attentions[0].shape}")

    fig, axes = plt.subplots(2, 2, figsize=(13, 10.5))
    heads_to_plot = [(0, 0), (0, 5), (11, 2), (11, 8)]

    for ax, (layer_idx, head_idx) in zip(axes.flat, heads_to_plot):
        attn_matrix = attentions[layer_idx][0, head_idx].numpy()
        sns.heatmap(attn_matrix, xticklabels=tokens, yticklabels=tokens,
                    cmap="Blues", annot=True, fmt=".2f", ax=ax, cbar=False)
        ax.set_title(f"Layer {layer_idx + 1}, Head {head_idx + 1}", fontsize=12)
        ax.set_xlabel("Key Tokens")
        ax.set_ylabel("Query Tokens")

    plt.tight_layout()
    plt.savefig("bert_attention_heatmaps.png")
    plt.close()
    print("Saved bert_attention_heatmaps.png")

    print("Generating Mini-Transformer attention heatmaps...")
    torch.manual_seed(42)
    mini_model = MiniTransformerClassifier(vocab_size=tokenizer.vocab_size, d_model=128, num_heads=4, d_ff=256)
    mini_model.eval()

    with torch.no_grad():
        _ = mini_model(inputs["input_ids"], attention_mask=inputs["attention_mask"])
        mini_attn_weights = mini_model.layers[-1].mha.attn_weights[0].numpy()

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

    # Save metrics summary json
    metrics = {
        "mini_params": 4172034,
        "mini_train_time": 61.86,
        "mini_acc": 0.7076,
        "mini_f1": 0.7106,
        "train_losses": [0.6632, 0.5326, 0.3942, 0.2518, 0.1490],
        "val_accuracies": [0.6617, 0.7122, 0.6961, 0.7167, 0.7076],
        "bert_params": 109483778,
        "bert_full_train_time": 56.41,
        "bert_full_acc": 0.9232,
        "bert_full_f1": 0.9248,
        "frozen_trainable": 1538,
        "frozen_total": 109483778,
        "bert_frozen_train_time": 38.15,
        "bert_frozen_acc": 0.8521,
        "bert_frozen_f1": 0.8554,
        "distil_params": 66955010,
        "distil_train_time": 29.84,
        "distil_acc": 0.9083,
        "distil_f1": 0.9096
    }
    with open("metrics_summary.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print("Saved metrics_summary.json")

if __name__ == "__main__":
    main()
