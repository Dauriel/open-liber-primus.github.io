"""The Gematria Primus: 29 runes, in order, with their prime values and Latin readings.
Index i (0..28) is the position in this table; all arithmetic on runes is on these indices, mod 29."""

TABLE = [  # (rune, prime, latin readings; the first is the canonical one)
    ("ᚠ", 2, ("f",)), ("ᚢ", 3, ("u", "v")), ("ᚦ", 5, ("th",)), ("ᚩ", 7, ("o",)),
    ("ᚱ", 11, ("r",)), ("ᚳ", 13, ("c", "k")), ("ᚷ", 17, ("g",)), ("ᚹ", 19, ("w",)),
    ("ᚻ", 23, ("h",)), ("ᚾ", 29, ("n",)), ("ᛁ", 31, ("i",)), ("ᛄ", 37, ("j",)),
    ("ᛇ", 41, ("eo",)), ("ᛈ", 43, ("p",)), ("ᛉ", 47, ("x",)), ("ᛋ", 53, ("s", "z")),
    ("ᛏ", 59, ("t",)), ("ᛒ", 61, ("b",)), ("ᛖ", 67, ("e",)), ("ᛗ", 71, ("m",)),
    ("ᛚ", 73, ("l",)), ("ᛝ", 79, ("ng", "ing")), ("ᛟ", 83, ("oe",)), ("ᛞ", 89, ("d",)),
    ("ᚪ", 97, ("a",)), ("ᚫ", 101, ("ae",)), ("ᚣ", 103, ("y",)), ("ᛡ", 107, ("ia", "io")),
    ("ᛠ", 109, ("ea",)),
]
N = 29
RUNES = [t[0] for t in TABLE]
PRIMES = [t[1] for t in TABLE]
LATIN = [t[2][0] for t in TABLE]
INDEX = {r: i for i, r in enumerate(RUNES)}

def to_latin(idx):
    return "".join(LATIN[i] for i in idx)

def from_latin(text):
    """Latin letters -> rune indices, longest reading first (ing before ng before n; th, eo, oe, ae, ia, io, ea).
    q -> c(w); characters that are not letters are dropped."""
    readings = sorted(((r, i) for i, t in enumerate(TABLE) for r in t[2]), key=lambda x: -len(x[0]))
    s = "".join(ch for ch in text.lower() if ch.isalpha()).replace("qu", "cw").replace("q", "c")
    out, k = [], 0
    while k < len(s):
        for r, i in readings:
            if s.startswith(r, k):
                out.append(i); k += len(r); break
        else:
            raise ValueError(f"no rune for {s[k]!r} in {text!r}")
    return out
