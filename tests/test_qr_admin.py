"""Approval and delivery use PageStore authority and one reserved grant ID."""

import os
import secrets
import sqlite3
import tempfile
import time
import unittest
from contextlib import nullcontext
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from unittest.mock import Mock

from email_delivery import EmailConfigError, guest_invitation_email_content
from invitations import invitation_grant
from qr_admin import _approve, _retry_email, handle_get
from qr_request_store import QRRequestError, QRRequestStore

os.environ.setdefault("HA_BASE_URL", "http://ha.example")
os.environ.setdefault("HA_TOKEN", "test-ha-token")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")
from server import parse_qurl_lifetime, parse_time, qr_admin_panel_url, utc_now


class FakePages:
    def __init__(self):
        self.page = {"id": "demo", "access_grants": []}
        self.replace_count = 0
        self.crash_after_replace = False

    def load(self, page_id):
        assert page_id == "demo"
        return {**self.page, "access_grants": list(self.page["access_grants"])}

    def replace(self, page_id, page):
        assert page_id == "demo"
        self.page = page
        self.replace_count += 1
        if self.crash_after_replace:
            self.crash_after_replace = False
            raise SystemExit("forced crash after durable PageStore write")


class QRApprovalTests(unittest.TestCase):
    def test_admin_link_requires_same_origin_ingress_browser(self):
        self.assertEqual(qr_admin_panel_url(
            "https://ha.example:8123", "/app/d3aed051_access_pages",
            "https://ha.example:8123", "same-origin", "d3aed051_access_pages"),
            "https://ha.example:8123/app/d3aed051_access_pages")
        self.assertEqual(qr_admin_panel_url(
            "https://ha.example:8123", "/hassio/ingress/d3aed051_access_pages",
            "https://ha.example:8123", "same-origin", "d3aed051_access_pages"),
            "https://ha.example:8123/hassio/ingress/d3aed051_access_pages")
        self.assertEqual(qr_admin_panel_url(
            "http://accesspages-qr.duckdns.org", "/app/local_access_pages_qr_trial",
            "http://accesspages-qr.duckdns.org", None, "local_access_pages_qr_trial"),
            "http://accesspages-qr.duckdns.org/app/local_access_pages_qr_trial")
        for origin, path, header, site, slug in (
            ("https://attacker.example", "/app/access_pages", "https://ha.example", "same-origin", "access_pages"),
            ("https://attacker.example", "/app/access_pages", "https://attacker.example", "cross-site", "access_pages"),
            ("https://ha.example/other", "/app/access_pages", "https://ha.example/other", "same-origin", "access_pages"),
            ("https://ha.example\r\nHost:evil", "/app/access_pages", "https://ha.example\r\nHost:evil", "same-origin", "access_pages"),
            ("https://ha.example", "/app/access_pages", "https://ha.example", "same-origin", "../bad"),
            ("https://ha.example", "/api/hassio_ingress/token", "https://ha.example", "same-origin", "access_pages"),
            ("https://ha.example", "/app/access_pages", None, None, "access_pages"),
            ("https://ha.example", "/app/access_pages", "https://ha.example", "cross-site", "access_pages"),
        ):
            with self.subTest(origin=origin):
                with self.assertRaises(ValueError):
                    qr_admin_panel_url(origin, path, header, site, slug)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store = QRRequestStore(Path(temporary.name) / "qr.sqlite3")
        self.identifier = self.store.enable("demo", now=time.time(),
                                            admin_url="http://ha.local/hassio/ingress/test")
        self.request_id, _ = self.store.submit(
            self.identifier, "Visitor", "guest@example.test", now=time.time())
        self.pages = FakePages()
        self.handler = Mock()
        self.sent = []
        self.fail_next = False

        def send_email(_config, recipient, _subject, _text, **kwargs):
            self.sent.append((recipient, kwargs.get("message_id")))
            if self.fail_next:
                self.fail_next = False
                raise EmailConfigError("SMTP failed")

        self.runtime = SimpleNamespace(
            QR_REQUEST_STORE=self.store,
            PAGE_STORE=self.pages,
            SMTP_SETTINGS_LOCK=Lock(),
            SMTP_CONFIG_STORE=SimpleNamespace(load=lambda: object()),
            SMTP_TEST_RECEIPT_STORE=SimpleNamespace(
                recent=lambda _config: True,
                verified_configuration=lambda _config: True),
            ACTIVITY_STORE=SimpleNamespace(register_guest=Mock()),
            GUEST_ACCESS=SimpleNamespace(local_config=lambda: {
                "hostname": "demo.duckdns.org", "host_port": 8443}),
            parse_qurl_lifetime=parse_qurl_lifetime,
            parse_time=parse_time, utc_now=utc_now,
            invitation_grant=invitation_grant,
            guest_invitation_email_content=guest_invitation_email_content,
            send_email=send_email,
            secrets=secrets, sqlite3=sqlite3, time=time,
            EmailConfigError=EmailConfigError, QRRequestError=QRRequestError,
            audit=Mock(),
        )
        self.approval = {"request_id": self.request_id, "lifetime": "8h",
                         "label": "Visitor", "recipient_email": "guest@example.test"}

    def test_repeat_approval_never_creates_or_sends_a_second_grant(self):
        _approve(self.handler, self.runtime, "demo", self.approval)
        first = self.pages.page["access_grants"][0]
        self.assertEqual(self.pages.replace_count, 1)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.store.row(self.request_id)["delivery"], "accepted")
        _approve(self.handler, self.runtime, "demo", self.approval)
        self.assertEqual(self.pages.replace_count, 1)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.pages.page["access_grants"][0]["id"], first["id"])

    def test_repeat_approval_with_changed_details_reports_existing_grant(self):
        _approve(self.handler, self.runtime, "demo", self.approval)
        for field, changed in (("recipient_email", "other@example.test"),
                               ("lifetime", "6h"), ("label", "Another guest")):
            with self.subTest(field=field):
                payload = {**self.approval, field: changed}
                with self.assertRaisesRegex(QRRequestError, "already created a guest"):
                    _approve(self.handler, self.runtime, "demo", payload)
        self.assertEqual(self.pages.replace_count, 1)
        self.assertEqual(len(self.sent), 1)

    def test_crash_after_grant_write_recovers_same_grant_without_autosend(self):
        self.pages.crash_after_replace = True
        with self.assertRaises(SystemExit):
            _approve(self.handler, self.runtime, "demo", self.approval)
        grant_id = self.pages.page["access_grants"][0]["id"]
        self.assertEqual(self.store.row(self.request_id)["status"], "reserved")
        _approve(self.handler, self.runtime, "demo", self.approval)
        self.assertEqual(self.store.row(self.request_id)["status"], "approved")
        self.assertEqual(self.pages.replace_count, 1)
        self.assertEqual(self.sent, [])
        _retry_email(self.handler, self.runtime, "demo", {"request_id": self.request_id})
        self.assertEqual(self.pages.page["access_grants"][0]["id"], grant_id)
        self.assertEqual(len(self.sent), 1)

    def test_failed_email_retry_uses_same_active_grant(self):
        self.fail_next = True
        _approve(self.handler, self.runtime, "demo", self.approval)
        grant_id = self.pages.page["access_grants"][0]["id"]
        self.assertEqual(self.store.row(self.request_id)["delivery"], "failed")
        _retry_email(self.handler, self.runtime, "demo", {"request_id": self.request_id})
        self.assertEqual(self.pages.replace_count, 1)
        self.assertEqual(self.pages.page["access_grants"][0]["id"], grant_id)
        self.assertNotEqual(self.sent[0][1], self.sent[1][1])
        self.assertEqual(self.store.row(self.request_id)["delivery"], "accepted")
        with self.assertRaises(QRRequestError):
            _retry_email(self.handler, self.runtime, "demo", {"request_id": self.request_id})

    def test_revoked_or_expired_grant_cannot_be_resent(self):
        _approve(self.handler, self.runtime, "demo", self.approval)
        self.pages.page["access_grants"] = []
        with self.assertRaises(QRRequestError):
            _retry_email(self.handler, self.runtime, "demo", {"request_id": self.request_id})
        self.assertEqual(self.store.row(self.request_id)["status"], "ended")
        self.assertEqual(len(self.sent), 1)

    def test_owner_corrected_email_is_persisted_for_failed_delivery_retry(self):
        self.approval["recipient_email"] = "corrected@example.test"
        self.fail_next = True
        _approve(self.handler, self.runtime, "demo", self.approval)
        self.assertEqual(self.store.row(self.request_id)["visitor_email"], "guest@example.test")
        self.assertEqual(self.store.row(self.request_id)["recipient_email"], "corrected@example.test")
        self.assertEqual(self.sent[0][0], "corrected@example.test")
        _retry_email(self.handler, self.runtime, "demo", {"request_id": self.request_id})
        self.assertEqual(self.sent[1][0], "corrected@example.test")
        self.assertEqual(self.pages.replace_count, 1)

    def test_invalid_owner_recipient_cannot_reserve_or_create_a_grant(self):
        for recipient in (None, "not-an-email", "guest@example.test\r\nBcc: attacker@example.test"):
            with self.subTest(recipient=recipient):
                self.approval["recipient_email"] = recipient
                with self.assertRaises(QRRequestError):
                    _approve(self.handler, self.runtime, "demo", self.approval)
                self.assertEqual(self.store.row(self.request_id)["status"], "pending")
                self.assertEqual(self.pages.replace_count, 0)
                self.assertEqual(self.sent, [])

    def test_qr_enablement_waits_for_local_https_configuration(self):
        self.store.disable("demo", now=time.time())
        self.handler._require_admin.return_value = True
        self.handler._load_page.return_value = self.pages.load("demo")
        self.runtime.GUEST_MODE = "local"
        self.runtime.GUEST_ACCESS = SimpleNamespace(
            mode=lambda: "local",
            local_config=lambda: (_ for _ in ()).throw(FileNotFoundError()))
        self.runtime.page_action_lock = lambda _page_id: nullcontext()

        self.assertTrue(handle_get(self.handler, "/api/admin/pages/demo/qr-requests", self.runtime))
        status, payload = self.handler._send_json.call_args.args
        self.assertEqual(status, 200)
        self.assertFalse(payload["enabled"])
        self.assertTrue(payload["smtp_ready"])
        self.assertFalse(payload["local_ready"])
        self.assertFalse(payload["enablement_ready"])

    def test_app_option_off_explains_why_qr_cannot_be_enabled(self):
        self.runtime.GUEST_MODE = "local"
        self.runtime.GUEST_ACCESS.mode = lambda: "local"
        self.runtime.QR_REQUEST_STORE = None
        self.handler._require_admin.return_value = True
        self.assertTrue(handle_get(self.handler, "/api/admin/pages/demo/qr-requests", self.runtime))
        self.handler._send_json.assert_called_once_with(200, {"available": False})
        self.handler._load_page.assert_not_called()


if __name__ == "__main__":
    unittest.main()
