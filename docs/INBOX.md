# Inbox — answering everything that is waiting for you

Opening a PR is half the job. The other half is answering the people who read
it. `jarhunt inbox` lists every notification thread where **someone else had
the last word**.

```bash
python3 -m jarhunt inbox                 # triage, read-only
python3 -m jarhunt inbox --mark-read     # also clear the notifications
python3 -m jarhunt inbox --json inbox.json
```

## What it looks at

For every unread notification whose reason is `review_requested`, `mention`,
`team_mention`, `comment`, `author`, `state_change`, `assign` or `subscribed`,
and whose subject is a pull request or an issue, it fetches:

- issue comments,
- pull-request review comments,
- review submissions (including `CHANGES_REQUESTED` / `APPROVED`),

then keeps the most recent human message. If that message is not yours, the
thread is listed. It is marked **`REPLY`** when the author is a maintainer
(`OWNER`, `MEMBER`, `COLLABORATOR`), when the message contains a question mark,
or when the review state is `CHANGES_REQUESTED`.

## How to answer

| Situation | What to do |
| --- | --- |
| A question about the repo or the bug | Answer from the code, with `file:line`. Never guess. |
| A review comment asking for a change | Make the change, push to the same branch, reply in one or two technical sentences. |
| `CHANGES_REQUESTED` | Treat it as the spec. If you disagree, explain once, politely, then accept the maintainer's call. |
| A bug report on your PR | Reproduce it, fix it, say what you changed. |
| A compliment or a "thanks" | One short sentence. Do not turn it into a conversation. |
| Silence for 14+ days | One polite follow-up, once. Never twice. |

## Etiquette

- Never ping a maintainer before ~14 days of silence.
- Never argue in a review thread; if it stalls, thank them and close cleanly.
- Never reply from a script that has not read the code — a wrong answer costs
  more than a late one.
- Keep the tone of the repository: if maintainers write one-line replies, do
  not write essays.

## Replying

`jarhunt.inbox.reply()` posts an issue comment, which is the right endpoint for
both issues and PR conversation threads:

```python
from jarhunt.gh import GitHub
from jarhunt import inbox

gh = GitHub()
inbox.reply(gh, "owner/name", 123, "Fixed in 4f2c1ab — the guard now runs before the parse.")
```

Review-thread comments (inline on a diff) are answered by pushing a commit and
replying in the thread; the API for inline replies is deliberately not wrapped
here, because a human should decide which line to answer.
