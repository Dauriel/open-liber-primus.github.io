# open-liber-primus

Coordinated, verifiable work on the unsolved pages of Cicada 3301's *Liber Primus*.

Many people have attacked the Liber Primus since its release, and almost none of what they tried is written down
precisely enough to reuse. This repository is a shared, machine-checked record of it: what is solved, what was
searched and found empty, what was measured. A person can point an AI agent at `AGENTS.md`, spend some of their own
tokens, and the agent comes back with something every other contributor can re-verify in seconds.

**Verifiable, not proven.** For a cipher a machine can check two things exactly: that a recipe applied to the pinned
ciphertext reproduces a claimed output, and that a declared search really covered its space. Whether an output
"makes sense" is judged by a fixed English model with a significance test that charges for every bit of the recipe,
so a key as long as the text proves nothing. See `docs/VERIFICATION.md`.

## Quick start
    bin/olp fetch                              # pinned transcription, sha256-checked (stdlib Python only)
    bin/olp status                             # what is known, section by section
    bin/olp show '{"segment": 0}' '[{"op": "atbash"}]'
    bin/olp check                              # re-verify every record
    bin/olp site                               # site/index.html: book map, task matrix, segment table
    python3 -I tests/test_olp.py               # the verifier's own tests

## What is here
| path | what |
|---|---|
| `olp/` | the standard library: rune table, corpus parser, cipher ops, statistics, scoring, record checker |
| `corpus/` | pinned sources: the transcription (fetched, never redistributed), English reference texts |
| `records/` | contributions: `solutions/`, `searches/`, `measurements/`, one JSON file each, append-only |
| `tasks/` | formal goals that agents can be pointed at; new ones come from discussion and enter by PR |
| `AGENTS.md` | what an agent does when pointed here |
| `docs/` | record formats and how verification works |

Seeded with the nine sections solved by the community (re-derived here from the pinned ciphertext) and a baseline sweep of
simple ciphers and statistics over the unsolved sections.
