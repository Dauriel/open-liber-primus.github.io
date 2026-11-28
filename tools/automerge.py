"""Merge routine record pull requests without a person; send everything else to a person.
Usage: python3 -I tools/automerge.py [--merge] [PR numbers...]     (no numbers: every open pull request)
Without --merge it only reports what it would do. Run it from a checkout of main: it uses main's code, tasks and
records, and reads the pull request's files as data (git show); nothing from the pull request is ever run.

A pull request is merged only when ALL of these hold:
  - it is open, not a draft, and labelled neither `needs-person` nor `hold`;
  - every changed path is an ADDED regular file records/searches/<id>.json or records/measurements/<id>.json
    (at most MAX_FILES of them); nothing else is touched;
  - each record: id = file name, author = the pull request's author, a proof id seen nowhere on main or in the
    same pull request, a `task` that exists on main and that the record matches (a measurement: the task's
    statistic, params and null; a search: the task's family and region, whole or exactly one shard of its grid);
  - a full replay with main's code says VERIFIED (not SPOT-CHECKED), and no search is a lead.
It is merged with --match-head-commit, so a commit pushed after the check cannot ride along.
Otherwise it gets the label `needs-person` and one comment saying why. Solutions, leads, new tasks, library and
tool changes always go to a person."""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from olp import records as R, tasks as TK, family as F

MAX_FILES = 20
PATH = re.compile(r"records/(searches|measurements)/([A-Za-z0-9][A-Za-z0-9._-]*)\.json")

def sh(*a, check=True):
    return subprocess.run(a, capture_output=True, text=True, check=check, cwd=ROOT).stdout

def gh_json(*a): return json.loads(sh("gh", *a))

def matches(task, rec):
    if task["kind"] == "measure": return TK.satisfies(task, rec, "verified")
    if task["kind"] != "search" or rec.get("kind") != "search": return False
    if R.canon(task["region"]) != R.canon(rec.get("region")) or R.canon(task["family"]) != R.canon(rec.get("family")): return False
    if "range" not in rec: return True
    r = rec["range"]
    return isinstance(r, list) and all(type(x) is int for x in r) and tuple(r) in set(TK.shards(task, F.size(task["family"])))

def judge(pr, tasks, existing):
    """(ok, reasons) for one pull request. Reads its files as data only."""
    n, sha, author = pr["number"], pr["head"]["sha"], pr["user"]["login"]
    sh("git", "fetch", "--no-tags", "-q", "origin", f"+refs/pull/{n}/head:refs/olp/pr{n}")
    if sh("git", "rev-parse", f"refs/olp/pr{n}").strip() != sha: return False, ["the branch moved while it was being checked; the next run will look again"], True
    base = sh("git", "merge-base", "HEAD", sha).strip()
    raw = sh("git", "diff", "--raw", "--no-renames", "-z", f"{base}..{sha}").split("\0")
    entries, reasons = [], []
    for i in range(0, len(raw) - 1, 2):
        meta, path = raw[i].split(), raw[i + 1]
        if not meta: continue
        new_mode, status = meta[1], meta[4]
        m = PATH.fullmatch(path)
        if status != "A" or new_mode != "100644" or not m:
            reasons.append(f"changes `{path[:120]}` ({status}): only new record files under records/searches or records/measurements are merged automatically")
        else: entries.append((path, m.group(2)))
    if not entries and not reasons: reasons.append("adds no records")
    if len(entries) > MAX_FILES: reasons.append(f"{len(entries)} records; at most {MAX_FILES} per pull request are merged automatically")
    if reasons: return False, reasons, False
    seen = set(existing); by_id = {t["id"]: t for t in tasks}
    for path, stem in entries:
        if int(sh("git", "cat-file", "-s", f"{sha}:{path}")) > 64 * 1024: reasons.append(f"`{stem}` is larger than 64 KB"); continue
        try: reasons += record_reasons(json.loads(sh("git", "show", f"{sha}:{path}")), stem, author, seen, by_id)
        except (ValueError, KeyError, TypeError, AttributeError) as e: reasons.append(f"`{stem}`: malformed ({type(e).__name__})")
    return not reasons, reasons, False

def record_reasons(rec, stem, author, seen, by_id):
    """Why one record cannot be merged automatically ([] if it can)."""
    reasons = []
    if not isinstance(rec, dict): return [f"`{stem}` is not a record"]
    if rec.get("id") != stem: reasons.append(f"`{stem}`: id differs from the file name")
    if rec.get("author") != author: reasons.append(f"`{stem}`: author must be the pull request's author")
    pid = R.proof_id(rec)
    if pid in seen: reasons.append(f"`{stem}`: the same claim is already on main or in this pull request (proof {pid[:16]})")
    seen.add(pid)
    t = by_id.get(rec.get("task"))
    if t is None: return reasons + [f"`{stem}`: names no task on main (free-form records are welcome; a person merges them)"]
    if not matches(t, rec): return reasons + [f"`{stem}`: does not match task `{t['id']}` (region, family/statistic, or shard grid)"]
    res = R.check(rec, replay=True)
    if res["status"] != "verified": return reasons + [f"`{stem}`: {res['status'].upper()} {res.get('reason', '')}".strip()]
    if rec.get("kind") == "search" and rec.get("outcome") == "lead": reasons.append(f"`{stem}` is a LEAD: a person should look at it")
    return reasons

def main(argv):
    merge = "--merge" in argv; nums = {int(x) for x in argv if x.isdigit()}
    tasks = TK.load(); existing = {R.proof_id(r) for r in R.load_all()}
    repo = os.environ.get("GITHUB_REPOSITORY") or gh_json("repo", "view", "--json", "nameWithOwner")["nameWithOwner"]
    prs = gh_json("api", f"repos/{repo}/pulls?state=open&per_page=100")
    merged = 0
    for pr in prs:
        n = pr["number"]; labels = {l["name"] for l in pr["labels"]}
        if (nums and n not in nums) or pr.get("draft") or labels & {"needs-person", "hold"}: continue
        try: ok, reasons, retry = judge(pr, tasks, existing)
        except (subprocess.CalledProcessError, OSError) as e:      # one bad pull request must not stop the sweep
            print(f"#{n}: skipped (could not read it: {getattr(e, 'stderr', '') or e})".strip()); continue
        if ok:
            print(f"#{n}: MERGE")
            if merge:
                sh("gh", "pr", "merge", str(n), "--squash", "--match-head-commit", pr["head"]["sha"])
                merged += 1      # bring the merged records into this checkout, so a later PR repeating them is caught
                sh("git", "fetch", "-q", "origin", "main"); sh("git", "merge", "-q", "--ff-only", "origin/main")
                existing = {R.proof_id(r) for r in R.load_all()}
        elif retry: print(f"#{n}: skipped ({reasons[0]})")
        else:
            print(f"#{n}: NEEDS A PERSON\n  " + "\n  ".join(reasons))
            if merge:
                body = ("Not merged automatically; a maintainer will look. Why:\n" + "\n".join(f"- {r}" for r in reasons[:15])
                        + "\n\n(tools/automerge.py; checked with main's code. Fix and push to have it checked again after a "
                        "maintainer removes the `needs-person` label, or just wait for review.)")
                sh("gh", "pr", "edit", str(n), "--add-label", "needs-person")
                sh("gh", "pr", "comment", str(n), "--body", body)
    if merged and merge and os.environ.get("GITHUB_ACTIONS"):
        sh("gh", "workflow", "run", "check.yml", "--ref", "main", "-f", "full=false")   # merges by the Actions token start no push run
    print(f"{merged} merged")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
