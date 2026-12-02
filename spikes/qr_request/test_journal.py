"""Non-production failure injection for the QR request design spike."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
import tempfile
import unittest

from email_delivery import guest_invitation_email_content
from invitations import invitation_grant
from pages import PageStore
from journal import RequestJournal


class JournalSpikeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.journal_path = root / "requests.sqlite3"
        self.journal = RequestJournal(self.journal_path)
        self.pages = PageStore(root / "pages")
        self.pages.create({"id": "guest", "title": "Guest", "resources": []})
        self.now = datetime.now(timezone.utc).timestamp()

    def tearDown(self):
        self.temporary.cleanup()

    def test_pending_limit_expiration_and_generation_invalidation(self):
        for index in range(10):
            self.journal.submit_for_test(f"request-{index}", "guest", "qr-1", self.now)
        with self.assertRaises(ValueError):
            self.journal.submit_for_test("overflow", "guest", "qr-1", self.now)
        self.assertEqual(self.journal.reconcile("request-0", grant_exists=False,
            grant_active=False, now=self.now + 86399), "pending")
        self.assertEqual(self.journal.reconcile("request-0", grant_exists=False,
            grant_active=False, now=self.now + 86400), "expired")
        self.assertEqual(self.journal.reconcile("request-1", grant_exists=False,
            grant_active=False, now=self.now, generation_current=False), "invalidated")
        with self.assertRaises(ValueError):
            self.journal.reserve("request-1", "guest", "qr-1", self.now, 3600)

    def test_concurrent_approval_crashes_and_manual_email_retry(self):
        self.journal.submit_for_test("request-1", "guest", "qr-1", self.now)
        with ThreadPoolExecutor(max_workers=8) as pool:
            claims = list(pool.map(lambda _: self.journal.reserve(
                "request-1", "guest", "qr-1", self.now, 3600), range(8)))
        self.assertEqual(sum(is_owner for _, is_owner in claims), 1)
        self.assertEqual(len({grant_id for grant_id, _ in claims}), 1)
        grant_id = claims[0][0]

        # Crash after reservation, before the existing PageStore grant write:
        restarted = RequestJournal(self.journal_path)
        self.assertEqual(restarted.reconcile("request-1", grant_exists=False,
            grant_active=False, now=self.now), "reserved")
        self.assertEqual(restarted.reserve("request-1", "guest", "qr-1",
            self.now, 7200), (grant_id, False))
        self.assertEqual(restarted.row("request-1")["duration_seconds"], 3600)

        # The admin explicitly resumes the reserved operation using the same ID.
        # The production flow would need to serialize this with page revocation.
        link = f"https://local.example/g/guest/{grant_id}/?bootstrap=secret"
        grant = invitation_grant({"qurl_link": link}, grant_id=grant_id,
            secret=secrets.token_urlsafe(16), created_at=datetime.fromtimestamp(self.now, timezone.utc),
            expires_at=datetime.fromtimestamp(self.now, timezone.utc) + timedelta(hours=1),
            label="Visitor", lifetime="1h", one_time_use=False,
            verification_required=False, notifications=None)
        grant["transport"] = "local"
        page = self.pages.load("guest")
        page["access_grants"].append(grant)
        self.pages.replace("guest", page)

        # Crash after PageStore write, before journal acknowledgement.
        restarted = RequestJournal(self.journal_path)
        self.assertEqual(restarted.reconcile("request-1", grant_exists=True,
            grant_active=True, now=self.now, generation_current=False), "approved")
        self.assertEqual(len(self.pages.load("guest")["access_grants"]), 1)
        first = restarted.start_delivery("request-1", grant_active=True, link_available=True)
        self.assertEqual(first[0], grant_id)
        with self.assertRaises(ValueError):
            restarted.start_delivery("request-1", grant_active=True, link_available=True)
        text, html = guest_invitation_email_content(link, verification_required=False)
        self.assertIn(link, text)
        self.assertIn(link, html)

        # SMTP may have accepted before a crash. Retrying may duplicate email,
        # but it retains the grant ID and Message-ID and never creates authority.
        restarted = RequestJournal(self.journal_path)
        restarted.recover_delivery_after_restart("request-1")
        self.assertEqual(restarted.row("request-1")["delivery"], "uncertain")
        self.assertEqual(restarted.start_delivery("request-1", grant_active=True,
            link_available=True), first)
        restarted.accepted_by_smtp("request-1")
        # A deliberate resend after SMTP acceptance is a new message for the
        # same renewable grant. An uncertain crash retry keeps its Message-ID.
        resend = restarted.start_delivery("request-1", grant_active=True,
            link_available=True)
        self.assertEqual(resend[0], grant_id)
        self.assertNotEqual(resend[1], first[1])
        restarted.accepted_by_smtp("request-1")
        self.assertEqual(len(self.pages.load("guest")["access_grants"]), 1)

        self.pages.remove_access_grant("guest", grant_id)
        self.assertEqual(restarted.reconcile("request-1", grant_exists=False,
            grant_active=False, now=self.now), "ended")
        with self.assertRaises(ValueError):
            restarted.start_delivery("request-1", grant_active=False, link_available=True)

    def test_mode_change_invalidates_uncommitted_reservation(self):
        self.journal.submit_for_test("request-1", "guest", "qr-1", self.now)
        self.journal.reserve("request-1", "guest", "qr-1", self.now, 3600)
        self.assertEqual(self.journal.reconcile("request-1", grant_exists=False,
            grant_active=False, now=self.now, local_mode=False), "invalidated")

    def test_detected_backup_rollback_invalidates_restored_requests(self):
        self.journal.submit_for_test("pending", "guest", "old-qr", self.now)
        self.journal.submit_for_test("reserved", "guest", "old-qr", self.now)
        self.journal.reserve("reserved", "guest", "old-qr", self.now, 3600)
        self.journal.invalidate_after_backup_rollback()
        restarted = RequestJournal(self.journal_path)
        for request_id in ("pending", "reserved"):
            self.assertEqual(restarted.row(request_id)["status"], "invalidated")
            with self.assertRaises(ValueError):
                restarted.reserve(request_id, "guest", "old-qr", self.now, 3600)


if __name__ == "__main__":
    unittest.main()
