"""Phase 3 — fork a repository and set up a working copy."""
from __future__ import annotations

import os
import subprocess
import time

from .gh import GitHub


def _run(cmd: list[str], cwd: str | None = None, check: bool = True):
    return subprocess.run(cmd, cwd=cwd, check=check, text=True,
                          capture_output=True)


def fork(gh: GitHub, repo: str, workspace: str = "./work", log=print) -> dict:
    """Fork `owner/name` into the authenticated account and clone it.

    Returns the paths and remotes an agent needs for the next phases.
    """
    login = gh.whoami()
    upstream = gh.get(f"/repos/{repo}")
    fork_name = repo.split("/")[1]

    try:
        fork_obj = gh.get(f"/repos/{login}/{fork_name}")
        log(f"  fork already exists: {fork_obj['full_name']}")
    except Exception:                                              # noqa: BLE001
        log(f"  forking {repo} -> {login}/{fork_name}")
        fork_obj = gh.post(f"/repos/{repo}/forks", {})
        for _ in range(20):                                        # forks are async
            time.sleep(3)
            try:
                fork_obj = gh.get(f"/repos/{login}/{fork_name}")
                break
            except Exception:                                      # noqa: BLE001
                continue

    os.makedirs(workspace, exist_ok=True)
    path = os.path.abspath(os.path.join(workspace, fork_name))
    token = gh.token
    if not os.path.isdir(os.path.join(path, ".git")):
        log(f"  cloning into {path}")
        _run(["git", "clone", f"https://x-access-token:{token}@github.com/{login}/{fork_name}.git",
              path])
    else:
        log(f"  reusing existing clone at {path}")

    remotes = _run(["git", "remote"], cwd=path).stdout.split()
    if "upstream" not in remotes:
        _run(["git", "remote", "add", "upstream", upstream["clone_url"]], cwd=path)
    _run(["git", "fetch", "upstream", "--quiet"], cwd=path, check=False)

    return {
        "repo": repo,
        "fork": f"{login}/{fork_name}",
        "path": path,
        "default_branch": upstream["default_branch"],
        "clone_url": fork_obj["clone_url"],
        "upstream_url": upstream["clone_url"],
    }


def branch(path: str, name: str, base: str = "upstream/main", log=print) -> str:
    """Create and check out a fix branch on top of the upstream default branch."""
    _run(["git", "fetch", "upstream", "--quiet"], cwd=path, check=False)
    _run(["git", "checkout", "-B", name, base], cwd=path)
    log(f"  on branch {name} (base {base})")
    return name


def commit_and_push(path: str, message: str, branch_name: str, log=print) -> None:
    _run(["git", "add", "-A"], cwd=path)
    _run(["git", "commit", "-m", message], cwd=path)
    _run(["git", "push", "-u", "origin", branch_name], cwd=path)
    log(f"  pushed {branch_name}")
