# Sources — where candidates come from

`jarhunt discover` merges four sources into one candidate list. Read-only: no
source is ever written to.

## 1. Silent Stars — <https://silentstars.dev>

The best source for a hunter. It ranks projects by an **undervalued score**:

```
signal ÷ log₁₀(stars + watchers)
```

High activity with few stars means an enthusiastic maintainer who almost
certainly reads every PR, and almost no competition from other contributors.

Two pages are parsed:

| Page | What it gives |
| --- | --- |
| `/projects/` | the whole directory (≈480 repos) with stars, health score and language |
| `/first-issues/` | repos that already ship ready-to-take issues, with language, description, signals such as *"30+ outside PRs merged · 6 mo"*, *"~8k lines of code"*, *"last commit today"*, and the issue links themselves |

`/first-issues/` entries arrive with their issues already attached, so they
outrank bare directory entries in the merged list.

## 2. Good First Issue — <https://goodfirstissue.dev>

A curated directory of projects that label issues for newcomers. Many entries
are large, well-known projects; the ranker's size and competition signals will
push most of them down, but the long tail is useful.

## 3. Up For Grabs — <https://up-for-grabs.net>

Projects that explicitly ask for help, usually with a documented task list.

## 4. GitHub search API

Two queries per language:

```
label:"good first issue" state:open no:assignee archived:false created:><90 days ago>
label:bug state:open no:assignee archived:false language:<lang> created:><90 days ago>
language:<lang> archived:false pushed:><60 days ago> stars:50..4000 good-first-issues:>0
```

Search is rate-limited to 30 requests per minute; the client backs off on its
own.

## Other places worth a manual look

| Source | Best for |
| --- | --- |
| <https://codetriage.com> | daily digests of open issues |
| <https://firsttimersonly.com> | the gentlest on-ramp |
| <https://github.com/topics/good-first-issue> | topic-based browsing |
| `https://github.com/<owner>/<repo>/issues?q=is:open+is:issue+no:assignee` | mining one specific project |

## Rules for adding a source

- It must be a public page or a documented API.
- It must not require an account or an API key of its own.
- It must be parsed defensively: if the page changes, `discover` logs a warning
  and keeps going with the other sources.
