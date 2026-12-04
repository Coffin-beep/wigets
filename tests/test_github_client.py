"""Tests for wigets.github_client (mocked network, demo mode)."""

import os
import tempfile
import unittest
from unittest.mock import patch

from wigets.config import is_valid_github_username
from wigets.github_client import (GitHubError, demo_activity, fetch_activity)


class TestUsernameValidation(unittest.TestCase):
    def test_valid_usernames(self) -> None:
        for name in ("octocat", "a", "a-b", "user123", "Coffin-beep"):
            self.assertTrue(is_valid_github_username(name), name)

    def test_invalid_usernames(self) -> None:
        for name in ("", "-bad", "bad-", "a" * 40, "bad name", "../etc", "a/b"):
            self.assertFalse(is_valid_github_username(name), name)


class TestDemoActivity(unittest.TestCase):
    def test_demo_is_labelled_and_deterministic(self) -> None:
        first = demo_activity("octocat")
        second = demo_activity("octocat")
        self.assertTrue(first.demo)
        self.assertEqual(first.username, "octocat")
        self.assertEqual(first.total_stars, second.total_stars)
        self.assertGreater(len(first.repos), 0)
        self.assertGreater(len(first.events), 0)


class TestFetchActivity(unittest.TestCase):
    def test_empty_username_raises_user_facing_error(self) -> None:
        with self.assertRaises(GitHubError):
            fetch_activity("")

    def test_invalid_username_raises_user_facing_error(self) -> None:
        with self.assertRaises(GitHubError):
            fetch_activity("-bad-")

    def test_fetch_parses_api_responses(self) -> None:
        profile = {"login": "octocat", "html_url": "https://github.com/octocat",
                   "avatar_url": "", "followers": 10, "following": 1,
                   "public_repos": 2}
        repos = [{"name": "hello", "html_url": "https://github.com/octocat/hello",
                  "stargazers_count": 5, "forks_count": 1, "language": "Python",
                  "updated_at": "2026-12-01T00:00:00Z", "description": "hi"}]
        events = [{"type": "PushEvent", "created_at": "2026-12-01T00:00:00Z",
                   "repo": {"name": "octocat/hello"}}]
        responses = iter([profile, repos, events])

        def fake_get_json(_url: str):  # noqa: ANN202 - test double
            return next(responses)

        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"WIGETS_CONFIG_DIR": tmp}):
                with patch("wigets.github_client._get_json", side_effect=fake_get_json):
                    activity = fetch_activity("octocat", use_cache=False)
        self.assertEqual(activity.username, "octocat")
        self.assertEqual(activity.followers, 10)
        self.assertEqual(activity.total_stars, 5)
        self.assertEqual(activity.repos[0].name, "hello")
        self.assertEqual(activity.events[0].type, "PushEvent")
        self.assertFalse(activity.demo)


if __name__ == "__main__":
    unittest.main()
