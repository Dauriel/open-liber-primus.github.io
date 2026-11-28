"""The second, independent test: dictionary words at the transcription's word marks.

Encryption in the Liber Primus keeps the word marks, so the solver cannot choose where words begin and end. A real
decryption must put English words into those fixed slots; text that only *looks* English to the trigram model
(e.g. "THETHETHE...") fails here. The vocabulary is every word seen at least twice in the pinned English texts
(olp/data/english_words.json, built by tools/build_english.py).

Null: uniform random runes. A slot of length L is a dictionary word by chance with p_L = |words of length L| / 29^L,
independently, so the number of hits is Poisson-binomial and its tail is computed exactly (no sampling).
evidence()  log10 P(hits >= observed) + bits * log10 2, significant at the same threshold as the trigram test."""
import json, math, os
from .runes import N
from .score import THRESHOLD

_V = None
def vocab():
    global _V
    if _V is None:
        d = json.load(open(os.path.join(os.path.dirname(__file__), "data", "english_words.json")))
        _V = {tuple(map(int, w.split(","))) for w in d["words"]}
    return _V

def slots(out, a, b, c, reversed_=False):
    """The output cut at the word marks of [a, b). If the recipe reverses the region an odd number of times the
    marks are mirrored, because output rune i then comes from cipher position b - 1 - i."""
    cuts = sorted(p - a for p in c.word_start if a < p < b)
    if reversed_: cuts = sorted((b - a) - x for x in cuts)
    e = [0] + cuts + [b - a]
    return [tuple(out[e[i]:e[i + 1]]) for i in range(len(e) - 1)]

def _log10_tail(ps, k):
    """log10 P(X >= k) for X a sum of independent Bernoulli(ps), exact, in log space."""
    if k <= 0: return 0.0
    NEG = -math.inf
    f = [0.0] + [NEG] * len(ps)                      # f[j] = ln P(j hits so far)
    for i, p in enumerate(ps):
        lp, lq = (math.log(p) if p > 0 else NEG), (math.log1p(-p) if p < 1 else NEG)
        for j in range(i + 1, 0, -1):
            x, y = f[j] + lq, f[j - 1] + lp
            m = max(x, y); f[j] = NEG if m == NEG else m + math.log(math.exp(x - m) + math.exp(y - m))
        f[0] = f[0] + lq
    tail = [v for v in f[k:] if v > NEG]
    if not tail: return -300.0
    m = max(tail); return (m + math.log(sum(math.exp(v - m) for v in tail))) / math.log(10)

def evidence(out, a, b, c, bits, reversed_=False):
    V = vocab(); by_len = {}
    for w in V: by_len[len(w)] = by_len.get(len(w), 0) + 1
    ws = slots(out, a, b, c, reversed_)
    ps = [min(1.0, by_len.get(len(w), 0) / N ** len(w)) for w in ws]
    hits = sum(w in V for w in ws)
    lp = _log10_tail(ps, hits) + bits * math.log10(2)
    return {"words": len(ws), "hits": hits, "expected_by_chance": round(sum(ps), 2), "bits": round(bits, 2),
            "log10_p_adjusted": round(max(lp, -300.0), 2), "significant": lp <= THRESHOLD}

def reverses(steps): return sum(1 for s in steps if s.get("op") == "reverse") % 2 == 1
