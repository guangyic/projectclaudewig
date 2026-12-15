"""The trained networks in plain numpy, so composing needs neither PyTorch nor a GPU.

`python -m claudewig.npmodel` converts runs/*.pt into assets/*.npz (float16 weights plus a JSON
header); the web service ships those. Outputs match PyTorch to within rounding.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from .corpus import ROOT

ASSETS = ROOT / "assets"


def _npz(path):
    z = np.load(path, allow_pickle=False)
    meta = json.loads(bytes(z["__meta__"]).decode())
    return {k: z[k].astype(np.float32) for k in z.files if k != "__meta__"}, meta


def _rms(x, w, eps=1.1920929e-07):
    return x / np.sqrt((x * x).mean(-1, keepdims=True) + eps) * w


class NPTransformer:
    """Same interface as model.Transformer at inference: net(ids, caches, start) -> logits."""

    def __init__(self, path):
        W, meta = _npz(path)
        self.meta = meta
        c = meta["config"]
        self.ctx, self.d, self.h, self.n = c["ctx"], c["d"], c["heads"], c["layers"]
        self.emb = W["emb.weight"]
        self.blocks = [{k.split(".", 2)[2]: v for k, v in W.items() if k.startswith(f"blocks.{i}.")} for i in range(self.n)]
        self.norm = W["norm.weight"]
        self.head = np.ascontiguousarray(self.emb.T)
        hd = self.d // self.h
        self.inv = 10000.0 ** (-np.arange(0, hd, 2, dtype=np.float32) / hd)
        for b in self.blocks:
            for k in ("qkv", "out", "w1", "w2", "w3"):
                b[k] = np.ascontiguousarray(b.pop(f"{k}.weight").T)

    def _rope(self, x, pos):
        ang = pos[:, None].astype(np.float32) * self.inv[None]
        c, s = np.cos(ang), np.sin(ang)
        a, b = x[..., ::2], x[..., 1::2]
        out = np.empty_like(x)
        out[..., ::2], out[..., 1::2] = a * c - b * s, a * s + b * c
        return out

    def __call__(self, ids, caches=None, start=0):
        ids = np.asarray(ids)
        B, L = ids.shape
        if caches is not None and not caches[0] and B > 1 and (ids == ids[:1]).all():
            one = self(ids[:1], caches, start)                 # identical prompts: compute once, share the cache
            for c in caches:
                c[:] = [np.repeat(c[0], B, 0), np.repeat(c[1], B, 0), c[2]]
            return np.repeat(one, B, 0)
        pos = np.arange(start, start + L)
        x = self.emb[ids].reshape(B * L, self.d)              # 2-D throughout: one GEMM per weight, not one per draft
        hd = self.d // self.h
        for i, b in enumerate(self.blocks):
            q, k, v = (_rms(x, b["n1.weight"]) @ b["qkv"]).reshape(B, L, 3, self.h, hd).transpose(2, 0, 3, 1, 4)
            q, k = self._rope(q, pos), self._rope(k, pos)
            if caches is not None:                             # preallocated, written in place: no copying per step
                c = caches[i]
                if not c:
                    cap = L + 512
                    c[:] = [np.empty((B, self.h, cap, hd), np.float32), np.empty((B, self.h, cap, hd), np.float32), 0]
                n = c[2]
                if n + L > c[0].shape[2]:
                    grow = lambda a: np.concatenate((a, np.empty_like(a)), 2)
                    c[0], c[1] = grow(c[0]), grow(c[1])
                c[0][:, :, n:n + L], c[1][:, :, n:n + L] = k, v
                c[2] = n + L
                k, v = c[0][:, :, :n + L], c[1][:, :, :n + L]
            s = q @ k.transpose(0, 1, 3, 2) / np.sqrt(hd)
            if L > 1:
                T_ = k.shape[2]
                s = s + np.where(np.arange(T_)[None] > np.arange(T_ - L, T_)[:, None], -1e30, 0).astype(np.float32)
            s = np.exp(s - s.max(-1, keepdims=True))
            a = (s / s.sum(-1, keepdims=True)) @ v
            x = x + a.transpose(0, 2, 1, 3).reshape(B * L, self.d) @ b["out"]
            y = _rms(x, b["n2.weight"])
            g = y @ b["w1"]
            x = x + (g / (1 + np.exp(-g)) * (y @ b["w2"])) @ b["w3"]
        return (_rms(x, self.norm) @ self.head).reshape(B, L, -1)


def _sig(x):
    return 1 / (1 + np.exp(-x))


class NPPerfNet:
    """Bidirectional two-layer GRU of perform.PerfNet."""

    def __init__(self, path):
        self.W, self.meta = _npz(path)
        self.n = self.meta["n"]

    def style(self, i):
        return self.W["style.weight"][i]

    def _gru(self, x, sfx):
        W = self.W
        wi, wh, bi, bh = (W[f"rnn.{k}_l{sfx}"] for k in ("weight_ih", "weight_hh", "bias_ih", "bias_hh"))
        H = wh.shape[1]
        gi = x @ wi.T + bi
        h, out = np.zeros(H, np.float32), np.empty((len(x), H), np.float32)
        order = range(len(x) - 1, -1, -1) if sfx.endswith("reverse") else range(len(x))
        for t in order:
            gh = wh @ h + bh
            r, z = _sig(gi[t, :H] + gh[:H]), _sig(gi[t, H:2 * H] + gh[H:2 * H])
            n = np.tanh(gi[t, 2 * H:] + r * gh[2 * H:])
            h = (1 - z) * n + z * h
            out[t] = h
        return out

    def __call__(self, x, z):
        W = self.W
        zz = np.repeat(z[None], len(x), 0)
        h = np.concatenate((x, zz), -1) @ W["inp.0.weight"].T + W["inp.0.bias"]
        h = _gelu(h)
        for layer in (0, 1):
            h = np.concatenate((self._gru(h, f"{layer}"), self._gru(h, f"{layer}_reverse")), -1)
        o = np.concatenate((h, zz), -1) @ W["out.0.weight"].T + W["out.0.bias"]
        return _gelu(o) @ W["out.2.weight"].T + W["out.2.bias"]


def _gelu(x):
    return 0.5 * x * (1 + _erf(x / np.sqrt(2)))


def _erf(x):
    # Numerical Recipes erfc approximation, accurate to about 1e-7
    s = np.sign(x)
    a = np.abs(x)
    t = 1 / (1 + 0.5 * a)
    y = 1 - t * np.exp(-a * a - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (
        0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))))
    return s * y


def _save(path, state, meta):
    arrs = {k: v.detach().cpu().numpy().astype(np.float16) for k, v in state.items()}
    arrs["__meta__"] = np.frombuffer(json.dumps(meta).encode(), np.uint8)
    np.savez_compressed(path, **arrs)


def export(names=("notes", "planner", "perform")):
    import torch
    ASSETS.mkdir(exist_ok=True)
    for nm in names:
        ck = torch.load(ROOT / f"runs/{nm}.pt", map_location="cpu", weights_only=True)
        meta = {k: v for k, v in ck.items() if k != "state"}
        state = {k: v for k, v in ck["state"].items() if k != "head.weight"}
        _save(ASSETS / f"{nm}.npz", state, meta)
        print(nm, round((ASSETS / f"{nm}.npz").stat().st_size / 1e6, 1), "MB")


def check():
    """Compare against PyTorch on real inputs."""
    import torch
    from .model import Transformer
    net, npn = Transformer.load(ROOT / "runs/notes.pt"), NPTransformer(ASSETS / "notes.npz")
    ids = np.random.default_rng(0).integers(4, 400, (2, 50))
    with torch.no_grad():
        ref = net(torch.tensor(ids)).numpy()
        cache = [[] for _ in net.blocks]
        net(torch.tensor(ids[:, :40]), cache)
        ref_step = net(torch.tensor(ids[:, 40:41]), cache, 40)[:, -1].numpy()
    got = npn(ids)
    cache = [[] for _ in range(npn.n)]
    npn(ids[:, :40], cache)
    step = npn(ids[:, 40:41], cache, 40)[:, -1]
    print("transformer max |diff|", float(np.abs(ref - got).max()), "with cache", float(np.abs(ref_step - step).max()),
          "logit scale", float(np.abs(ref).max()))
    from .perform import PerfNet
    ck = torch.load(ROOT / "runs/perform.pt", map_location="cpu", weights_only=True)
    pn = PerfNet(ck["n"])
    pn.load_state_dict({k: v.half().float() for k, v in ck["state"].items()})
    pn.eval()
    npp = NPPerfNet(ASSETS / "perform.npz")
    x = np.random.default_rng(1).normal(size=(300, pn.inp[0].in_features - 16)).astype(np.float32)
    with torch.no_grad():
        r = pn(torch.tensor(x)[None], pn.style(torch.tensor([3])))[0].numpy()
    print("performer max |diff|", float(np.abs(r - npp(x, npp.style(3))).max()), "output scale", float(np.abs(r).max()))


if __name__ == "__main__":
    export()
    check()
