"""
Custom Transformer Architecture Implemented Completely From Scratch for Question 3:
Abstractive Text Summarization on CNN / Daily Mail.

Strictly avoids nn.Transformer, nn.MultiheadAttention, F.scaled_dot_product_attention,
or any pre-built transformer blocks. Implements tensor-level math from 'Attention Is All You Need'.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class PositionalEncoding(nn.Module):
    """
    Sinusoidal Positional Encoding from Vaswani et al. (2017):
    PE(pos, 2i)   = sin( pos / 10000^(2i / d_model) )
    PE(pos, 2i+1) = cos( pos / 10000^(2i / d_model) )
    """
    def __init__(self, d_model, max_len=2048, dropout=0.1):
        super().__init__()
        self.d_model = d_model
        self.dropout = nn.Dropout(p=dropout)

        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)

        # Register as non-trainable persistent buffer
        self.register_buffer("pe", pe.unsqueeze(0))  # [1, max_len, d_model]

    def forward(self, x):
        # x: [batch_size, seq_len, d_model]
        seq_len = x.size(1)
        if seq_len > self.pe.size(1):
            pe = torch.zeros(seq_len, self.d_model, device=x.device)
            pos = torch.arange(0, seq_len, dtype=torch.float, device=x.device).unsqueeze(1)
            div = torch.exp(torch.arange(0, self.d_model, 2, device=x.device).float() * (-math.log(10000.0) / self.d_model))
            pe[:, 0::2] = torch.sin(pos * div)
            pe[:, 1::2] = torch.cos(pos * div)
            x = x + pe.unsqueeze(0)
        else:
            x = x + self.pe[:, :seq_len]
        return self.dropout(x)


class MultiHeadAttentionFromScratch(nn.Module):
    """
    Multi-Head Attention from scratch using pure tensor operations:
    Attention(Q, K, V) = softmax( (Q K^T) / sqrt(d_k) + mask ) V
    """
    def __init__(self, d_model, n_heads, dropout=0.1):
        super().__init__()
        assert d_model % n_heads == 0, f"d_model ({d_model}) must be divisible by n_heads ({n_heads})"

        self.d_model = d_model
        self.n_heads = n_heads
        self.d_k = d_model // n_heads

        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)

        self.W_o = nn.Linear(d_model, d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, q, k, v, mask=None):
        # q: [batch_size, q_len, d_model]
        # k: [batch_size, k_len, d_model]
        # v: [batch_size, v_len, d_model]
        # mask: [batch_size, 1, q_len, k_len] or broadcastable
        batch_size = q.size(0)

        # 1. Linear projections and split into heads: [batch_size, n_heads, len, d_k]
        Q = self.W_q(q).view(batch_size, -1, self.n_heads, self.d_k).transpose(1, 2)
        K = self.W_k(k).view(batch_size, -1, self.n_heads, self.d_k).transpose(1, 2)
        V = self.W_v(v).view(batch_size, -1, self.n_heads, self.d_k).transpose(1, 2)

        # 2. Scaled Dot-Product Attention:
        # scores: [batch_size, n_heads, q_len, k_len]
        scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(self.d_k)

        if mask is not None:
            if mask.dtype == torch.bool:
                scores = scores.masked_fill(~mask, -1e9)
            else:
                scores = scores.masked_fill(mask == 0, -1e9)

        attention_weights = F.softmax(scores, dim=-1)
        attention_probs = self.dropout(attention_weights)

        # 3. Multiply by values: [batch_size, n_heads, q_len, d_k]
        context = torch.matmul(attention_probs, V)

        # 4. Concatenate heads: [batch_size, q_len, d_model]
        context = context.transpose(1, 2).contiguous().view(batch_size, -1, self.d_model)

        # 5. Output linear projection
        output = self.W_o(context)

        return output, attention_weights


class PositionwiseFeedForward(nn.Module):
    """
    Position-wise Feed-Forward Network:
    FFN(x) = max(0, x W_1 + b_1) W_2 + b_2
    """
    def __init__(self, d_model, d_ff, dropout=0.1):
        super().__init__()
        self.linear1 = nn.Linear(d_model, d_ff)
        self.linear2 = nn.Linear(d_ff, d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        return self.linear2(self.dropout(F.relu(self.linear1(x))))


class EncoderLayer(nn.Module):
    """
    Transformer Encoder Layer:
    Sub-layer 1: LayerNorm(x + Dropout(SelfAttention(x)))
    Sub-layer 2: LayerNorm(x + Dropout(FFN(x)))
    """
    def __init__(self, d_model, n_heads, d_ff, dropout=0.1):
        super().__init__()
        self.self_attn = MultiHeadAttentionFromScratch(d_model, n_heads, dropout)
        self.ffn = PositionwiseFeedForward(d_model, d_ff, dropout)

        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x, src_mask):
        attn_out, _ = self.self_attn(x, x, x, mask=src_mask)
        x = self.norm1(x + self.dropout(attn_out))
        ffn_out = self.ffn(x)
        x = self.norm2(x + self.dropout(ffn_out))
        return x


class DecoderLayer(nn.Module):
    """
    Transformer Decoder Layer:
    Sub-layer 1: LayerNorm(x + Dropout(MaskedSelfAttention(x)))
    Sub-layer 2: LayerNorm(x + Dropout(CrossAttention(x, enc_output)))
    Sub-layer 3: LayerNorm(x + Dropout(FFN(x)))
    """
    def __init__(self, d_model, n_heads, d_ff, dropout=0.1):
        super().__init__()
        self.self_attn = MultiHeadAttentionFromScratch(d_model, n_heads, dropout)
        self.cross_attn = MultiHeadAttentionFromScratch(d_model, n_heads, dropout)
        self.ffn = PositionwiseFeedForward(d_model, d_ff, dropout)

        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.norm3 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x, enc_outputs, tgt_mask, cross_mask):
        self_attn_out, _ = self.self_attn(x, x, x, mask=tgt_mask)
        x = self.norm1(x + self.dropout(self_attn_out))
        cross_attn_out, cross_weights = self.cross_attn(x, enc_outputs, enc_outputs, mask=cross_mask)
        x = self.norm2(x + self.dropout(cross_attn_out))
        ffn_out = self.ffn(x)
        x = self.norm3(x + self.dropout(ffn_out))
        return x, cross_weights


class TransformerEncoder(nn.Module):
    def __init__(self, vocab_size, d_model, n_layers, n_heads, d_ff, max_len=2048, dropout=0.1, pad_idx=0):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, d_model, padding_idx=pad_idx)
        self.scale = math.sqrt(d_model)
        self.pos_encoder = PositionalEncoding(d_model, max_len=max_len, dropout=dropout)
        self.layers = nn.ModuleList([EncoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(n_layers)])
        self.norm = nn.LayerNorm(d_model)

    def forward(self, src, src_mask):
        x = self.embedding(src) * self.scale
        x = self.pos_encoder(x)
        for layer in self.layers:
            x = layer(x, src_mask)
        return self.norm(x)


class TransformerDecoder(nn.Module):
    def __init__(self, vocab_size, d_model, n_layers, n_heads, d_ff, max_len=2048, dropout=0.1, pad_idx=0):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, d_model, padding_idx=pad_idx)
        self.scale = math.sqrt(d_model)
        self.pos_encoder = PositionalEncoding(d_model, max_len=max_len, dropout=dropout)
        self.layers = nn.ModuleList([DecoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(n_layers)])
        self.norm = nn.LayerNorm(d_model)
        self.fc_out = nn.Linear(d_model, vocab_size)

    def forward(self, tgt, enc_outputs, tgt_mask, cross_mask):
        x = self.embedding(tgt) * self.scale
        x = self.pos_encoder(x)
        all_cross_attns = []
        for layer in self.layers:
            x, cross_weights = layer(x, enc_outputs, tgt_mask, cross_mask)
            all_cross_attns.append(cross_weights)
        x = self.norm(x)
        logits = self.fc_out(x)
        return logits, all_cross_attns[-1]


class FullSeq2SeqTransformer(nn.Module):
    def __init__(self, vocab_size, d_model=256, n_layers=3, n_heads=4, d_ff=512,
                 max_src_len=1024, max_tgt_len=1024, dropout=0.1, pad_idx=0):
        super().__init__()
        self.pad_idx = pad_idx
        self.d_model = d_model
        self.encoder = TransformerEncoder(vocab_size, d_model, n_layers, n_heads, d_ff,
                                          max_len=max_src_len, dropout=dropout, pad_idx=pad_idx)
        self.decoder = TransformerDecoder(vocab_size, d_model, n_layers, n_heads, d_ff,
                                          max_len=max_tgt_len, dropout=dropout, pad_idx=pad_idx)

    def make_src_mask(self, src):
        # [batch_size, 1, 1, src_len]
        return (src != self.pad_idx).unsqueeze(1).unsqueeze(2)

    def make_tgt_mask(self, tgt):
        # Combined target padding and causal (look-ahead) mask
        batch_size, tgt_len = tgt.size()
        pad_mask = (tgt != self.pad_idx).unsqueeze(1).unsqueeze(2)
        causal_mask = torch.tril(torch.ones((tgt_len, tgt_len), device=tgt.device)).bool().unsqueeze(0).unsqueeze(1)
        return pad_mask & causal_mask

    def forward(self, src, tgt):
        src_mask = self.make_src_mask(src)
        tgt_mask = self.make_tgt_mask(tgt)
        cross_mask = src_mask

        enc_outputs = self.encoder(src, src_mask)
        logits, last_cross_attn = self.decoder(tgt, enc_outputs, tgt_mask, cross_mask)
        return logits, last_cross_attn

    def count_parameters(self):
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
