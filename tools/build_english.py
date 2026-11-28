"""Rebuild olp/data/english3.json (rune trigram counts) and olp/data/english_words.json (the rune spellings of every
word seen at least twice) from the pinned public-domain texts in corpus/REFERENCE.json.
Only derived counts and word lists are committed, never the texts. Run: python3 -I tools/build_english.py"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from olp.fetch import pinned
from olp.runes import from_latin

def body(text):
    a = text.find("*** START OF"); b = text.find("*** END OF")
    text = text[text.index("\n", a) + 1 if a >= 0 else 0: b if b > 0 else len(text)]
    return text

counts, n, wc = {}, 0, {}
srcs = json.load(open(os.path.join(ROOT, "corpus", "REFERENCE.json")))["english"]
for e in srcs:
    words = re.findall(r"[a-z]+", body(pinned(e).decode("utf-8", "replace")).lower())
    runes = []
    for w in words:
        r = from_latin(w); runes += r                   # word boundaries are not runes in the stream
        k = ",".join(map(str, r)); wc[k] = wc.get(k, 0) + 1
    for i in range(len(runes) - 2):
        k = f"{runes[i]},{runes[i+1]},{runes[i+2]}"; counts[k] = counts.get(k, 0) + 1; n += 1
out = {"about": "rune trigram counts of the pinned English texts (corpus/REFERENCE.json); rebuild with tools/build_english.py",
       "sources": [e["sha256"] for e in srcs], "trigrams": n, "counts": dict(sorted(counts.items()))}
json.dump(out, open(os.path.join(ROOT, "olp", "data", "english3.json"), "w"), separators=(",", ":"))
print(f"{n} trigrams, {len(counts)} distinct")
V = sorted(k for k, v in wc.items() if v >= 2)
json.dump({"about": "rune spellings (comma-joined indices) of words seen at least twice in the pinned English texts; rebuild with tools/build_english.py",
           "sources": [e["sha256"] for e in srcs], "words": V}, open(os.path.join(ROOT, "olp", "data", "english_words.json"), "w"), separators=(",", ":"))
print(f"{len(V)} words")
