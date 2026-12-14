"""Decoder-only transformer with rotary positions and a key/value cache."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class Config:
    vocab: int
    d: int = 384
    layers: int = 8
    heads: int = 6
    ctx: int = 1024
    drop: float = 0.1


def rope(x, pos, base=10000.0):
    d = x.shape[-1]
    inv = base ** (-torch.arange(0, d, 2, device=x.device, dtype=torch.float32) / d)
    ang = pos.float()[:, None] * inv[None]
    c, s = ang.cos().to(x.dtype), ang.sin().to(x.dtype)
    a, b = x[..., ::2], x[..., 1::2]
    return torch.stack((a * c - b * s, a * s + b * c), -1).flatten(-2)


class Block(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.h, self.p = c.heads, c.drop
        self.n1, self.n2 = nn.RMSNorm(c.d), nn.RMSNorm(c.d)
        self.qkv, self.out = nn.Linear(c.d, 3 * c.d, bias=False), nn.Linear(c.d, c.d, bias=False)
        f = int(c.d * 8 / 3) // 32 * 32
        self.w1, self.w2, self.w3 = nn.Linear(c.d, f, bias=False), nn.Linear(c.d, f, bias=False), nn.Linear(f, c.d, bias=False)
        self.drop = nn.Dropout(c.drop)

    def forward(self, x, pos, cache=None):
        B, L, D = x.shape
        q, k, v = self.qkv(self.n1(x)).view(B, L, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        q, k = rope(q, pos), rope(k, pos)
        if cache is not None:
            if cache:
                k, v = torch.cat((cache[0], k), 2), torch.cat((cache[1], v), 2)
            cache[:] = [k, v]
        a = F.scaled_dot_product_attention(q, k, v, is_causal=L > 1, dropout_p=self.p if self.training else 0.0)
        x = x + self.drop(self.out(a.transpose(1, 2).reshape(B, L, D)))
        y = self.n2(x)
        return x + self.drop(self.w3(F.silu(self.w1(y)) * self.w2(y)))


class Transformer(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.c = c
        self.emb = nn.Embedding(c.vocab, c.d)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        self.norm, self.head = nn.RMSNorm(c.d), nn.Linear(c.d, c.vocab, bias=False)
        self.head.weight = self.emb.weight
        self.drop = nn.Dropout(c.drop)
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.normal_(p, std=0.02)
        for b in self.blocks:
            for m in (b.out, b.w3):
                nn.init.normal_(m.weight, std=0.02 / (2 * c.layers) ** 0.5)

    def forward(self, ids, caches=None, start=0):
        pos = torch.arange(start, start + ids.shape[1], device=ids.device)
        x = self.drop(self.emb(ids))
        for i, b in enumerate(self.blocks):
            x = b(x, pos, None if caches is None else caches[i])
        return self.head(self.norm(x))

    def save(self, path, **meta):
        torch.save({"config": asdict(self.c), "state": {k: v.half().cpu() for k, v in self.state_dict().items()}, **meta}, path)

    @classmethod
    def load(cls, path, device="cpu"):
        ck = torch.load(path, map_location="cpu", weights_only=True)
        m = cls(Config(**ck["config"]))
        m.load_state_dict(ck["state"])
        return m.to(device).float().eval()


def device():
    return "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
