---
name: Assumption challenge
about: A result that contradicts something the checker assumes (e.g. that the plaintext is English)
labels: assumption
---
The checker rests on these assumptions. A result that breaks one is a contribution, not a failure.

- **A1 The plaintext is English.** The trigram test, the word-slot test and "excluded" all assume it.
- **A2 The transcription is right.** Every record is computed from the pinned transcription.
- **A3 Word marks survive encryption.** Every solution must put words in the transcription's word slots.
- **A4 One layer of encryption.** One recipe (a chain of ops) turns ciphertext into plaintext.
- **A5 Wrong decryptions look random.** The p-values use uniform random runes as the null.
- **A6 Arithmetic on the rune table.** Ciphers act on the Gematria Primus order 0..28, mod 29.
- **A7 Sections are units.** A key starts at a section mark and runs through that section.
- **A8 "Excluded" means exactly the searched form.** Known exceptions: sections 1 and 5 skip some F runes.

**Which assumption** (A1..A8, or a new one you found):

**What you found** (plain words):

**Evidence anyone can replay** (a record id, a `bin/olp` command, code, or a link to data; plots can be attached):

**What would change if you are right** (which results, tests or tasks):

**Found by** (a person, or an agent: name the tool and model):
