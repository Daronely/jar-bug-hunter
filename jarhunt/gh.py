"""Tiny GitHub API client. Standard library only, no dependencies."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
UA = "jar-bug-hunter/1.0 (+https://github.com/Daronely/jar-bug-hunter)"


class GitHubError(RuntimeError):
    def __init__(self, status, url, body):
        self.status, self.url, self.body = status, url, body
        super().__init__(f"GitHub {status} for {url}: {body[:200]}")


class GitHub:
    """Minimal REST wrapper with pagination, retries and rate-limit awareness."""

    def __init__(self, token: str | None = None, api: str = API):
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not self.token:
            raise SystemExit(
                "No token. Export GITHUB_TOKEN (a fine-grained PAT with "
                "contents:write + pull_requests:write on your forks)."
            )
        self.api = api
        self.calls = 0
        self.login = None

    # ---------------------------------------------------------------- core
    def _request(self, method, path, params=None, body=None, raw=False, retries=3):
        url = path if path.startswith("http") else f"{self.api}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", UA)
        if data:
            req.add_header("Content-Type", "application/json")
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    self.calls += 1
                    payload = r.read()
                    if raw:
                        return payload
                    return json.loads(payload) if payload else None
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")
                if e.code in (403, 429) and "rate limit" in body.lower() and attempt < retries - 1:
                    wait = int(e.headers.get("Retry-After", 0)) or 30
                    print(f"  ! rate limited, sleeping {wait}s")
                    time.sleep(wait)
                    continue
                if e.code >= 500 and attempt < retries - 1:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise GitHubError(e.code, url, body) from None
            except urllib.error.URLError as e:
                if attempt < retries - 1:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise
        raise GitHubError(0, url, "unreachable")

    def get(self, path, **params):
        return self._request("GET", path, params=params)

    def post(self, path, body):
        return self._request("POST", path, body=body)

    def patch(self, path, body):
        return self._request("PATCH", path, body=body)

    def put(self, path, body):
        return self._request("PUT", path, body=body)

    def paginate(self, path, per_page=100, max_pages=5, **params):
        params = dict(params, per_page=per_page)
        for page in range(1, max_pages + 1):
            batch = self._request("GET", path, params=dict(params, page=page))
            if not batch:
                return
            yield from batch
            if len(batch) < per_page:
                return

    # ------------------------------------------------------------- helpers
    def whoami(self):
        if not self.login:
            self.login = self.get("/user")["login"]
        return self.login

    def rate_limit(self):
        r = self.get("/rate_limit")["resources"]["core"]
        return r["remaining"], r["limit"], r["reset"]

    def search_repos(self, query, sort="updated", order="desc", per_page=30, pages=1):
        out = []
        for page in range(1, pages + 1):
            r = self.get("/search/repositories", q=query, sort=sort, order=order,
                         per_page=per_page, page=page)
            out += r.get("items", [])
            if len(out) >= r.get("total_count", 0):
                break
        return out

    def search_issues(self, query, sort="created", order="desc", per_page=50, pages=1):
        out = []
        for page in range(1, pages + 1):
            r = self.get("/search/issues", q=query, sort=sort, order=order,
                         per_page=per_page, page=page)
            out += r.get("items", [])
            if len(out) >= r.get("total_count", 0):
                break
        return out


def fetch_text(url: str, timeout: int = 40) -> str:
    """Fetch a plain web page (used for the repo-discovery sites)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")
