"""Tests for wigets.config (stdlib unittest, no network, no GUI)."""

import json
import tempfile
import unittest
from pathlib import Path

from wigets.config import (ConfigError, default_config, load_config, parse_config,
                           save_config, validate_config)


class TestConfig(unittest.TestCase):
    def test_default_config_is_valid(self) -> None:
        self.assertEqual(validate_config(default_config()), [])

    def test_parse_sound(self) -> None:
        data = json.loads(Path("tools/assets/sound_config.json").read_text(encoding="utf-8"))
        config = parse_config(data)
        self.assertEqual(len(config.widgets), 5)
        self.assertEqual(validate_config(config), [])

    def test_parse_flawed_has_findings(self) -> None:
        data = json.loads(Path("tools/assets/flawed_config.json").read_text(encoding="utf-8"))
        config = parse_config(data)
        findings = validate_config(config)
        self.assertGreaterEqual(len(findings), 4)
        fields = {f.field for f in findings}
        self.assertIn("theme", fields)
        self.assertIn("opacity", fields)
        for finding in findings:
            self.assertTrue(finding.fix, "every finding needs a fix")

    def test_parse_malformed_raises_config_error(self) -> None:
        with self.assertRaises(ConfigError):
            parse_config(["not", "a", "dict"])

    def test_load_missing_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = load_config(Path(tmp) / "missing.json")
            self.assertEqual(config.theme, "dark")

    def test_load_malformed_backs_up_and_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{oops", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)
            self.assertTrue((Path(tmp) / "config.json.bak").exists())

    def test_save_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            config = default_config()
            config.ensure_widget("github").settings["username"] = "octocat"
            save_config(config, path)
            loaded = load_config(path)
            self.assertEqual(loaded.widget("github").settings["username"], "octocat")
            self.assertEqual(validate_config(loaded), [])

    def test_duplicate_widget_id_is_a_finding(self) -> None:
        config = default_config()
        config.widgets.append(config.widgets[0])
        findings = validate_config(config)
        self.assertTrue(any("duplicate" in f.rule for f in findings))


if __name__ == "__main__":
    unittest.main()
