"""GitHub API client (stdlib only).

Module: github_client.py
Description: Fetch a GitHub user's profile, repositories and recent
public events with caching, rate-limit handling and a labelled demo mode.
Usage: from wigets.github_client import fetch_activity

Security (Claude-Skills security standard):
- The optional token comes only from ``GITHUB_TOKEN`` / ``GH_TOKEN``
  environment variables. It is sent as an ``Authorization`` header and
  is never logged, never written to disk and never stored in config.
- The username is validated before it is interpolated into a URL, so
  path traversal / header injection through a crafted username is
  impossible.
- All network calls have a timeout; failures fall back to the on-disk
  cache instead of raising tracebacks into the UI.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from wigets.config import cache_dir, is_valid_github_username

API_BASE = "https://api.github.com"
USER_AGENT = "Wigets/1.0 (+https://github.com/Coffin-beep/wigets)"
CACHE_TTL_SECONDS = 300
REQUEST_TIMEOUT = 10


class GitHubError(RuntimeError):
    """A user-facing GitHub error (no traceback in the UI)."""


@dataclass
class GitHubRepo:
    """One repository summary."""

    name: str
    url: str
    stars: int = 0
    forks: int = 0
    language: str = ""
    updated_at: str = ""
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict."""
        return asdict(self)


@dataclass
class GitHubEvent:
    """One recent public event."""

    type: str
    repo: str
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict."""
        return asdict(self)


@dataclass
class GitHubActivity:
    """Aggregated activity for one user."""

    username: str
    profile_url: str = ""
    avatar_url: str = ""
    followers: int = 0
    following: int = 0
    public_repos: int = 0
    total_stars: int = 0
    repos: list[GitHubRepo] = field(default_factory=list)
    events: list[GitHubEvent] = field(default_factory=list)
    demo: bool = False
    from_cache: bool = False
    fetched_at: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict."""
        data = asdict(self)
        return data


def _token() -> str:
    """Return the GitHub token from the environment (never from config)."""
    return os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", "")


def _get_json(url: str) -> Any:
    """GET ``url`` and decode JSON, raising :class:`GitHubError` on failure."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    token = _token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise GitHubError("user not found (HTTP 404)") from exc
        if exc.code in (403, 429):
            raise GitHubError(
                "GitHub rate limit exceeded (HTTP 403/429); "
                "set GITHUB_TOKEN for a higher limit or wait and retry"
            ) from exc
        raise GitHubError(f"GitHub API error (HTTP {exc.code})") from exc
    except urllib.error.URLError as exc:
        raise GitHubError(f"network error: {exc.reason}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise GitHubError("GitHub API returned an unreadable response") from exc


def _cache_path(username: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9-]", "_", username)
    return cache_dir() / f"github_{safe}.json"


def _read_cache(username: str) -> GitHubActivity | None:
    path = _cache_path(username)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        activity = GitHubActivity(**{k: v for k, v in data.items() if k in GitHubActivity.__dataclass_fields__})
        activity.repos = [GitHubRepo(**r) for r in data.get("repos", [])]
        activity.events = [GitHubEvent(**e) for e in data.get("events", [])]
        activity.from_cache = True
        return activity
    except (OSError, json.JSONDecodeError, TypeError):
        return None


def _write_cache(activity: GitHubActivity) -> None:
    try:
        path = _cache_path(activity.username)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(activity.to_dict(), ensure_ascii=False, indent=2),
                        encoding="utf-8")
    except OSError:
        pass  # Cache is best-effort; never break the widget over it.


def demo_activity(username: str = "demo-user") -> GitHubActivity:
    """Return deterministic, clearly labelled demo data (no network)."""
    return GitHubActivity(
        username=username,
        profile_url=f"https://github.com/{username}",
        avatar_url="",
        followers=128,
        following=42,
        public_repos=17,
        total_stars=342,
        repos=[
            GitHubRepo(name="wigets", url=f"https://github.com/{username}/wigets",
                       stars=56, forks=4, language="Python",
                       updated_at="2026-12-03T10:00:00Z",
                       description="Desktop widgets with autostart for Windows 11"),
            GitHubRepo(name="dotfiles", url=f"https://github.com/{username}/dotfiles",
                       stars=23, forks=2, language="Shell",
                       updated_at="2026-11-28T09:30:00Z",
                       description="Windows 11 + PowerShell setup"),
            GitHubRepo(name="notes-app", url=f"https://github.com/{username}/notes-app",
                       stars=11, forks=1, language="Python",
                       updated_at="2026-11-20T18:45:00Z",
                       description="Offline notes with sync"),
        ],
        events=[
            GitHubEvent(type="PushEvent", repo=f"{username}/wigets",
                        created_at="2026-12-03T10:00:00Z"),
            GitHubEvent(type="PullRequestEvent", repo=f"{username}/wigets",
                        created_at="2026-12-02T15:12:00Z"),
            GitHubEvent(type="StarEvent", repo=f"{username}/dotfiles",
                        created_at="2026-12-01T08:20:00Z"),
        ],
        demo=True,
        fetched_at=time.time(),
    )


def fetch_activity(username: str, *, use_cache: bool = True,
                   max_age: int = CACHE_TTL_SECONDS) -> GitHubActivity:
    """Fetch activity for ``username`` (network, with cache fallback).

    Raises :class:`GitHubError` with a user-facing message when the
    username is invalid, the user does not exist, or the network and
    cache are both unavailable.
    """
    username = username.strip()
    if not username:
        raise GitHubError("GitHub username is empty; set it in Settings or use demo mode")
    if not is_valid_github_username(username):
        raise GitHubError(
            f"invalid GitHub username '{username}': use 1-39 letters, digits or "
            "hyphens, not starting/ending with a hyphen"
        )
    cached = _read_cache(username) if use_cache else None
    if cached is not None and (time.time() - cached.fetched_at) < max_age:
        return cached
    try:
        profile = _get_json(f"{API_BASE}/users/{username}")
        repos_raw = _get_json(f"{API_BASE}/users/{username}/repos?sort=updated&per_page=10")
        events_raw = _get_json(f"{API_BASE}/users/{username}/events/public?per_page=10")
    except GitHubError:
        if cached is not None:
            return cached
        raise
    repos: list[GitHubRepo] = []
    total_stars = 0
    if isinstance(repos_raw, list):
        for item in repos_raw:
            if not isinstance(item, dict):
                continue
            stars = int(item.get("stargazers_count", 0) or 0)
            total_stars += stars
            repos.append(GitHubRepo(
                name=str(item.get("name", "?")),
                url=str(item.get("html_url", "")),
                stars=stars,
                forks=int(item.get("forks_count", 0) or 0),
                language=str(item.get("language") or ""),
                updated_at=str(item.get("updated_at", "")),
                description=str(item.get("description") or ""),
            ))
    events: list[GitHubEvent] = []
    if isinstance(events_raw, list):
        for item in events_raw:
            if not isinstance(item, dict):
                continue
            repo = item.get("repo") or {}
            events.append(GitHubEvent(
                type=str(item.get("type", "Event")),
                repo=str(repo.get("name", "?")) if isinstance(repo, dict) else "?",
                created_at=str(item.get("created_at", "")),
            ))
    activity = GitHubActivity(
        username=str(profile.get("login", username)) if isinstance(profile, dict) else username,
        profile_url=str(profile.get("html_url", f"https://github.com/{username}")) if isinstance(profile, dict) else "",
        avatar_url=str(profile.get("avatar_url", "")) if isinstance(profile, dict) else "",
        followers=int(profile.get("followers", 0) or 0) if isinstance(profile, dict) else 0,
        following=int(profile.get("following", 0) or 0) if isinstance(profile, dict) else 0,
        public_repos=int(profile.get("public_repos", 0) or 0) if isinstance(profile, dict) else len(repos),
        total_stars=total_stars,
        repos=repos[:10],
        events=events[:10],
        fetched_at=time.time(),
    )
    _write_cache(activity)
    return activity
