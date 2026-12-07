# Honours — the merged-PR roll

The only number that counts is **merged**. `jarhunt honors` counts every pull
request you authored that was merged into *someone else's* repository and
renders them as a markdown roll.

```bash
python3 -m jarhunt honors                                   # print the block
python3 -m jarhunt honors --out honors.md                   # save it
python3 -m jarhunt honors --profile Daronely/Daronely       # write it to your profile README
```

## What counts

- `author:<you> type:pr is:merged` — merged pull requests only;
- repositories you do not own — your own projects are excluded by default
  (`--include-own` adds them back);
- any repository, any language, any age.

Open, closed-unmerged and draft PRs are **not** honours. That is the point: the
roll cannot be inflated by opening more PRs.

## The profile README protocol

The block is wrapped in two HTML comments:

```markdown
<!-- jar-honors:start -->
... generated table ...
<!-- jar-honors:end -->
```

`--profile owner/repo` fetches `README.md`, replaces everything between the
markers (or appends the block at the end if the markers are missing), and
commits it with the message `chore(profile): update merged-PR honours roll`.

Because the markers are stable, the roll can be regenerated on every run
without ever touching the rest of the profile.

## Keeping it honest

- The roll is generated, never hand-edited — a hand-written entry is a claim
  the script cannot verify.
- The date column is the merge date, not the PR date.
- If a PR was merged but the maintainer later reverted it, remove it by hand
  and say so in the commit message.
