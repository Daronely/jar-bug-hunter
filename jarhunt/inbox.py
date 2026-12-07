"""Phase 7 — sweep the inbox: every question, review and ping that needs an answer.

Read-only by default. Pass `mark_read=True` to clear the notifications it has
already triaged.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .gh import GitHub

MAINTAINER = {"OWNER", "MEMBER", "COLLABORATOR"}
REASONS = {"review_requested", "mention", "team_mention", "comment", "author",
           "state_change", "assign", "subscribed"}


def _last_message(gh: GitHub, repo: str, number: int, is_pr: bool) -> dict | None:
    """The most recent human message on an issue or PR thread."""
    msgs = []
    for c in gh.get(f"/repos/{repo}/issues/{number}/comments", per_page=50) or []:
        msgs.append({"author": c["user"]["login"], "assoc": c.get("author_association"),
                     "body": c["body"], "at": c["created_at"], "kind": "comment",
                     "url": c["html_url"]})
    if is_pr:
        for c in gh.get(f"/repos/{repo}/pulls/{number}/comments", per_page=50) or []:
            msgs.append({"author": c["user"]["login"], "assoc": c.get("author_association"),
                         "body": c["body"], "at": c["created_at"], "kind": "review comment",
                         "url": c["html_url"]})
        for r in gh.get(f"/repos/{repo}/pulls/{number}/reviews", per_page=50) or []:
            if r.get("body") or r.get("state") in ("CHANGES_REQUESTED", "APPROVED"):
                msgs.append({"author": r["user"]["login"], "assoc": r.get("author_association"),
                             "body": r.get("body") or f"[{r['state']}]",
                             "at": r["submitted_at"], "kind": f"review:{r['state']}",
                             "url": r["html_url"]})
    msgs = [m for m in msgs if m["at"]]
    return max(msgs, key=lambda m: m["at"]) if msgs else None


def sweep(gh: GitHub, log=print, mark_read: bool = False, limit: int = 60) -> list[dict]:
    login = gh.whoami()
    out = []
    notes = gh.get("/notifications", all="false", per_page=50, page=1) or []
    for n in notes[:limit]:
        if n["reason"] not in REASONS:
            continue
        subject = n["subject"]
        if subject["type"] not in ("PullRequest", "Issue"):
            continue
        repo = n["repository"]["full_name"]
        number = int(subject["url"].rsplit("/", 1)[-1])
        is_pr = subject["type"] == "PullRequest"
        try:
            last = _last_message(gh, repo, number, is_pr)
        except Exception as e:                                     # noqa: BLE001
            log(f"  ! {repo}#{number}: {e}")
            continue
        if not last or last["author"] == login:
            continue                                   # you already had the last word
        needs = (last["assoc"] in MAINTAINER or "?" in last["body"]
                 or "CHANGES_REQUESTED" in last["kind"])
        out.append({
            "repo": repo, "number": number, "type": subject["type"], "title": subject["title"],
            "reason": n["reason"], "updated": n["updated_at"],
            "last_author": last["author"], "last_assoc": last["assoc"],
            "last_kind": last["kind"], "last_at": last["at"],
            "last_body": last["body"][:400], "url": last["url"],
            "needs_reply": needs,
        })
        if mark_read:
            gh.patch(f"/notifications/threads/{n['id']}", {})
    out.sort(key=lambda r: (not r["needs_reply"], r["last_at"]), reverse=False)
    for r in out:
        flag = "REPLY" if r["needs_reply"] else "info "
        log(f"  {flag} {r['repo']}#{r['number']} ({r['last_kind']} by {r['last_author']})")
        log(f"         {r['title'][:70]}")
    return out


def reply(gh: GitHub, repo: str, number: int, body: str, log=print) -> dict:
    """Answer on an issue or PR thread. Keep it short and technical."""
    c = gh.post(f"/repos/{repo}/issues/{number}/comments", {"body": body})
    log(f"  replied on {repo}#{number}: {c['html_url']}")
    return {"url": c["html_url"], "at": c["created_at"]}
