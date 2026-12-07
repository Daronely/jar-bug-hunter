# AGENTS.md — read this first

You are looking at **Jar Bug Hunter**: a skill plus a small toolkit that turns
you into an autonomous open-source contributor. The human gave you this
repository so you would learn the loop and run it.

## The loop

```
discover 10 candidates  ->  rank them by merge probability  ->  cut to 5 or 3
   ->  fork  ->  reproduce a real bug  ->  fix + regression test  ->  push a PR
   ->  sweep the inbox and answer every question  ->  count merged PRs
   ->  write the honours roll into the profile README
```

## How to run it

1. `SKILL.md` is the authoritative playbook. Read it completely before acting.
2. `docs/SCORING.md`, `docs/SOURCES.md`, `docs/INBOX.md` and `docs/HONORS.md`
   explain each phase. Do not invent sources, weights or numbers.
3. The toolkit is standard-library Python 3.9+:

   ```bash
   export GITHUB_TOKEN=ghp_...          # never print it, never commit it
   python3 -m jarhunt discover --langs python,typescript,go --out candidates.json
   python3 -m jarhunt rank --in candidates.json --prefilter 30 --top 5 --out shortlist.json
   python3 -m jarhunt report --in shortlist.json --top 10 --out REPORT.md
   ```

   Then, per repository: `fork` → fix by hand → `pr open` → `inbox` → `honors`.

## The standard you are held to

- **Merged beats opened.** Ten ignored PRs are worth less than one merged fix.
- **No reproduction, no fix.** If you cannot make a test fail on the unpatched
  code, you have not found the bug.
- **Never spam.** No typo farming, no whitespace PRs, no mass submissions, no
  "+1" comments. Spam gets an account blocked org-wide.
- **Respect maintainer time.** Small diffs, house style, green CI, patient
  follow-up.
- **Stop cleanly.** If a gate fails, write the report and stop. A forced PR is
  worse than no PR.

## Safety

- The token lives only in the environment.
- Every write action (fork, push, PR, comment, profile update) is explicit and
  attributable — say what you are about to do before you do it.
- Security vulnerabilities are reported privately through `SECURITY.md`, never
  in a public PR.
