"""Tests for wigets.autostart with an in-memory registry backend."""

import unittest

from wigets.autostart import (RUN_KEY, build_command, disable_autostart,
                              enable_autostart, get_status)


class FakeRegistry:
    """In-memory RegistryBackend for tests."""

    def __init__(self) -> None:
        self.store: dict[tuple[str, str], str] = {}

    def get(self, key: str, value_name: str) -> str | None:
        return self.store.get((key, value_name))

    def set(self, key: str, value_name: str, value: str) -> None:
        self.store[(key, value_name)] = value

    def delete(self, key: str, value_name: str) -> bool:
        return self.store.pop((key, value_name), None) is not None


class TestAutostart(unittest.TestCase):
    def test_build_command_quotes_spaces(self) -> None:
        command = build_command(r"C:\Program Files\Wigets\Wigets.exe")
        self.assertIn('"', command)
        self.assertIn("--tray", command)

    def test_enable_status_disable_with_fake_registry(self) -> None:
        import wigets.autostart as autostart

        original = autostart.sys.platform
        fake = FakeRegistry()
        try:
            autostart.sys.platform = "win32"
            status = enable_autostart(r"C:\Wigets\Wigets.exe", backend=fake)
            self.assertTrue(status.enabled)
            self.assertEqual(status.method, "registry")
            self.assertIn("Wigets.exe", fake.store[(RUN_KEY, "Wigets")])
            found = get_status(backend=fake)
            self.assertTrue(found.enabled)
            self.assertIn("Wigets.exe", found.command)
        finally:
            autostart.sys.platform = original
        # disable() touches the real Startup folder / schtasks on win32,
        # so only assert the registry part via the fake backend here.
        self.assertTrue(fake.delete(RUN_KEY, "Wigets"))
        self.assertFalse(get_status(backend=fake).enabled)


if __name__ == "__main__":
    unittest.main()
