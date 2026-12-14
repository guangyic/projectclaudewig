"""Is it new music, or a quotation? Longest melodic and full-texture matches against the training set.

Matching is transposition-invariant: an event is (interval from previous event, time since it).
"""
from __future__ import annotations
from collections import defaultdict
import numpy as np
from .corpus import Score, load_all


def melody(s: Score):
    top = {}
    for n in s.notes:
        if n.hand == 0:
            top[n.on] = max(top.get(n.on, 0), n.pitch)
    o = sorted(top)
    return [(top[b] - top[a], b - a) for a, b in zip(o, o[1:])], o


def texture(s: Score):
    by = defaultdict(list)
    for n in s.notes:
        by[n.on].append(n.pitch)
    o = sorted(by)
    return [(min(by[b]) - min(by[a]), b - a, tuple(p - min(by[b]) for p in sorted(by[b]))) for a, b in zip(o, o[1:])], o


class Index:
    def __init__(self, scores, feature, n=6):
        self.n, self.f = n, feature
        self.seqs = [(f"{s.corpus}/{s.name}", feature(s)[0]) for s in scores]
        self.ix = defaultdict(list)
        for i, (_, q) in enumerate(self.seqs):
            for j in range(len(q) - n + 1):
                self.ix[tuple(q[j:j + n])].append((i, j))

    def longest(self, s: Score):
        """(events matched, source, share of the piece inside any match of 12+ events)"""
        q, _ = self.f(s)
        best, src, cover = 0, "", np.zeros(len(q), bool)
        for a in range(len(q) - self.n + 1):
            for i, j in self.ix.get(tuple(q[a:a + self.n]), ())[:400]:
                t, k = self.seqs[i][1], self.n
                while a + k < len(q) and j + k < len(t) and q[a + k] == t[j + k]:
                    k += 1
                if k >= 12:
                    cover[a:a + k] = True
                if k > best and len(set(q[a:a + k])) > 3:         # ignore trills and Alberti loops
                    best, src = k, self.seqs[i][0]
        return dict(longest=best + 1, source=src, copied_share=round(float(cover.mean()), 3) if len(q) else 0.0)


def build():
    from .train_notes import is_held_out
    S = load_all()
    tr = [s for s in S if not is_held_out(s)]
    return Index(tr, melody), Index(tr, texture), [s for s in S if is_held_out(s)]


if __name__ == "__main__":
    m, t, held = build()
    for s in held:
        print(s.name, "melody", m.longest(s), "texture", t.longest(s))
