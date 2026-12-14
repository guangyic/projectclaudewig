"""Run the original 2017 Project Ludwig weights, for an honest before/after comparison.

Needs a checkout of github.com/guangyic/projectludwig beside this repo, plus h5py.
Follows the 2017 recipe: one random corpus chord per 4-beat bar, 24 bars, temperature 0.5.
  python scripts/ludwig2017.py output/ludwig2017
"""
import pickle
import random
import sys
import warnings
from pathlib import Path
import h5py
import numpy as np
from music21 import chord, converter, note, stream

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT.parent / "projectludwig"
sys.path[:0] = [str(ROOT), str(OLD)]
import check                                      # noqa: E402  (from projectludwig)
import musicology                                 # noqa: E402
from claudewig.corpus import Bar, Chord, Note, Score, TPQ   # noqa: E402
from claudewig.export import write_midi           # noqa: E402


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"refused {module}.{name}")


def load(name):
    with open(OLD / "sample_models_and_pickles" / name, "rb") as f:
        return SafeUnpickler(f, encoding="latin1").load()


def hard_sigmoid(x):
    return np.clip(0.2 * x + 0.5, 0, 1)


class Ludwig:
    def __init__(self):
        f = h5py.File(OLD / "sample_models_and_pickles/model_bigtome_700.h5", "r")["model_weights"]
        g = lambda l, n: f[f"{l}/{l}/{n}:0"][()]
        self.lstm = [(g(f"lstm_{i}", "kernel"), g(f"lstm_{i}", "recurrent_kernel"), g(f"lstm_{i}", "bias")) for i in (1, 2, 3)]
        self.dense = g("dense_1", "kernel"), g("dense_1", "bias")
        self.words = load("indices_val.p")
        self.ix = {w: i for i, w in self.words.items()}

    def predict(self, sentence):
        x = None
        for k, (W, U, b) in enumerate(self.lstm):
            a = (W[[self.ix[w] for w in sentence]] if k == 0 else x @ W) + b
            h, c, out = np.zeros(128), np.zeros(128), []
            for t in range(len(a)):
                i, fo, cc, o = np.split(a[t] + h @ U, 4)
                c = hard_sigmoid(fo) * c + hard_sigmoid(i) * np.tanh(cc)
                h = hard_sigmoid(o) * np.tanh(c)
                out.append(h)
            x = np.array(out)
        z = x[-1] @ self.dense[0] + self.dense[1]
        z = (z - z.max()) / 0.5                    # temperature 0.5, as in 2017
        p = np.exp(z)
        return self.words[int(np.random.choice(len(p), p=p / p.sum()))]

    def bar(self, corpus):
        a = np.random.randint(0, len(corpus) - 100)
        sent, rules, length = corpus[a:a + 100], [], 0.0
        while length <= 4.1:
            w = self.predict(sent)
            for _ in range(100):
                if rules or (w[0] != "R" and len(w.split(",")) == 2):
                    break
                w = self.predict(sent)
            else:
                w = random.choice([c for c in self.ix if c[0] != "R" and len(c.split(",")) == 2 and float(c.split(",")[1]) > 0])
            sent = sent[1:] + [w]
            rules.append(w)
            length += float(w.split(",")[1])
            if len(rules) > 300:
                break
        return " ".join(rules)


def main(out, seed=0):
    random.seed(seed)
    np.random.seed(seed)
    net = Ludwig()
    corpus = [w for w in load("corpus.p") if w in net.ix]
    print(len(corpus), "seed tokens known to the network")
    chords = [c for f in sorted((OLD / "midi").glob("*.mid")) for c in converter.parse(f).flatten().getElementsByClass(chord.Chord)]
    notes = []
    for b, c in enumerate(random.sample(chords, 24)):
        v = stream.Voice()
        v.insert(0, c)
        rules = check.prune_rules(net.bar(corpus).replace(" A", " C").replace(" X", " C").replace("A,", "C,").replace("X,", "C,"))
        mel = check.clean_up_notes(check.prune_notes(musicology.unparse_rules(rules, v)))
        for m in mel:
            if isinstance(m, note.Note) and m.quarterLength > 0:
                notes.append(Note(round((4 * b + float(m.offset)) * TPQ), max(1, round(float(m.quarterLength) * TPQ)), m.pitch.midi, 0))
        for p in c.pitches:
            notes.append(Note(4 * b * TPQ, max(6, round(float(c.quarterLength) * TPQ)), p.midi, 1))
    s = Score("Ludwig 2017", "ludwig2017", (0, 1), [Bar(i * 96, 96, 4, 4) for i in range(25)], sorted(notes, key=lambda n: (n.on, n.pitch)), [], [])
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sec = 60 / 100 / TPQ
    write_midi([(n.on * sec, (n.on + n.dur) * sec, n.pitch, 80) for n in s.notes], [], out.with_suffix(".mid"))
    out.with_suffix(".pkl").write_bytes(pickle.dumps(s))
    print(len(s.notes), "notes", out)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
