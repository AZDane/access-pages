"""Keep App release headings compatible with Home Assistant update notes."""

import re
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1] / "homeassistant-app"


class HomeAssistantChangelogTests(unittest.TestCase):
    def test_version_headings_are_bare_and_latest_matches_config(self):
        # Core 2026.11.0 matches `^#* {latest_version}\n`. If the heading
        # includes a title, its update entity returns the entire changelog.
        changelog = (APP_DIR / "CHANGELOG.md").read_text()
        headings = re.findall(r"^## (.+)$", changelog, re.MULTILINE)
        self.assertTrue(headings)
        for heading in headings:
            with self.subTest(heading=heading):
                self.assertRegex(heading, r"^\d+\.\d+\.\d+$")
        config = (APP_DIR / "config.yaml").read_text()
        version = re.search(r'^version: "([^"]+)"$', config, re.MULTILINE)
        self.assertIsNotNone(version)
        self.assertEqual(headings[0], version.group(1))


if __name__ == "__main__":
    unittest.main()
