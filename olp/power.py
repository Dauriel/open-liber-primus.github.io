"""Power: would this search have noticed the answer if the answer were in it?

A dead end only means something if the search could have found English. If the true recipe is a member of the
family, its output IS the plaintext, and the search's best scores at least that high; so the search would report a
lead whenever real plaintext of this length clears the threshold after paying the search's bits. That is checkable
without knowing the plaintext: take held-out English (the plaintext of the solved sections, which the trigram model
never saw: it was trained on Gutenberg books), cut windows of the region's length, and count how many would be
significant at the same bits. power = that fraction.

  power >= 0.95  the dead end EXCLUDES the family on that region (assuming English-like plaintext)
  power <  0.95  the dead end is INCONCLUSIVE (region too short, or the family too large for its length)
The assumption is stated, not hidden: a non-English or doubly-encrypted plaintext would not be detected."""
import json, os
from . import corpus, transforms, score as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDES = 0.95
CONTROLS = ["seg00-atbash", "seg01-vigenere-divinity", "seg02-plain", "seg03-atbash-shift3", "seg04-plain",
            "seg05-vigenere-firfumferenfe", "seg06-plain", "seg16-totient-primes", "seg17-plain"]   # the seed solutions
_T = None

def control_text():
    """The solved plaintext, in book order (2977 runes)."""
    global _T
    if _T is None:
        c = corpus.load(); out = []
        for k in CONTROLS:
            r = json.load(open(os.path.join(ROOT, "records", "solutions", k + ".json"), encoding="utf-8"))
            a, b = c.span(r["region"]); out += transforms.apply(r["recipe"], c.runes[a:b], list(range(a, b)))
        _T = out
    return _T

_P = {}
def power(n, bits, windows=32):
    key = (n, round(bits, 2))
    if key not in _P:
        t = control_text(); L = len(t); hits = 0
        if n < 3: _P[key] = 0.0; return 0.0
        for w in range(windows):
            o = (w * L) // windows
            win = [t[(o + i) % L] for i in range(n)]          # cyclic when the region is longer than the controls
            hits += S.evidence(win, bits)["significant"]
        _P[key] = round(hits / windows, 3)
    return _P[key]
