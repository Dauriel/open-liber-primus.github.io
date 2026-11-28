"""olp: the command line. python3 -I -m olp <command> ...   (stdlib only; run from the repo root)

  fetch                         download and sha256-check the pinned corpus
  show REGION [RECIPE]          decrypt a region with a recipe (JSON or @file) and print text + evidence
  measure STAT REGION [PARAMS] [--null K high|low] [--out FILE]   compute a statistic (and a shuffle null)
  search FAMILY REGION [--range LO HI] [--out FILE]   run the members of a family (JSON or @file) and report the best
  search --task ID [--range LO HI] [--out FILE]        the same, with the family and region of a search task
  shard TASK [--first]          brute force: pick an uncovered shard of a search task (random unless --first) and
                                print the command that runs it
  check [--quick] [FILES...]    verify records (default: all of records/); exit 1 if any is rejected
                                (--quick: don't replay every member of each search)
  status                        what has been done, by section and page
  site [DIR]                    build the static site (default: site/)
REGION is JSON: '{"segment": 9}', '{"page": 30}', '{"pages": [30, 32]}', '{"span": [6409, 6600]}'."""
import datetime, json, math, os, random, sys
from . import corpus, records as R, score as S, bits as B, family as F, stats as ST, transforms as T, tasks as TK
from .runes import to_latin

def arg_json(s):
    if s.startswith("@"): return json.load(open(s[1:], encoding="utf-8"))
    return json.loads(s)

def opt(args, name, n=1):
    if name in args:
        i = args.index(name); v = args[i + 1:i + 1 + n]; del args[i:i + 1 + n]; return v
    return None

def stamp(rec):
    rec.update({"author": os.environ.get("OLP_AUTHOR", "<github-handle>"), "agent": os.environ.get("OLP_AGENT", ""),
                "model": os.environ.get("OLP_MODEL", ""), "date": datetime.date.today().isoformat()})
    return rec

def write(rec, out):
    rec = {"id": os.path.splitext(os.path.basename(out))[0], **rec}
    with open(out, "w", encoding="utf-8") as f: json.dump(rec, f, indent=1, ensure_ascii=False); f.write("\n")
    print(f"wrote {out}  proof {R.proof_id(rec)[:16]}  ->  {R.check(rec)['status']}")

def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"): print(__doc__); return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "fetch":
        c = corpus.load(); print(f"corpus OK: {len(c.runes)} runes, {len(c.seg_start)} segments, {len(c.page_start)} pages"); return 0
    if cmd == "show":
        c = corpus.load(); region = arg_json(args[0]); steps = arg_json(args[1]) if len(args) > 1 else []
        a, b = c.span(region); out = T.apply(steps, c.runes[a:b], list(range(a, b)))
        print(to_latin(out)); print(json.dumps(S.evidence(out, B.recipe_bits(steps, b - a))))
        print("output_sha256", R.output_hash(out)); return 0
    if cmd == "measure":
        null = opt(args, "--null", 2); out = opt(args, "--out")
        name, region = args[0], arg_json(args[1]); params = arg_json(args[2]) if len(args) > 2 else {}
        c = corpus.load(); a, b = c.span(region)
        v = ST.STATS[name](c.runes[a:b], list(range(a, b)), c, params)
        rec = {"kind": "measurement", "region": region, "statistic": name, "params": params, "value": v}
        if null:
            rec["null"] = {"shuffles": int(null[0]), "tail": null[1], "p_value": 0}
            rec["null"]["p_value"] = R.null_p(rec, ST.STATS[name], c.runes[a:b], list(range(a, b)), c)
        print(json.dumps(rec, ensure_ascii=False))
        if out: write(stamp(rec), out[0])
        return 0
    if cmd == "search":
        out = opt(args, "--out"); rng = opt(args, "--range", 2); task = opt(args, "--task")
        if task:
            t = next(t for t in TK.load() if t["id"] == task[0]); fam, region = t["family"], t["region"]
        else: fam, region = arg_json(args[0]), arg_json(args[1])
        c = corpus.load(); a, b = c.span(region); n = F.size(fam); best = (-math.inf, -1)
        lo, hi = (int(rng[0]), int(rng[1])) if rng else (0, n); m = hi - lo
        for i in range(lo, hi):
            s = S.score(T.apply(F.member(fam, i), c.runes[a:b], list(range(a, b))))
            if s > best[0]: best = (s, i)
            if m > 1000 and (i - lo) % (m // 20) == 0: print(f"  {i - lo}/{m}", file=sys.stderr)
        top = T.apply(F.member(fam, best[1]), c.runes[a:b], list(range(a, b)))
        ev = S.evidence(top, R.search_bits(fam, best[1], b - a))
        rec = {"kind": "search", "region": region, "family": fam, "size": n,
               "best": {"index": best[1], "score": round(best[0], 6)}, "outcome": "lead" if ev["significant"] else "dead_end"}
        if rng: rec["range"] = [lo, hi]
        if task: rec["task"] = task[0]
        print(json.dumps(ev)); print("best member:", json.dumps(F.member(fam, best[1])), "\n", to_latin(top)[:120])
        if out: write(stamp(rec), out[0])
        return 0
    if cmd == "shard":
        first = "--first" in args; args = [x for x in args if x != "--first"]
        t = next(t for t in TK.load() if t["id"] == args[0]); n = F.size(t["family"])
        pairs = [(r, R.check(r, replay=False)) for r in R.load_all()]
        cv = TK.coverage(t, pairs); grid = TK.shards(t, n)
        def covered(lo, hi): return any(a <= lo and hi <= b for a, b in cv["intervals"])
        todo = [(j, lo, hi) for j, (lo, hi) in enumerate(grid) if not covered(lo, hi)]
        print(f"{t['id']}: {n:,} members in {len(grid)} shards; {cv['covered']:,} covered ({100 * cv['covered'] / n:.2f}%), {len(todo)} shards open"
              + (f"; LEAD in {', '.join(cv['leads'])}" if cv["leads"] else ""))
        if not todo: return 0
        j, lo, hi = todo[0] if first else random.choice(todo)
        rid = f"{t['id']}-{j:05d}"
        print(f"shard {j}: members {lo}..{hi - 1}. First check nobody has it open:  gh pr list --search {rid}")
        print(f"  bin/olp search --task {t['id']} --range {lo} {hi} --out records/searches/{rid}.json")
        return 0
    if cmd == "check":
        quick = "--quick" in args; args = [x for x in args if x != "--quick"]
        recs = [dict(json.load(open(f, encoding="utf-8")), _file=f) for f in args] if args else R.load_all()
        bad = 0
        for r in recs:
            res = R.check(r, replay=not quick); stem = os.path.splitext(os.path.basename(r["_file"]))[0]
            if r.get("id") != stem: res = {"status": "rejected", "reason": f"id {r.get('id')!r} must equal the file name {stem!r}"}
            bad += res["status"] == "rejected"
            if quick and res["status"] != "rejected" and r.get("kind") == "search": res["status"] = "quick-ok"
            print(f"{res['status'].upper():13} {R.proof_id(r)[:16]}  {r['_file']}  {res.get('reason', '')}")
        print(f"{len(recs) - bad}/{len(recs)} records pass"); return 1 if bad else 0
    if cmd == "status":
        from .site import status_text; print(status_text()); return 0
    if cmd == "site":
        from .site import build; d = args[0] if args else "site"; build(d); print(f"site written to {d}/index.html"); return 0
    print(f"unknown command {cmd!r}\n{__doc__}"); return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
