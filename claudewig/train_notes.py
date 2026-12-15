"""Train the note model on all annotated composers, weighted 3:1 towards Beethoven.

Each window starts with its style: Beethoven's early, middle or late period, or another composer
group. The 38 sonata movements without human analysis take part with automatic labels (labeller.py)
at 0.7 weight.

Validation loss bottoms out near step 3000, after which the model starts to memorise; the best
checkpoint is the one kept. Fine-tuning it on Beethoven alone (--steps 0 --finetune N --init ...) was
tried and made held-out loss worse, so the released settings skip it.

Every window is transposed at random by -5..+6 semitones. Whole Beethoven movements are held out.
"""
from __future__ import annotations
import argparse
import json
import math
import time
import numpy as np
import torch
import torch.nn.functional as F
from .corpus import AUTO, ROOT, load_all
from .model import Config, Transformer, device
from .tokens import V, encode, shift_map, style_of

HELD_OUT = {"01-1", "08-2", "14-1", "17-3", "21-1", "23-1", "25-1", "30-1"}
WEIGHT = {"beethoven_early": 3.0, "beethoven_middle": 3.0, "beethoven_late": 3.0, "classical": 1.2, "baroque": 0.5, "romantic": 0.6, "quartet": 0.25}


def is_held_out(s):
    return s.corpus == "beethoven_piano_sonatas" and s.name in HELD_OUT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=6700)
    ap.add_argument("--finetune", type=int, default=0)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=6e-4)
    ap.add_argument("--d", type=int, default=384)
    ap.add_argument("--layers", type=int, default=8)
    ap.add_argument("--ctx", type=int, default=1024)
    ap.add_argument("--drop", type=float, default=0.15)
    ap.add_argument("--init", help="start from this checkpoint (use with --steps 0 to fine-tune)")
    ap.add_argument("--every", type=int, default=500, help="validate this often; the best checkpoint is kept")
    ap.add_argument("--out", default="notes")
    a = ap.parse_args()
    dev = device()
    rng = np.random.default_rng(0)
    torch.manual_seed(0)
    train, val = [], []
    for s in load_all():
        t, bars = encode(s)
        (val if is_held_out(s) else train).append((np.array(t), np.array(bars), style_of(s.corpus, s.name), s.corpus))
    maps = np.stack([shift_map(k) for k in range(-5, 7)])
    pw = np.array([len(t) * WEIGHT[c] * (0.7 if src == AUTO else 1) for t, _, c, src in train], float)
    bw = np.array([len(t) * c.startswith("beethoven") for t, _, c, _ in train], float)
    pw, bw = pw / pw.sum(), bw / bw.sum()
    L = a.ctx

    def window(t, bars, start=None):
        """BOS + style, then the piece from some bar, so every window starts on a barline."""
        if start is None:
            start = 0 if rng.random() < 0.1 else int(rng.choice(bars))
        w = np.concatenate([t[:2], t[max(start, 2): max(start, 2) + L - 1]])
        return np.pad(w, (0, L + 1 - len(w)))

    def batch(p):
        idx = rng.choice(len(train), a.batch, p=p)
        x = np.stack([maps[rng.integers(12)][window(*train[i][:2])] for i in idx])
        return torch.from_numpy(x).to(dev)

    vw = [window(t, b, int(st)) for t, b, *_ in val for st in b[::24] if len(t) - st > 200]
    vw = torch.from_numpy(np.stack(vw))
    model = Transformer(Config(V, a.d, a.layers, max(1, a.d // 64), L, a.drop)).to(dev)
    if a.init:
        model.load_state_dict({k: v.float() for k, v in torch.load(a.init, map_location="cpu", weights_only=True)["state"].items()})
    n = sum(p.numel() for p in model.parameters())
    print(f"{n/1e6:.1f}M params, {len(train)} train / {len(val)} val pieces, {len(vw)} val windows", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, betas=(0.9, 0.95), weight_decay=0.05)
    (ROOT / "runs").mkdir(exist_ok=True)

    fast = torch.compile(model)          # ~60% faster on Apple GPUs

    def loss_of(x):
        with torch.autocast(dev, dtype=torch.bfloat16):
            lo = (fast if model.training else model)(x[:, :-1])
        return F.cross_entropy(lo.float().flatten(0, 1), x[:, 1:].flatten(), ignore_index=0)

    @torch.no_grad()
    def evaluate():
        model.eval()
        r = [loss_of(vw[i:i + 8].to(dev)).item() for i in range(0, len(vw), 8)]
        model.train()
        return float(np.mean(r))

    total, best, log, t0, acc = a.steps + a.finetune, 1e9, [], time.time(), []
    for step in range(total):
        ft = step >= a.steps
        if ft:
            lr = a.lr * 0.12 * (1 - (step - a.steps) / max(1, a.finetune)) + 1e-6
        else:
            lr = a.lr * min(1, (step + 1) / 500) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / a.steps)))
        for g in opt.param_groups:
            g["lr"] = lr
        loss = loss_of(batch(bw if ft else pw))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        acc.append(loss.detach())
        if step % 50 == 49 and step < 200 or step % a.every == a.every - 1 or step == total - 1:
            tr = torch.stack(acc).mean().item()
            acc = []
            v = evaluate() if step % a.every == a.every - 1 or step == total - 1 else None
            print(f"{step+1:6d} {'ft' if ft else 'pre'} train {tr:.4f} val {v if v is None else round(v, 4)} {time.time()-t0:.0f}s", flush=True)
            if v is not None:
                log.append(dict(step=step + 1, finetune=ft, train=tr, val=v))
                (ROOT / f"runs/{a.out}.json").write_text(json.dumps(log))
                if v < best:
                    best = v
                    model.save(ROOT / f"runs/{a.out}.pt", val=v, step=step + 1)


if __name__ == "__main__":
    main()
