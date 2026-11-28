"""Self-test of the verifier. Run: python3 -I tests/test_olp.py
Known solutions must verify and match the pinned known plaintext; every way of cheating must be rejected."""
import copy, json, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from olp import corpus, records as R, transforms as T, family as F, tasks as TK, score as S
from olp.fetch import pinned
from olp.runes import from_latin, to_latin

C = corpus.load()
def rec(path): return json.load(open(os.path.join(ROOT, path), encoding="utf-8"))

class Corpus(unittest.TestCase):
    def test_pinned_shape(self):
        self.assertEqual((len(C.runes), len(C.seg_start), len(C.page_start)), (15933, 18, 72))
    def test_gematria(self):   # the published key values of DIVINITY and FIRFUMFERENFE
        self.assertEqual(from_latin("divinity"), [23, 10, 1, 10, 9, 10, 16, 26])
        self.assertEqual(from_latin("firfumferenfe"), [0, 10, 4, 0, 1, 19, 0, 18, 4, 18, 9, 0, 18])

class KnownSolutions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ref = json.load(open(os.path.join(ROOT, "corpus", "REFERENCE.json")))["known_plaintext"]
        text = "\n".join(pinned(e).decode("utf-8") for e in ref)
        lat = " ".join(l.split("\t")[-1] for l in text.splitlines() if re.search("[A-Z]{2}", l) and not re.search("[ᚠ-ᛪ]", l))
        ref = to_latin(from_latin(lat)); cls.grams = {ref[i:i + 10] for i in range(len(ref) - 9)}
    def test_all_seed_solutions_verify_and_match_reference(self):
        d = os.path.join(ROOT, "records", "solutions")
        for f in sorted(os.listdir(d)):
            r = rec(f"records/solutions/{f}"); res = R.check(r)
            self.assertEqual(res["status"], "verified", f)
            a, b = C.span(r["region"]); out = to_latin(T.apply(r["recipe"], C.runes[a:b], list(range(a, b))))
            cov = sum(out[i:i + 10] in self.grams for i in range(len(out) - 9)) / (len(out) - 9)
            # segment 2 ends in a word list absent from the reference text; it is checked by significance alone
            self.assertGreaterEqual(cov, 0.45 if r["region"] == {"segment": 2} else 0.95, f)

class MustFail(unittest.TestCase):
    def base(self): return rec("records/solutions/seg16-totient-primes.json")
    def rejected(self, r): self.assertEqual(R.check(r)["status"], "rejected", R.check(r))
    def test_tampered_output(self):
        r = self.base(); r["output_sha256"] = "0" * 64; self.rejected(r)
    def test_unknown_op_and_param_and_field(self):
        r = self.base(); r["recipe"] = [{"op": "magic"}]; self.rejected(r)
        r = self.base(); r["recipe"][0]["oops"] = 1; self.rejected(r)
        r = self.base(); r["confidence"] = "high"; self.rejected(r)
    def test_free_key_cannot_make_noise_english(self):
        a = C.seg_start[9]; n = 300
        tgt = (from_latin("it is the duty of every pilgrim to know himself and to seek the truth within") * 9)[:n]
        steps = [{"op": "vigenere", "key": [(C.runes[a + i] - tgt[i]) % 29 for i in range(n)]}]
        out = T.apply(steps, C.runes[a:a + n], list(range(a, a + n)))
        r = {"id": "x", "kind": "solution", "region": {"span": [a, a + n]}, "author": "x", "recipe": steps, "output_sha256": R.output_hash(out)}
        res = R.check(r); self.assertEqual(res["status"], "rejected"); self.assertIn("not significant", res["reason"])
    def test_free_key_cannot_hide_in_a_one_member_search(self):
        a = C.seg_start[9]; n = 300
        tgt = (from_latin("it is the duty of every pilgrim to know himself and to seek the truth within") * 9)[:n]
        steps = [{"op": "vigenere", "key": [(C.runes[a + i] - tgt[i]) % 29 for i in range(n)]}]
        sc = round(S.score(T.apply(steps, C.runes[a:a + n], list(range(a, a + n)))), 6)
        r = {"id": "x", "kind": "search", "region": {"span": [a, a + n]}, "author": "x", "family": {"steps": steps, "vars": {}},
             "size": 1, "best": {"index": 0, "score": sc}, "outcome": "lead"}
        self.rejected(r)
        r["outcome"] = "dead_end"; self.assertEqual(R.check(r)["status"], "verified")   # honest label passes
    def test_search_lies_are_caught(self):
        r = rec("records/searches/seg07-shift-family.json")
        self.assertEqual(R.check(r)["status"], "verified")
        lie = copy.deepcopy(r); lie["best"]["score"] -= 0.5; self.rejected(lie)          # best does not reproduce
        lie = copy.deepcopy(r); lie["size"] += 1; self.rejected(lie)                      # wrong size
        fam = r["family"]; worse = min(range(F.size(fam)), key=lambda i: S.score(T.apply(F.member(fam, i), C.runes[C.seg_start[7]:C.seg_start[8]], [])))
        lie = copy.deepcopy(r); lie["best"] = {"index": worse, "score": round(S.score(T.apply(F.member(fam, worse), C.runes[C.seg_start[7]:C.seg_start[8]], [])), 6)}
        self.rejected(lie)                                                                # a better member exists
    def test_hiding_a_hit_as_dead_end(self):
        fam = {"steps": [{"op": "atbash"}, {"op": "shift", "k": {"var": "k"}, "mode": "add"}], "vars": {"k": {"range": [0, 28]}}}
        a, b = C.span({"segment": 3}); sc = [S.score(T.apply(F.member(fam, i), C.runes[a:b], [])) for i in range(29)]
        i = max(range(29), key=sc.__getitem__)
        r = {"id": "x", "kind": "search", "region": {"segment": 3}, "author": "x", "family": fam, "size": 29,
             "best": {"index": i, "score": round(sc[i], 6)}, "outcome": "dead_end"}
        self.rejected(r); r["outcome"] = "lead"; self.assertEqual(R.check(r)["status"], "verified")
    def test_measurement_lies(self):
        r = rec("records/measurements/seg09-doublets.json"); self.assertEqual(R.check(r)["status"], "verified")
        lie = copy.deepcopy(r); lie["value"] += 1; self.rejected(lie)
        lie = copy.deepcopy(r); lie["null"]["p_value"] = 0.5; self.rejected(lie)

class Tasks(unittest.TestCase):
    def test_tasks_are_a_dag_with_known_kinds(self):
        ts = TK.order(TK.load())
        pos = {t["id"]: i for i, t in enumerate(ts)}
        for t in ts:
            self.assertIn(t["kind"], ("solve", "search", "measure"))
            for d in t.get("depends_on", []): self.assertLess(pos[d], pos[t["id"]])

if __name__ == "__main__":
    unittest.main(verbosity=1)
