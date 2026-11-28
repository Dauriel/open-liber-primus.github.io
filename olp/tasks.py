"""Tasks: formal goals anyone (or any agent) can be pointed at. A task is data in tasks/<id>.json:
  id, title, kind ("solve" | "search" | "measure"), region, statement (plain words), depends_on [task ids],
  proposed_by, and for search a fixed family, for measure a statistic + params (+ optional null {shuffles, tail}).
A task is DONE when a record passes `olp check` and matches it:
  solve   -> a VERIFIED solution on the same region
  search  -> a VERIFIED or SPOT-CHECKED search on the same region with the same family (canonical JSON)
  measure -> a VERIFIED measurement on the same region, statistic and params (and the same null settings)
New tasks come from discussion (Discord, issues) and enter by pull request, reviewed by a person."""
import json, os
from .records import ROOT, canon

def load():
    d = os.path.join(ROOT, "tasks"); out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"): out.append(json.load(open(os.path.join(d, f), encoding="utf-8")))
    return out

def satisfies(task, rec, status):
    if canon(task["region"]) != canon(rec.get("region")): return False
    if task["kind"] == "solve": return rec.get("kind") == "solution" and status == "verified"
    if task["kind"] == "search":
        return rec.get("kind") == "search" and status in ("verified", "spot-checked") and canon(task["family"]) == canon(rec.get("family"))
    if task["kind"] == "measure":
        if rec.get("kind") != "measurement" or status != "verified": return False
        if task["statistic"] != rec.get("statistic") or canon(task["params"]) != canon(rec.get("params")): return False
        if "null" in task:
            n = rec.get("null") or {}
            return n.get("shuffles") == task["null"]["shuffles"] and n.get("tail") == task["null"]["tail"]
        return True
    return False

def order(tasks):
    """Topological order (dependencies first; ties by id). Raises on unknown ids or cycles."""
    ids = {t["id"]: t for t in tasks}; done, out, mark = set(), [], set()
    def visit(i, stack=()):
        if i in done: return
        if i in stack: raise ValueError(f"task cycle through {i}")
        if i not in ids: raise ValueError(f"unknown task {i}")
        for d in sorted(ids[i].get("depends_on", [])): visit(d, stack + (i,))
        done.add(i); out.append(ids[i])
    for i in sorted(ids): visit(i)
    return out
