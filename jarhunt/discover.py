"""Phase 1 — discover candidate repositories.

Mines the repo-discovery sites (Silent Stars first, because it ranks projects
by an *undervalued* score: high activity, low visibility, low PR competition)
and GitHub's own search API, then normalises everything into one candidate
list. Read-only: this module never writes to GitHub.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone

from .gh import GitHub, fetch_text

SILENTSTARS_PROJECTS = "https://silentstars.dev/projects/"
SILENTSTARS_ISSUES = "https://silentstars.dev/first-issues/"
GOODFIRSTISSUE = "https://goodfirstissue.dev"
UPFORGRABS = "https://up-for-grabs.net"

REPO_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")


@dataclass
class Candidate:
    repo: str                      # "owner/name"
    source: str                    # where it came from
    language: str = ""
    description: str = ""
    stars: int | None = None
    signals: list[str] = field(default_factory=list)
    issues: list[dict] = field(default_factory=list)   # {number,title,kind,url}
    hint: str = ""

    def to_dict(self):
        return asdict(self)


def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", html)


def _strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s).strip()


# --------------------------------------------------------------- silentstars
def silentstars_projects(limit: int = 200) -> list[Candidate]:
    """The Silent Stars directory, sorted by undervalued score."""
    html = fetch_text(SILENTSTARS_PROJECTS)
    out: list[Candidate] = []
    seen = set()
    for m in re.finditer(
        r'href="https://github\.com/([^/"]+)/([^/"?]+)\?utm_source=silentstars\.dev"'
        r'[^>]*class="footer-stars"[^>]*>(.*?)</a>', html, re.S):
        owner, name, stars_html = m.group(1), m.group(2), m.group(3)
        repo = f"{owner}/{name}"
        if repo in seen:
            continue
        seen.add(repo)
        digits = re.sub(r"[^\d]", "", _strip_tags(stars_html))
        window = html[max(0, m.start() - 6000):m.start()]
        health = re.findall(r'class="health-value"[^>]*>\s*(\d+)\s*/\s*([A-Za-z ]+?)\s*<', window)
        lang = re.findall(r'class="card-lang"[^>]*>\s*([^<]+?)\s*<', window)
        cand = Candidate(repo=repo, source="silentstars.dev",
                         stars=int(digits) if digits else None)
        if health:
            cand.signals.append(f"health {health[-1][0]}/100 ({health[-1][1].strip().lower()})")
        if lang:
            cand.language = lang[-1].strip()
        out.append(cand)
        if len(out) >= limit:
            break
    return out


def silentstars_first_issues(limit: int = 60) -> list[Candidate]:
    """Silent Stars' "first issues" page: repos with ready-to-take issues."""
    html = fetch_text(SILENTSTARS_ISSUES)
    chunks = html.split('class="fi-head"')[1:]
    out: list[Candidate] = []
    for chunk in chunks:
        repo_m = re.search(r'class="fi-repo"[^>]*>\s*([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\s*<', chunk)
        if not repo_m:
            continue
        lang = re.search(r'class="fi-lang"[^>]*>\s*([^<]+?)\s*<', chunk)
        desc = re.search(r'class="fi-desc"[^>]*>(.*?)</p>', chunk, re.S)
        signals = [_strip_tags(s) for s in re.findall(r'<li[^>]*>(.*?)</li>', chunk.split('class="fi-issues"')[0], re.S)]
        cand = Candidate(repo=repo_m.group(1), source="silentstars.dev/first-issues",
                         language=lang.group(1) if lang else "",
                         description=_clean(_strip_tags(desc.group(1))) if desc else "",
                         signals=[_clean(s) for s in signals if s.strip()])
        for im in re.finditer(
            r'<li class="fi-issue" data-kind="([^"]*)".*?'
            r'href="(https://github\.com/[^"]+?/issues/(\d+))[^"]*"[^>]*>(.*?)</a>'
            r'(?:.*?class="fi-meta"[^>]*>(.*?)</span>)?', chunk, re.S):
            cand.issues.append({
                "number": int(im.group(3)),
                "url": im.group(2),
                "kind": im.group(1),
                "title": _clean(_strip_tags(im.group(4))),
                "meta": _clean(_strip_tags(im.group(5) or "")),
            })
        out.append(cand)
        if len(out) >= limit:
            break
    return out


# ---------------------------------------------------------- other directories
def goodfirstissue(limit: int = 200) -> list[Candidate]:
    html = fetch_text(GOODFIRSTISSUE)
    seen, out = set(), []
    for owner, name in REPO_RE.findall(html):
        repo = f"{owner}/{name}"
        if repo in seen or name in ("site", "issues"):
            continue
        seen.add(repo)
        out.append(Candidate(repo=repo, source="goodfirstissue.dev"))
        if len(out) >= limit:
            break
    return out


def up_for_grabs(limit: int = 100) -> list[Candidate]:
    html = fetch_text(UPFORGRABS)
    seen, out = set(), []
    for owner, name in REPO_RE.findall(html):
        repo = f"{owner}/{name}"
        if repo in seen:
            continue
        seen.add(repo)
        out.append(Candidate(repo=repo, source="up-for-grabs.net"))
        if len(out) >= limit:
            break
    return out


# ------------------------------------------------------------- github search
def _since(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()


def github_issues(gh: GitHub, languages: list[str], per_lang: int = 15) -> list[Candidate]:
    """Open, unassigned bug issues that nobody has claimed yet."""
    out: list[Candidate] = []
    queries = ['label:"good first issue" state:open no:assignee archived:false']
    for lang in languages:
        queries.append(f'label:bug state:open no:assignee archived:false language:{lang}')
    for q in queries:
        for item in gh.search_issues(f"{q} created:>{_since(90)}", per_page=per_lang):
            repo = item["repository_url"].rsplit("/", 2)[-2] + "/" + item["repository_url"].rsplit("/", 1)[-1]
            out.append(Candidate(
                repo=repo, source="github issue search",
                issues=[{"number": item["number"], "url": item["html_url"],
                         "kind": ",".join(l["name"] for l in item.get("labels", [])),
                         "title": item["title"], "meta": f"opened {item['created_at'][:10]}"}]))
    return out


def github_repos(gh: GitHub, languages: list[str], per_lang: int = 15) -> list[Candidate]:
    """Actively maintained, mid-sized repos that ask for outside help."""
    out: list[Candidate] = []
    for lang in languages:
        q = (f"language:{lang} archived:false pushed:>{_since(60)} stars:50..4000 "
             f"good-first-issues:>0")
        for r in gh.search_repos(q, sort="updated", per_page=per_lang):
            out.append(Candidate(repo=r["full_name"], source="github repo search",
                                 language=r.get("language") or "",
                                 description=(r.get("description") or "")[:200],
                                 stars=r.get("stargazers_count")))
    return out


# ------------------------------------------------------------------- driver
def merge(candidates: list[Candidate]) -> list[Candidate]:
    """One entry per repo; sources and issues are merged."""
    by_repo: dict[str, Candidate] = {}
    for c in candidates:
        cur = by_repo.get(c.repo)
        if cur is None:
            by_repo[c.repo] = c
            continue
        if c.source not in cur.source.split(" + "):
            cur.source += " + " + c.source
        cur.language = cur.language or c.language
        cur.description = cur.description or c.description
        cur.stars = cur.stars if cur.stars is not None else c.stars
        for s in c.signals:
            if s not in cur.signals:
                cur.signals.append(s)
        known = {i["number"] for i in cur.issues}
        cur.issues += [i for i in c.issues if i["number"] not in known]
    return list(by_repo.values())


def discover(gh: GitHub, languages: list[str], sources: list[str] | None = None,
             limit: int = 60, log=print) -> list[Candidate]:
    sources = sources or ["silentstars", "github"]
    pool: list[Candidate] = []
    if "silentstars" in sources:
        try:
            c = silentstars_first_issues()
            log(f"  silentstars.dev/first-issues  -> {len(c)} repos with ready issues")
            pool += c
        except Exception as e:                                    # noqa: BLE001
            log(f"  ! silentstars first-issues failed: {e}")
        try:
            c = silentstars_projects(limit=120)
            log(f"  silentstars.dev/projects      -> {len(c)} repos")
            pool += c
        except Exception as e:                                    # noqa: BLE001
            log(f"  ! silentstars projects failed: {e}")
    if "goodfirstissue" in sources:
        try:
            c = goodfirstissue()
            log(f"  goodfirstissue.dev            -> {len(c)} repos")
            pool += c
        except Exception as e:                                    # noqa: BLE001
            log(f"  ! goodfirstissue failed: {e}")
    if "upforgrabs" in sources:
        try:
            c = up_for_grabs()
            log(f"  up-for-grabs.net              -> {len(c)} repos")
            pool += c
        except Exception as e:                                    # noqa: BLE001
            log(f"  ! up-for-grabs failed: {e}")
    if "github" in sources:
        c = github_issues(gh, languages)
        log(f"  github issue search           -> {len(c)} issues")
        pool += c
        c = github_repos(gh, languages)
        log(f"  github repo search            -> {len(c)} repos")
        pool += c

    merged = merge(pool)
    # repos that already hand you an issue outrank bare directory entries
    merged.sort(key=lambda c: (len(c.issues) == 0, -(c.stars or 0)))
    return merged[:limit]
