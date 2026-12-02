"""Public QR routes reject without allocating request or guest authority."""

from contextlib import nullcontext
from email.message import Message
import os
from pathlib import Path
from types import SimpleNamespace
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("HA_BASE_URL", "http://ha.example")
os.environ.setdefault("HA_TOKEN", "test-ha-token")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")

import server
from pages import PageNotFoundError
from qr_request_store import QRRequestStore


class QRPublicRouteTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db_path = Path(temporary.name) / "qr.sqlite3"
        self.store = QRRequestStore(self.db_path)
        self.identifier = "A" * 43
        self.handler = Mock()
        headers = Message()
        headers.add_header("X-QR-Request-Token", "private-test-token")
        headers.add_header("Origin", "https://demo.duckdns.org:8443")
        self.handler.headers = headers
        self.handler._read_json.return_value = {
            "name": "Visitor", "email": "guest@example.test"}
        self.access = SimpleNamespace(
            mode=lambda: "local", locked=lambda: nullcontext(),
            local_config=lambda: {"hostname": "demo.duckdns.org", "host_port": 8443},
        )
        self.pages = Mock()
        self.pages.load.return_value = {"id": "demo", "access_grants": []}
        self.ha = Mock()
        self.email = Mock()
        self.patchers = [
            patch.object(server, "GUEST_MODE", "local"),
            patch.object(server, "QR_REQUEST_STORE", self.store),
            patch.object(server, "QR_REQUEST_TOKEN", "private-test-token"),
            patch.object(server, "GUEST_ACCESS", self.access),
            patch.object(server, "PAGE_STORE", self.pages),
            patch.object(server, "HA_CLIENT", self.ha),
            patch.object(server, "SMTP_CONFIG_STORE", SimpleNamespace(
                load=lambda: SimpleNamespace(administrator_email="owner@example.test"))),
            patch.object(server, "SMTP_TEST_RECEIPT_STORE", SimpleNamespace(
                recent=lambda _config: True, verified_configuration=lambda _config: True)),
            patch.object(server, "send_email", self.email),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def call(self, identifier=None):
        server.Handler._receive_qr_request(
            self.handler, "/api/qr/requests/" + (identifier or self.identifier))

    def request_count(self):
        with sqlite3.connect(self.db_path) as db:
            return db.execute("SELECT count(*) FROM requests").fetchone()[0]

    def assert_no_side_effects(self):
        self.assertEqual(self.request_count(), 0)
        self.email.assert_not_called()
        self.pages.replace.assert_not_called()
        self.assertEqual(self.ha.mock_calls, [])
        self.pages.load.assert_not_called()
        self.handler._read_json.assert_not_called()

    def test_qr_identifier_is_redacted_from_gateway_log(self):
        handler = object.__new__(server.Handler)
        handler.path = "/api/qr/requests/" + self.identifier
        handler.address_string = lambda: "127.0.0.1"
        handler.log_date_time_string = lambda: "test time"
        handler.stderr_write = Mock()
        handler.log_message('"%s" %s %s',
                            f"POST {handler.path} HTTP/1.1", "202", "-")
        message = handler.stderr_write.call_args.args[0]
        self.assertNotIn(self.identifier, message)
        self.assertIn("/api/qr/requests/[redacted]", message)

    def test_layerv_rejects_before_lookup_or_body_read(self):
        with patch.object(server, "GUEST_MODE", "layerv"):
            self.call()
        self.assert_no_side_effects()
        self.handler._send_json.assert_called_once_with(404, {"error": "not found"})

    def test_app_option_off_rejects_before_lookup_or_body_read(self):
        with patch.object(server, "QR_REQUEST_STORE", None), patch.object(server, "QR_REQUEST_TOKEN", ""):
            self.call()
        self.assert_no_side_effects()
        self.handler._send_json.assert_called_once_with(404, {"error": "not found"})

    def test_mode_switch_rejects_existing_identifier_before_body_read(self):
        identifier = self.store.enable("demo", now=time.time())
        with patch.object(server.GUEST_ACCESS, "mode", return_value="layerv"):
            self.call(identifier)
        self.assert_no_side_effects()

    def test_wrong_listener_token_rejects_before_lookup_or_body_read(self):
        identifier = self.store.enable("demo", now=time.time())
        self.handler.headers.replace_header("X-QR-Request-Token", "wrong")
        self.call(identifier)
        self.assert_no_side_effects()

    def test_no_enabled_pages_rejects_before_body_read(self):
        self.call()
        self.assert_no_side_effects()
        self.handler._send_json.assert_called_once_with(404, {"error": "not found"})

    def test_disabled_or_regenerated_identifier_rejects_without_allocation(self):
        previous = self.store.enable("demo", now=time.time())
        self.store.regenerate("demo", now=time.time())
        self.call(previous)
        self.assert_no_side_effects()
        self.handler._send_json.reset_mock()
        current = self.store.active_identifier("demo")
        self.store.disable("demo", now=time.time())
        self.call(current)
        self.assert_no_side_effects()

    def test_invalid_identifier_rejects_before_body_read(self):
        self.call("bad")
        self.assert_no_side_effects()

    def test_deleted_page_cannot_create_request_or_notify(self):
        identifier = self.store.enable("demo", now=time.time())
        self.pages.load.side_effect = PageNotFoundError("demo")
        self.call(identifier)
        self.assertEqual(self.request_count(), 0)
        self.email.assert_not_called()
        self.pages.replace.assert_not_called()
        self.handler._send_json.assert_called_once_with(404, {"error": "not found"})

    def test_wrong_origin_rejects_before_body_read(self):
        identifier = self.store.enable("demo", now=time.time())
        self.handler.headers.replace_header("Origin", "https://attacker.example")
        self.call(identifier)
        self.assert_no_side_effects()
        self.handler._send_json.assert_called_once_with(403, {"error": "Invalid request origin"})

    def test_submission_stores_pending_and_sends_owner_link_without_grant(self):
        identifier = self.store.enable(
            "demo", now=time.time(), admin_url="http://ha.local/hassio/ingress/access_pages")
        self.call(identifier)
        self.assertEqual(self.request_count(), 1)
        self.email.assert_called_once()
        self.assertIn("http://ha.local/hassio/ingress/access_pages",
                      self.email.call_args.args[3])
        self.assertIn("qr_page=demo", self.email.call_args.args[3])
        self.assertIn("qr_request=req_", self.email.call_args.args[3])
        self.pages.replace.assert_not_called()
        self.handler._send_json.assert_called_once_with(
            server.HTTPStatus.ACCEPTED, {"received": True})


if __name__ == "__main__":
    unittest.main()
