"""The public face: `olp status` (text) and `olp site` (one static HTML page, inline SVG, no JavaScript library),
both built from the same state: every record re-checked, every task matched.

Pictures (colours from a validated palette; state is never colour alone: icons and labels go with it):
  Book map        - one cell per page of the transcription; solved pages green with a check mark, pages with a
                    lead amber with "!", other pages shaded by how much verified work touches them (light = none).
  Dependency matrix - tasks in dependency order; a mark above the diagonal at (row i, column j) means task j uses
                    task i; the diagonal shows each task's state. Everything sits above the diagonal by construction.
  Section table   - what is solved and by which recipe, which families were searched, what was measured."""
import html, json, math, os
from . import corpus, records as R, tasks as TK
from .runes import to_latin

STATUS = {"good": "#0aac23", "warning": "#fbb315"}
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]   # blue ramp, 100..700


def state():
    c = corpus.load()
    recs = R.load_all()
    for r in recs:
        res = R.check(r)
        stem = os.path.splitext(os.path.basename(r["_file"]))[0]
        if r.get("id") != stem: res = {"status": "rejected", "reason": "id differs from file name"}
        r["_res"] = res
        a, b = c.span(r["region"]); r["_span"] = (a, b)
    ok = [r for r in recs if r["_res"]["status"] != "rejected"]
    tasks = TK.order(TK.load())
    for t in tasks:
        t["_done_by"] = [r["id"] for r in ok if TK.satisfies(t, r, r["_res"]["status"])]
    segs = []
    for k in range(len(c.seg_start)):
        a, b = c.span({"segment": k})
        pages = [i for i, p in enumerate(c.page_start) if a <= p < b]
        touch = [r for r in ok if r["_span"][0] < b and a < r["_span"][1]]
        sol = [r for r in touch if r["kind"] == "solution" and r["_span"] == (a, b)]
        lead = [r for r in touch if r["kind"] == "search" and r["outcome"] == "lead"]
        segs.append({"k": k, "span": (a, b), "pages": pages, "solved": sol, "lead": lead, "records": touch})
    pages = []
    for i in range(len(c.page_start)):
        a, b = c.span({"page": i})
        seg = next(s for s in segs if s["span"][0] <= a < s["span"][1])
        touch = [r for r in ok if r["_span"][0] < b and a < r["_span"][1]]
        work = sum(r["size"] if r["kind"] == "search" else 1 for r in touch)   # keys tried + measurements
        pages.append({"i": i, "span": (a, b), "seg": seg["k"], "solved": bool(seg["solved"]),
                      "lead": bool(seg["lead"]), "n": work, "records": touch})
    return {"corpus": c, "records": recs, "ok": ok, "tasks": tasks, "segs": segs, "pages": pages}


def fam_summary(fam):
    def step(s):
        if isinstance(s, dict) and set(s) == {"var"}:
            d = fam["vars"][s["var"]]
            return "|".join(v["op"] for v in d["values"]) if "values" in d else s["var"]
        ps = []
        for k, v in s.items():
            if k == "op": continue
            if isinstance(v, dict) and set(v) == {"var"}:
                d = fam["vars"][v["var"]]
                if "range" in d: ps.append(f"{k}∈{d['range'][0]}..{d['range'][1]}")
                elif "tuples" in d: ps.append(f"{k}∈29^{d['tuples']['length']}")
                else: ps.append(f"{k}∈{{{','.join(map(str, d['values']))}}}")
            else: ps.append(f"{k}={v}")
        return s["op"] + (f"({', '.join(ps)})" if ps else "")
    return " → ".join(step(s) for s in fam["steps"])


def recipe_summary(steps):
    out = []
    for s in steps:
        p = [f"{k}={json.dumps(v) if k != 'key' else to_latin(v).upper()}" for k, v in s.items() if k not in ("op", "literal")]
        if s.get("literal"): p.append(f"literal F at {len(s['literal'].get('positions', []))} positions")
        out.append(s["op"] + (f"({', '.join(p)})" if p else ""))
    return " → ".join(out) or "none (plain runes)"


def status_text():
    st = state(); c = st["corpus"]; L = []
    n_sol = sum(1 for s in st["segs"] if s["solved"]); runes_sol = sum(s["span"][1] - s["span"][0] for s in st["segs"] if s["solved"])
    L.append(f"Liber Primus: {len(c.runes)} runes, {len(st['segs'])} segments, {len(st['pages'])} pages")
    L.append(f"solved: {n_sol}/{len(st['segs'])} segments, {runes_sol} runes ({100 * runes_sol / len(c.runes):.1f}%)")
    L.append(f"records: {len(st['ok'])} pass of {len(st['records'])};  tasks done: {sum(1 for t in st['tasks'] if t['_done_by'])}/{len(st['tasks'])}\n")
    for s in st["segs"]:
        a, b = s["span"]; pg = f"pages {s['pages'][0]}-{s['pages'][-1]}" if s["pages"] else ""
        tag = "SOLVED" if s["solved"] else ("LEAD" if s["lead"] else "open")
        L.append(f"segment {s['k']:2}  {pg:13} {b - a:5} runes  {tag:6}")
        for r in s["solved"]: L.append(f"    solution  {r['id']}: {recipe_summary(r['recipe'])}")
        for r in s["records"]:
            if r["kind"] == "search":
                ev = r["_res"].get("evidence", {})
                L.append(f"    search    {fam_summary(r['family'])}  ({r['size']} members, {r['_res']['status']}, {r['outcome']}, best z={ev.get('z')})")
            elif r["kind"] == "measurement":
                p = r["_res"].get("p_value"); v = r["value"]
                L.append(f"    measure   {r['statistic']} = {json.dumps(v)[:60]}" + (f"  (shuffle p={p:.4f})" if p else "") + ("" if r["_span"] == (a, b) else f"  [region {json.dumps(r['region'])}]"))
    L.append("\nopen tasks:")
    for t in st["tasks"]:
        if not t["_done_by"]: L.append(f"  {t['id']:30} {t['title']}")
    return "\n".join(L)


def esc(x): return html.escape(str(x), quote=True)


def book_map(st, cols=12, cell=46, gap=4):
    pages = st["pages"]; rows = math.ceil(len(pages) / cols)
    W, H = cols * (cell + gap) + 40, rows * (cell + gap) + 30
    mx = max([math.log10(p["n"] + 1) for p in pages if not p["solved"]] + [1])
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Book map: one cell per page">']
    for p in pages:
        x = 30 + (p["i"] % cols) * (cell + gap); y = 10 + (p["i"] // cols) * (cell + gap)
        if p["solved"]: fill, icon = STATUS["good"], "✓"
        elif p["lead"]: fill, icon = STATUS["warning"], "!"
        else:
            fill = "var(--empty)" if p["n"] == 0 else SEQ[min(len(SEQ) - 1, round((len(SEQ) - 1) * math.log10(p["n"] + 1) / mx))]; icon = ""
        kinds = {}
        for r in p["records"]: kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        tip = f"page {p['i']} · segment {p['seg']} · {'SOLVED' if p['solved'] else 'LEAD' if p['lead'] else 'open'} · " + \
              (", ".join(f"{v} {k}" for k, v in sorted(kinds.items())) or "nothing tried yet") + (f" · {p['n']:,} keys tried + measurements" if p["n"] else "")
        out.append(f'<a href="#seg{p["seg"]}"><g class="cell"><title>{esc(tip)}</title>'
                   f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{fill}"/>'
                   f'<text x="{x + 5}" y="{y + 14}" class="pn">{p["i"]}</text>'
                   f'<text x="{x + cell / 2}" y="{y + cell / 2 + 8}" class="ic" text-anchor="middle">{icon}</text></g></a>')
    out.append("</svg>")
    return "".join(out)


def dep_matrix(st, cell=14):
    ts = st["tasks"]; n = len(ts); idx = {t["id"]: i for i, t in enumerate(ts)}; lab = 210
    W, H = lab + n * cell + 10, lab + n * cell + 10
    out = [f'<svg class=matrix viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Task dependency matrix">']
    for i, t in enumerate(ts):
        y = lab + i * cell
        out.append(f'<text x="{lab - 6}" y="{y + cell - 3}" text-anchor="end" class="ml">{esc(t["id"])}</text>')
        out.append(f'<text transform="translate({lab + i * cell + cell - 3},{lab - 6}) rotate(-90)" class="ml">{esc(t["id"])}</text>')
        for j in range(n):
            x = lab + j * cell
            if j == i:
                done = bool(t["_done_by"]); fill = STATUS["good"] if done else "var(--open)"
                tip = f"{t['id']}: {t['title']} · {'DONE by ' + ', '.join(t['_done_by']) if done else 'open'}"
                out.append(f'<g><title>{esc(tip)}</title><rect x="{x + 1}" y="{y + 1}" width="{cell - 2}" height="{cell - 2}" rx="2" fill="{fill}"/>'
                           + (f'<text x="{x + cell / 2}" y="{y + cell - 3}" text-anchor="middle" class="mi">✓</text>' if done else "") + "</g>")
            elif j > i and t["id"] in ts[j].get("depends_on", []):
                out.append(f'<g><title>{esc(ts[j]["id"] + " uses " + t["id"])}</title><rect x="{x + 3}" y="{y + 3}" width="{cell - 6}" height="{cell - 6}" rx="2" fill="{SEQ[4]}"/></g>')
            elif j > i:
                out.append(f'<rect x="{x + cell / 2 - 1}" y="{y + cell / 2 - 1}" width="2" height="2" fill="var(--grid)"/>')
    out.append("</svg>")
    return "".join(out)


CSS = """
:root{--surface:#ffffff;--text:#191919;--muted:#666666;--empty:#efefef;--open:#d0d0d0;--grid:#c8c8c8;--line:#e3e3e3}
@media (prefers-color-scheme: dark){:root{--surface:#191919;--text:#efefef;--muted:#9c9c9c;--empty:#2a2a2a;--open:#4a4a4a;--grid:#444;--line:#333}}
body{background:var(--surface);color:var(--text);font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.6rem;margin-bottom:.2rem} h2{font-size:1.15rem;margin-top:2.2rem} .muted{color:var(--muted)}
.tiles{display:flex;gap:1rem;flex-wrap:wrap;margin:1.2rem 0}.tile{border:1px solid var(--line);border-radius:8px;padding:.7rem 1rem;min-width:150px}
.tile b{display:block;font-size:1.6rem}.legend{display:flex;gap:1.2rem;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:4px}
svg text{fill:var(--text)} .pn{font-size:10px;fill:var(--muted)} .ic{font-size:20px;font-weight:700;fill:#191919}
.ml{font-size:9px;fill:var(--muted)} .mi{font-size:9px;fill:#191919} .cell:hover rect{stroke:var(--text);stroke-width:2}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{border-bottom:1px solid var(--line);padding:.35rem .4rem;text-align:left;vertical-align:top}
code{font-size:12px} .pt{word-break:break-all} .matrix{max-width:820px} .ok{color:#0aac23} .tag{font-size:11px;border:1px solid var(--line);border-radius:4px;padding:0 4px}
"""


def build(d):
    st = state(); c = st["corpus"]; os.makedirs(d, exist_ok=True)
    n_sol = sum(1 for s in st["segs"] if s["solved"]); runes_sol = sum(s["span"][1] - s["span"][0] for s in st["segs"] if s["solved"])
    fams = {R.canon(r["family"]) for r in st["ok"] if r["kind"] == "search"}
    tried = sum(r["size"] for r in st["ok"] if r["kind"] == "search")
    H = [f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>open-liber-primus</title><style>{CSS}</style><body>",
         "<h1>open-liber-primus</h1><p class=muted>Coordinated, verifiable work on the Liber Primus. Every claim below was "
         "re-derived from the pinned transcription by <code>olp check</code>; nothing here is taken on trust.</p>",
         "<div class=tiles>"
         f"<div class=tile><b>{n_sol}/{len(st['segs'])}</b>segments solved</div>"
         f"<div class=tile><b>{100 * runes_sol / len(c.runes):.1f}%</b>of {len(c.runes)} runes solved</div>"
         f"<div class=tile><b>{len(st['ok'])}</b>verified records</div>"
         f"<div class=tile><b>{tried:,}</b>keys tried in {len(fams)} search families</div>"
         f"<div class=tile><b>{sum(1 for t in st['tasks'] if t['_done_by'])}/{len(st['tasks'])}</b>tasks done</div></div>",
         "<h2>Book map: what has been solved and tried, page by page</h2><p class=muted>Pages and segments are numbered by the "
         "page and segment marks of the pinned transcription (72 pages, 18 segments), not by the community's page numbers.</p>",
         "<div class=legend>"
         f"<span><span class=sw style='background:{STATUS['good']}'></span>✓ solved</span>"
         f"<span><span class=sw style='background:{STATUS['warning']}'></span>! lead (significant, not yet a solution)</span>"
         "<span><span class=sw style='background:var(--empty)'></span>nothing tried</span>"
         f"<span><span class=sw style='background:{SEQ[1]}'></span><span class=sw style='background:{SEQ[3]}'></span><span class=sw style='background:{SEQ[6]}'></span>work touching the page: keys tried in verified searches + measurements, log scale (light to dark = little to much). A page split between two segments collects the work on both.</span>"
         "</div>", book_map(st), "<p class=muted>Hover a page for what touched it; click to jump to its segment.</p>",
         "<h2>Tasks and how they depend on each other</h2><p class=muted>Tasks are listed in dependency order, so every "
         "dependency sits above the diagonal: a blue mark in row <i>i</i>, column <i>j</i> means task <i>j</i> builds on task <i>i</i>. "
         "The diagonal is each task's state (green ✓ done, grey open).</p>", dep_matrix(st),
         "<h2>Segments</h2><table><tr><th>segment</th><th>pages</th><th>runes</th><th>state</th><th>what is known</th></tr>"]
    for s in st["segs"]:
        a, b = s["span"]; pg = f"{s['pages'][0]}–{s['pages'][-1]}" if s["pages"] else ""
        tag = "<span class=ok>✓ solved</span>" if s["solved"] else ("! lead" if s["lead"] else "open")
        items = []
        for r in s["solved"]: items.append(f"<b>solution</b> <code>{esc(r['id'])}</code>: {esc(recipe_summary(r['recipe']))}<br><span class='muted pt'>{esc(to_latin(R.transforms.apply(r['recipe'], c.runes[a:b], list(range(a, b))))[:160])}…</span>")
        for r in s["records"]:
            if r["kind"] == "search":
                ev = r["_res"].get("evidence", {})
                items.append(f"<b>search</b> {esc(fam_summary(r['family']))} · {r['size']:,} keys · <span class=tag>{esc(r['_res']['status'])}</span> {esc(r['outcome'].replace('_', ' '))} (best z={ev.get('z')})")
            elif r["kind"] == "measurement" and r["_span"] == (a, b):
                p = r["_res"].get("p_value")
                items.append(f"<b>measure</b> {esc(r['statistic'])} = <code>{esc(json.dumps(r['value'])[:70])}</code>" + (f" · shuffle p = {p:.4f}" if p else ""))
        H.append(f"<tr id=seg{s['k']}><td>{s['k']}</td><td>{pg}</td><td>{b - a}</td><td>{tag}</td><td>{'<br>'.join(items) or '<span class=muted>nothing yet</span>'}</td></tr>")
    H.append("</table><h2>Open tasks</h2><table><tr><th>task</th><th>kind</th><th>statement</th><th>uses</th></tr>")
    for t in st["tasks"]:
        if not t["_done_by"]: H.append(f"<tr><td><code>{esc(t['id'])}</code></td><td>{esc(t['kind'])}</td><td>{esc(t['statement'])}</td><td>{esc(', '.join(t.get('depends_on', [])))}</td></tr>")
    H.append("</table><h2>Contribute</h2><p>Point an agent at <code>AGENTS.md</code> in the repository, or follow it yourself. "
             "Every record carries a proof id (sha256 of its claim); anyone can re-check it with <code>bin/olp check</code>.</p></body></html>")
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write("\n".join(H))
    json.dump({"segments": [{"segment": s["k"], "pages": s["pages"], "span": s["span"], "solved": bool(s["solved"]),
                             "records": [r["id"] for r in s["records"]]} for s in st["segs"]],
               "tasks": [{k: v for k, v in t.items() if not k.startswith("_")} | {"done_by": t["_done_by"]} for t in st["tasks"]],
               "records": [{"id": r["id"], "file": r["_file"], "proof": R.proof_id(r), "status": r["_res"]["status"]} for r in st["records"]]},
              open(os.path.join(d, "data.json"), "w"), indent=1)
