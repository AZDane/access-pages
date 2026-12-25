"""Schedule boundaries and durable recovery using real stores, fake transports."""
from contextlib import nullcontext
from datetime import date, datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from activity import GuestActivityStore
from email_delivery import EmailConfigError, VerificationRecipientStore
from guest_access import GuestAccessState
from invitations import grant_window_open
from layerv import BrokerLayerVClient, LayerVError
from pages import PageStore
from schedules import ScheduleStore, Scheduler, occurrence_window, schedule_mode, upcoming, validate_schedule
from tests.test_pages import VALID_PAGE


def instant(value):
    return datetime.fromisoformat(value).timestamp()


def definition(**changes):
    return validate_schedule({"label": "Visitor", "email": "guest@example.test", "timezone": "UTC", "kind": "weekly",
                              "delivery": "at_start", "weekdays": list(range(7)), "start_time": "09:00", "end_time": "12:00", **changes})


class CalendarTests(unittest.TestCase):
    def test_dates_weekdays_and_inclusive_start_date_limits(self):
        d = definition(weekdays=[0], first_date="2026-11-16", last_date="2026-11-23")
        for day in ("2026-11-16", "2026-11-23"):
            self.assertIsNotNone(occurrence_window(d, date.fromisoformat(day)))
        for day in ("2026-11-09", "2026-11-17", "2026-11-30"):
            self.assertIsNone(occurrence_window(d, date.fromisoformat(day)))

    def test_overnight_belongs_to_start_date(self):
        d = definition(kind="once", date="2026-11-14", start_time="22:00", end_time="02:00", next_day=True)
        window = occurrence_window(d, date(2026, 11, 14))
        self.assertEqual(window["end"], instant("2026-11-15T02:00:00+00:00"))
        self.assertIsNone(occurrence_window(d, date(2026, 11, 15)))

    def test_dst_gaps_and_folds_skip_instead_of_guessing(self):
        for day, clock in ((date(2026, 3, 8), "02:30"), (date(2026, 11, 1), "01:30")):
            window = occurrence_window(definition(timezone="America/New_York", start_time=clock), day)
            self.assertIn("daylight-saving", window["reason"])
            self.assertIsNone(window["start"])

    def test_dst_changes_utc_but_preserves_local_time(self):
        d = definition(timezone="America/New_York")
        before = occurrence_window(d, date(2026, 3, 7))
        after = occurrence_window(d, date(2026, 3, 8))
        self.assertEqual(after["start"] - before["start"], 23 * 3600)

    def test_long_dst_window_skipped_and_leap_date_supported(self):
        d = definition(timezone="America/New_York", start_time="12:00", end_time="12:00", next_day=True)
        self.assertFalse(occurrence_window(d, date(2026, 10, 31))["reason"])
        with patch("schedules.QURL_MAX_LIFETIME_DAYS", 1):
            self.assertIn("duration", occurrence_window(d, date(2026, 10, 31))["reason"])
        d = definition(kind="once", date="2028-02-29")
        self.assertEqual(upcoming(d, instant("2026-01-01T00:00:00+00:00"))[0]["local_date"], "2028-02-29")

    def test_input_boundaries(self):
        for changes in ({"email": "bad"}, {"timezone": "../UTC"}, {"start_time": "24:00"},
                        {"end_time": "08:00"}, {"next_day": "false"}, {"weekdays": [True]},
                        {"first_date": "2026-02-30"}, {"weekdays": []}, {"label": ""},
                        {"end_time": "10:00", "end_day_offset": 30}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                definition(**changes)


class SchedulerFixture:
    """Shared setup and helpers, deliberately without discoverable test methods."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.now = instant("2026-11-14T08:59:00+00:00")
        # Scheduling and activity retention must advance on the same test clock.
        self.enterContext(patch(
            "activity._now",
            side_effect=lambda: datetime.fromtimestamp(self.now, timezone.utc),
        ))
        pages = PageStore(self.root / "pages")
        pages.create(VALID_PAGE)
        self.store = ScheduleStore(self.root / "admin" / "schedules.sqlite3")
        self.client = Mock(spec=BrokerLayerVClient)
        self.client.create_qurl.side_effect = self.mint
        self.r = SimpleNamespace(PAGE_STORE=pages, LAYERV_CLIENT=self.client,
                                 SMTP_CONFIG_STORE=Mock(), VERIFICATION_RECIPIENTS=VerificationRecipientStore(self.root / "recipients.json"),
                                 ACTIVITY_STORE=GuestActivityStore(self.root / "activity.sqlite3"), cleanup_guest_sessions=Mock(),
                                 page_action_lock=lambda _: nullcontext(), audit=Mock())
        self.r.SMTP_CONFIG_STORE.configured.return_value = True
        self.scheduler = Scheduler(self.r, self.store, clock=lambda: self.now)
        self.schedule_id = self.store.save("cat-sitter", definition(), self.now)
        self.sender = self.enterContext(patch("schedules.send_email"))

    def mint(self, **kwargs):
        return {"qurl_link": "https://qurl.invalid/#synthetic", "qurl_id": "q_synthetic", "resource_id": "synthetic-resource",
                "resource_crid": "synthetic-crid", "upstream_scope": "guest", "target_path_applied": True,
                "expires_at": kwargs.get("expires_at") or datetime.fromtimestamp(self.now + 86400, timezone.utc).isoformat()}

    def start_window(self):
        self.now = instant("2026-11-14T09:00:00+00:00")
        self.scheduler.tick()

    def grants(self):
        return self.r.PAGE_STORE.load("cat-sitter")["access_grants"]

    def row(self):
        return self.store.work()[0]


class SchedulerTests(SchedulerFixture, unittest.TestCase):
    def test_invitation_language_persists_and_formats_email(self):
        from localization import translate
        self.store.save("cat-sitter", definition(language="th"), self.now, schedule_id=self.schedule_id)
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.grants()[0]["language"], "th")
        self.assertEqual(self.sender.call_args.args[2], translate("Your scheduled Access Pages invitation", "th"))
        self.assertIn("2026-11-14 09:00", self.sender.call_args.args[3])

    def test_fresh_grant_at_start_exact_end_and_new_grant_next_day(self):
        self.scheduler.tick()
        self.client.create_qurl.assert_not_called()
        self.start_window()
        first = self.grants()[0]
        self.assertEqual(instant(first["expires_at"]), instant("2026-11-14T12:00:00+00:00"))
        self.assertEqual(self.row()["state"], "ready")
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.row()["state"], "accepted")
        self.assertEqual(self.grants()[0]["qurl_link"], "")
        self.assertNotIn("grant", self.row()["record"])
        self.now += 86400
        self.scheduler.tick()
        self.assertEqual(len(self.grants()), 1)
        self.assertNotEqual(self.grants()[0]["id"], first["id"])
        self.assertEqual(self.client.create_qurl.call_count, 2)

    def test_offline_late_delivery_preserves_end_and_skips_old_windows(self):
        self.now = instant("2026-11-14T09:10:00+00:00")
        self.scheduler.tick()
        self.assertEqual(instant(self.grants()[0]["expires_at"]), instant("2026-11-14T12:00:00+00:00"))
        self.now = instant("2026-11-15T09:16:00+00:00")
        self.scheduler.tick()
        self.assertEqual(self.client.create_qurl.call_count, 1)
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "skipped")

    def test_email_shows_original_overnight_window_inside_card_in_saved_timezone(self):
        self.store.save("cat-sitter", definition(
            timezone="America/Phoenix", start_time="22:00", end_time="02:00", next_day=True,
        ), self.now, self.schedule_id)
        self.now = instant("2026-11-15T05:10:00+00:00")
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        text = self.sender.call_args.args[3]
        html = self.sender.call_args.kwargs["html_body"]
        for value in ("Nov 14, 2026 at 10:00 PM MST (-0700)", "Nov 15, 2026 at 02:00 AM MST (-0700)", "America/Phoenix"):
            self.assertIn(value, text)
            self.assertLess(html.index(value), html.index("Open Guest Controls"))
        self.assertTrue(html.rstrip().endswith("</html>"))

    def test_missing_smtp_blocks_until_explicit_resume(self):
        self.r.SMTP_CONFIG_STORE.configured.return_value = False
        self.start_window()
        self.assertEqual(self.store.get(self.schedule_id)["status"], "blocked")
        self.client.create_qurl.assert_not_called()
        self.r.SMTP_CONFIG_STORE.configured.return_value = True
        self.scheduler.tick()
        self.client.create_qurl.assert_not_called()
        self.store.status(self.schedule_id, "enabled", self.now)
        self.now += 86400
        self.scheduler.tick()
        self.client.create_qurl.assert_called_once()

    def test_email_retry_reuses_link_and_message_id_across_restart(self):
        self.start_window()
        self.sender.side_effect = EmailConfigError("synthetic failure")
        self.scheduler.tick(delivery=True)
        first = self.sender.call_args
        self.now += 100
        self.scheduler = Scheduler(self.r, ScheduleStore(self.store.path), clock=lambda: self.now)
        self.sender.side_effect = None
        self.scheduler.tick(delivery=True)
        self.assertEqual(first, self.sender.call_args)
        self.client.create_qurl.assert_called_once()
        self.assertEqual(self.row()["state"], "accepted")

    def test_replacement_revokes_old_qurl_and_emails_new_link_with_original_end(self):
        self.client.create_qurl.side_effect = lambda **kwargs: {
            **self.mint(**kwargs), "qurl_link": f'https://qurl.invalid/{kwargs["grant_id"]}'}
        self.start_window()
        self.scheduler.tick(delivery=True)
        original = self.grants()[0]
        occurrence_id = self.row()["id"]
        self.now += 61
        reserved = self.store.replace_invitation("cat-sitter", occurrence_id, self.now, "layerv", {original["id"]})
        self.scheduler.deny(reserved)
        self.assertEqual(self.grants(), [])
        self.scheduler = Scheduler(self.r, ScheduleStore(self.store.path), clock=lambda: self.now)
        self.scheduler.tick()
        self.client.retire_grant.assert_called_once_with(page_id="cat-sitter", grant_id=original["id"])
        self.scheduler.tick()
        replacement = self.grants()[0]
        self.assertNotEqual(replacement["id"], original["id"])
        self.assertEqual(replacement["expires_at"], original["expires_at"])
        self.assertEqual(self.client.create_qurl.call_count, 2)
        self.assertEqual(self.client.create_qurl.call_args.kwargs["expires_at"], original["expires_at"])
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.sender.call_count, 2)
        self.assertNotEqual(self.sender.call_args_list[0].args[3], self.sender.call_args_list[1].args[3])
        self.assertNotEqual(self.sender.call_args_list[0].kwargs["message_id"], self.sender.call_args_list[1].kwargs["message_id"])
        self.assertIn("Nov 14, 2026 at 12:00 PM UTC", self.sender.call_args.args[3])
        guest = self.store.get(self.schedule_id)["guest_id"]
        events = self.store.timeline(self.r.ACTIVITY_STORE, "cat-sitter", guest, kind="delivery", now=self.now)["events"]
        self.assertEqual(len(events), 2)
        self.assertTrue(all(event["state"] == "accepted" for event in events))
        self.assertFalse(any("qurl.invalid" in json.dumps(event) for event in events))

    def test_replacement_requires_accepted_live_grant_and_cannot_repeat_while_pending(self):
        self.start_window()
        occurrence = self.row()
        with self.assertRaises(ValueError):
            self.store.replace_invitation("cat-sitter", occurrence["id"], self.now, "layerv", {occurrence["record"]["grant_id"]})
        self.scheduler.tick(delivery=True)
        self.now += 61
        with self.assertRaises(ValueError):
            self.store.replace_invitation("other-page", occurrence["id"], self.now, "layerv", {occurrence["record"]["grant_id"]})
        with self.assertRaises(ValueError):
            self.store.replace_invitation("cat-sitter", occurrence["id"], self.now, "local", {occurrence["record"]["grant_id"]})
        self.store.replace_invitation("cat-sitter", occurrence["id"], self.now, "layerv", {occurrence["record"]["grant_id"]})
        with self.assertRaises(ValueError):
            self.store.replace_invitation("cat-sitter", occurrence["id"], self.now, "layerv", {occurrence["record"]["grant_id"]})

    def test_replacement_waits_for_old_remote_retirement_and_retries_same_new_email(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        old = self.grants()[0]
        self.now += 61
        reserved = self.store.replace_invitation("cat-sitter", self.row()["id"], self.now, "layerv", {old["id"]})
        self.scheduler.deny(reserved)
        self.client.retire_grant.side_effect = LayerVError("temporarily unavailable", status=503)
        self.scheduler.tick()
        self.assertEqual(self.row()["state"], "replacing")
        self.assertEqual(self.client.create_qurl.call_count, 1)
        self.client.retire_grant.side_effect = None
        self.scheduler.tick()
        self.scheduler.tick()
        self.assertEqual(self.client.create_qurl.call_count, 2)
        self.sender.side_effect = EmailConfigError("uncertain delivery")
        self.scheduler.tick(delivery=True)
        first = self.sender.call_args
        self.now += 100
        self.sender.side_effect = None
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.sender.call_args, first)
        self.assertEqual(self.row()["state"], "accepted")

    def test_replacement_after_contact_edit_uses_original_recipient(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        old = self.grants()[0]
        self.now += 61
        updated = definition(email="new@example.test")
        self.store.save("cat-sitter", updated, self.now, self.schedule_id)
        row = self.store.replace_invitation("cat-sitter", self.row()["id"], self.now, "layerv", {old["id"]})
        self.scheduler.deny(row)
        self.scheduler.tick()
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.row()["state"], "accepted")
        self.assertEqual(self.sender.call_args.args[1], "guest@example.test")
        guest = self.store.get(self.schedule_id)["guest_id"]
        event = self.store.delivery_timeline("cat-sitter", guest, None, (1e12, ""), now=self.now)[0]
        self.assertNotIn("guest@example.test", json.dumps(event))

    def test_paused_schedule_can_replace_its_still_active_invitation(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        old = self.grants()[0]
        self.now += 61
        self.store.status(self.schedule_id, "paused", self.now)
        row = self.store.replace_invitation("cat-sitter", self.row()["id"], self.now, "layerv", {old["id"]})
        self.scheduler.deny(row)
        self.scheduler.tick()
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.row()["state"], "accepted")
        self.assertEqual(self.sender.call_count, 2)

    def test_permanent_email_failure_revokes_before_remote_cleanup(self):
        self.start_window()
        failure = EmailConfigError("synthetic rejection")
        failure.permanent = True
        self.sender.side_effect = failure
        self.client.retire_grant.side_effect = lambda **kw: self.assertEqual(self.grants(), [])
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "failed")
        self.assertEqual(json.loads((self.root / "recipients.json").read_text()), {})

    def test_ambiguous_mint_is_retired_before_new_attempt(self):
        self.client.create_qurl.side_effect = LayerVError("lost reply", status=503)
        self.start_window()
        old_id = self.row()["record"]["grant_id"]
        self.assertEqual(self.grants(), [])
        self.now += 100
        self.scheduler.tick()
        self.client.retire_grant.assert_called_with(page_id="cat-sitter", grant_id=old_id)
        self.client.create_qurl.side_effect = self.mint
        self.now += 10
        self.scheduler.tick()
        self.assertNotEqual(self.grants()[0]["id"], old_id)

    def test_cleanup_outage_retries_without_reenabling_access(self):
        self.start_window()
        self.store.status(self.schedule_id, "paused", self.now)
        self.client.retire_grant.side_effect = LayerVError("offline")
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.row()["state"], "cancelling")
        self.client.retire_grant.side_effect = None
        self.scheduler.tick()
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "cancelled")

    def test_expired_slow_creation_never_sends(self):
        def slow(**kwargs):
            self.now += 901
            return self.mint(**kwargs)
        self.client.create_qurl.side_effect = slow
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.sender.assert_not_called()
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "failed")

    def test_pause_preserves_accepted_but_revoke_option_ends_it(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.store.status(self.schedule_id, "paused", self.now)
        self.scheduler.tick()
        self.assertEqual(len(self.grants()), 1)
        self.store.status(self.schedule_id, "paused", self.now, revoke=True)
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])

    def test_cancel_between_commit_and_send_and_owner_revocation(self):
        self.start_window()
        grant_id = self.grants()[0]["id"]
        self.r.PAGE_STORE.remove_access_grant("cat-sitter", grant_id)
        self.scheduler.tick(delivery=True)
        self.sender.assert_not_called()
        self.assertEqual(self.grants(), [])

    def test_interrupted_commit_cannot_restore_revoked_grant(self):
        self.start_window()
        row = self.row()
        self.store.put(row, "committing")
        self.r.PAGE_STORE.remove_access_grant("cat-sitter", row["record"]["grant_id"])
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "cancelled")

    def test_interrupted_commit_with_saved_grant_can_continue(self):
        self.start_window()
        self.store.put(self.row(), "committing")
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        self.sender.assert_called_once()
        self.client.create_qurl.assert_called_once()

    def test_crash_after_smtp_acceptance_may_repeat_same_message(self):
        self.start_window()
        self.store.put(self.row(), "sending")
        self.scheduler.tick(delivery=True)
        self.sender.assert_called_once()
        self.client.create_qurl.assert_called_once()

    def test_history_contains_no_invitation_secrets_or_recipient(self):
        self.start_window()
        history = json.dumps(self.store.history("cat-sitter"))
        for secret in ("qurl.invalid", "token_hash", "guest@example.test", "synthetic-crid"):
            self.assertNotIn(secret, history)

    def test_normal_restart_retains_jobs_restore_blocks_and_revokes(self):
        self.store.check_recovery(self.r.PAGE_STORE)
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.assertFalse(self.store.check_recovery(self.r.PAGE_STORE))
        self.assertEqual(self.store.get(self.schedule_id)["status"], "enabled")
        self.store.path.with_name("schedule-authorization").unlink()
        self.assertTrue(self.store.check_recovery(self.r.PAGE_STORE))
        self.assertEqual(self.store.get(self.schedule_id)["status"], "blocked")
        self.assertEqual(self.grants(), [])
        self.scheduler.tick()
        self.assertEqual(self.client.create_qurl.call_count, 1)

    def test_old_database_and_new_permit_detect_rollback(self):
        self.store.check_recovery(self.r.PAGE_STORE)
        backup = self.root / "backup.sqlite3"
        shutil.copy2(self.store.path, backup)
        self.store.check_recovery(self.r.PAGE_STORE)
        shutil.copy2(backup, self.store.path)
        self.assertTrue(self.store.check_recovery(self.r.PAGE_STORE))

    def test_clock_rollback_blocks_and_revokes(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.now -= 120
        self.scheduler.tick()
        self.assertEqual(self.store.get(self.schedule_id)["status"], "blocked")
        self.assertEqual(self.grants(), [])

    def test_dst_skip_is_recorded_once(self):
        self.now = instant("2026-03-08T06:59:00+00:00")
        self.store.save("cat-sitter", definition(timezone="America/New_York", start_time="02:30"), self.now, self.schedule_id)
        self.now += 3600
        self.scheduler.tick()
        self.scheduler.tick()
        self.client.create_qurl.assert_not_called()
        self.assertEqual(len(self.store.history("cat-sitter")), 1)
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "skipped")

    def test_two_guests_and_repeated_ticks_never_duplicate_occurrence(self):
        self.store.save("cat-sitter", definition(label="Second"), self.now)
        self.start_window()
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        self.scheduler.tick(delivery=True)
        self.assertEqual(len(self.grants()), 2)
        self.assertEqual(self.client.create_qurl.call_count, 2)
        self.assertEqual(self.sender.call_count, 2)

    def test_schema_future_version_fails_closed(self):
        with self.store.connect() as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(ValueError):
            self.scheduler.tick()


class LocalSchedulerTests(SchedulerFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.r.PAGES_DIR = self.root / "pages"
        self.r.GUEST_ACCESS = GuestAccessState(self.r.PAGES_DIR)
        self.r.GUEST_ACCESS.set_mode("local")
        self.r.GUEST_ACCESS.set_local_config({
            "hostname": "test.duckdns.org", "private_ip": "192.168.1.5",
            "host_port": 8443, "source_networks": ["192.168.1.0/24"],
            "acme_email": "owner@example.test", "accept_lets_encrypt_terms": True,
        })
        self.r.GUEST_MODE = "local"
        self.r.MANAGED_GUEST_MODE = True
        self.r.LAYERV_CLIENT = Mock()  # The App does not run its LayerV broker in local mode.
        self.status_path = self.root / "admin-runtime" / "local-guest-status.json"
        self.status_path.parent.mkdir()
        self.set_ready(True)

    def set_ready(self, ready):
        self.status_path.write_text(json.dumps({
            "configured": True, "hostname": "test.duckdns.org",
            "private_ip": "192.168.1.5", "host_port": 8443,
            "mapped_port": 8443, "port_mapping_matches": True,
            "listener_running": ready, "dns_verified": ready,
            "certificate_expires_at": datetime.now(timezone.utc).timestamp() + 86400,
        }))

    def test_local_schedule_waits_for_listener_then_emails_private_link(self):
        self.assertEqual(schedule_mode(self.r), "local")
        self.set_ready(False)
        self.start_window()
        self.assertEqual(self.grants(), [])
        self.sender.assert_not_called()
        self.set_ready(True)
        self.scheduler.tick()
        grant = self.grants()[0]
        self.assertEqual(grant["transport"], "local")
        self.assertEqual(instant(grant["not_before"]), instant("2026-11-14T09:00:00+00:00"))
        self.assertEqual(instant(grant["expires_at"]), instant("2026-11-14T12:00:00+00:00"))
        self.assertTrue(grant["qurl_link"].startswith("https://test.duckdns.org:8443/g/cat-sitter/"))
        self.assertEqual(grant["qurl_id"], "")
        self.set_ready(False)
        self.scheduler.tick(delivery=True)
        self.sender.assert_not_called()
        self.set_ready(True)
        self.scheduler.tick(delivery=True)
        self.sender.assert_called_once()
        self.assertIn("https://test.duckdns.org:8443/", self.sender.call_args.args[3])
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "accepted")
        self.r.LAYERV_CLIENT.create_qurl.assert_not_called()
        self.r.LAYERV_CLIENT.retire_grant.assert_not_called()

    def test_local_pause_revoke_and_restore_deny_without_layer_v(self):
        self.store.check_recovery(self.r.PAGE_STORE)
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.assertEqual(len(self.grants()), 1)
        self.store.status(self.schedule_id, "paused", self.now, revoke=True)
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.store.history("cat-sitter")[0]["state"], "cancelled")
        self.r.LAYERV_CLIENT.retire_grant.assert_not_called()
        self.store.status(self.schedule_id, "enabled", self.now)
        self.now += 86400
        self.scheduler.tick()
        self.assertEqual(len(self.grants()), 1)
        self.store.path.with_name("schedule-authorization").unlink()
        self.assertTrue(self.store.check_recovery(self.r.PAGE_STORE))
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.store.get(self.schedule_id)["status"], "blocked")

    def test_local_advance_email_has_closed_window_and_new_link_next_day(self):
        advanced = definition()
        advanced["delivery"] = "day_before"
        self.store.save("cat-sitter", advanced, self.now, self.schedule_id)
        self.scheduler.tick()
        first = self.grants()[0]
        self.assertFalse(grant_window_open(first, datetime.fromtimestamp(self.now, timezone.utc)))
        self.scheduler.tick(delivery=True)
        self.assertEqual(self.sender.call_count, 1)
        self.assertEqual(self.grants()[0]["qurl_link"], "")
        self.now = instant("2026-11-14T12:01:00+00:00")
        self.scheduler.tick()
        self.assertEqual(len(self.grants()), 1)
        self.assertNotEqual(self.grants()[0]["id"], first["id"])
        self.r.LAYERV_CLIENT.create_qurl.assert_not_called()

    def test_replacement_rotates_local_link_without_layer_v_or_extending_access(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        old = self.grants()[0]
        self.now += 61
        row = self.store.replace_invitation("cat-sitter", self.row()["id"], self.now, "local", {old["id"]})
        self.scheduler.deny(row)
        self.scheduler.tick()
        self.scheduler.tick()
        replacement = self.grants()[0]
        self.assertEqual(replacement["transport"], "local")
        self.assertNotEqual(replacement["id"], old["id"])
        self.assertEqual(replacement["expires_at"], old["expires_at"])
        self.r.LAYERV_CLIENT.create_qurl.assert_not_called()
        self.r.LAYERV_CLIENT.retire_grant.assert_not_called()
        self.scheduler.tick(delivery=True)
        self.assertIn(replacement["id"], self.sender.call_args.args[3])

    def test_layer_v_cleanup_waits_without_blocking_local_occurrence(self):
        self.r.GUEST_ACCESS.set_mode("layerv")
        self.r.GUEST_MODE = "layerv"
        broker = Mock(spec=BrokerLayerVClient)
        broker.create_qurl.side_effect = self.mint
        self.r.LAYERV_CLIENT = broker
        self.start_window()
        old = self.grants()[0]
        self.store.pause_page("cat-sitter", self.now, revoke=True)
        self.r.PAGE_STORE.remove_access_grant("cat-sitter", old["id"])
        self.r.GUEST_ACCESS.set_mode("local")
        self.r.GUEST_MODE = "local"
        self.r.LAYERV_CLIENT = Mock()
        self.store.status(self.schedule_id, "enabled", self.now)
        self.now += 86400
        self.scheduler.tick()
        self.assertEqual(self.grants()[0]["transport"], "local")
        self.assertTrue(any(row["record"].get("grant_id") == old["id"]
                            and row["state"] == "cancelling" for row in self.store.work()))
        self.r.LAYERV_CLIENT.retire_grant.assert_not_called()

    def test_local_route_support_requires_configured_managed_mode(self):
        self.r.SCHEDULE_STORE = self.store
        self.r.SCHEDULE_TIMEZONE = "UTC"
        self.r.NOTIFICATION_TARGET_STORE = Mock(load=Mock(return_value=[]))
        import sqlite3
        from pages import PageConfigError, PageNotFoundError
        self.r.sqlite3 = sqlite3
        self.r.PageConfigError = PageConfigError
        self.r.PageNotFoundError = PageNotFoundError
        import schedule_routes
        handler = SimpleNamespace(_require_admin=Mock(return_value=True), _send_json=Mock())
        with patch("schedule_routes.time.time", return_value=self.now):
            schedule_routes.handle(handler, "/api/admin/pages/cat-sitter/schedules", self.r)
        self.assertTrue(handler._send_json.call_args.args[1]["supported"])
        with patch("schedule_routes.time.time", return_value=self.now):
            schedule_routes.handle(handler, "/api/admin/pages/cat-sitter/schedules",
                                   self.r, {"definition": definition(label="Second")})
        self.assertEqual(handler._send_json.call_args.args[0], 200)
        self.r.MANAGED_GUEST_MODE = False
        with patch("schedule_routes.time.time", return_value=self.now):
            schedule_routes.handle(handler, "/api/admin/pages/cat-sitter/schedules", self.r)
        self.assertFalse(handler._send_json.call_args.args[1]["supported"])

class ScheduleRoutesTests(unittest.TestCase):
    setUp = SchedulerTests.setUp
    mint = SchedulerTests.mint
    start_window = SchedulerTests.start_window
    grants = SchedulerTests.grants
    row = SchedulerTests.row

    def route(self, payload=None, suffix="", authorized=True):
        import schedule_routes
        import sqlite3
        from pages import PageConfigError, PageNotFoundError
        self.r.SCHEDULE_STORE = self.store
        self.r.SCHEDULE_TIMEZONE = "America/Phoenix"
        self.r.NOTIFICATION_TARGET_STORE = Mock(load=Mock(return_value=[]))
        self.r.sqlite3 = sqlite3
        self.r.PageConfigError = PageConfigError
        self.r.PageNotFoundError = PageNotFoundError
        handler = SimpleNamespace(_require_admin=Mock(return_value=authorized), _send_json=Mock())
        with patch("schedule_routes.time.time", return_value=self.now):
            handled = schedule_routes.handle(handler, "/api/admin/pages/cat-sitter/schedules" + suffix, self.r, payload)
        self.assertTrue(handled)
        return handler._send_json

    def test_admin_authentication_required(self):
        reply = self.route(authorized=False)
        reply.assert_not_called()

    def test_owner_replacement_denies_old_access_before_reply(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        old = self.grants()[0]
        self.now += 61
        reply = self.route({"action": "replace_invitation", "occurrence_id": self.row()["id"]})
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertEqual(self.grants(), [])
        self.r.cleanup_guest_sessions.assert_called_with("cat-sitter", old["id"])
        self.assertEqual(self.row()["state"], "replacing")
        self.assertEqual(self.route({"action": "replace_invitation", "occurrence_id": self.row()["id"]}).call_args.args[0], 400)

    def test_listing_never_exposes_pending_outbox_secret(self):
        self.start_window()
        reply = self.route()
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertNotIn("qurl.invalid", json.dumps(reply.call_args.args[1]))
        self.assertIn("America/Phoenix", reply.call_args.args[1]["timezones"])
        self.assertIn("Europe/London", reply.call_args.args[1]["timezones"])

    def test_cannot_edit_schedule_from_another_page(self):
        self.r.PAGE_STORE.create({**VALID_PAGE, "id": "other-page"})
        other = self.store.save("other-page", definition(), self.now)
        reply = self.route({"action": "pause"}, "/" + other)
        self.assertEqual(reply.call_args.args[0], 400)
        self.assertEqual(self.store.get(other)["status"], "enabled")

    def test_explicit_pause_and_revoke_denies_before_worker_tick(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        reply = self.route({"action": "pause", "revoke_active": True}, "/" + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertEqual(self.grants(), [])

    def test_missing_smtp_prevents_creation_and_resume_but_allows_edit(self):
        self.r.SMTP_CONFIG_STORE.configured.return_value = False
        reply = self.route({"definition": definition()})
        self.assertEqual(reply.call_args.args[0], 400)
        reply = self.route({"action": "resume"}, "/" + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 400)
        reply = self.route({"definition": definition(label="Updated")}, "/" + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 200)

    def test_preview_has_timezone_and_duplicate_guest_warning_without_minting(self):
        reply = self.route({"action": "preview", "definition": definition()})
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertTrue(reply.call_args.args[1]["warning"])
        self.client.create_qurl.assert_not_called()

    def test_edit_preview_does_not_advertise_processed_date(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        revised = definition(start_time="10:00")
        reply = self.route({"action": "preview", "definition": revised}, "/" + self.schedule_id)
        self.assertEqual(reply.call_args.args[1]["upcoming"][0]["local_date"], "2026-11-15")
        once = definition(kind="once", date="2026-11-14", start_time="10:00")
        reply = self.route({"definition": once}, "/" + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 400)
        self.client.create_qurl.assert_called_once()


    def test_revoke_guest_denies_all_its_schedules_including_deleted_and_preserves_other_guest(self):
        guest = self.store.get(self.schedule_id)["guest_id"]
        deleted = self.store.save("cat-sitter", definition(), self.now, guest_id=guest)
        other = self.store.save("cat-sitter", definition(), self.now)
        self.start_window()
        for _ in range(10):
            self.now += 2
            self.scheduler.tick()
            self.scheduler.tick(delivery=True)
        self.assertEqual(len(self.grants()), 3)
        other_grant = next(row["record"]["grant_id"] for row in self.store.work() if row["schedule"] == other)
        self.store.status(deleted, "deleted", self.now)
        self.client.retire_grant.side_effect = LayerVError("offline")
        self.r.SMTP_CONFIG_STORE.configured.return_value = False
        reply = self.route({"action": "revoke_guest", "guest_id": guest})
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertEqual([grant["id"] for grant in self.grants()], [other_grant])
        self.assertEqual(self.store.get(self.schedule_id)["status"], "revoked")
        self.assertEqual(self.store.get(deleted)["status"], "deleted")
        self.assertEqual(self.store.get(other)["status"], "enabled")
        self.assertEqual(self.r.cleanup_guest_sessions.call_count, 2)
        pending = [row for row in self.store.work() if row["schedule"] != other]
        self.assertEqual(len(pending), 2)
        self.assertTrue(all(row["state"] == "cancelling" for row in pending))
        self.scheduler.tick()
        self.assertEqual(len([row for row in self.store.work() if row["schedule"] != other]), 2)
        self.client.retire_grant.side_effect = None
        self.scheduler.tick()
        self.assertEqual(len(self.store.history("cat-sitter")), 3)
        self.assertEqual(self.route({"action": "revoke_guest", "guest_id": guest}).call_args.args[0], 200)
        self.assertEqual([grant["id"] for grant in self.grants()], [other_grant])

    def test_revoked_state_survives_restart_and_pause_all_until_explicit_resume(self):
        guest = self.store.get(self.schedule_id)["guest_id"]
        self.route({"action": "revoke_guest", "guest_id": guest})
        self.store = ScheduleStore(self.store.path)
        self.assertEqual(self.store.get(self.schedule_id)["status"], "revoked")
        self.route({"action": "pause_all"})
        self.route({"action": "pause"}, "/" + self.schedule_id)
        self.assertEqual(self.store.get(self.schedule_id)["status"], "revoked")
        self.assertEqual(self.route({"action": "resume"}, "/" + self.schedule_id).call_args.args[0], 200)
        self.assertEqual(self.store.get(self.schedule_id)["status"], "enabled")

    def test_revoked_history_purges_after_retention_and_cleanup_but_paused_stays(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        guest = self.store.get(self.schedule_id)["guest_id"]
        paused = self.store.save("cat-sitter", definition(), self.now)
        self.store.status(paused, "paused", self.now)
        self.route({"action": "revoke_guest", "guest_id": guest})
        self.client.retire_grant.side_effect = LayerVError("offline")
        self.now += 31 * 86400
        self.scheduler.tick()
        self.assertEqual(self.store.get(self.schedule_id)["status"], "revoked")
        self.client.retire_grant.side_effect = None
        self.scheduler.tick()
        self.scheduler.tick()
        with self.assertRaises(ValueError):
            self.store.get(self.schedule_id)
        self.assertEqual(self.store.get(paused)["status"], "paused")
        self.assertEqual(len(self.store.guests("cat-sitter")), 1)

    def test_revoke_guest_auth_page_isolation_and_pending_delivery(self):
        self.start_window()
        guest = self.store.get(self.schedule_id)["guest_id"]
        payload = {"action": "revoke_guest", "guest_id": guest}
        self.route(payload, authorized=False).assert_not_called()
        foreign = self.store.save("other-page", definition(), self.now)
        for invalid in ({**payload, "guest_id": self.store.get(foreign)["guest_id"]}, {**payload, "guest_id": []}):
            self.assertEqual(self.route(invalid).call_args.args[0], 400)
        self.assertEqual(self.store.get(self.schedule_id)["status"], "enabled")
        self.assertEqual(self.route(payload).call_args.args[0], 200)
        self.assertEqual(self.grants(), [])
        self.scheduler.tick(delivery=True)
        self.sender.assert_not_called()
        self.now += 86400
        self.scheduler.tick()
        self.client.create_qurl.assert_called_once()

    def test_timeline_requires_admin_and_guest_on_page(self):
        guest_id = self.store.get(self.schedule_id)["guest_id"]
        payload = {"action": "timeline", "guest_id": guest_id}
        self.route(payload, authorized=False).assert_not_called()
        self.assertEqual(self.route(payload).call_args.args[0], 200)
        other = self.store.save("other-page", definition(), self.now)
        foreign = self.store.get(other)["guest_id"]
        self.assertEqual(self.route({**payload, "guest_id": foreign}).call_args.args[0], 400)
        for extra in ({"kind": []}, {"cursor": {"at": 10**400, "key": ""}}, {"occurrence_id": []}):
            self.assertEqual(self.route({**payload, **extra}).call_args.args[0], 400)
        self.assertEqual(self.route({"definition": definition(), "guest_id": foreign}).call_args.args[0], 400)


class GuestTimelineTests(unittest.TestCase):
    setUp = SchedulerTests.setUp
    mint = SchedulerTests.mint
    start_window = SchedulerTests.start_window
    grants = SchedulerTests.grants

    def guest_id(self):
        return self.store.get(self.schedule_id)["guest_id"]

    def action(self, grant_id, at):
        with patch(
            "activity._now", return_value=datetime.fromtimestamp(at, timezone.utc)
        ):
            self.r.ACTIVITY_STORE.record_action(
                grant_id=grant_id,
                entity_id="light.kitchen",
                entity_name="Kitchen",
                action_id="turn_on",
                parameters={},
                outcome="success",
                error="",
            )

    def test_same_contact_is_not_identity_and_explicit_guest_is_page_bound(self):
        other = self.store.save("cat-sitter", definition(), self.now)
        self.assertNotEqual(self.guest_id(), self.store.get(other)["guest_id"])
        duplicate = self.store.save(
            "cat-sitter", definition(), self.now, guest_id=self.guest_id()
        )
        self.assertEqual(self.guest_id(), self.store.get(duplicate)["guest_id"])
        with self.assertRaises(ValueError):
            self.store.save(
                "other-page", definition(), self.now, guest_id=self.guest_id()
            )
        with self.assertRaises(ValueError):
            self.store.save(
                "cat-sitter", definition(), self.now, other, self.guest_id()
            )
        self.assertEqual(
            self.guest_id(),
            ScheduleStore(self.store.path).get(self.schedule_id)["guest_id"],
        )

    def test_timeline_combines_windows_without_affecting_expiry_and_survives_retirement(
        self,
    ):
        self.start_window()
        self.scheduler.tick(delivery=True)
        first = self.grants()[0]
        self.action(first["id"], self.now + 30)
        with patch(
            "activity._now",
            return_value=datetime.fromtimestamp(self.now + 30, timezone.utc),
        ):
            self.r.ACTIVITY_STORE.record_registered_initial_access(
                "cat-sitter", first["id"]
            )
        self.now = instant("2026-11-14T12:00:00+00:00")
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])
        self.now = instant("2026-11-15T09:00:00+00:00")
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        second = self.grants()[0]
        self.assertNotEqual(first["id"], second["id"])
        self.action(second["id"], self.now + 30)
        with patch(
            "activity._now",
            return_value=datetime.fromtimestamp(self.now + 60, timezone.utc),
        ):
            timeline = self.store.timeline(
                self.r.ACTIVITY_STORE, "cat-sitter", self.guest_id()
            )
            events = timeline["events"]
            self.assertEqual(len([e for e in events if e["type"] == "action"]), 2)
            self.assertEqual(len([e for e in events if e["type"] == "delivery"]), 2)
            self.assertEqual(len({e["occurrence_id"] for e in events}), 2)
            window = events[0]["occurrence_id"]
            filtered = self.store.timeline(
                self.r.ACTIVITY_STORE,
                "cat-sitter",
                self.guest_id(),
                occurrence_id=window,
            )
            self.assertTrue(
                all(e["occurrence_id"] == window for e in filtered["events"])
            )
            delivery = self.store.timeline(
                self.r.ACTIVITY_STORE, "cat-sitter", self.guest_id(), kind="delivery"
            )
            self.assertTrue(all(e["type"] == "delivery" for e in delivery["events"]))
            self.assertNotIn("qurl.invalid", json.dumps(events))
            self.assertNotIn("token_hash", json.dumps(events))
            self.assertNotIn("grant_id", json.dumps(events))
            self.assertNotIn("guest@example", json.dumps(events))

    def test_pagination_ties_do_not_omit_or_duplicate_actions(self):
        self.start_window()
        grant = self.grants()[0]
        for _ in range(125):
            self.action(grant["id"], self.now)
        with patch(
            "activity._now", return_value=datetime.fromtimestamp(self.now, timezone.utc)
        ):
            result = []
            cursor = None
            while True:
                page = self.store.timeline(
                    self.r.ACTIVITY_STORE,
                    "cat-sitter",
                    self.guest_id(),
                    kind="activity",
                    cursor=cursor,
                )
                result.extend(e["key"] for e in page["events"])
                cursor = page["next_cursor"]
                if cursor is None:
                    break
            self.assertEqual(len(result), 125)
            self.assertEqual(len(set(result)), 125)
        for cursor in ({"at": float("nan"), "key": ""}, {"at": 1, "key": []}, "bad"):
            with self.assertRaises(ValueError):
                self.store.timeline(
                    self.r.ACTIVITY_STORE, "cat-sitter", self.guest_id(), cursor=cursor
                )
        with self.assertRaises(ValueError):
            self.store.timeline(self.r.ACTIVITY_STORE, "other-page", self.guest_id())

    def test_contact_edit_updates_future_schedules_but_not_accepted_occurrence(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        duplicate = self.store.save(
            "cat-sitter",
            definition(start_time="13:00", end_time="14:00"),
            self.now,
            guest_id=self.guest_id(),
        )
        self.store.save(
            "cat-sitter",
            definition(label="Updated", email="new@example.test"),
            self.now,
            self.schedule_id,
        )
        self.assertEqual(
            self.store.get(duplicate)["definition"]["email"], "new@example.test"
        )
        self.assertEqual(self.store.work()[0]["record"]["email"], "guest@example.test")
        self.assertEqual(self.store.work()[0]["state"], "accepted")
        self.assertEqual(len(self.grants()), 1)

    def test_deleted_profiles_wait_for_history_and_cleanup_and_active_profiles_remain(
        self,
    ):
        self.start_window()
        self.scheduler.tick(delivery=True)
        self.store.status(self.schedule_id, "deleted", self.now)
        self.now += 31 * 86400
        self.store.housekeeping(self.now)
        self.assertEqual(
            len(self.store.guests("cat-sitter")), 1
        )  # Unfinished remote handoff retained.
        self.client.retire_grant.side_effect = LayerVError("offline")
        self.scheduler.tick()
        self.assertEqual(len(self.store.guests("cat-sitter")), 1)
        self.client.retire_grant.side_effect = None
        self.scheduler.tick()
        self.scheduler.tick()
        self.assertEqual(self.store.guests("cat-sitter"), [])
        active = self.store.save("cat-sitter", definition(), self.now)
        self.store.status(active, "paused", self.now)
        self.store.housekeeping(self.now + 90 * 86400)
        self.assertEqual(len(self.store.guests("cat-sitter")), 1)

    def test_old_schedule_migration_preserves_jobs_and_never_matches_contacts(self):
        import sqlite3

        path = self.root / "v1.sqlite3"
        with sqlite3.connect(path) as db:
            db.execute(
                "CREATE TABLE schedules (id TEXT PRIMARY KEY,page TEXT,definition TEXT,status TEXT,revision INTEGER,cursor REAL)"
            )
            for id_ in ("schedule_a", "schedule_b"):
                db.execute(
                    "INSERT INTO schedules VALUES(?,?,?,?,?,?)",
                    (
                        id_,
                        "cat-sitter",
                        json.dumps(definition()),
                        "enabled",
                        7,
                        self.now,
                    ),
                )
            db.execute("PRAGMA user_version=1")
        migrated = ScheduleStore(path)
        rows = migrated.schedules("cat-sitter")
        self.assertEqual(len({r["guest_id"] for r in rows}), 2)
        self.assertTrue(
            all(
                r["revision"] == 7
                and r["status"] == "enabled"
                and r["cursor"] == self.now
                for r in rows
            )
        )
        self.assertEqual(len(migrated.guests("cat-sitter")), 2)
        self.assertEqual(rows, migrated.schedules("cat-sitter"))

    def test_delivery_history_pages_beyond_old_hundred_row_limit(self):
        self.start_window()
        original = self.store.work()[0]
        with self.store.connect() as db:
            for i in range(125):
                db.execute(
                    "INSERT INTO occurrences(id,schedule,page,local_date,start,end,state,due,record,send_at,revision) VALUES(?,?,?,?,?,?,?,?,?,0,1)",
                    (
                        f"occ_test{i}",
                        self.schedule_id,
                        "cat-sitter",
                        f"date{i}",
                        self.now + i,
                        self.now + 3600,
                        "failed",
                        0,
                        json.dumps(original["record"]),
                    ),
                )
        result = []
        cursor = None
        while True:
            page = self.store.timeline(
                self.r.ACTIVITY_STORE,
                "cat-sitter",
                self.guest_id(),
                kind="delivery",
                cursor=cursor,
            )
            result.extend(e["key"] for e in page["events"])
            cursor = page["next_cursor"]
            if cursor is None:
                break
        self.assertEqual(len(result), 126)
        self.assertEqual(len(set(result)), 126)
