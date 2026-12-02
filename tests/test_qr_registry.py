import json
import stat
import tempfile
import unittest
from pathlib import Path

from qr_registry import QRRegistry


class QRRegistryTests(unittest.TestCase):
    def test_missing_empty_malformed_and_symlink_registry_all_deny(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ids.json"
            registry = QRRegistry(path)
            identifier = "A" * 43
            self.assertFalse(registry.allows(identifier))
            registry.publish([])
            self.assertFalse(registry.allows(identifier))
            for content in (
                b"not json",
                b'{"version":1,"mode":"layerv","identifiers":["' + identifier.encode() + b'"]}',
                b'{"version":1,"mode":"local","identifiers":[],"page_title":"Private"}',
                b"x" * 20_001,
            ):
                path.write_bytes(content)
                self.assertFalse(registry.allows(identifier))
            target = Path(directory) / "target"
            target.write_text(json.dumps({"version": 1, "mode": "local",
                                          "identifiers": [identifier]}))
            path.unlink()
            path.symlink_to(target)
            self.assertFalse(registry.allows(identifier))

    def test_projection_contains_only_current_opaque_identifiers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ids.json"
            registry = QRRegistry(path)
            first, second = "A" * 43, "B" * 43
            registry.publish([first])
            self.assertTrue(registry.allows(first))
            self.assertFalse(registry.allows(second))
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)
            self.assertEqual(set(json.loads(path.read_text())),
                             {"version", "mode", "identifiers"})
            registry.publish([second])
            self.assertFalse(registry.allows(first))
            self.assertTrue(registry.allows(second))
