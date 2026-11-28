# Maintaining open-liber-primus

Nobody has to watch pull requests. The work splits three ways.

**Machines, always on**
- `check.yml` replays every added record with main's code on each pull request, and rebuilds the site on every
  change to main.
- `merge.yml` verifies routine record pull requests with main's code. The variable `AUTOMERGE` picks the mode:
  `label` (start here): it adds `verified-routine` and a comment with a one-line merge command; you merge.
  `on`: it merges. Unset: off. Everything that is not routine gets `needs-person` and a comment saying why.
  `gh variable set AUTOMERGE --body label` · `gh variable set AUTOMERGE --body on` · `gh variable delete AUTOMERGE`
  Skip one pull request: label it `hold`. Dry run from a clone: `python3 -I tools/automerge.py` (report mode).
- `check.yml` also replays every record in full once a week.

**Why automerge is hard to exploit, and what remains**
- It never runs pull request code: main's checker reads the pull request's files as data. The two actions it uses
  are pinned to commits, because the job holds a write token.
- A record only qualifies if it does a job a maintainer wrote as a task: the family, region, statistic and shard
  come from main, so the pull request controls only the claimed best, score and outcome, which are recomputed.
  It cannot make the checker run something expensive or new, and a sampled (unverified) record never qualifies.
- It merges exactly the commit it checked (`--match-head-commit`); a later push cannot ride along.
- Leads and solutions never qualify; nor do tasks, code, workflows, or anything outside records/searches and
  records/measurements. Comments it writes contain no text from the pull request beyond sanitised file names.
- Floods: duplicates are refused; after 40 automatic merges in 24 hours an author goes to a person. Many valid
  shards from many accounts is simply a lot of real work.
- **The real risk is main itself.** The automerge job trusts main's code. If a malicious change to the checker were
  merged by a person, the next sweep would run it with a write token. So every change outside `records/` needs a
  maintainer's review: `.github/CODEOWNERS` plus this ruleset (admins can still push directly):
  `gh api -X POST repos/open-liber-primus/open-liber-primus.github.io/rulesets --input .github/ruleset-main.json`
  (undo: `gh api repos/open-liber-primus/open-liber-primus.github.io/rulesets`, then `-X DELETE .../rulesets/<id>`).
- Pull requests from first-time contributors wait for your approval before `check.yml` runs on them (repository
  setting); `merge.yml` uses `pull_request_target` and runs without that approval, which is safe only because it
  runs main's code. Never change it to check out or run the pull request.

**People, about once a week** (one owner plus one or two trusted people from the Discord is enough)
- The `needs-person` queue: `gh pr list --label needs-person`.
  - *Solution*: read the plaintext. Is it English that fits the book? That is the last rung; machines cannot do it.
  - *Lead*: re-run it (`bin/olp check <file>`), look at the output, decide whether it deserves a task.
  - *Free-form record* (no task): merge if it is honest about what it tried; the checker already verified it.
  - *Library or tool change*: read the code; it must meet the bar in the site's Contribute section. Its own CI ran
    with its own code, so it proves nothing until someone has read it.
- Task proposals (`gh issue list --label task-proposal`): write the good ones as `tasks/<id>.json`. This is the real
  ongoing job: `bin/olp next` hands out ready tasks, so a short queue means idle agents.
- Now and then: `gh workflow run check.yml` replays every record in full.

**Never automatic**: solutions, leads, tasks, library code, workflows. Removing `needs-person` after a fix makes the
next sweep look again.

## Where things live, and keeping the repository small

The free organization's 500 MB is Actions artifacts plus GitHub Packages; the git repository is not part of it.
GitHub's guidance for repositories is under 1 GB (under 5 GB strongly), files over 100 MB are blocked, and a Pages
site may be up to 1 GB. This project stays far below all of these by design:

- **Records** are small JSON (about 0.5 KB; 57 records are 29 KB). 10,000 brute-force shards would be about 5 MB.
  `tools/pr_guard.py` rejects a record over 64 KB and any file over 1 MB in a pull request.
- **The transcription is never stored**: it is fetched from its pinned URL and checked by sha256. Same for the English
  reference texts. Only small derived tables live in `olp/data/` (about 260 KB).
- **The site is built, not committed** (`site/` is ignored); the Pages artifact is kept 1 day.
- **Analyses, plots, papers, data** go to Discussions ("Show and tell", with a form), where images and files are
  attachments, not git history. Large data belongs on external hosting (a gist, Zenodo, Hugging Face), linked from
  the discussion. What can be checked is then turned into a measurement record, a task, or a tool.

Check the size now and then: `gh api repos/open-liber-primus/open-liber-primus.github.io --jq .size` (KB).
