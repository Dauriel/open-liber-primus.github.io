---
name: Tool proposal
about: A new op, statistic, key stream or faster search for the shared library
labels: tool-proposal
---
**What the tool does** (one paragraph; what input, what output):

**Why it matters for the Liber Primus** (which pages or ideas need it; links to Discord threads or prior work):

**Known answer** (an input and the output it must give, worked out by hand or by an independent program):

**Its cost in bits** (ops only: every free parameter must be charged in `olp/bits.py`, or noise will look like English):

**Checklist for the pull request that follows**
- [ ] Python standard library only, deterministic
- [ ] a known-answer test in `tests/`
- [ ] all nine known solutions and both calibration tests still pass (`python3 -I tests/test_olp.py`)
- [ ] a new op has an entry in `COST` and is charged in `recipe_bits` (`olp/bits.py`)
- [ ] a faster search gives the same best member, score and proof id on every existing record (`bin/olp check`)

A person reads every library pull request before it is merged: its own CI checks ran with its own code.
