"""Layout-only persistence keeps current guest authority and rolls back publish failures."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("HA_BASE_URL", "http://ha.example")
os.environ.setdefault("HA_TOKEN", "test-ha-token")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")

import admin
from pages import PageStore, page_admin_view
import server


class LayoutRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = PageStore(Path(self.temp.name))
        self.page = self.store.create({
            "id": "room", "title": "Room", "description": "Welcome", "columns": "2",
            "resources": [{"id": name, "name": name, "entity_id": "switch." + name,
                           "domain": "switch", "actions": [{"id": "turn_on", "service": "turn_on", "name": "On"}]}
                          for name in ("one", "two")],
        })
        view = page_admin_view(self.page)
        self.payload = {"expected": {key: view[key] for key in (
            "resources", "group_by_area", "columns", "compact_cards",
        )}, "order": ["two", "one"], "columns": "3", "compact_cards": True}
        self.responses = []
        self.handler = Mock()
        self.handler._require_admin.return_value = True
        self.handler._send_json.side_effect = lambda *args: self.responses.append(args)

    def post(self, publisher):
        with patch.object(server, "PAGE_STORE", self.store), patch.object(server, "POLICY_PUBLISHER", publisher):
            admin.handle_post(self.handler, "/api/admin/pages/room/layout", self.payload, server.RUNTIME)

    def test_publish_failure_restores_page(self):
        publisher = Mock()
        publisher.publish.side_effect = server.PolicyPublishError("Not available")
        self.post(publisher)
        self.assertEqual(self.responses[0][0], 502)
        self.assertEqual(self.store.load("room"), self.page)

    def test_preserves_unrelated_concurrent_edits_and_guest_grants(self):
        latest = copy.deepcopy(self.page)
        latest["description"] = "New welcome"
        latest["access_grants"] = [{"id": "grant_aaaaaaaaaaaaaaaa", "token_hash": "a" * 64,
            "credential_flow": "bootstrap-v1", "transport": "local",
            "created_at": "2026-12-20T00:00:00Z", "expires_at": "2026-12-25T00:00:00Z"}]
        self.store.replace("room", latest)
        before = self.store.load("room")
        publisher = Mock()
        self.post(publisher)
        self.assertEqual(self.responses[0][0], 200)
        saved = self.store.load("room")
        self.assertEqual(saved["access_grants"], before["access_grants"])
        self.assertEqual(saved["description"], "New welcome")
        self.assertEqual([resource["id"] for resource in saved["resources"]], ["two", "one"])
        publisher.publish.assert_called_once_with(saved)

    def test_permission_change_conflicts_without_publishing(self):
        latest = copy.deepcopy(self.page)
        latest["resources"][0]["actions"] = [{"id": "turn_off", "service": "turn_off", "name": "Off"}]
        self.store.replace("room", latest)
        publisher = Mock()
        self.post(publisher)
        self.assertEqual(self.responses[0][0], 409)
        publisher.prepare.assert_not_called()
        publisher.publish.assert_not_called()
