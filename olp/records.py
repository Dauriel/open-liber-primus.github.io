"""Records are the contributions; `check` re-derives every claim in one from the pinned corpus.

Common fields: id (= file name without .json), kind, region, author (GitHub handle), agent, model, date,
optional task (a task id), optional notes (free text: shown, never verified).
kind "solution":    recipe (list of steps), output_sha256 (of the output runes, see output_hash).
                    VERIFIED when the output reproduces and is significant after paying the recipe's bits.
kind "search":      family, size, best {index, score}, outcome "dead_end" | "lead".
                    Replayed in full when size x region length <= FULL_BUDGET, otherwise a seeded sample
                    (SPOT-CHECKED). The best member must reproduce its score, no replayed member may beat it,
                    and outcome must match: "lead" iff the best is significant after paying log2(size) bits.
kind "measurement": statistic, params, value, optional null {"shuffles": K, "tail": "high"|"low", "p_value": p}
                    (p = share of seeded shuffles of the region at least as extreme, add-one smoothed).
The proof id of a record is the sha256 of its verifiable fields in canonical JSON; anyone can recompute it."""
import hashlib, json, math, os, random
from . import corpus, transforms, score as S, bits as B, family as F, stats as ST

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL_BUDGET = 20_000_000          # rune-steps a verifier replays in full
SPOT_BUDGET = 2_000_000           # rune-steps for a seeded spot check
KINDS = {"solution": ("recipe", "output_sha256"), "search": ("family", "size", "best", "outcome"),
         "measurement": ("statistic", "params", "value")}
COMMON = {"id", "kind", "region", "author", "agent", "model", "date", "task", "notes", "null"}

def canon(x): return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
def output_hash(runes): return hashlib.sha256(",".join(map(str, runes)).encode()).hexdigest()

def proof_id(rec):
    keep = {k: rec[k] for k in ("kind", "region") + KINDS.get(rec.get("kind"), ()) if k in rec}
    if rec.get("kind") == "measurement" and "null" in rec: keep["null"] = rec["null"]
    return hashlib.sha256(canon(keep).encode()).hexdigest()

def _region(rec):
    c = corpus.load(); a, b = c.span(rec["region"]); return c, a, b

def _run(steps, c, a, b): return transforms.apply(steps, c.runes[a:b], list(range(a, b)))

def _fail(reason, **kw): return {"status": "rejected", "reason": reason, **kw}

def check(rec):
    rec = {k: v for k, v in rec.items() if not k.startswith("_")}
    try:
        kind = rec.get("kind")
        if kind not in KINDS: return _fail(f"unknown kind {kind!r}")
        missing = [k for k in ("id", "region", "author") + KINDS[kind] if k not in rec]
        if missing: return _fail(f"missing fields {missing}")
        extra = set(rec) - COMMON - set(KINDS[kind])
        if extra: return _fail(f"unknown fields {sorted(extra)}")
        c, a, b = _region(rec); n = b - a
        if kind == "solution":
            out = _run(rec["recipe"], c, a, b)
            if output_hash(out) != rec["output_sha256"]: return _fail("output does not reproduce (sha256 differs)")
            ev = S.evidence(out, B.recipe_bits(rec["recipe"], n))
            if not ev["significant"]: return _fail("output reproduces but is not significant after paying for the recipe", evidence=ev)
            return {"status": "verified", "evidence": ev}
        if kind == "search":
            fam = rec["family"]; size = F.size(fam)
            if size != rec["size"]: return _fail(f"size is {size}, record says {rec['size']}")
            bi, bs = int(rec["best"]["index"]), float(rec["best"]["score"])
            got = S.score(_run(F.member(fam, bi), c, a, b))
            if abs(got - bs) > 1e-6: return _fail(f"best member {bi} scores {got:.6f}, record says {bs}")
            full = size * n <= FULL_BUDGET
            if full: idx = range(size)
            else:
                k = max(50, SPOT_BUDGET // max(n, 1)); rng = random.Random(proof_id(rec))
                idx = sorted(set(rng.randrange(size) for _ in range(k)))
            for i in idx:
                s = S.score(_run(F.member(fam, i), c, a, b))
                if s > bs + 1e-6: return _fail(f"member {i} scores {s:.6f}, above the claimed best {bs}")
            ev = S.evidence(_run(F.member(fam, bi), c, a, b), search_bits(fam, bi, n))
            want = "lead" if ev["significant"] else "dead_end"
            if rec["outcome"] != want: return _fail(f"outcome should be {want!r}", evidence=ev)
            return {"status": "verified" if full else "spot-checked", "replayed": len(idx), "size": size, "evidence": ev}
        if kind == "measurement":
            name = rec["statistic"]
            if name not in ST.STATS: return _fail(f"unknown statistic {name!r}")
            f = ST.STATS[name]; pos = list(range(a, b)); r = c.runes[a:b]
            v = f(r, pos, c, rec["params"])
            if not _same(v, rec["value"]): return _fail(f"value is {v}, record says {rec['value']}")
            out = {"status": "verified", "value": v}
            if "null" in rec:
                nl = rec["null"]; K = int(nl["shuffles"])
                if not isinstance(v, (int, float)): return _fail("a null needs a numeric statistic")
                if not 1 <= K <= 10000: return _fail("shuffles must be 1..10000")
                p = null_p(rec, f, r, pos, c)
                if abs(p - float(nl["p_value"])) > 1e-9: return _fail(f"null p_value is {p}, record says {nl['p_value']}")
                out["p_value"] = p
            return out
    except (ValueError, KeyError, TypeError, IndexError) as e:
        return _fail(f"malformed: {e}")

def search_bits(fam, i, n):
    """A search pays for choosing among its members AND for its best member's own recipe, so a family holding one
    long fixed key is charged like that key."""
    return math.log2(F.size(fam)) + B.recipe_bits(F.member(fam, i), n)

def null_p(rec, f, r, pos, c):
    """Share of seeded shuffles of the region whose statistic is at least as extreme (add-one smoothed).
    The seed is the proof id with p_value blanked, so the claimed p cannot steer its own check."""
    nl = rec["null"]; K = int(nl["shuffles"]); v = f(r, pos, c, rec["params"])
    seed = proof_id({**rec, "null": {**nl, "p_value": None}}); rng = random.Random(seed); hits = 0
    for _ in range(K):
        s = r[:]; rng.shuffle(s); w = f(s, pos, c, rec["params"])
        hits += (w >= v) if nl["tail"] == "high" else (w <= v)
    return (hits + 1) / (K + 1)

def _same(x, y):
    if isinstance(x, float) or isinstance(y, float): return abs(float(x) - float(y)) <= 1e-6
    return x == y

def load_all(kind_dirs=("solutions", "searches", "measurements")):
    out = []
    for d in kind_dirs:
        p = os.path.join(ROOT, "records", d)
        if not os.path.isdir(p): continue
        for f in sorted(os.listdir(p)):
            if f.endswith(".json"):
                rec = json.load(open(os.path.join(p, f), encoding="utf-8")); rec["_file"] = f"records/{d}/{f}"; out.append(rec)
    return out
