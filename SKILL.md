---
name: jar-bug-hunter
description: >-
  Turn any coding agent into an autonomous open-source bug hunter. Given this
  repository, the agent searches every repo-discovery site (Silent Stars,
  Good First Issue, Up For Grabs, GitHub search), shortlists ten promising
  projects, ranks them by the probability that a pull request gets merged,
  forks the winners, reproduces and fixes a real bug with a regression test,
  pushes the PR, answers every question in its GitHub inbox, and finally
  counts the merged PRs and writes them into the profile README as an
  honours roll. Use when the user wants to contribute to open source, land
  merged PRs, find good-first-issues, or run an autonomous bug-hunting run.
---

# Jar Bug Hunter

The goal is never "open a pull request". The goal is **a pull request that gets
merged**. Everything below exists to protect that one number.

A jar is a sealed world. Every repository is a jar someone else built; your job
is to open it carefully, fix one real thing inside, and close the lid again
without leaving a mess.

## 0 — Boot sequence

Do these three things before anything else.

1. Read `docs/SCORING.md` (how candidates are ranked) and `docs/SOURCES.md`
   (where they come from). Never invent a source or a score.
2. Make sure a GitHub token is in the environment — never in a file, never in a
   commit, never printed:

   ```bash
   export GITHUB_TOKEN=ghp_...      # fine-grained: contents:write + pull_requests:write
   python3 -m jarhunt --version
   ```

3. If the human gave you a target repository, treat it as candidate #1 and
   still run discovery around it — the point is to compare, not to obey the
   first link you see.

## 1 — Discover ten candidates

```bash
python3 -m jarhunt discover --langs python,typescript,go --limit 40 --out candidates.json
```

This mines Silent Stars (directory + first-issues), Good First Issue, Up For
Grabs and GitHub's search API, then merges everything into one list. Silent
Stars comes first on purpose: it ranks projects by an *undervalued* score
(activity ÷ visibility), so its top entries are actively maintained repos with
few stars — enthusiastic maintainers, almost no PR competition.

**Gate:** at least 10 candidates survive. Fewer than 10 means the sources were
thin — widen `--langs` or add `--sources goodfirstissue,upforgrabs` and run
again. Never pad the list with repos you have not looked at.

## 2 — Rank them, then cut to five (or three)

```bash
python3 -m jarhunt rank --in candidates.json --prefilter 30 --top 5 --out shortlist.json
python3 -m jarhunt report --in shortlist.json --top 10 --out REPORT.md
```

`rank` scores each repository on seven signals (maintainer responsiveness,
outside-PR merge rate, freshness, claimable issues, PR-queue competition,
buildability, process friction) and prints a **merge probability in percent**.
Hard skips — archived, fork, dead for six months, no outside PR ever merged —
are removed, not down-weighted.

Then decide how many to work on:

- **3 repos** when each fix is non-trivial (default for a first run).
- **5 repos** when the shortlist is full of small, well-scoped bugs.

Work them in descending probability order. If a repo fails its gate in phase 4,
drop it and take the next one — do not lower the bar.

## 3 — Fork and set up

```bash
python3 -m jarhunt fork owner/name --branch fix/123-short-slug
```

This forks into your account, clones the fork, wires `upstream`, and checks out
a branch on top of the upstream default branch. Then, by hand:

- install dependencies exactly the way `CONTRIBUTING.md` says;
- run the **full** test suite before touching anything — the baseline must be
  green, or you must record precisely what was already red;
- read the last 10 merged PRs and copy their conventions: title style, body
  structure, commit format, changelog policy, CLA/DCO.

## 4 — Hunt the bug

Preference order:

1. a confirmed `bug` issue with reproduction steps, unassigned, no linked PR,
   opened 3–60 days ago;
2. a `good first issue` a maintainer has confirmed in the comments;
3. a bug you found yourself — valid **only** if you can prove it with a
   failing test.

Good shapes: edge cases (empty string, zero, negative, unicode, huge input),
off-by-one, swapped arguments, wrong comparison, missing error handling around
I/O or parsing, doc/code mismatch, deprecated API the project's own linter
flags.

Skip: feature requests disguised as bugs, design debates, anything needing a
refactor larger than ~200 lines, and **security vulnerabilities** — report
those privately through `SECURITY.md`, never in a public PR.

**Gate:** you can reproduce the bug locally, or you have a test that fails on
the unpatched code. No reproduction, no fix. Move to the next candidate.

## 5 — Fix it properly

- Smallest correct diff. One logical change. No drive-by refactors, no
  reformatting, no dependency bumps you do not need.
- Add or extend a regression test that fails before the fix and passes after.
- Run the whole relevant suite, not just your own test.
- Match the repo's style, naming, imports and commit-message format.

## 6 — Open the pull request

```bash
python3 -m jarhunt pr open --repo owner/name --branch fix/123-short-slug \
  --title "fix: crash on empty query string" --body-file pr.md
```

Body skeleton:

```markdown
## What
One sentence on the bug.

## Why it happens
Root cause in code terms, with file:line references.

## The fix
What changed, and why this is the smallest correct change.

## How I tested
- New regression test `test_x` — fails on main, passes with this patch
- Full `make test` green locally

Fixes #123
```

Before pushing, verify: CI green, diff contains only intended files, issue
referenced, CLA/DCO satisfied, no secrets or tokens anywhere in the diff.

## 7 — Sweep the inbox

When the PRs are open, answer everything that is waiting for you:

```bash
python3 -m jarhunt inbox
```

Every thread where someone else had the last word is listed, with the ones
that need an answer marked `REPLY`. For each:

- a question about the repo or the bug → answer it with facts from the code,
  not from memory;
- a review comment → fix it, push to the same branch, reply in one or two
  technical sentences;
- a request for changes you disagree with → explain once, politely, and accept
  the maintainer's call;
- a bug report on your PR → reproduce it, fix it, say so.

Reply with `python3 -m jarhunt inbox` → then
`gh api`/`curl` or the `reply()` helper in `jarhunt/inbox.py`. Never ping a
maintainer before ~14 days of silence, and only once after that.

## 8 — Honours

```bash
python3 -m jarhunt honors --profile YOUR_LOGIN/YOUR_LOGIN
```

This counts every PR of yours that was **merged into someone else's
repository**, renders them as a markdown honours roll, and writes it into your
profile README between the `jar-honors` markers. If the markers are missing it
appends the block at the end of the README.

Report the number in your final message: how many PRs are open, how many were
merged, and which projects they landed in.

## Red lines

- Never open a PR for a change you cannot explain line by line.
- Never farm trivial PRs (typos, formatting, link bumps) to inflate numbers.
- Never claim manual verification for a fix you only reasoned about.
- Never add promotions, signatures or "generated by" watermarks to a PR.
- Never submit speculative fixes for unconfirmed issues.
- Never touch dependencies you do not need for the actual bug.
- Never print, log or commit the token.

## Definition of done

A run succeeds only when one of these is true:

1. every shortlisted repository has an open, green, well-described PR with a
   realistic chance of merging, the inbox has been swept and answered, and the
   honours roll is up to date; **or**
2. the run stopped at a gate and produced `REPORT.md`: what was searched, what
   was rejected, and why. Stopping cleanly is a valid, expected outcome.
