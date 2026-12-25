"""Tablet authority, calendar lifecycle and isolation using real durable stores."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import secrets
import tempfile
import time
from threading import Event, RLock
import unittest
from unittest.mock import patch

from guest_access import GuestAccessState
from wall_tablet import TabletStore, TabletSessions, active_projection, check_schedules, publish_projection, schedules_overlap, wifi_payload
from tests import test_broker_guest_sessions as broker_fixture
from tests import test_schedules as calendar_fixture
import ha_broker


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = TabletStore(Path(self.tmp.name) / 'pages')
        self.store.directory.mkdir()
        self.sessions = TabletSessions(Path(self.tmp.name) / 'sessions.sqlite3')
        self.id, self.pair = self.store.enroll('room', 'Hall tablet', 100)
        self.registration = self.store.load('room')['tablets'][self.id]

    def test_one_time_pairing_survives_restart_and_is_page_scoped(self):
        secret = self.sessions.pair('room', self.id, self.pair, self.registration, 101)
        self.assertTrue(secret)
        self.assertNotEqual(secret, self.pair)
        self.assertIsNone(self.sessions.pair('room', self.id, self.pair, self.registration, 102))
        restarted = TabletSessions(self.sessions.path)
        self.assertTrue(restarted.valid('room', self.id, secret, self.registration))
        self.assertFalse(restarted.valid('other', self.id, secret, self.registration))
        self.assertFalse(restarted.valid('room', self.id, self.pair, self.registration))
        self.assertNotIn(secret.encode(), self.sessions.path.read_bytes())
        self.assertNotIn(self.pair, self.store.path('room').read_text())
        self.assertEqual(self.sessions.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.store.path('room').stat().st_mode & 0o777, 0o640)

    def test_concurrent_pairing_consumes_setup_authorization_once(self):
        def attempt(_):
            return self.sessions.pair('room', self.id, self.pair, self.registration, 101)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt, range(8)))
        accepted = [secret for secret in results if secret is not None]
        self.assertEqual(len(accepted), 1)
        self.assertTrue(self.sessions.valid('room', self.id, accepted[0], self.registration))

    def test_storage_rejects_traversal_and_symlink_escape(self):
        for page in ('../secret', '/tmp/secret', 'room/../../secret', 'room\\secret', ' room', ''):
            with self.subTest(page=page), self.assertRaises(ValueError):
                self.store.load(page)
        self.store.path('linked').symlink_to(Path(self.tmp.name) / 'outside.json')
        with self.assertRaises(ValueError):
            self.store.load('linked')

    def test_expiry_and_individual_revocation(self):
        self.assertIsNone(self.sessions.pair('room', self.id, self.pair, self.registration, 700))
        with self.assertRaisesRegex(ValueError, 'already has a tablet'):
            self.store.enroll('room', 'Other', 101)
        second, _ = self.store.enroll('room', 'Other', 101, replace=True)
        self.store.revoke('room', self.id)
        self.assertNotIn(self.id, self.store.load('room')['tablets'])
        self.assertIn(second, self.store.load('room')['tablets'])

    def test_wifi_encoding_and_owner_readback_does_not_return_password(self):
        wifi = dict(ssid='Room;:,"\\', password='pass;:,"\\word', hidden=True, security='WPA')
        self.store.wifi('room', wifi)
        self.assertEqual(wifi_payload(wifi), 'WIFI:T:WPA;S:Room\\;\\:\\,\\"\\\\;P:pass\\;\\:\\,\\"\\\\word;H:true;;')
        public = self.store.public('room')
        self.assertNotIn('password', public['wifi'])
        self.assertTrue(public['wifi_password_saved'])
        self.store.wifi('room', {**wifi, 'password': None})
        self.assertEqual(self.store.load('room')['wifi']['password'], wifi['password'])
        self.store.wifi('room', None)
        self.assertIsNone(self.store.load('room')['wifi'])


class WallCalendarFixture(calendar_fixture.SchedulerFixture):
    def setUp(self):
        super().setUp()
        self.r.PAGES_DIR = self.root / 'pages'
        self.r.SCHEDULE_STORE = self.store
        self.r.GUEST_ACCESS = GuestAccessState(self.r.PAGES_DIR)
        self.r.GUEST_ACCESS.set_mode('local')
        self.r.GUEST_ACCESS.set_local_config(dict(hostname='test.duckdns.org', private_ip='192.168.1.5', host_port=8443,
            source_networks=['192.168.1.0/24'], acme_email='owner@example.test', accept_lets_encrypt_terms=True))
        self.r.GUEST_MODE = 'local'
        self.r.MANAGED_GUEST_MODE = True
        self.r.SMTP_CONFIG_STORE.configured.return_value = False
        self.enterContext(patch('schedules.local_schedule_ready', return_value=True))
        self.d = calendar_fixture.definition(channel='tablet', verification_required=False)
        self.store.save('cat-sitter', self.d, self.now, self.schedule_id)
        page = self.r.PAGE_STORE.load('cat-sitter')
        self.r.PAGE_STORE.replace('cat-sitter', {**page, 'wall_tablet': True})
        self.tablets = TabletStore(self.r.PAGES_DIR)
        self.id, _ = self.tablets.enroll('cat-sitter', 'Room tablet', self.now)


class WallCalendarTests(WallCalendarFixture, unittest.TestCase):
    def test_idle_projection_skips_writes_but_renews_active_and_clears_once(self):
        with patch.object(self.tablets, 'save', wraps=self.tablets.save) as save:
            for _ in range(20):
                self.tablets.publish('cat-sitter', None)
            save.assert_not_called()
            projection = dict(issued_at=100, valid_until=115, end=200)
            self.tablets.publish('cat-sitter', projection)
            renewed = {**projection, 'issued_at':105, 'valid_until':120}
            self.tablets.publish('cat-sitter', renewed)
            self.assertEqual(self.tablets.load('cat-sitter')['projection'], renewed)
            self.assertEqual(save.call_count, 2)
            self.tablets.publish('cat-sitter', None)
            for _ in range(20):
                self.tablets.publish('cat-sitter', None)
            self.assertEqual(save.call_count, 3)
            self.assertIsNone(TabletStore(self.r.PAGES_DIR).load('cat-sitter')['projection'])

    def test_calendar_start_restart_expiry_and_next_visit_without_email(self):
        self.scheduler.tick()
        publish_projection(self.r, self.now)
        self.assertIsNone(self.tablets.load('cat-sitter')['projection'])
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        first = self.tablets.load('cat-sitter')['projection']
        self.assertTrue(first)
        self.assertTrue(self.grants()[0]['qurl_link'])
        self.sender.assert_not_called()
        self.client.create_qurl.assert_not_called()
        self.now += 60
        self.scheduler = calendar_fixture.Scheduler(self.r, self.store, clock=lambda: self.now)
        self.scheduler.tick()
        publish_projection(self.r, self.now)
        self.assertEqual(first['url'], self.tablets.load('cat-sitter')['projection']['url'])
        self.now = first['end']
        self.assertIsNone(active_projection(self.tablets.load('cat-sitter'), self.r.PAGE_STORE.load('cat-sitter'), self.now))
        self.scheduler.tick()
        publish_projection(self.r, self.now)
        self.assertIsNone(self.tablets.load('cat-sitter')['projection'])
        self.assertIn(self.id, self.tablets.load('cat-sitter')['tablets'])
        self.now = first['start'] + 86400
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        second = self.tablets.load('cat-sitter')['projection']
        self.assertNotEqual(first['url'], second['url'])

    def test_tablet_history_and_email_replacement_are_separate(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        row = self.store.work()[0]
        guest = self.store.schedules('cat-sitter')[0]['guest_id']
        events = self.store.delivery_timeline('cat-sitter', guest, None, (self.now + 1000, 'z'), now=self.now + 120)
        self.assertEqual(events[0]['channel'], 'tablet')
        self.assertFalse(events[0]['can_replace'])
        with self.assertRaisesRegex(ValueError, 'cannot be replaced by email'):
            self.store.replace_invitation('cat-sitter', row['id'], self.now + 120, 'local', {row['record']['grant_id']})
        self.assertEqual(self.store.work()[0]['state'], 'accepted')

    def test_back_to_back_visits_switch_without_retaining_previous_invitation(self):
        self.store.save('cat-sitter', {**self.d, 'start_time': '12:00', 'end_time': '13:00'}, self.now)
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        first = self.tablets.load('cat-sitter')['projection']
        self.now = first['end']
        self.scheduler.tick()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        second = self.tablets.load('cat-sitter')['projection']
        self.assertEqual(second['start'], first['end'])
        self.assertNotEqual(second['url'], first['url'])
        self.assertEqual(len(self.grants()), 1)

    def test_overlap_back_to_back_overnight_timezone_and_dst(self):
        def d(**kw):
            return calendar_fixture.definition(channel='tablet', verification_required=False, **kw)
        self.assertTrue(schedules_overlap(d(), d(start_time='11:00'), self.now))
        self.assertFalse(schedules_overlap(d(), d(start_time='12:00', end_time='13:00'), self.now))
        self.assertTrue(schedules_overlap(d(start_time='23:00', end_time='02:00', next_day=True), d(start_time='01:00', end_time='03:00'), self.now))
        self.assertFalse(schedules_overlap(d(weekdays=[0]), d(weekdays=[1]), self.now))
        with self.assertRaises(ValueError):
            check_schedules(self.store, 'cat-sitter', self.now, d())
        check_schedules(self.store, 'cat-sitter', self.now, d(start_time='12:00', end_time='13:00'))
        # Nonexistent one-time clocks are skipped by the existing calendar.
        gap = d(kind='once', date='2027-03-14', timezone='America/New_York', start_time='02:30', end_time='04:00')
        self.assertFalse(schedules_overlap(gap, gap, self.now))
        a = d(kind='once', date='2026-11-15')
        b = d(kind='once', date='2026-11-15', timezone='Europe/Amsterdam', start_time='10:00', end_time='13:00')
        self.assertTrue(schedules_overlap(a, b, self.now))


class TabletBrokerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = broker_fixture.BrokerGuestSessionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        f = self.fixture
        self.state = GuestAccessState(f.pages.directory)
        self.state.set_local_config(dict(hostname='test.duckdns.org', private_ip='192.168.1.5', host_port=8443,
            source_networks=['192.168.1.0/24'], acme_email='owner@example.test', accept_lets_encrypt_terms=True))
        self.state.set_mode('local')
        f.registry.write_text(json.dumps({'page-a': {'hash': sha256(f.cap_a.encode()).hexdigest(), 'transport': 'local'},
                                         'page-b': {'hash': sha256(f.cap_b.encode()).hexdigest(), 'transport': 'local'}}))
        self.enterContext(patch('ha_broker.local_dns_allowed', return_value=True))
        self.enterContext(patch('ha_broker.local_certificate_allowed', return_value=True))
        self.secret = secrets.token_urlsafe(32)
        page = f.pages.load('page-a')
        page.update(wall_tablet=True, tablet_wifi_enabled=True, tablet_wifi_between_visits=True)
        grant = page['access_grants'][0]
        grant.update(transport='local', wall_tablet=True, token_hash=sha256(self.secret.encode()).hexdigest())
        f.pages.replace('page-a', page)
        self.store = TabletStore(f.pages.directory)
        self.tablet, pair = self.store.enroll('page-a', 'Wall', time.time())
        self.projection = dict(visit='visit-one', grant_id=f.grant_a, token_hash=grant['token_hash'], start=time.time()-1,
            end=f.expiry.timestamp(), url=f'https://test.duckdns.org:8443/g/page-a/{f.grant_a}/?bootstrap={self.secret}',
            issued_at=time.time()-1, valid_until=time.time()+15)
        self.store.publish('page-a', self.projection)
        self.store.wifi('page-a', dict(ssid='Test network', password='test-password', security='WPA', hidden=False))
        status, result = self.call('pair', secret=pair)
        self.assertEqual(status, 200, result)
        self.session = result['session']

    def call(self, operation, secret=None, **extra):
        f = self.fixture
        return f.request('/guest/v1/tablet-action' if operation == 'action' else '/guest/v1/tablet', f.cap_a, 'page-a',
            dict(operation=operation, tablet_id=self.tablet, secret=secret or self.session, **extra))

    def test_tablet_and_multiple_phone_sessions_are_separate(self):
        f = self.fixture
        status, tablet = self.call('view')
        self.assertEqual(status, 200, tablet)
        cards = {r['id']: r for r in tablet['resources']}
        self.assertEqual(cards['wall-access']['qr'], self.projection['url'])
        self.assertIn('test-password', cards['wall-wifi']['qr'])
        phones = []
        for _ in range(2):
            status, phone = f.exchange(f.cap_a, 'page-a', f.grant_a, self.secret)
            self.assertEqual(status, 200, phone)
            phones.append(phone['session'])
        self.assertNotEqual(*phones)
        for session in phones:
            status, view = f.request('/guest/v1/page-view', f.cap_a, 'page-a', dict(grant_id=f.grant_a, session=session))
            self.assertEqual(status, 200, view)
            self.assertNotIn('wall_tablet', view)
            self.assertNotIn('WIFI:', json.dumps(view))
            self.assertNotIn('test-password', json.dumps(view))
            self.assertNotEqual(self.call('view', secret=session)[0], 200)
        self.assertNotEqual(f.request('/guest/v1/page-view', f.cap_a, 'page-a', dict(grant_id=f.grant_a, session=self.session))[0], 200)
        self.assertNotEqual(f.request('/guest/v1/tablet', f.cap_b, 'page-b', dict(operation='view', tablet_id=self.tablet, secret=self.session))[0], 200)

    def test_expiry_offline_projection_and_revocation(self):
        self.store.publish('page-a', {**self.projection, 'valid_until': time.time()-1})
        status, inactive = self.call('view')
        self.assertEqual(status, 200, inactive)
        self.assertFalse(inactive['wall_tablet']['active'])
        self.assertEqual(inactive['resources'], [])
        self.assertNotIn('test-password', json.dumps(inactive))
        self.assertNotIn('WIFI:', json.dumps(inactive))
        action = dict(visit='visit-one', resource_id='garden', action_id='turn_on', parameters={}, proximity=None)
        self.assertNotEqual(self.call('action', **action)[0], 200)
        ha_broker.HA_CLIENT.call_service.assert_not_called()
        self.store.publish('page-a', self.projection)
        self.assertEqual(self.call('view')[0], 200)
        self.store.revoke('page-a', self.tablet)
        self.assertNotEqual(self.call('view')[0], 200)

    def test_mode_change_disable_and_read_race_deny(self):
        self.state.set_mode('layerv')
        self.assertNotEqual(self.call('view')[0], 200)
        self.state.set_mode('local')
        def disable(*args):
            page = self.fixture.pages.load('page-a')
            self.fixture.pages.replace('page-a', {**page, 'wall_tablet': False})
            return []
        ha_broker.HA_CLIENT.get_states.side_effect = disable
        self.assertNotEqual(self.call('view')[0], 200)
        ha_broker.HA_CLIENT.call_service.assert_not_called()

    def test_action_rechecks_enrollment_and_visit_before_ha(self):
        action = dict(visit='visit-one', resource_id='garden', action_id='turn_on', parameters={}, proximity=None)
        status, result = self.call('action', **action)
        self.assertEqual(status, 200, result)
        ha_broker.HA_CLIENT.call_service.assert_called_once()
        self.assertNotEqual(self.call('action', **{**action, 'visit': 'next-visit'})[0], 200)
        self.assertEqual(ha_broker.HA_CLIENT.call_service.call_count, 1)

    def test_revocation_during_action_preparation_prevents_ha_dispatch(self):
        original = ha_broker._service_data
        def revoke_before_dispatch(*args, **kwargs):
            result = original(*args, **kwargs)
            self.store.revoke('page-a', self.tablet)
            return result
        with patch('ha_broker._service_data', side_effect=revoke_before_dispatch):
            status, _ = self.call('action', visit='visit-one', resource_id='garden',
                                  action_id='turn_on', parameters={}, proximity=None)
        self.assertNotEqual(status, 200)
        ha_broker.HA_CLIENT.call_service.assert_not_called()

class WallOwnerRoutesTests(WallCalendarFixture, unittest.TestCase):
    # Keep fixture helpers without duplicating inherited test discovery below.
    route = calendar_fixture.ScheduleRoutesTests.route

    def test_owner_overlap_edit_pause_and_back_to_back(self):
        overlap = {**self.d, 'label': 'Second visit', 'start_time': '11:00', 'end_time': '13:00'}
        reply = self.route({'definition': overlap})
        self.assertEqual(reply.call_args.args[0], 400)
        following = {**overlap, 'start_time': '12:00'}
        reply = self.route({'definition': following})
        self.assertEqual(reply.call_args.args[0], 200)
        second = reply.call_args.args[1]['id']
        self.assertEqual(self.route({'definition': overlap}, '/' + second).call_args.args[0], 400)
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        reply = self.route({'action': 'pause'}, '/' + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 200)
        self.assertEqual(self.grants(), [])
        self.assertIsNone(self.tablets.load('cat-sitter')['projection'])
        self.assertIn(self.id, self.tablets.load('cat-sitter')['tablets'])

    def test_enabling_validates_local_mode_and_existing_overlaps(self):
        from wall_tablet import page_change
        from pages import PageConfigError
        self.r.PageConfigError = PageConfigError
        page = self.r.PAGE_STORE.load('cat-sitter')
        self.state = self.r.GUEST_ACCESS
        self.state.set_mode('layerv')
        with self.assertRaises(PageConfigError):
            page_change(self.r, 'cat-sitter', page)
        self.state.set_mode('local')
        self.store.save('cat-sitter', self.d, self.now)
        with patch('wall_tablet.time.time', return_value=self.now), self.assertRaises(PageConfigError):
            page_change(self.r, 'cat-sitter', page)

    def test_tablet_admin_requires_owner_and_hides_secrets(self):
        from wall_tablet import handle_admin
        from types import SimpleNamespace
        from unittest.mock import Mock
        from pages import PageNotFoundError
        self.r.PageNotFoundError = PageNotFoundError
        handler = SimpleNamespace(_require_admin=Mock(return_value=False), _send_json=Mock())
        self.assertTrue(handle_admin(handler, '/api/admin/pages/cat-sitter/tablets', self.r, {'action':'enroll','label':'Room'}))
        handler._send_json.assert_not_called()
        handler._require_admin.return_value = True
        handle_admin(handler, '/api/admin/pages/cat-sitter/tablets', self.r)
        result = handler._send_json.call_args.args[1]
        self.assertEqual(len(result['tablets']), 1)
        self.assertNotIn('pair_hash', json.dumps(result))


class SingleTabletAndModeTests(WallCalendarFixture, unittest.TestCase):
    def test_mode_change_requires_confirmation_and_does_not_restore_old_access(self):
        from wall_tablet import page_change
        from pages import PageConfigError
        self.r.PageConfigError = PageConfigError
        page = self.r.PAGE_STORE.load('cat-sitter')
        changed = {**page, 'wall_tablet': False}
        with self.assertRaisesRegex(PageConfigError, 'Confirm changing'):
            page_change(self.r, page['id'], changed, page)
        self.assertIn(self.id, self.tablets.load(page['id'])['tablets'])
        page_change(self.r, page['id'], {**changed, 'access_mode_confirmation': 'SWITCH'}, page)
        self.assertEqual(self.tablets.load(page['id'])['tablets'], {})
        self.assertEqual(self.r.PAGE_STORE.load(page['id'])['access_grants'], [])
        self.assertEqual(self.store.get(self.schedule_id)['status'], 'revoked')

    def test_replace_requires_confirmation_and_preserves_guest_schedule(self):
        from wall_tablet import handle_admin
        from types import SimpleNamespace
        from unittest.mock import Mock
        from pages import PageNotFoundError
        self.r.PageNotFoundError = PageNotFoundError
        h = SimpleNamespace(_require_admin=Mock(return_value=True), _send_json=Mock())
        path='/api/admin/pages/cat-sitter/tablets'
        handle_admin(h,path,self.r,{'action':'enroll','label':'Second'})
        self.assertEqual(h._send_json.call_args.args[0],400)
        handle_admin(h,path,self.r,{'action':'replace','label':'Replacement'})
        self.assertEqual(h._send_json.call_args.args[0],400)
        self.assertIn(self.id,self.tablets.load('cat-sitter')['tablets'])
        handle_admin(h,path,self.r,{'action':'replace','label':'Replacement','confirmation':'REPLACE'})
        self.assertEqual(h._send_json.call_args.args[0],200)
        self.assertNotIn(self.id,self.tablets.load('cat-sitter')['tablets'])
        self.assertEqual(len(self.tablets.load('cat-sitter')['tablets']),1)
        self.assertEqual(self.store.get(self.schedule_id)['status'],'enabled')

    def test_occupied_month_includes_multi_day_and_issued_windows_after_edit(self):
        from wall_tablet import occupied_month
        from datetime import datetime, timezone
        self.start_window()
        self.scheduler.tick(delivery=True)
        month=datetime.fromtimestamp(self.now,timezone.utc).strftime('%Y-%m')
        windows=occupied_month(self.store,'cat-sitter',month,'UTC',self.now,exclude=self.schedule_id)
        self.assertTrue(windows)
        self.assertTrue(windows[0]['issued'])
        self.assertEqual(windows[0]['schedule_id'], self.schedule_id)
        self.assertEqual(windows[0]['guest_id'], self.store.get(self.schedule_id)['guest_id'])
        self.assertLessEqual(windows[0]['start'],self.now)
        self.assertGreater(windows[0]['end'],self.now)
        self.assertTrue(occupied_month(self.store,'cat-sitter','2099-01','UTC',self.now))
        with self.assertRaises(ValueError):
            occupied_month(self.store,'cat-sitter',month,'invalid-zone',self.now)

    def test_occupied_month_includes_stay_starting_in_previous_month(self):
        from wall_tablet import occupied_month
        from datetime import datetime, timezone
        self.store.status(self.schedule_id, 'paused', self.now)
        self.store.save('cat-sitter',calendar_fixture.definition(kind='once',channel='tablet',verification_required=False,
            date='2099-01-30',start_time='12:00',end_time='10:00',end_day_offset=4),self.now)
        windows=occupied_month(self.store,'cat-sitter','2099-02','UTC',self.now)
        self.assertEqual(len(windows),1)
        self.assertEqual(datetime.fromtimestamp(windows[0]['start'],timezone.utc).day,30)
        self.assertEqual(datetime.fromtimestamp(windows[0]['end'],timezone.utc).day,3)

class StartNowTests(unittest.TestCase):
    def test_start_now_uses_server_time_and_preserves_end_and_lifetime(self):
        from datetime import date
        from schedules import validate_schedule, occurrence_window, upcoming, ScheduleStore
        now = calendar_fixture.instant('2026-12-23T06:59:37+00:00')
        payload = dict(label='Family', channel='tablet', timezone='America/Phoenix', kind='once',
                       date='2026-12-21', end_date='2026-12-24', start_time='00:00', end_time='12:00',
                       delivery='at_start', verification_required=False, one_time_use=False, start_now=True)
        d = validate_schedule(payload, now=now)
        self.assertEqual(d['date'], '2026-12-22')
        w = occurrence_window(d, date(2026, 12, 22))
        self.assertEqual(w['start'], now)
        self.assertEqual(w['end'], calendar_fixture.instant('2026-12-24T19:00:00+00:00'))
        self.assertEqual(upcoming(d, now)[0]['start'], now)
        with tempfile.TemporaryDirectory() as root:
            store = ScheduleStore(Path(root)/'schedule.sqlite')
            id = store.save('room', d, now)
            store.plan(store.get(id), now)
            rows = store.work()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['start'], now)
            self.assertEqual(rows[0]['state'], 'pending')
            store.plan(store.get(id), now + 20)
            self.assertEqual(len(store.work()), 1)
        for changes in ({'kind':'weekly'}, {'channel':'email'}, {'start_now':'true'}, {'end_date':'2027-02-01'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_schedule({**payload, **changes}, now=now)

    def test_normal_schedules_do_not_accept_injected_immediate_timestamp(self):
        from schedules import validate_schedule, upcoming
        now = calendar_fixture.instant('2026-12-23T10:00:00+00:00')
        d = validate_schedule(dict(label='Family',channel='tablet',timezone='UTC',kind='once',date='2026-12-23',
            end_date='2026-12-24', start_time='09:00',end_time='12:00',delivery='at_start',verification_required=False,
            start_now_at=now),now=now)
        self.assertNotIn('start_now_at',d)
        self.assertEqual(upcoming(d,now),[])


class GuestSharingTests(WallCalendarFixture, unittest.TestCase):
    route = calendar_fixture.ScheduleRoutesTests.route

    def test_slow_email_does_not_block_renewal_or_owner_revocation(self):
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        original = self.grants()
        self.r.SMTP_CONFIG_STORE.configured.return_value = True
        page_lock = RLock()
        self.r.page_action_lock = lambda _: page_lock
        sending, finish = Event(), Event()
        def slow_send(*args, **kwargs):
            self.assertIn(original[0]['qurl_link'], args[3])
            sending.set()
            if not finish.wait(5):
                raise RuntimeError('Test delivery was not released')
        def renew_and_revoke():
            publish_projection(self.r, self.now + 5)
            self.assertEqual(self.tablets.load('cat-sitter')['projection']['issued_at'], self.now + 5)
            with page_lock, self.r.GUEST_ACCESS.locked(exclusive=True):
                self.r.PAGE_STORE.revoke_page_access_grants('cat-sitter')
                self.tablets.publish('cat-sitter', None)
        with patch('schedule_routes.send_email', side_effect=slow_send), ThreadPoolExecutor(max_workers=2) as pool:
            delivery = pool.submit(self.route, {'action':'email_guest','email':'guest@example.test'}, '/' + self.schedule_id)
            try:
                self.assertTrue(sending.wait(2))
                pool.submit(renew_and_revoke).result(timeout=2)
                self.assertFalse(delivery.done())
            finally:
                finish.set()
            self.assertEqual(delivery.result(timeout=2).call_args.args, (200, {'sent':True}))
        self.assertEqual(self.grants(), [])
        self.assertIsNone(self.tablets.load('cat-sitter')['projection'])
        reply = self.route({'action':'share_guest'}, '/' + self.schedule_id)
        self.assertEqual(reply.call_args.args[0], 400)

    def test_only_owner_can_share_current_stay_and_email_reuses_invitation(self):
        self.route({'action':'share_guest'}, '/' + self.schedule_id, authorized=False).assert_not_called()
        response = self.route({'action':'share_guest'}, '/' + self.schedule_id)
        self.assertEqual(response.call_args.args[0], 400)
        self.start_window()
        self.scheduler.tick(delivery=True)
        publish_projection(self.r, self.now)
        original = self.grants()
        result = self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args
        self.assertEqual(result[0], 200)
        self.assertEqual(result[1]['url'], original[0]['qurl_link'])
        self.assertNotIn('wifi', result[1])
        self.assertNotIn('pair', result[1])
        self.assertEqual(self.route({'action':'email_guest','email':'guest@example.test'}, '/' + self.schedule_id).call_args.args[0], 400)
        self.r.SMTP_CONFIG_STORE.configured.return_value = True
        with patch('schedule_routes.send_email') as send:
            result = self.route({'action':'email_guest','email':'guest@example.test'}, '/' + self.schedule_id)
            self.assertEqual(result.call_args.args, (200, {'sent':True}))
            self.assertIn(original[0]['qurl_link'], send.call_args.args[3])
            self.assertIn('local network', send.call_args.args[3])
            self.assertIn('local network', send.call_args.kwargs['html_body'])
            send.assert_called_once()
        self.assertEqual(self.grants(), original)
        self.assertEqual(self.route({'action':'share_guest'}, '/wrong').call_args.args[0], 400)
        # Expired projection, paused stay, deleted grant, disabled page and mode
        # changes must never return a retained invitation from disk.
        projection = self.tablets.load('cat-sitter')['projection']
        self.tablets.publish('cat-sitter', {**projection, 'valid_until':self.now})
        self.assertEqual(self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args[0], 400)
        self.tablets.publish('cat-sitter', projection)
        self.store.status(self.schedule_id, 'paused', self.now)
        self.assertEqual(self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args[0], 400)
        self.store.status(self.schedule_id, 'enabled', self.now)
        page = self.r.PAGE_STORE.load('cat-sitter')
        for replacement in ({**page, 'wall_tablet':False}, {**page, 'access_grants':[]}):
            self.r.PAGE_STORE.replace('cat-sitter', replacement)
            self.assertEqual(self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args[0], 400)
        self.r.PAGE_STORE.replace('cat-sitter', page)
        self.r.GUEST_ACCESS.set_mode('layerv')
        self.assertEqual(self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args[0], 400)
        self.r.GUEST_ACCESS.set_mode('local')
        self.now = projection['end']
        self.assertEqual(self.route({'action':'share_guest'}, '/' + self.schedule_id).call_args.args[0], 400)
