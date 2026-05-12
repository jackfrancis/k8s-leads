"""Manage a local mirror of kubernetes/community."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

DEFAULT_REMOTE = "https://github.com/kubernetes/community.git"
DEFAULT_CACHE_DIR = Path(os.path.expanduser("~/.cache/k8s-leads/community"))


class Repo:
    def __init__(self, path: Path = DEFAULT_CACHE_DIR, remote: str = DEFAULT_REMOTE):
        self.path = Path(path)
        self.remote = remote

    def ensure(self, fetch: bool = True) -> None:
        """Clone the repo if missing; otherwise (optionally) fetch updates."""
        if not (self.path / ".git").exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                ["git", "clone", self.remote, str(self.path)],
                check=True,
            )
            return
        if fetch:
            subprocess.run(
                ["git", "-C", str(self.path), "fetch", "--prune", "origin"],
                check=True,
            )

    def _run(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.path), *args],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout

    def show_file(self, sha: str, path: str) -> str | None:
        """Return the file contents at a given commit, or None if not present."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.path), "show", f"{sha}:{path}"],
                check=True,
                capture_output=True,
                text=True,
            )
            return result.stdout
        except subprocess.CalledProcessError:
            return None

    def first_parent_sha_before(self, when: str, branch: str = "HEAD") -> str | None:
        """Most recent first-parent commit on/before ISO date string `when`."""
        out = self._run(
            "rev-list",
            "--first-parent",
            "-1",
            f"--before={when}",
            branch,
        ).strip()
        return out or None

    def commit_date(self, sha: str) -> str:
        """ISO author date for the given SHA (YYYY-MM-DD)."""
        return self._run("show", "-s", "--format=%ad", "--date=short", sha).strip()
