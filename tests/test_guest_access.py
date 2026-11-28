"""Security boundaries for optional local guest access."""

import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from guest_access import BackupGeneration, GuestAccessState, durable_write, local_dns_allowed, validate_local_config


ROOT = Path(__file__).resolve().parents[1]


def load_worker(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'homeassistant-app' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GuestAccessSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_backup_marker_detects_rollback_and_migration_is_once_only(self):
        generation = BackupGeneration(self.root)
        self.assertEqual(generation.check(initialized=False), 'legacy')
        generation.rotate()
        backup = generation.included.read_bytes()
        generation.rotate()
        self.assertEqual(generation.check(initialized=True), 'current')
        generation.included.write_bytes(backup)
        self.assertEqual(generation.check(initialized=True), 'rollback')
        generation.included.unlink()
        generation.excluded.unlink()
        self.assertEqual(generation.check(initialized=True), 'rollback')
        generation.included.write_bytes(backup)
        self.assertEqual(generation.check(initialized=True), 'rollback')

    def test_dns_good_is_bound_to_hostname_ip_and_freshness(self):
        path = self.root / 'dns.json'
        now = time.time()
        def save(state, verified_at=now):
            durable_write(path, json.dumps({'hostname': 'test.duckdns.org',
                'private_ip': '192.168.1.5', 'state': state,
                'verified_at': verified_at}).encode())
        save('good')
        self.assertTrue(local_dns_allowed(path, 'test.duckdns.org', '192.168.1.5'))
        self.assertFalse(local_dns_allowed(path, 'other.duckdns.org', '192.168.1.5'))
        self.assertFalse(local_dns_allowed(path, 'test.duckdns.org', '192.168.1.6'))
        save('mismatch')
        self.assertFalse(local_dns_allowed(path, 'test.duckdns.org', '192.168.1.5'))
        save('good', now - 24 * 3600 - 1)
        self.assertFalse(local_dns_allowed(path, 'test.duckdns.org', '192.168.1.5'))

    def test_confirmed_dns_mismatch_wins_over_resolver_outage(self):
        worker = load_worker('local_provisioner')
        config = {'hostname': 'test.duckdns.org', 'private_ip': '192.168.1.5'}
        def records(_hostname, kind, base):
            if 'cloudflare' in base:
                return {'192.168.1.6'} if kind == 'A' else set()
            raise OSError('resolver unavailable')
        with patch.object(worker, '_resolver_records', side_effect=records):
            self.assertEqual(worker.verify_public_dns(config), 'mismatch')
        with patch.object(worker, '_resolver_records', side_effect=OSError('offline')):
            self.assertEqual(worker.verify_public_dns(config), 'unavailable')

    def test_existing_local_connection_rechecks_dns_before_proxying(self):
        config = {'hostname': 'test.duckdns.org', 'private_ip': '192.168.1.5',
                  'host_port': 8443, 'source_networks': ['192.168.1.0/24'],
                  'acme_email': 'owner@example.com', 'accept_lets_encrypt_terms': True}
        with patch.dict(os.environ, {'LOCAL_GUEST_CONFIG_JSON': json.dumps(config)}):
            listener = load_worker('local_listener')
        handler = object.__new__(listener.LocalGuestHandler)
        handler.server = Mock(expiry=time.time() + 3600)
        handler._deny = Mock()
        with (patch.object(listener, 'local_dns_allowed', return_value=False),
              patch.object(listener, 'HTTPConnection') as upstream):
            handler._proxy('GET')
        handler._deny.assert_called_once()
        upstream.assert_not_called()

    def test_transition_waits_for_dispatched_operation(self):
        state = GuestAccessState(self.root)
        state.set_mode('layerv')
        entered = threading.Event()
        release = threading.Event()
        changed = threading.Event()
        def dispatched_action():
            with state.locked():
                entered.set()
                release.wait(3)
        def transition():
            with state.locked(exclusive=True):
                state.set_mode('transition')
            changed.set()
        action = threading.Thread(target=dispatched_action)
        action.start()
        self.assertTrue(entered.wait(1))
        switch = threading.Thread(target=transition)
        switch.start()
        try:
            self.assertFalse(changed.wait(0.1))
        finally:
            release.set()
            action.join(2)
            switch.join(2)
        self.assertTrue(changed.is_set())
        self.assertEqual(state.mode(), 'transition')

    def test_config_rejects_public_address_or_public_source(self):
        config = {'hostname': 'test.duckdns.org', 'private_ip': '192.168.1.5',
                  'host_port': 8443, 'source_networks': ['192.168.1.0/24'],
                  'acme_email': 'owner@example.com', 'accept_lets_encrypt_terms': True}
        self.assertEqual(validate_local_config(config)['private_ip'], '192.168.1.5')
        for field, value in (('private_ip', '8.8.8.8'),
                             ('source_networks', ['0.0.0.0/0']),
                             ('hostname', 'unrelated.example.com')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_local_config({**config, field: value})


if __name__ == '__main__':
    unittest.main()
