"""Multi-day calendar boundaries, durable visits and unchanged session limits."""
from datetime import date, datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from invitations import scheduled_window, grant_window_open
from schedules import occurrence_window, validate_schedule, Scheduler, ScheduleStore
from tests import test_schedules as fixture
from tests.test_wall_tablet import WallCalendarFixture
from wall_tablet import check_schedules, schedules_overlap, publish_projection


class MultiDayValidationTests(unittest.TestCase):
    def test_one_time_dates_weekly_duration_and_legacy_overnight(self):
        d = fixture.definition(kind='once', date='2026-12-21', end_date='2027-01-04')
        w = occurrence_window(d, date(2026, 12, 21))
        self.assertEqual(w['end'] - w['start'], 14 * 86400 + 3 * 3600)
        self.assertFalse(w['reason'])
        self.assertEqual(d['end_day_offset'], 14)
        weekly = fixture.definition(end_day_offset=7, end_time='09:00', weekdays=[0])
        self.assertEqual(occurrence_window(weekly, date(2026, 12, 21))['end'], fixture.instant('2026-12-28T09:00:00Z'))
        legacy = fixture.definition(start_time='22:00', end_time='02:00', next_day=True)
        legacy.pop('end_day_offset')
        self.assertEqual(occurrence_window(legacy, date(2026, 12, 21))['end'] - occurrence_window(legacy, date(2026, 12, 21))['start'], 4 * 3600)

    def test_configured_limit_and_advance_delivery(self):
        now = fixture.instant('2026-12-20T09:00:00Z')
        payload = fixture.definition(kind='once', date='2026-12-21', end_date='2027-01-20', end_time='09:00')
        self.assertEqual(validate_schedule(payload, now=now)['end_day_offset'], 30)
        for changes in ({'end_time': '09:01'}, {'end_date': '2027-01-21'}, {'end_date': '2026-12-20'}, {'delivery': 'day_before'}, {'delivery': 'immediate'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_schedule({**payload, **changes}, now=now)
        with patch('schedules.QURL_MAX_LIFETIME_DAYS', 7):
            with self.assertRaises(ValueError):
                validate_schedule(payload, now=now)
            self.assertEqual(fixture.definition(end_day_offset=7, end_time='09:00')['end_day_offset'], 7)
        for offset in (-1, True, 1.5, '7', 31):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                fixture.definition(end_day_offset=offset)
        with self.assertRaises(ValueError):
            fixture.definition(kind='once', date='9999-12-31', end_day_offset=1)

    def test_elapsed_dst_and_delivery_horizon_remain_bounded(self):
        d = fixture.definition(kind='once', date='2026-10-31', end_date='2026-11-30', end_time='09:00', timezone='America/New_York')
        self.assertIn('limit', occurrence_window(d, date(2026, 10, 31))['reason'])
        d = fixture.definition(kind='once', date='2026-10-31', end_date='2026-11-14', timezone='America/New_York')
        self.assertFalse(occurrence_window(d, date(2026, 10, 31))['reason'])
        now = datetime(2026, 12, 21, tzinfo=timezone.utc)
        for days in (2, 14, 30):
            start, end = scheduled_window(now.isoformat(), (now + timedelta(days=days)).isoformat(), now)
            self.assertEqual(end - start, timedelta(days=days))
        for start, end, limit in ((now, now + timedelta(days=30, seconds=1), 30), (now, now + timedelta(days=8), 7), (now + timedelta(days=1), now + timedelta(days=31), 30)):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                scheduled_window(start.isoformat(), end.isoformat(), now, limit)


class MultiDayLifecycle:
    def test_two_week_visit_keeps_same_grant_across_restart_and_expires(self):
        d = fixture.definition(kind='once', date='2026-11-14', end_date='2026-11-28', end_time='09:00')
        self.store.save('cat-sitter', d, self.now, self.schedule_id)
        self.start_window()
        self.scheduler.tick(delivery=True)
        grant = self.grants()[0]
        if not hasattr(self.r, 'GUEST_MODE'):
            self.assertEqual(self.client.create_qurl.call_args.kwargs['session_duration'], '86400s')
            self.assertEqual(self.client.create_qurl.call_args.kwargs['expires_in'], '20160m')
        self.now += 10 * 86400
        self.store = ScheduleStore(self.store.path)
        self.scheduler = Scheduler(self.r, self.store, clock=lambda: self.now)
        self.scheduler.tick()
        self.assertEqual(self.grants()[0]['id'], grant['id'])
        self.assertTrue(grant_window_open(grant, datetime.fromtimestamp(self.now, timezone.utc)))
        self.now = fixture.instant('2026-11-28T09:00:00Z')
        self.assertFalse(grant_window_open(grant, datetime.fromtimestamp(self.now, timezone.utc)))
        self.scheduler.tick()
        self.assertEqual(self.grants(), [])

    def test_lowered_limit_prevents_mint_in_both_modes(self):
        self.store.save('cat-sitter', fixture.definition(kind='once', date='2026-11-14', end_day_offset=14), self.now, self.schedule_id)
        with patch('schedules.QURL_MAX_LIFETIME_DAYS', 7):
            self.start_window()
        self.assertEqual(self.grants(), [])


class LayerVMultiDayTests(MultiDayLifecycle, fixture.SchedulerFixture, unittest.TestCase):
    pass


class LocalMultiDayTests(MultiDayLifecycle, WallCalendarFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.r.SMTP_CONFIG_STORE.configured.return_value = True


class WallMultiDayTests(WallCalendarFixture, unittest.TestCase):
    def test_multiweek_projection_restores_same_qr_and_switches_back_to_back(self):
        d = fixture.definition(channel='tablet', verification_required=False, kind='once', date='2026-11-14', end_date='2026-11-28', end_time='09:00')
        self.store.save('cat-sitter', d, self.now, self.schedule_id)
        following = fixture.definition(channel='tablet', verification_required=False, kind='once', date='2026-11-28', end_date='2026-12-12', end_time='09:00')
        check_schedules(self.store, 'cat-sitter', self.now, following)
        self.store.save('cat-sitter', following, self.now)
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        first = self.tablets.load('cat-sitter')['projection']
        edited = fixture.definition(kind='once', date='2026-11-21', end_date='2026-12-05')
        with self.assertRaisesRegex(ValueError, 'issued invitation'):
            check_schedules(self.store, 'cat-sitter', self.now, edited, self.schedule_id)
        self.now += 8 * 86400
        self.scheduler = Scheduler(self.r, ScheduleStore(self.store.path), clock=lambda: self.now)
        self.scheduler.tick()
        publish_projection(self.r, self.now)
        self.assertEqual(self.tablets.load('cat-sitter')['projection']['url'], first['url'])
        self.now = first['end']
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        self.assertNotEqual(self.tablets.load('cat-sitter')['projection']['url'], first['url'])
        self.assertIn(self.id, self.tablets.load('cat-sitter')['tablets'])

    def test_overlap_across_multiple_days_and_weekly_self_overlap(self):
        def once(day, end, zone='UTC'):
            return fixture.definition(kind='once', date=day, end_date=end, timezone=zone, end_time='09:00')
        a = once('2026-11-14', '2026-11-28')
        for zone in ('UTC', 'Europe/Amsterdam'):
            self.assertTrue(schedules_overlap(a, once('2026-11-25', '2026-12-01', zone), self.now))
            self.assertFalse(schedules_overlap(a, once('2026-12-01', '2026-12-15', zone), self.now))
        self.assertFalse(schedules_overlap(a, once('2026-11-28', '2026-12-12'), self.now))
        for d in (fixture.definition(end_day_offset=2), fixture.definition(weekdays=[0], end_day_offset=14)):
            with self.subTest(d=d), self.assertRaisesRegex(ValueError, 'own next occurrence'):
                check_schedules(self.store, 'cat-sitter', self.now, d, self.schedule_id)
        for d in (fixture.definition(weekdays=[0], end_day_offset=7, end_time='09:00'), fixture.definition(weekdays=[0], first_date='2026-11-16', last_date='2026-11-16', end_day_offset=14)):
            check_schedules(self.store, 'cat-sitter', self.now, d, self.schedule_id)
        # An ongoing multi-day weekly occurrence that started over a week ago still conflicts.
        old = fixture.definition(weekdays=[0], first_date='2026-11-02', last_date='2026-11-02', end_day_offset=20)
        self.assertTrue(schedules_overlap(old, once('2026-11-15', '2026-11-16'), self.now))
