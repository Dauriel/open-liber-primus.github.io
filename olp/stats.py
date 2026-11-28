"""The statistics library: named, deterministic measurements on a region. Adding one is a reviewed code change.
Each takes (runes, positions, corpus, params) and returns a number (or a list/dict of numbers)."""
import json, math, os
from .runes import N, PRIMES

_ENG = None
def english_unigram():
    """Rune frequencies of the English reference texts (from olp/data/english3.json), smoothed so none is zero."""
    global _ENG
    if _ENG is None:
        d = json.load(open(os.path.join(os.path.dirname(__file__), "data", "english3.json")))
        f = [0.5] * N
        for k, cnt in d["counts"].items(): f[int(k.split(",")[2])] += cnt
        t = sum(f); _ENG = [x / t for x in f]
    return _ENG

def ioc(r, pos, c, p):
    """Index of coincidence, normalised so uniform random text gives about 1.0 (English runes: about 1.7-1.8)."""
    n = len(r); f = [0] * N
    for x in r: f[x] += 1
    return round(N * sum(k * (k - 1) for k in f) / (n * (n - 1)), 6) if n > 1 else 0.0

def doublets(r, pos, c, p):
    """How many adjacent pairs are the same rune (expected about (n-1)/29 for random text)."""
    return sum(1 for i in range(1, len(r)) if r[i] == r[i - 1])

def lag_coincidences(r, pos, c, p):
    """For each lag k in params["lags"], how many i have r[i] == r[i+k] (a Vigenere key length shows as a peak)."""
    return {str(k): sum(1 for i in range(len(r) - k) if r[i] == r[i + k]) for k in p["lags"]}

def frequencies(r, pos, c, p):
    """Count of each rune, by index 0..28."""
    f = [0] * N
    for x in r: f[x] += 1
    return f

def word_lengths(r, pos, c, p):
    """Histogram of word lengths (by the transcription's word marks) in the region: {length: count}."""
    a = pos[0]; h = {}
    for L in c.words(a, pos[-1] + 1): h[str(L)] = h.get(str(L), 0) + 1
    return dict(sorted(h.items(), key=lambda kv: int(kv[0])))

def prime_sum(r, pos, c, p):
    """Sum of the Gematria prime values of the region (the solved pages use such sums, e.g. for page numbers)."""
    return sum(PRIMES[x] for x in r)

def unigram_distance(r, pos, c, p):
    """How far the region's rune frequencies are from a reference, in bits (KL divergence): params {"to": "uniform"}
    (0 for perfectly flat; English text is about 0.45) or {"to": "english"} (0 for English-like frequencies). Test a
    claim about it with a null of random runes: --null K high --null-model uniform."""
    n = len(r); f = [0] * N
    for x in r: f[x] += 1
    ref = [1 / N] * N if p.get("to", "uniform") == "uniform" else english_unigram()
    if p.get("to", "uniform") not in ("uniform", "english"): raise ValueError("unigram_distance: to must be uniform or english")
    return round(sum(k / n * math.log2((k / n) / q) for k, q in zip(f, ref) if k), 6) if n else 0.0

STATS = {f.__name__: f for f in (ioc, doublets, lag_coincidences, frequencies, word_lengths, prime_sum, unigram_distance)}
