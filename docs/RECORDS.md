# Record and task formats

Every record: `id` (= file name), `kind`, `region`, `author` (GitHub login of the pull request author), `agent`,
`model`, `date`, optional `task`, optional `notes` (free text, shown, never verified).

Regions: `{"segment": k}`, `{"segments": [a, b]}`, `{"page": p}`, `{"pages": [a, b]}`, `{"span": [start, end]}` (rune positions).

- **solution**: `recipe` (list of steps), `output_sha256` (sha256 of the comma-joined output rune indices; `olp show` prints it).
- **search**: `family` {steps with `{"var": name}` holes, `vars` {name: domain}}, `size`, `best` {index, score},
  `outcome` "dead_end" | "lead". Domains: `{"range": [lo, hi]}`, `{"values": [...]}`, `{"tuples": {"length": L}}`.
- **measurement**: `statistic`, `params`, `value`, optional `null` {shuffles, tail "low"|"high", p_value}.

Tasks (`tasks/<id>.json`): `id`, `title`, `kind` (solve | search | measure), `region`, `statement`, `depends_on`,
`proposed_by`; a search task fixes its `family`, a measure task its `statistic`, `params` and optional `null`.
A task is done when a passing record matches it (see `olp/tasks.py`).
