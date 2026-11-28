"""How English-like a rune sequence is, and whether that could be chance.

score(r)     mean log2 P(rune | two previous runes) under the trigram model (olp/data/english3.json).
null(n)      mean and sd of score for uniformly random runes of length n (seeded, so everyone gets the same).
evidence     log10 of the chance that a random sequence scores this high, *after* paying for every bit used to
             choose the recipe: log10 p_adjusted = log10 p(z) + bits * log10 2.
             A recipe chosen from 2^bits possibilities could have been tuned to the text; this charges for it.
A result is SIGNIFICANT when log10 p_adjusted <= THRESHOLD (-6: one in a million after the charge)."""
import json, math, os, random
from .runes import N

THRESHOLD = -6.0
_M = None

def model():
    global _M
    if _M is None:
        d = json.load(open(os.path.join(os.path.dirname(__file__), "data", "english3.json")))
        tri, bi = {}, {}
        for k, c in d["counts"].items():
            a, b, x = map(int, k.split(",")); tri[(a, b, x)] = c; bi[(a, b)] = bi.get((a, b), 0) + c
        alpha = 0.5
        lp = [[[math.log2((tri.get((a, b, x), 0) + alpha) / (bi.get((a, b), 0) + alpha * N)) for x in range(N)]
               for b in range(N)] for a in range(N)]
        _M = lp
    return _M

def score(r):
    if len(r) < 3: return float("-inf")
    lp = model()
    return sum(lp[r[i - 2]][r[i - 1]][r[i]] for i in range(2, len(r))) / (len(r) - 2)

_NULL = {}
def null(n, samples=300):
    if n not in _NULL:
        rng = random.Random(f"olp-null-{n}")
        xs = [score([rng.randrange(N) for _ in range(n)]) for _ in range(samples)]
        mu = sum(xs) / len(xs); sd = (sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5
        _NULL[n] = (mu, sd)
    return _NULL[n]

def log10_tail(z):
    """log10 P(Z >= z) for a standard normal, stable for large z."""
    if z < 5: return math.log10(max(0.5 * math.erfc(z / math.sqrt(2)), 1e-300))
    return -(z * z / 2 + math.log(z * math.sqrt(2 * math.pi))) / math.log(10)

def evidence(r, bits):
    s = score(r); mu, sd = null(len(r)); z = (s - mu) / sd
    lp = log10_tail(z) + bits * math.log10(2)
    return {"score": round(s, 6), "z": round(z, 3), "bits": round(bits, 2), "log10_p_adjusted": round(lp, 2),
            "significant": lp <= THRESHOLD}
