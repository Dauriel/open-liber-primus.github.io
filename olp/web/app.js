// open-liber-primus page script: the page reader, record filters, copy buttons. No library, no build step.
// The transcription is fetched from its pinned GitHub URL in the visitor's browser and shown only after its sha256
// and the hash of its rune stream match the values the checker used (both are in the page data).
(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("olp-data").textContent);
  const IDX = new Map(D.runes.map(([g], i) => [g, i]));
  const LAT = D.runes.map(r => r[1].toUpperCase());
  const DELIM = new Set(["-", ".", "&", "$", "§", "/", "%"]);
  const WORD = new Set(D.words);
  const OFFSET = new Map(), PLAIN = new Map();   // filled once the ciphertext is fetched and checked
  for (const p of D.plain) p.d.forEach((x, i) => OFFSET.set(p.a + i, x));
  const $ = s => document.querySelector(s);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

  async function sha256hex(bytes) {
    if (!(window.crypto && crypto.subtle)) return null;
    const h = await crypto.subtle.digest("SHA-256", bytes);
    return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
  }

  let corpus = null;
  function load() {
    if (!corpus) corpus = (async () => {
      const res = await fetch(D.source.url);
      if (!res.ok) throw new Error(`could not fetch the transcription (HTTP ${res.status})`);
      const buf = await res.arrayBuffer();
      const sha = await sha256hex(buf);
      if (sha && sha !== D.source.sha256) throw new Error(`the fetched file is not the pinned one (sha256 ${sha.slice(0, 16)}…)`);
      const text = new TextDecoder("utf-8").decode(buf);
      const at = text.indexOf("ᚱ"), body = at >= 0 ? text.slice(at) : text;   // same rule as olp/corpus.py
      const runes = [], extra = {};
      for (const ch of body) {
        if (IDX.has(ch)) runes.push(IDX.get(ch));
        else if (!DELIM.has(ch) && !/\s/.test(ch)) extra[runes.length] = (extra[runes.length] || "") + ch;
      }
      const rh = await sha256hex(new TextEncoder().encode(runes.join(",")));
      if (rh && rh !== D.source.rune_hash) throw new Error("the rune stream read here differs from the checker's");
      let good = 0;
      for (const p of D.plain) {
        const out = p.d.map((d, i) => (runes[p.a + i] + d) % 29);
        out.forEach((x, i) => PLAIN.set(p.a + i, x));
        if (sha && await sha256hex(new TextEncoder().encode(out.join(","))) === p.sha) good++;
      }
      const box = $("#browsercheck");
      if (box) box.innerHTML = sha
        ? `<b>✓ Checked in your browser</b> the transcription came from GitHub, its sha256 matches the pin, its ${runes.length.toLocaleString()} runes hash to the same value the checker uses, and ${good} of ${D.plain.length} solved sections reproduce their records' output sha256.`
        : `<b>Fetched</b> (this browser cannot compute sha256 here, so the pin was not checked; open the page over https).`;
      return { runes, extra, checked: !!sha };
    })();
    return corpus;
  }

  function wordsOf(a, b) {
    const out = []; let s = a;
    for (let p = a + 1; p < b; p++) if (WORD.has(p)) { out.push([s, p]); s = p; }
    out.push([s, b]); return out;
  }

  async function showPage(i) {
    const R = $("#reader"); if (!R || !D.pages[i]) return;
    const [a, b] = D.pages[i], seg = D.page_seg[i];
    R.replaceChildren(el("p", "muted", "Fetching and checking the pinned transcription…"));
    let C;
    try { C = await load(); } catch (e) { R.replaceChildren(el("p", "err", "Could not show runes: " + e.message)); return; }
    const head = el("div", "rhead");
    const prev = el("a", "pg", "‹"); prev.href = pageHref(Math.max(0, i - 1));
    const next = el("a", "pg", "›"); next.href = pageHref(Math.min(D.pages.length - 1, i + 1));
    for (const t of document.querySelectorAll(".ptabs a")) t.classList.toggle("on", t.getAttribute("href") === `#page-${i}`);
    const solved = OFFSET.has(a);
    head.append(prev, el("b", null, `Page ${i}`), el("span", "muted", `section ${seg} · runes ${a.toLocaleString()}–${(b - 1).toLocaleString()} · ${b - a} runes`),
      el("span", "badge " + (solved ? "t-solved" : "t-open"), solved ? "✓ solved" : "open"), next);
    const text = el("div", "runes");
    const lines = [a, ...D.lines.filter(p => p > a && p < b), b];
    for (let k = 0; k + 1 < lines.length; k++) {
      const line = el("div", "line");
      for (const [s, e] of wordsOf(lines[k], lines[k + 1])) {
        const w = el("span", "w");
        const r = el("span", "r"), l = el("span", "l"), pl = el("span", "p");
        let ex = "";
        for (let p = s; p < e; p++) {
          const x = C.runes[p]; const g = el("span", null, D.runes[x][0]); g.title = `${LAT[x]} · position ${p}`; r.append(g);
          if (C.extra[p]) ex += C.extra[p];
          l.append(LAT[x]);
          if (PLAIN.has(p)) pl.append(LAT[PLAIN.get(p)]);
        }
        if (ex) w.append(el("span", "x", ex));
        w.append(r, l); if (solved) w.append(pl);
        line.append(w);
      }
      text.append(line);
    }
    const key = el("p", "muted small", solved
      ? "Top: runes. Middle: their Latin reading. Bottom: the plaintext of the verified solution. Hover a rune for its position."
      : "Top: runes. Bottom: their Latin reading, still encrypted. Hover a rune for its position.");
    const recs = D.records.filter(r => r.span[0] < b && a < r.span[1]);
    const list = el("div", "rlist");
    list.append(el("h3", null, recs.length ? `Tried on this page (${recs.length})` : "Nothing tried on this page yet"));
    for (const r of recs.sort((x, y) => (y.date || "").localeCompare(x.date || ""))) {
      const it = el("div", "ritem");
      it.append(el("span", "badge t-" + r.tier, `${r.mark} ${r.label}`), el("code", null, r.id), el("div", null, r.summary));
      const meta = el("div", "muted small", `${r.author || ""} · ${r.date || ""} · proof ${r.proof} · verify: bin/olp check ${r.file}`);
      it.append(meta); if (r.notes) it.append(el("div", "note", r.notes)); list.append(it);
    }
    R.replaceChildren(head, text, key, ...(D.section == null ? [list] : []));   // a section page lists its records below
  }

  // On a section page (D.section set) the reader shows that section's pages; a page of another section is a link there.
  function pageHref(n) { return D.section == null || D.page_seg[n] === D.section ? `#page-${n}` : `../${D.page_seg[n]}/#page-${n}`; }
  function route() {
    if (!$("#reader")) {                       // the front page has no reader: just run the browser check
      if ($("#browsercheck")) load().catch(e => { $("#browsercheck").textContent = "Could not check here: " + e.message; });
      return;
    }
    const m = location.hash.match(/^#page-(\d+)$/);
    let i = m ? +m[1] : null;
    if (D.section != null && (i == null || D.page_seg[i] !== D.section)) i = D.page_seg.indexOf(D.section);
    if (i != null) { showPage(i); const r = $("#reader"); if (m && r && r.getBoundingClientRect().top < 0) r.scrollIntoView({ behavior: "smooth" }); }
  }
  window.addEventListener("hashchange", route); route();

  // The /records/ page: filters over records/index.json, rendered 200 rows at a time (scales with the data, not the page).
  if ($("#rpage")) (async () => {
    const F = { kind: $("#r-kind"), result: $("#r-result"), section: $("#r-section"), method: $("#r-method"), q: $("#r-q"), shards: $("#r-shards") };
    const body = $("#r-body"), count = $("#r-count"), more = $("#r-more");
    const P = new URLSearchParams(location.search);
    for (const k of ["kind", "result", "section", "method", "q"]) if (P.get(k)) F[k].value = P.get(k);
    F.shards.checked = P.get("shards") === "1" || P.get("result") === "shard";
    let all = [], hits = [], shown = 0;
    try { all = (await (await fetch("index.json")).json()).records; }
    catch (e) { count.textContent = "Could not load index.json (open this page over http, not as a file)."; return; }
    const cell = (tag, cls, text) => el(tag, cls, text);
    function row(x) {
      const tr = el("tr");
      tr.append(cell("td", "nowrap", x.date));
      const b = el("td"); b.append(el("span", "badge t-" + x.result, `${x.mark} ${x.label}`)); tr.append(b);
      const sc = el("td"); x.sections.slice(0, 3).forEach((k, i) => { if (i) sc.append(", "); const a = el("a", null, String(k)); a.href = `../s/${k}/`; sc.append(a); });
      if (x.sections.length > 3) sc.append("…"); tr.append(sc);
      const id = el("td"); id.append(el("code", null, x.id)); tr.append(id);
      const w = el("td", null, x.summary); if (x.task) w.append(el("div", "muted small", "task " + x.task)); if (x.notes) w.append(el("div", "note", x.notes)); tr.append(w);
      tr.append(cell("td", "nowrap", x.author));
      const v = el("td"); const btn = el("button", "copy", "copy"); btn.dataset.copy = "bin/olp check " + x.file; v.append(btn); tr.append(v);
      return tr;
    }
    function render(reset) {
      if (reset) { body.replaceChildren(); shown = 0; }
      const next = hits.slice(shown, shown + 200); next.forEach(x => body.append(row(x))); shown += next.length;
      count.textContent = `${hits.length.toLocaleString()} of ${all.length.toLocaleString()} records` + (shown < hits.length ? ` · showing ${shown.toLocaleString()}` : "");
      more.hidden = shown >= hits.length;
    }
    // With a section AND a method chosen (e.g. a click on a box of "What has been tried"), a panel sums up every
    // family of that method there, planned ones included, with the task prompt for what is still open.
    const SJ = {}, focus = $("#r-focus");
    const WORD = { lead: ["lead", "! lead"], structure: ["structure", "◆ structure lead"], excluded: ["excluded", "⊘ excluded"], inconclusive: ["inconclusive", "? inconclusive"],
      part: ["shard", "in progress"], claimed: ["claimed", "~ claimed (sampled only)"], planned: ["open", "planned"], none: ["open", "not tried yet"] };
    async function showFocus(sec, m) {
      focus.replaceChildren(); if (sec === "" || !m) return;
      try { SJ[sec] = SJ[sec] || await (await fetch(`s/${sec}.json`)).json(); } catch (e) { return; }
      const g = (SJ[sec].methods || []).find(x => x.method === m); if (!g) return;
      const box = el("div", "focus"); const h = el("h3", null, `${m} on section ${sec}`); box.append(h);
      const tb = el("table"); tb.append(el("tr")); tb.firstChild.append(el("th", null, "family"), el("th", null, "keys"), el("th", null, "result"), el("th", null, "next"));
      for (const f of g.families) {
        const tr = el("tr"); const [cls, word] = WORD[f.state] || ["open", f.state];
        const res = el("td"); res.append(el("span", "badge t-" + cls, f.state === "part" ? `${(100 * f.covered).toFixed(1)}% covered` : word));
        if (f.records.length) res.append(el("div", "muted small", `${f.records.length} record${f.records.length > 1 ? "s" : ""}`));
        const nx = el("td");
        if (f.prompt) { const b = el("button", "copy", "copy agent prompt"); b.dataset.copy = f.prompt; nx.append(el("div", "muted small", "task " + f.task), b); }
        else if (f.state === "none") nx.append(el("span", "muted small", "no task yet: propose one"));
        tr.append(el("td", null, f.family), el("td", "num", f.keys.toLocaleString()), res, nx); tb.append(tr);
      }
      box.append(tb, el("p", "muted small", "Excluded rules out keys of exactly that form (no skipped runes); inconclusive means every key was tried but the section is too short to tell. The records behind each line are listed below."));
      const a = el("a", null, `Section ${sec} page →`); a.href = `../s/${sec}/`; box.append(a);
      focus.append(box);
    }
    function apply() {
      const q = F.q.value.toLowerCase(), sec = F.section.value;
      showFocus(sec, F.method.value);
      hits = all.filter(x => (!F.kind.value || x.kind === F.kind.value) && (!F.result.value || x.result === F.result.value)
        && (!sec || x.sections.includes(+sec)) && (!F.method.value || x.method === F.method.value)
        && (F.shards.checked || !x.shard || F.result.value === "shard")
        && (!q || [x.id, x.task, x.author, x.summary, x.notes, x.method].join(" ").toLowerCase().includes(q)));
      const U = new URLSearchParams();
      for (const k of ["kind", "result", "section", "method", "q"]) if (F[k].value) U.set(k, F[k].value);
      if (F.shards.checked) U.set("shards", "1");
      history.replaceState(null, "", "?" + U.toString());
      render(true);
    }
    for (const c of Object.values(F)) c.addEventListener("input", apply);
    more.addEventListener("click", () => render(false));
    apply();
  })();

  // Gematria Primus calculator: the same reading rule as olp/runes.py from_latin (longest reading first, qu -> cw, q -> c)
  const READ = D.runes.flatMap(([, , , rs], i) => rs.map(r => [r, i])).sort((x, y) => y[0].length - x[0].length);
  const isPrime = n => { if (n < 2) return false; for (let d = 2; d * d <= n; d++) if (n % d === 0) return false; return true; };
  function fromText(word) {
    const out = [];
    for (const ch of word) if (IDX.has(ch)) out.push(IDX.get(ch));
    if (out.length) return out;
    const s = word.toLowerCase().replace(/[^a-z]/g, "").replace(/qu/g, "cw").replace(/q/g, "c");
    for (let k = 0; k < s.length;) {
      const m = READ.find(([r]) => s.startsWith(r, k));
      if (!m) return null; out.push(m[1]); k += m[0].length;
    }
    return out;
  }
  const gin = $("#gp-in"), gout = $("#gp-out");
  function gematria() {
    if (!gin || !gout) return;
    const words = gin.value.split(/[\s\-.•·]+/).filter(Boolean).map(w => [w, fromText(w)]);
    const box = el("div", "gpwords"); let all = [];
    for (const [w, idx] of words) {
      if (!idx) { box.append(el("span", "err", `no rune reading for “${w}”`)); continue; }
      const sum = idx.reduce((t, i) => t + D.runes[i][2], 0); all = all.concat(idx);
      const c = el("div", "gpw");
      c.append(el("span", "r", idx.map(i => D.runes[i][0]).join("")), el("span", "l", idx.map(i => LAT[i]).join("·")),
               el("span", "s", `Σ ${sum}${isPrime(sum) ? " · prime" : ""}`));
      box.append(c);
    }
    const total = all.reduce((t, i) => t + D.runes[i][2], 0);
    const sum = el("div", "gpsum");
    sum.innerHTML = all.length ? `<b>${all.length}</b> runes · indices <b>${all.join(" ")}</b><br>prime sum <b>${total}</b>${isPrime(total) ? " (prime)" : ""} · mod 29 <b>${total % 29}</b> · as a Vigenère key: <code>${JSON.stringify({ op: "vigenere", key: all })}</code>` : "";
    gout.replaceChildren(box, sum);
  }
  if (gin) { gin.addEventListener("input", gematria); gematria(); }

  // copy buttons
  document.addEventListener("click", e => {
    const b = e.target.closest("button.copy"); if (!b) return;
    const done = () => { const t = b.textContent; b.textContent = "copied ✓"; setTimeout(() => (b.textContent = t), 1400); };
    if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.copy).then(done, () => prompt("Copy:", b.dataset.copy));
    else prompt("Copy:", b.dataset.copy);
  });
})();
