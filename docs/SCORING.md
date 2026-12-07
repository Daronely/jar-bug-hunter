# Scoring — how the merge probability is estimated

The number printed by `jarhunt rank` is a **weighted sum of seven signals**, each
scored 0–1 from data the GitHub API already returns. It is not magic and it is
not a promise: it is a way of comparing ten repositories without reading ten
codebases.

```
probability = Σ weight_i × score_i        (0–100)
```

| Signal | Weight | 1.0 when | 0.0 when | Why it matters |
| --- | --- | --- | --- | --- |
| `responsiveness` | 20 | median first maintainer reply ≤ 24 h | ≥ 30 days | A PR into a silent repo is a PR that dies. |
| `external_merges` | 20 | outsiders' PRs are merged, and often | nobody outside ever got merged | This is the single best predictor of "will my PR land". |
| `freshness` | 15 | last push ≤ 3 days ago | ≥ 60 days ago | Abandoned projects merge nothing. |
| `issue_supply` | 15 | 3+ open, unassigned, labelled issues | none | A confirmed bug beats a bug you invented. |
| `competition` | 10 | ≤ 2 open PRs | ≥ 40 open PRs | Crowded queues mean weeks of waiting. |
| `buildability` | 10 | small repo, tests or CI present | huge repo, no tests | You cannot fix what you cannot run. |
| `friction` | 10 | no CLA, CONTRIBUTING.md, PR template | CLA plus no docs | Process friction is where good PRs go to stall. |

## Caps and skips

Hard skips (the repository is dropped, not down-weighted):

- archived, or a fork of something else;
- no push in the last 180 days;
- no outside contributor's PR merged in the last 6 months;
- larger than ~400 MB — an agent cannot build it locally.

Caps applied after the weighted sum:

- **no claimable issue → maximum 55 %.** A bug you found yourself is a
  speculative PR until you prove it with a failing test.
- **fewer than two outside merges in 6 months → maximum 60 %.** One merge can
  be a fluke.

Verdicts: `excellent` ≥ 75, `good` ≥ 60, `risky` ≥ 45, `poor` below that.

## Unknown signals

If a signal cannot be measured (for example no closed issue has a maintainer
comment, so responsiveness is unknown) it scores a neutral **0.4** — never 0
and never 1. This keeps a repo with missing data from being punished as hard as
a repo with bad data.

## Tuning it

Weights live in `jarhunt/rank.py` as `WEIGHTS`, and every sub-score is a plain
function of the raw signals stored in the ranking JSON. Change a weight, re-run
`jarhunt rank`, and compare the new shortlist with the old one. If you cannot
explain why a repository moved, the model is wrong — fix the model, not the
repository.
