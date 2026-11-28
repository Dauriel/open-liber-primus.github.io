"""CI guard for pull requests. Usage: python3 -I tools/pr_guard.py <base-sha> <pr-author>
- records are append-only: a PR may add records, never modify or delete one;
- every added record must name the PR author as its author (credit follows the PR, nothing else);
- a PR that changes the library (olp/, tests/, corpus/, tools/, .github/) is flagged for human review: its
  record checks ran with the PR's own code, so they prove nothing until a person has read that code."""
import json, os, subprocess, sys
base, author = sys.argv[1], sys.argv[2]
diff = subprocess.run(["git", "diff", "--name-status", f"{base}...HEAD"], capture_output=True, text=True, check=True).stdout
bad, added, lib = [], [], []
for line in diff.splitlines():
    st, path = line.split("\t")[0], line.split("\t")[-1]
    if path.startswith("records/"):
        if st != "A": bad.append(f"{path}: records are append-only ({st})")
        elif path.endswith(".json"): added.append(path)
    elif path.split("/")[0] in ("olp", "tests", "corpus", "tools", ".github", "bin") or path == "olp_cli.py": lib.append(path)
for p in added:
    a = json.load(open(p, encoding="utf-8")).get("author")
    if a != author: bad.append(f"{p}: author is {a!r}, but the pull request is by {author!r}")
for b in bad: print("GUARD FAIL", b)
if lib: print("NEEDS HUMAN REVIEW (library change):", ", ".join(lib))
print("added records:", " ".join(added) or "none")
open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a").write(f"added={' '.join(added)}\n")
sys.exit(1 if bad else 0)
