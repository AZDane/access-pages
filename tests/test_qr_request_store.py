"""Security invariants of the durable QR request association store."""

import sqlite3
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from qr_request_store import (
    MAX_PENDING_PER_QR,
    QRRequestError,
    QRRequestStore,
    validate_visitor,
)


class QRRequestStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "requests.sqlite3"
        self.store = QRRequestStore(self.path)
        self.now = 1000.0

    def counts(self):
        with sqlite3.connect(self.path) as db:
            return [db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                    for table in ("codes", "requests")]

    def test_disabled_default_and_invalid_identifier_allocate_nothing(self):
        self.assertEqual(self.store.enabled_identifiers(), ())
        self.assertEqual(self.counts(), [0, 0])
        with self.assertRaises(QRRequestError):
            self.store.submit("x" * 43, "Visitor", "visitor@example.test", now=self.now)
        self.assertEqual(self.counts(), [0, 0])
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_enable_is_stable_and_regeneration_invalidates_pending(self):
        first = self.store.enable("demo", now=self.now)
        self.assertEqual(first, self.store.enable("demo", now=self.now + 1))
        request_id, created = self.store.submit(first, "Visitor", "visitor@example.test",
                                                now=self.now)
        self.assertTrue(created)
        second = self.store.regenerate("demo", now=self.now + 2)
        self.assertNotEqual(first, second)
        self.assertEqual(self.store.lookup(first), None)
        self.assertEqual(self.store.enabled_identifiers(), (second,))
        with self.assertRaises(QRRequestError):
            self.store.submit(first, "Another", "another@example.test", now=self.now + 3)
        self.assertEqual(self.store.row(request_id)["status"], "invalidated")
        self.assertEqual(self.store.row(request_id)["visitor_email"], "")
        self.assertEqual(self.counts(), [1, 1])
        self.store.disable("demo", now=self.now + 4)
        self.assertEqual(self.store.enabled_identifiers(), ())
        self.assertEqual(self.counts(), [0, 1])

    def test_duplicate_is_idempotent_and_cap_is_enforced(self):
        identifier = self.store.enable("demo", now=self.now)
        first, created = self.store.submit(identifier, "Guest", "Guest@Example.test",
                                           now=self.now)
        self.assertTrue(created)
        duplicate, created = self.store.submit(identifier, "Other name", "guest@example.test",
                                               now=self.now + 1)
        self.assertEqual(first, duplicate)
        self.assertFalse(created)
        for index in range(1, MAX_PENDING_PER_QR):
            self.store.submit(identifier, "Guest", f"guest{index}@example.test",
                              now=self.now + index)
        with self.assertRaisesRegex(QRRequestError, "limit"):
            self.store.submit(identifier, "Extra", "extra@example.test", now=self.now + 20)
        self.assertEqual(self.counts(), [1, MAX_PENDING_PER_QR])
        self.assertTrue(self.store.deny(first, page_id="demo", now=self.now + 21))
        self.assertFalse(self.store.deny(first, page_id="demo", now=self.now + 21))
        self.store.submit(identifier, "Extra", "extra@example.test", now=self.now + 22)
        self.assertEqual(self.store.row(first)["visitor_name"], "")

    def test_pending_expires_after_24_hours_without_extension_on_restart(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)
        restarted = QRRequestStore(self.path)
        self.assertEqual(len(restarted.pending("demo", now=self.now + 86399)), 1)
        self.assertEqual(restarted.pending("demo", now=self.now + 86400), [])
        self.assertEqual(restarted.row(request_id)["status"], "expired")
        self.assertEqual(restarted.row(request_id)["visitor_email"], "")

    def test_idle_housekeeping_expires_and_purges_visitor_claims(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)
        self.store.housekeeping(now=self.now + 86400)
        self.assertEqual(self.store.row(request_id)["status"], "expired")
        self.assertEqual(self.store.row(request_id)["visitor_email"], "")
        self.store.housekeeping(now=self.now + 8 * 86400)
        self.assertIsNone(self.store.row(request_id))

    def test_closed_records_are_purged_and_missing_store_fails_closed(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)
        self.store.deny(request_id, page_id="demo", now=self.now + 1)
        self.store.submit(identifier, "Guest", "new@example.test",
                          now=self.now + 1 + 7 * 86400)
        self.assertIsNone(self.store.row(request_id))
        self.path.unlink()
        with self.assertRaises(sqlite3.OperationalError):
            self.store.submit(identifier, "Guest", "again@example.test",
                              now=self.now + 2 + 7 * 86400)
        self.assertFalse(self.path.exists())

    def test_concurrent_reservation_creates_one_grant_association(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)

        def reserve():
            return self.store.reserve(request_id, page_id="demo", identifier=identifier,
                                      duration_seconds=3600, recipient_email="owner-confirmed@example.test",
                                      now=self.now + 1)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _index: reserve(), range(2)))
        self.assertEqual(results[0][0], results[1][0])
        self.assertEqual(sorted(result[1] for result in results), [False, True])
        self.assertEqual(self.store.row(request_id)["grant_id"], results[0][0])
        self.assertEqual(self.store.row(request_id)["recipient_email"], "owner-confirmed@example.test")
        self.assertEqual(self.store.unsettled_associations()[0]["grant_id"], results[0][0])
        with self.assertRaisesRegex(QRRequestError, "details"):
            self.store.reserve(request_id, page_id="demo", identifier=identifier,
                               duration_seconds=7200, recipient_email="owner-confirmed@example.test",
                               now=self.now + 1)
        with self.assertRaisesRegex(QRRequestError, "details"):
            self.store.reserve(request_id, page_id="demo", identifier=identifier,
                               duration_seconds=3600, recipient_email="changed@example.test",
                               now=self.now + 1)
        self.assertEqual(self.store.reconcile(
            request_id, grant_exists=False, grant_active=False,
            current_identifier=identifier, local_mode=True, now=self.now + 2,
        ), "reserved")
        self.assertEqual(self.store.reconcile(
            request_id, grant_exists=True, grant_active=True,
            current_identifier=identifier, local_mode=True, now=self.now + 3,
        ), "approved")
        with self.assertRaises(QRRequestError):
            reserve()
        self.assertEqual(self.store.reconcile(
            request_id, grant_exists=False, grant_active=False,
            current_identifier=identifier, local_mode=True, now=self.now + 4,
        ), "ended")
        self.assertEqual(self.store.unsettled_associations(), [])

    def test_disable_or_rollback_does_not_restore_approved_grant(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)
        self.store.reserve(request_id, page_id="demo", identifier=identifier,
                           duration_seconds=3600, recipient_email="guest@example.test",
                           now=self.now + 1)
        self.store.reconcile(request_id, grant_exists=True, grant_active=True,
                             current_identifier=identifier, local_mode=True,
                             now=self.now + 2)
        self.store.disable("demo", now=self.now + 3)
        self.assertEqual(self.store.row(request_id)["status"], "approved")
        self.store.invalidate_all_after_rollback(now=self.now + 4)
        self.assertEqual(self.store.enabled_identifiers(), ())
        self.assertEqual(self.store.row(request_id)["status"], "approved")
        # PageStore's independent rollback fence revokes actual grants. The
        # request journal must recognize that, never re-authorize the row.
        self.assertEqual(self.store.reconcile(
            request_id, grant_exists=False, grant_active=False,
            current_identifier=None, local_mode=True, now=self.now + 3,
        ), "ended")

    def test_delivery_retry_reuses_grant_and_uncertain_message_id(self):
        identifier = self.store.enable("demo", now=self.now)
        request_id, _ = self.store.submit(identifier, "Guest", "guest@example.test",
                                          now=self.now)
        grant_id, _ = self.store.reserve(request_id, page_id="demo",
                                          identifier=identifier,
                                          duration_seconds=3600,
                                          recipient_email="guest@example.test", now=self.now + 1)
        with self.assertRaises(QRRequestError):
            self.store.start_delivery(request_id, grant_active=True,
                                      link_available=True)
        self.store.reconcile(request_id, grant_exists=True, grant_active=True,
                             current_identifier=identifier, local_mode=True,
                             now=self.now + 2)
        first_grant, first_message = self.store.start_delivery(
            request_id, grant_active=True, link_available=True)
        self.assertEqual(first_grant, grant_id)
        self.store.delivery_result(request_id, accepted=False)
        second_grant, second_message = self.store.start_delivery(
            request_id, grant_active=True, link_available=True)
        self.assertEqual(second_grant, grant_id)
        self.assertNotEqual(first_message, second_message)
        self.store.recover_interrupted_delivery()
        third_grant, uncertain_message = self.store.start_delivery(
            request_id, grant_active=True, link_available=True)
        self.assertEqual(third_grant, grant_id)
        self.assertEqual(uncertain_message, second_message)
        self.store.delivery_result(request_id, accepted=True)
        with self.assertRaises(QRRequestError):
            self.store.start_delivery(request_id, grant_active=True,
                                      link_available=True)
        self.store.reconcile(request_id, grant_exists=False, grant_active=False,
                             current_identifier=identifier, local_mode=True,
                             now=self.now + 3)
        with self.assertRaises(QRRequestError):
            self.store.start_delivery(request_id, grant_active=False,
                                      link_available=True)

    def test_notification_budget_and_restart_do_not_repeat_admin_email(self):
        identifier = self.store.enable("demo", now=self.now)
        for index in range(12):
            request_id, _ = self.store.submit(
                identifier, "Guest", f"guest{index}@example.test",
                now=self.now + index,
            )
            self.assertTrue(self.store.claim_notification(request_id, now=self.now + index))
            self.assertFalse(self.store.claim_notification(request_id, now=self.now + index))
            self.store.deny(request_id, page_id="demo", now=self.now + index)
        request_id, _ = self.store.submit(
            identifier, "Guest", "extra@example.test", now=self.now + 13,
        )
        self.assertFalse(self.store.claim_notification(request_id, now=self.now + 13))
        self.assertEqual(self.store.row(request_id)["notification"], "budgeted")

        self.store.disable("demo", now=self.now + 14)
        identifier = self.store.enable("demo", now=self.now + 15)
        request_id, _ = self.store.submit(
            identifier, "Guest", "new@example.test", now=self.now + 15,
        )
        self.assertTrue(self.store.claim_notification(request_id, now=self.now + 15))
        restarted = QRRequestStore(self.path)
        restarted.recover_interrupted_notifications()
        self.assertEqual(restarted.row(request_id)["notification"], "uncertain")
        self.assertFalse(restarted.claim_notification(request_id, now=self.now + 16))

    def test_visitor_claims_are_bounded_and_control_characters_rejected(self):
        for name, email in (("", "valid@example.test"),
                            ("A\nB", "valid@example.test"),
                            ("A\u202eB", "valid@example.test"),
                            ("A" * 81, "valid@example.test"),
                            ("Guest", "invalid"),
                            ("Guest", "a,b@example.test"),
                            ("Guest", "a@example..test")):
            with self.subTest(name=name, email=email), self.assertRaises(QRRequestError):
                validate_visitor(name, email)
