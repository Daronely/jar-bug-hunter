"""jarhunt — the command line entry point.

    python3 -m jarhunt discover --langs python,typescript
    python3 -m jarhunt rank --in candidates.json --top 5
    python3 -m jarhunt fork owner/name
    python3 -m jarhunt pr open --repo owner/name --branch fix/12-crash --title "..." --body-file pr.md
    python3 -m jarhunt pr status
    python3 -m jarhunt inbox
    python3 -m jarhunt honors --profile Daronely/Daronely
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .gh import GitHub
from . import discover as D
from . import rank as R
from . import fork as F
from . import pr as P
from . import inbox as I
from . import honors as H


def _write(path: str | None, obj) -> None:
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"  wrote {path}")
    else:
        print(text)


def _load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_discover(a) -> None:
    gh = GitHub(a.token)
    langs = [l.strip() for l in a.langs.split(",") if l.strip()]
    print(f"jarhunt {__version__} — discovering ({', '.join(langs)})")
    cands = D.discover(gh, langs, sources=a.sources.split(","), limit=a.limit)
    print(f"  {len(cands)} unique candidate repositories")
    _write(a.out, [c.to_dict() for c in cands])


def cmd_rank(a) -> None:
    gh = GitHub(a.token)
    data = _load(a.inp)
    repos = [c["repo"] if isinstance(c, dict) else c for c in data]
    if a.prefilter:
        # cheap pass first: only the ones that already ship a claimable issue
        repos = [r for r in repos][:a.prefilter]
    print(f"ranking {len(repos)} repositories (this is the slow, API-heavy phase)")
    ranked = R.rank(gh, repos)
    live = [r for r in ranked if not r.get("skip")]
    print(f"  {len(live)} passed the hard skips, {len(ranked) - len(live)} rejected")
    for r in live[:a.top]:
        print(f"  {r['probability']:>3}%  {r['repo']:<42} {r['verdict']}")
    _write(a.out, ranked)


def cmd_report(a) -> None:
    ranked = _load(a.inp)
    live = [r for r in ranked if not r.get("skip")]
    lines = ["# Jar Bug Hunter — run report", "",
             f"Shortlist of {min(a.top, len(live))} from {len(ranked)} scanned repositories.", "",
             "| # | Repository | Merge chance | Language | Claimable issues | Why |",
             "| --- | --- | --- | --- | --- | --- |"]
    for i, r in enumerate(live[:a.top], 1):
        issues = ", ".join(f"#{i2['number']}" for i2 in (r.get("claimable_issues") or [])[:3]) or "—"
        why = "; ".join(r.get("evidence", [])[:3])
        lines.append(f"| {i} | [{r['repo']}]({r['url']}) | **{r['probability']}%** | "
                     f"{r.get('language') or '—'} | {issues} | {why} |")
    skipped = [r for r in ranked if r.get("skip")]
    if skipped:
        lines += ["", "## Rejected", ""]
        lines += [f"- `{r['repo']}` — {r['skip']}" for r in skipped]
    text = "\n".join(lines) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"  wrote {a.out}")
    else:
        print(text)


def cmd_fork(a) -> None:
    gh = GitHub(a.token)
    info = F.fork(gh, a.repo, workspace=a.workspace)
    if a.branch:
        F.branch(info["path"], a.branch, base=f"upstream/{info['default_branch']}")
    _write(a.out, info)


def cmd_pr(a) -> None:
    gh = GitHub(a.token)
    if a.pr_cmd == "open":
        body = open(a.body_file, encoding="utf-8").read() if a.body_file else a.body or ""
        res = P.open_pr(gh, a.repo, a.branch, a.title, body, base=a.base)
        _write(a.out, res)
    else:
        _write(a.out, P.status(gh, repos=a.repos.split(",") if a.repos else None))


def cmd_inbox(a) -> None:
    gh = GitHub(a.token)
    items = I.sweep(gh, mark_read=a.mark_read, limit=a.limit)
    if a.json:
        _write(a.json, items)
    print(f"  {sum(1 for i in items if i['needs_reply'])} thread(s) need an answer")


def cmd_honors(a) -> None:
    gh = GitHub(a.token)
    prs = H.merged_prs(gh, include_own=a.include_own)
    block = H.render(prs, gh.whoami())
    if a.out:
        open(a.out, "w", encoding="utf-8").write(block + "\n")
        print(f"  wrote {a.out}")
    else:
        print(block)
    if a.profile:
        H.write_profile(gh, a.profile, block)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="jarhunt", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--token", help="GitHub token (default: $GITHUB_TOKEN)")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("discover", help="phase 1 — mine the discovery sites")
    d.add_argument("--langs", default="python,typescript,javascript,go")
    d.add_argument("--sources", default="silentstars,github")
    d.add_argument("--limit", type=int, default=60)
    d.add_argument("--out", default="candidates.json")
    d.set_defaults(fn=cmd_discover)

    r = sub.add_parser("rank", help="phase 2 — score and rank by merge probability")
    r.add_argument("--in", dest="inp", default="candidates.json")
    r.add_argument("--out", default="shortlist.json")
    r.add_argument("--top", type=int, default=5)
    r.add_argument("--prefilter", type=int, default=30,
                   help="only analyse the first N candidates")
    r.set_defaults(fn=cmd_rank)

    rep = sub.add_parser("report", help="render a markdown report from a ranking")
    rep.add_argument("--in", dest="inp", default="shortlist.json")
    rep.add_argument("--out")
    rep.add_argument("--top", type=int, default=10)
    rep.set_defaults(fn=cmd_report)

    f = sub.add_parser("fork", help="phase 3 — fork, clone, wire up upstream")
    f.add_argument("repo")
    f.add_argument("--workspace", default="./work")
    f.add_argument("--branch", help="also create a fix branch")
    f.add_argument("--out")
    f.set_defaults(fn=cmd_fork)

    pr = sub.add_parser("pr", help="phase 6 — open or track pull requests")
    prs = pr.add_subparsers(dest="pr_cmd", required=True)
    o = prs.add_parser("open")
    o.add_argument("--repo", required=True)
    o.add_argument("--branch", required=True)
    o.add_argument("--title", required=True)
    o.add_argument("--body")
    o.add_argument("--body-file")
    o.add_argument("--base")
    o.add_argument("--out")
    s = prs.add_parser("status")
    s.add_argument("--repos")
    s.add_argument("--out")
    pr.set_defaults(fn=cmd_pr)

    i = sub.add_parser("inbox", help="phase 7 — triage notifications")
    i.add_argument("--mark-read", action="store_true")
    i.add_argument("--limit", type=int, default=60)
    i.add_argument("--json")
    i.set_defaults(fn=cmd_inbox)

    h = sub.add_parser("honors", help="phase 8 — merged PR roll + profile README")
    h.add_argument("--out")
    h.add_argument("--profile", help="owner/repo of your profile README, e.g. Daronely/Daronely")
    h.add_argument("--include-own", action="store_true")
    h.set_defaults(fn=cmd_honors)

    a = p.parse_args(argv)
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
