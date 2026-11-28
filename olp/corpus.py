"""The pinned Liber Primus transcription, parsed into a rune stream with its structure.

Delimiters of the transcription: - word, . clause, & paragraph, $ segment, § chapter, / line, % page. The first five
end a word; a line or page break (or a newline) alone does not, as words run on across them.
Positions are indices into the rune stream of the whole book (0-based). A *region* names part of it:
  {"segment": 3}  {"page": 12}  {"segments": [7, 8]}  {"pages": [10, 14]} (inclusive)  {"span": [start, end)}.
Characters that are neither runes nor delimiters (digits, punctuation, quotes) are kept as `extra` at the rune
position that follows them, so nothing in the source is lost, but they never enter the rune stream."""
import json, os
from .runes import INDEX

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "corpus", "SOURCE.json")
DELIMS = {"-": "word", ".": "clause", "&": "paragraph", "$": "segment", "§": "chapter", "/": "line", "%": "page"}
# Only these end a word. A line or page break (or a bare newline) with no word mark is inside a word: on the solved
# pages every such break cuts one word ("pil/grim", "circu/mference"), never two (issue #26).
WORD_END = {"-", ".", "&", "$", "§"}

class Corpus:
    def __init__(self, text):
        self.runes = []                       # rune indices 0..28
        self.word_start = set()               # positions that begin a word
        self.seg_start, self.page_start = [0], [0]
        self.line_start = [0]
        self.extra = {}                       # position -> non-rune characters seen just before it
        body = text[text.index("ᚱ"):] if "ᚱ" in text else text   # skip the delimiter legend
        new_word = True
        for ch in body:
            if ch in INDEX:
                if new_word: self.word_start.add(len(self.runes)); new_word = False
                self.runes.append(INDEX[ch])
            elif ch in DELIMS:
                if ch in WORD_END: new_word = True
                d = DELIMS[ch]; p = len(self.runes)
                if d == "segment" and self.seg_start[-1] != p: self.seg_start.append(p)
                if d == "page" and self.page_start[-1] != p: self.page_start.append(p)
                if d == "line" and self.line_start[-1] != p: self.line_start.append(p)
            elif ch.isspace():
                pass
            else:
                self.extra[len(self.runes)] = self.extra.get(len(self.runes), "") + ch
        n = len(self.runes)
        for lst in (self.seg_start, self.page_start, self.line_start):
            if lst[-1] == n: lst.pop()

    def bounds(self, starts, k):
        if not 0 <= k < len(starts): raise ValueError(f"no such unit {k} (0..{len(starts)-1})")
        return starts[k], (starts[k + 1] if k + 1 < len(starts) else len(self.runes))

    def span(self, region):
        """Region dict -> (start, end) half-open rune positions."""
        if "span" in region: a, b = region["span"]
        elif "segment" in region: a, b = self.bounds(self.seg_start, region["segment"])
        elif "page" in region: a, b = self.bounds(self.page_start, region["page"])
        elif "segments" in region: a, b = self.bounds(self.seg_start, region["segments"][0])[0], self.bounds(self.seg_start, region["segments"][1])[1]
        elif "pages" in region: a, b = self.bounds(self.page_start, region["pages"][0])[0], self.bounds(self.page_start, region["pages"][1])[1]
        else: raise ValueError(f"unknown region {region}")
        if not 0 <= a < b <= len(self.runes): raise ValueError(f"bad span {a}..{b}")
        return a, b

    def words(self, a, b):
        """Split [a, b) into word lengths (by the transcription's word boundaries)."""
        cuts = sorted(p for p in self.word_start if a < p < b)
        edges = [a] + cuts + [b]
        return [edges[i + 1] - edges[i] for i in range(len(edges) - 1)]

def source():
    with open(SOURCE, encoding="utf-8") as f: return json.load(f)

_C = None
def load():
    """The parsed corpus (fetched on first use, sha256-checked)."""
    global _C
    if _C is None:
        from .fetch import pinned
        _C = Corpus(pinned(source()).decode("utf-8"))
    return _C
