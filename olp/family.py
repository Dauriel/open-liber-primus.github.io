"""A *family* is a recipe template with variables, so a whole search is data that anyone can replay.

{"steps": [{"op": "atbash"}, {"op": "shift", "k": {"var": "k"}}],
 "vars":  {"k": {"range": [0, 28]}}}
Domains:  {"range": [lo, hi]} (inclusive integers)   {"values": [v1, v2, ...]} (any JSON values)
          {"tuples": {"length": L}} (every key of L runes, 29^L of them, in lexicographic order)
Members are numbered 0..size-1 by a mixed-radix count over the variables in sorted name order (last name
fastest), so member i can be rebuilt directly: a verifier can replay all of them or a seeded sample."""
import itertools
from .runes import N

def _dom_size(d):
    if "range" in d: lo, hi = d["range"]; return max(0, hi - lo + 1)
    if "values" in d: return len(d["values"])
    if "tuples" in d: return N ** int(d["tuples"]["length"])
    raise ValueError(f"unknown domain {d}")

def _dom_get(d, i):
    if "range" in d: return d["range"][0] + i
    if "values" in d: return d["values"][i]
    if "tuples" in d:
        L = int(d["tuples"]["length"]); out = []
        for _ in range(L): out.append(i % N); i //= N
        return out[::-1]
    raise ValueError(f"unknown domain {d}")

def size(fam):
    s = 1
    for v in sorted(fam["vars"]): s *= _dom_size(fam["vars"][v])
    return s

def assignment(fam, i):
    names = sorted(fam["vars"]); vals = {}
    if not 0 <= i < size(fam): raise ValueError("member index out of range")
    for v in reversed(names):
        n = _dom_size(fam["vars"][v]); vals[v] = _dom_get(fam["vars"][v], i % n); i //= n
    return vals

def _fill(x, vals):
    if isinstance(x, dict):
        if set(x) == {"var"}: return vals[x["var"]]
        return {k: _fill(v, vals) for k, v in x.items()}
    if isinstance(x, list): return [_fill(v, vals) for v in x]
    return x

def member(fam, i):
    """The concrete recipe (list of steps) of member i."""
    unknown = set(_vars_used(fam["steps"])) - set(fam["vars"])
    if unknown: raise ValueError(f"undeclared variables {sorted(unknown)}")
    return _fill(fam["steps"], assignment(fam, i))

def _vars_used(x):
    if isinstance(x, dict):
        if set(x) == {"var"}: yield x["var"]; return
        for v in x.values(): yield from _vars_used(v)
    elif isinstance(x, list):
        for v in x: yield from _vars_used(v)
