"""Phase 6 — open the pull request, then keep track of it."""
from __future__ import annotations

from .gh import GitHub


def open_pr(gh: GitHub, upstream_repo: str, branch_name: str, title: str, body: str,
            base: str | None = None, log=print) -> dict:
    """Open a PR from your fork's branch against the upstream default branch."""
    login = gh.whoami()
    repo = gh.get(f"/repos/{upstream_repo}")
    base = base or repo["default_branch"]
    name = upstream_repo.split("/")[1]
    pr = gh.post(f"/repos/{upstream_repo}/pulls", {
        "title": title,
        "body": body,
        "head": f"{login}:{branch_name}",
        "base": base,
        "maintainer_can_modify": True,
    })
    log(f"  opened {pr['html_url']}")
    return {"number": pr["number"], "url": pr["html_url"], "repo": upstream_repo,
            "branch": branch_name, "base": base, "title": title}


def status(gh: GitHub, repos: list[str] | None = None, log=print) -> list[dict]:
    """Every PR you authored, with its state and review verdict."""
    login = gh.whoami()
    q = f"author:{login} type:pr"
    if repos:
        q += " " + " ".join(f"repo:{r}" for r in repos)
    out = []
    for item in gh.search_issues(q, sort="updated", per_page=100, pages=2):
        repo = item["repository_url"].replace("https://api.github.com/repos/", "")
        state = "merged" if item.get("pull_request", {}).get("merged_at") else item["state"]
        out.append({"repo": repo, "number": item["number"], "title": item["title"],
                    "state": state, "url": item["html_url"],
                    "updated": item["updated_at"], "comments": item["comments"]})
    out.sort(key=lambda r: r["updated"], reverse=True)
    for r in out:
        log(f"  {r['state']:<8} {r['repo']}#{r['number']}  {r['title'][:60]}")
    return out
