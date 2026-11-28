# How verification works

**Pinned inputs.** The transcription (`corpus/SOURCE.json`) and the English reference texts (`corpus/REFERENCE.json`)
are fetched by URL and refused unless their sha256 matches. The English model (`olp/data/english3.json`) holds only
rune-trigram counts derived from public-domain books; `tools/build_english.py` rebuilds it.

**Recipes are data.** A recipe is a list of steps from a fixed vocabulary (`olp/transforms.py`: atbash, shift,
vigenere, stream, reverse; plus a `literal` rule for runes left unencrypted). Nothing a contributor submits is executed
as code. Adding an op is a library change, reviewed by a person and tested.

**Significance.** `score` is the mean log2-probability per rune under the trigram model. Its null distribution for
random runes of the same length is sampled with a fixed seed. A result's evidence is
`log10 p_adjusted = log10 P(Z >= z) + bits * log10 2`, where `bits` is what it costs to describe the recipe (every key
rune, every literal position, every parameter); a search pays `log2(size of the family)` plus its best member's
recipe bits, so a one-member family holding a long key is charged like that key. Significant means
`log10 p_adjusted <= -6`. The nine known solutions score between 10^-29 and 10^-473; a key forced to make English out of
300 unsolved runes scores 10^+271 (rejected).

**Searches.** Members of a family are numbered, so any member can be rebuilt. A search is replayed in full up to 2e7
rune-steps, otherwise on a sample seeded by the record's proof id (status SPOT-CHECKED). The claimed best must
reproduce, no replayed member may beat it, and the outcome (`dead_end` / `lead`) must match its significance.

**Measurements.** The statistic is recomputed exactly. A shuffle null, if claimed, is recomputed with a seed derived
from the record, so the claimed p-value cannot steer its own check.

**Proof id.** sha256 of the record's verifiable fields in canonical JSON. Anyone can recompute it and re-run
`bin/olp check` locally; no server is involved.

**Limits, stated plainly.** The English model can be fooled by text that is English-like but not a message; a person
reads every solution before it is called one. The transcription itself may contain errors (e.g. "widsom" in segment 1);
a corrected transcription is a deliberate re-pin, recorded in `corpus/SOURCE.json`.
