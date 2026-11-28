"""A language-independent detector: does the output have letter-frequency structure that random runes do not?

Every natural language, in any alphabet, uses some letters far more than others; uniform random runes do not. So
an output whose rune frequencies are far from flat is a STRUCTURE LEAD, whatever its language, and also when it is
still under a single substitution (any relabelling of runes keeps the frequencies). This is the check the English
tests cannot make (assumption A1).

  G(out)    the G statistic of the rune counts against uniform: 2 * sum c_i ln(c_i / (n/29)).
  evidence  a PROVABLE tail bound, not an approximation: by the method of types, for n runes from the uniform
            distribution P(G >= g) <= T(n) * exp(-g/2), where T(n) = C(n+28, 28) is the number of possible count
            tables. Then the search's bits are paid, plus one bit for being a second test. Significant at the same
            threshold as the English test.

Limits, stated: frequencies cannot see through a remaining polyalphabetic layer (a Vigenère under the plaintext
flattens them); short regions cannot reach significance (the bound is conservative: roughly 500+ runes are needed
for English-like structure); a structure lead is a reason for a person to look, never a solution."""
import math
from .runes import N
from .score import THRESHOLD

SECOND_TEST_BITS = 1.0

def G(out):
    n = len(out)
    if n == 0: return 0.0
    cnt = [0] * N
    for x in out: cnt[x] += 1
    e = n / N
    return 2 * sum(k * math.log(k / e) for k in cnt if k)

def log10_tail_bound(n, g):
    """log10 of an upper bound on P(G >= g) for n uniform random runes (method of types; never below the truth)."""
    log_types = math.lgamma(n + N) - math.lgamma(N) - math.lgamma(n + 1)
    return min(0.0, (log_types - g / 2) / math.log(10))

def evidence(out, bits):
    g = G(out); b = bits + SECOND_TEST_BITS
    lp = log10_tail_bound(len(out), g) + b * math.log10(2)
    return {"G": round(g, 6), "n": len(out), "bits": round(b, 2), "log10_p_adjusted": round(lp, 2), "significant": lp <= THRESHOLD}
