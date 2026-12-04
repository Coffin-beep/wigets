"""Contract tests for the CLI tools (output standard: exit 0/1/2, no traceback)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_tool(tool: str, *args: str) -> subprocess.CompletedProcess:
    """Run a tool and return the completed process."""
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / tool), *args],
        capture_output=True, text=True, timeout=60, cwd=str(ROOT),
    )


class TestConfigValidatorContract(unittest.TestCase):
    def test_sound_exits_0(self) -> None:
        result = run_tool("config_validator.py", "tools/assets/sound_config.json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_flawed_exits_1(self) -> None:
        result = run_tool("config_validator.py", "tools/assets/flawed_config.json")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FIX", result.stdout)

    def test_malformed_exits_2(self) -> None:
        result = run_tool("config_validator.py", "tools/assets/malformed_config.json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("BLOCKED", result.stderr)

    def test_json_format_parses(self) -> None:
        result = run_tool("config_validator.py", "tools/assets/sound_config.json",
                          "--format", "json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["verdict"], "PASS")

    def test_missing_file_exits_2(self) -> None:
        result = run_tool("config_validator.py", "tools/assets/nope.json")
        self.assertEqual(result.returncode, 2)

    def test_help_exits_0(self) -> None:
        result = run_tool("config_validator.py", "--help")
        self.assertEqual(result.returncode, 0)


class TestGitHubActivityContract(unittest.TestCase):
    def test_demo_exits_0(self) -> None:
        result = run_tool("github_activity.py", "--demo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("DEMO DATA", result.stdout)
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_demo_json_parses(self) -> None:
        result = run_tool("github_activity.py", "--demo", "--format", "json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["activity"]["demo"])

    def test_invalid_username_exits_2(self) -> None:
        result = run_tool("github_activity.py", "--username=-bad-name-")
        self.assertEqual(result.returncode, 2)
        self.assertIn("BLOCKED", result.stderr)

    def test_missing_username_exits_2(self) -> None:
        result = run_tool("github_activity.py")
        self.assertEqual(result.returncode, 2)

    def test_help_exits_0(self) -> None:
        result = run_tool("github_activity.py", "--help")
        self.assertEqual(result.returncode, 0)


class TestOtherTools(unittest.TestCase):
    def test_autostart_status_runs(self) -> None:
        result = run_tool("autostart_manager.py", "status", "--format", "json")
        self.assertIn(result.returncode, (0, 1), result.stdout + result.stderr)
        json.loads(result.stdout)  # must parse as JSON
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_doctor_runs_without_traceback(self) -> None:
        result = run_tool("widget_doctor.py", "--no-network", "--format", "json")
        self.assertIn(result.returncode, (0, 1), result.stdout + result.stderr)
        json.loads(result.stdout)
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_all_tools_help_exits_0(self) -> None:
        for tool in ("autostart_manager.py", "widget_doctor.py"):
            result = run_tool(tool, "--help")
            self.assertEqual(result.returncode, 0, tool)


class TestContractFile(unittest.TestCase):
    def test_contract_runs_match_reality(self) -> None:
        contract = json.loads((ROOT / "tools" / "assets" / "contract.json").read_text(encoding="utf-8"))
        for run in contract["runs"]:
            result = run_tool(run["tool"], *run["args"])
            self.assertEqual(result.returncode, run["exit"],
                             f"{run['tool']} {run['args']}: {result.stdout} {result.stderr}")
            if run.get("json"):
                json.loads(result.stdout)
            self.assertNotIn("Traceback", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
