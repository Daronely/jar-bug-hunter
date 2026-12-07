"""Phase 2 — score every candidate and estimate the chance its PR gets merged.

The model is deliberately boring and inspectable: seven weighted signals, each
scored 0..1 from data the GitHub API already gives us, plus hard skips. See
docs/SCORING.md for the reasoning behind every weight.
"""
from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone

from .gh import GitHub

NOW = datetime.now(timezone.utc)
MAINTAINER = {"OWNER", "MEMBER", "COLLABORATOR"}
ISSUE_LABELS = ("bug", "good first issue", "help wanted", "easy", "starter")
WEIGHTS = {
    "responsiveness": 20,     # do maintainers answer humans?
    "external_merges": 20,    # do they merge outside PRs at all?
    "freshness": 15,          # is the repo alive right now?
    "issue_supply": 15,       # is there a real, claimable bug?
    "competition": 10,        # how crowded is the PR queue?
    "buildability": 10,       # can an agent build and test it locally?
    "friction": 10,           # CLA, templates, process
}


def _days(iso: str | None) -> float | None:
    if not iso:
        return None
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (NOW - dt).total_seconds() / 86400


def _label_names(obj) -> list[str]:
    return [l["name"].lower() if isinstance(l, dict) else str(l).lower()
            for l in obj.get("labels", [])]


def _is_issue(obj) -> bool:
    return "pull_request" not in obj


def analyse(gh: GitHub, repo: str, log=print) -> dict:
    """Collect the raw signals for one repository."""
    r = gh.get(f"/repos/{repo}")
    out: dict = {
        "repo": repo, "url": r["html_url"], "archived": r["archived"], "fork": r["fork"],
        "language": r.get("language") or "", "stars": r["stargazers_count"],
        "size_kb": r["size"], "pushed_days": _days(r.get("pushed_at")),
        "open_issues": r.get("open_issues_count", 0),
        "default_branch": r.get("default_branch", "main"),
        "license": (r.get("license") or {}).get("spdx_id"),
        "topics": r.get("topics", []),
        "skip": None, "evidence": [],
    }

    # ---- hard skips -------------------------------------------------
    if r["archived"]:
        out["skip"] = "archived"
    elif r["fork"]:
        out["skip"] = "fork"
    elif out["pushed_days"] is None or out["pushed_days"] > 180:
        out["skip"] = "no commits in 6 months"
    elif r["size"] > 400_000:
        out["skip"] = "too large to build locally"
    if out["skip"]:
        return out

    # ---- closed PRs: do outsiders get merged? -----------------------
    closed = gh.get(f"/repos/{repo}/pulls", state="closed", per_page=50,
                    sort="updated", direction="desc") or []
    ext = [p for p in closed if p.get("author_association") not in MAINTAINER]
    ext_recent = [p for p in ext if (_days(p.get("created_at")) or 999) <= 180]
    merged_recent = [p for p in ext_recent if p.get("merged_at")]
    out["external_prs_6mo"] = len(ext_recent)
    out["external_merged_6mo"] = len(merged_recent)
    out["last_external_merge_days"] = min(
        (_days(p["merged_at"]) for p in merged_recent), default=None)
    if not merged_recent:
        out["skip"] = "no outside PR merged in 6 months"
        return out
    out["evidence"].append(
        f"{len(merged_recent)}/{len(ext_recent)} outside PRs merged in 6 months")

    # ---- open PR backlog: how crowded is the queue? -----------------
    open_prs = gh.get(f"/repos/{repo}/pulls", state="open", per_page=50) or []
    out["open_prs"] = len(open_prs)
    out["evidence"].append(f"{len(open_prs)} open PRs")

    # ---- claimable issues -------------------------------------------
    issues = [i for i in (gh.get(f"/repos/{repo}/issues", state="open", per_page=50) or [])
              if _is_issue(i)]
    claimable = []
    for i in issues:
        age = _days(i["created_at"])
        labels = _label_names(i)
        if i.get("assignee") or i.get("assignees"):
            continue
        if not any(any(k in l for k in ISSUE_LABELS) for l in labels):
            continue
        if age is None or not (2 <= age <= 90):
            continue
        claimable.append({"number": i["number"], "title": i["title"], "age_days": round(age),
                          "labels": labels, "comments": i.get("comments", 0),
                          "url": i["html_url"]})
    claimable.sort(key=lambda i: (i["comments"], -i["age_days"]))
    out["claimable_issues"] = claimable[:8]
    out["evidence"].append(f"{len(claimable)} claimable issues")

    # ---- maintainer responsiveness ----------------------------------
    closed_issues = [i for i in (gh.get(f"/repos/{repo}/issues", state="closed", per_page=10,
                                        sort="updated", direction="desc") or [])
                     if _is_issue(i)][:5]
    waits = []
    for i in closed_issues:
        try:
            comments = gh.get(f"/repos/{repo}/issues/{i['number']}/comments", per_page=30) or []
        except Exception:                                        # noqa: BLE001
            continue
        created = datetime.fromisoformat(i["created_at"].replace("Z", "+00:00"))
        for c in comments:
            if c.get("author_association") in MAINTAINER:
                first = datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))
                waits.append((first - created).total_seconds() / 3600)
                break
    out["median_first_response_hours"] = round(statistics.median(waits), 1) if waits else None
    if waits:
        out["evidence"].append(f"median first maintainer reply {out['median_first_response_hours']}h")

    # ---- buildability + process friction ----------------------------
    try:
        root = {e["name"].lower(): e for e in gh.get(f"/repos/{repo}/contents")}
    except Exception:                                            # noqa: BLE001
        root = {}
    has_contributing = any(n.startswith("contributing") for n in root)
    out["has_contributing"] = has_contributing
    has_tests = any(n in ("test", "tests", "spec", "__tests__", "testdata") for n in root)
    has_ci = False
    has_pr_template = False
    cla = False
    if ".github" in root:
        try:
            ghdir = {e["name"].lower(): e for e in gh.get(f"/repos/{repo}/contents/.github")}
            has_ci = "workflows" in ghdir
            has_pr_template = any("pull_request_template" in n for n in ghdir)
            cla = any("cla" in n for n in ghdir)
        except Exception:                                        # noqa: BLE001
            pass
    out.update(has_tests=has_tests or has_ci, has_ci=has_ci,
               has_pr_template=has_pr_template, cla=cla)
    if has_contributing:
        out["evidence"].append("CONTRIBUTING.md present")
    if has_ci:
        out["evidence"].append("CI workflows present")
    if cla:
        out["evidence"].append("CLA present")
    return out


# ------------------------------------------------------------------ scoring
def _ramp(value, good, bad) -> float:
    """1.0 at `good`, 0.0 at `bad`, linear in between."""
    if value is None:
        return 0.4
    if good == bad:
        return 1.0 if value <= good else 0.0
    lo, hi = min(good, bad), max(good, bad)
    v = min(max(value, lo), hi)
    score = (v - bad) / (good - bad)
    return round(min(max(score, 0.0), 1.0), 3)


def score(info: dict) -> dict:
    """Turn raw signals into 0..1 sub-scores, a percentage and a verdict."""
    if info.get("skip"):
        return {**info, "probability": 0, "subscores": {}, "verdict": f"skip: {info['skip']}"}

    s = {}
    s["responsiveness"] = _ramp(info.get("median_first_response_hours"), 24, 720)
    merged, total = info["external_merged_6mo"], info["external_prs_6mo"]
    rate = merged / total if total else 0.0
    volume = min(merged / 4, 1.0)                 # 4+ outside merges = full marks
    s["external_merges"] = round(0.6 * rate + 0.4 * volume, 3)
    s["freshness"] = _ramp(info["pushed_days"], 3, 60)
    n = len(info.get("claimable_issues") or [])
    s["issue_supply"] = round(min(n / 3, 1.0), 3)
    s["competition"] = _ramp(info.get("open_prs", 0), 2, 40)
    size_ok = _ramp(info["size_kb"], 2_000, 120_000)
    s["buildability"] = round(0.5 * size_ok + (0.5 if info.get("has_tests") else 0.1), 3)
    s["friction"] = round(
        (0.5 if not info.get("cla") else 0.0)
        + (0.25 if info.get("has_contributing") else 0.0)
        + (0.25 if info.get("has_pr_template") else 0.1), 3)

    raw = sum(WEIGHTS[k] * s[k] for k in WEIGHTS)       # 0..100
    probability = round(raw)
    if n == 0:
        probability = min(probability, 55)              # no claimable bug = speculative
    if info["external_merged_6mo"] < 2:
        probability = min(probability, 60)
    verdict = ("excellent" if probability >= 75 else
               "good" if probability >= 60 else
               "risky" if probability >= 45 else "poor")
    return {**info, "subscores": s, "probability": probability, "verdict": verdict}


def rank(gh: GitHub, repos: list[str], log=print) -> list[dict]:
    results = []
    for i, repo in enumerate(repos, 1):
        try:
            info = analyse(gh, repo, log=log)
        except Exception as e:                                     # noqa: BLE001
            log(f"  ! {repo}: {e}")
            continue
        sc = score(info)
        mark = "x" if sc.get("skip") else f"{sc['probability']}%"
        log(f"  [{i}/{len(repos)}] {repo:<45} {mark}")
        results.append(sc)
    results.sort(key=lambda r: (-r["probability"], r.get("stars") or 0))
    return results
