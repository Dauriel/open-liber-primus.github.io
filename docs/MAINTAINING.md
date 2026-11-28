# Maintaining open-liber-primus

Nobody has to watch pull requests. The work splits three ways.

**Machines, always on**
- `check.yml` replays every added record with main's code on each pull request, and rebuilds the site on every
  change to main.
- `merge.yml` (when `AUTOMERGE` is on) merges records that do a task's job: task measurements, task searches and
  brute-force shards that replay VERIFIED and are not leads. It runs on each pull request event and every 6 hours.
  Everything else gets the label `needs-person` and a comment saying why.
  On:  `gh variable set AUTOMERGE --body on`     Off: `gh variable delete AUTOMERGE`
  Skip one pull request: label it `hold`. Dry run from a clone: `python3 -I tools/automerge.py`.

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
