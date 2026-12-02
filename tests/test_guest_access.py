"""Security boundaries for optional local guest access."""

import importlib.util
from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from guest_access import BackupGeneration, GuestAccessState, certificate_expiry, durable_write, local_certificate_allowed, local_dns_allowed, validate_local_config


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

    def test_certificate_expiry_is_bound_to_hostname_and_ip(self):
        path = self.root / 'certificate-status.json'
        def save(expires_at):
            durable_write(path, json.dumps({'hostname': 'test.duckdns.org',
                'private_ip': '192.168.1.5', 'expires_at': expires_at}).encode())
        save(time.time() + 60)
        self.assertTrue(local_certificate_allowed(path, 'test.duckdns.org', '192.168.1.5'))
        self.assertFalse(local_certificate_allowed(path, 'other.duckdns.org', '192.168.1.5'))
        self.assertFalse(local_certificate_allowed(path, 'test.duckdns.org', '192.168.1.6'))
        save(time.time() - 1)
        self.assertFalse(local_certificate_allowed(path, 'test.duckdns.org', '192.168.1.5'))
        save('Infinity')
        self.assertFalse(local_certificate_allowed(path, 'test.duckdns.org', '192.168.1.5'))

    def test_provisioner_publishes_certificate_status_after_install(self):
        worker = load_worker('local_provisioner')
        config = {'hostname': 'test.duckdns.org', 'private_ip': '192.168.1.5',
                  'acme_email': 'owner@example.com'}
        private = self.root / 'private'
        certificates = private / 'production' / 'certificates'
        certificates.mkdir(parents=True)
        (certificates / 'test.duckdns.org.crt').write_bytes(b'certificate')
        (certificates / 'test.duckdns.org.key').write_bytes(b'key')
        status = self.root / 'certificate-status.json'
        expiry = time.time() + 3600
        with (patch.object(worker, 'PRIVATE', private),
              patch.object(worker, 'TLS', self.root / 'tls'),
              patch.object(worker, 'CERT_STATUS', status),
              patch.object(worker, '_lego'),
              patch.object(worker, 'certificate_expiry', return_value=expiry)):
            self.assertEqual(worker._install_certificate(config), expiry)
        self.assertEqual((self.root / 'tls/certificate.pem').read_bytes(), b'certificate')
        self.assertEqual((self.root / 'tls/private-key.pem').read_bytes(), b'key')
        self.assertTrue(local_certificate_allowed(status, 'test.duckdns.org', '192.168.1.5'))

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
        handler.path = '/g/page-a/grant_abcdefghijklmnop/'
        handler._deny = Mock()
        with (patch.object(listener, 'local_dns_allowed', return_value=False),
              patch.object(listener, 'HTTPConnection') as upstream):
            handler._proxy('GET')
        handler._deny.assert_called_once()
        upstream.assert_not_called()

    def _local_listener(self):
        config = {'hostname': 'test.duckdns.org', 'private_ip': '192.168.1.5',
                  'host_port': 8443, 'source_networks': ['192.168.1.0/24'],
                  'acme_email': 'owner@example.com', 'accept_lets_encrypt_terms': True}
        with patch.dict(os.environ, {'LOCAL_GUEST_CONFIG_JSON': json.dumps(config)}):
            return load_worker('local_listener')

    @staticmethod
    def _handler(listener):
        handler = object.__new__(listener.LocalGuestHandler)
        handler.server = Mock(expiry=time.time() + 3600)
        handler.client_address = ('192.168.1.2', 5000)
        handler.path = '/g/page-a/grant_abcdefghijklmnop/'
        handler.headers = Message()
        handler.headers.add_header('Host', 'test.duckdns.org:8443')
        handler.rfile = BytesIO()
        handler.wfile = BytesIO()
        handler._deny = Mock()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        return handler

    def test_disabled_qr_identifier_stops_at_listener_before_guest_infrastructure(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.path = '/request/' + 'A' * 43
        with (patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener.QR_ROUTES, 'allows', return_value=False) as registry,
              patch.object(listener, '_routes') as guest_routes,
              patch.object(listener, 'HTTPConnection') as backend,
              patch.object(listener.REQUEST_SLOTS, 'acquire') as slots):
            handler._proxy('POST')
        registry.assert_called_once_with('A' * 43)
        handler._deny.assert_called_once_with(listener.HTTPStatus.NOT_FOUND)
        guest_routes.assert_not_called()
        backend.assert_not_called()
        slots.assert_not_called()

    def test_app_option_off_stops_qr_before_identifier_lookup_or_body(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.path = '/request/' + 'A' * 43
        with (patch.object(listener, 'QR_REQUEST_TOKEN', ''),
              patch.object(listener.QR_ROUTES, 'allows') as registry,
              patch.object(listener, '_routes') as guest_routes,
              patch.object(listener, 'HTTPConnection') as backend,
              patch.object(listener.REQUEST_SLOTS, 'acquire') as slots):
            handler._proxy('POST')
        handler._deny.assert_called_once_with(listener.HTTPStatus.NOT_FOUND)
        registry.assert_not_called()
        guest_routes.assert_not_called()
        backend.assert_not_called()
        slots.assert_not_called()

    def test_enabled_qr_post_forwards_only_form_fields_and_origin(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        identifier = 'A' * 43
        handler.path = '/request/' + identifier
        handler.headers.add_header('Origin', 'https://test.duckdns.org:8443')
        handler.headers.add_header('Content-Type', 'application/x-www-form-urlencoded')
        body = b'name=Visitor&email=guest%40example.test'
        handler.headers.add_header('Content-Length', str(len(body)))
        handler.rfile = BytesIO(body)
        response = Mock(status=listener.HTTPStatus.ACCEPTED)
        response.read.return_value = b'{"received":true}'
        with (patch.object(listener.QR_ROUTES, 'allows', return_value=True),
              patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener.QR_SOURCE_LIMIT, 'allow', return_value=True),
              patch.object(listener.QR_IDENTIFIER_LIMIT, 'allow', return_value=True),
              patch.object(listener.QR_GLOBAL_LIMIT, 'allow', return_value=True),
              patch.object(listener, 'HTTPConnection') as connection,
              patch.object(listener, '_routes') as guest_routes):
            connection.return_value.getresponse.return_value = response
            handler._proxy('POST')
        guest_routes.assert_not_called()
        request = connection.return_value.request.call_args
        self.assertEqual(request.args[:2], ('POST', '/api/qr/requests/' + identifier))
        self.assertEqual(json.loads(request.kwargs['body']),
                         {'name': 'Visitor', 'email': 'guest@example.test'})
        self.assertEqual(request.kwargs['headers'], {
            'Content-Type': 'application/json',
            'Origin': 'https://test.duckdns.org:8443',
            'X-QR-Request-Token': 'private-test-token',
        })
        handler._deny.assert_not_called()

    def test_qr_form_limits_referer_to_its_own_origin(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler._qr_html(listener.HTTPStatus.OK, listener.QR_FORM, form=True)
        headers = dict(call.args for call in handler.send_header.call_args_list)
        self.assertEqual(headers['Referrer-Policy'], 'same-origin')
        self.assertIn("style-src 'sha256-" + listener.QR_STYLE_HASH + "'",
                      headers['Content-Security-Policy'])
        self.assertNotIn('unsafe-inline', headers['Content-Security-Policy'])
        self.assertNotIn(b'test.duckdns.org', listener.QR_FORM)

    def test_enabled_qr_post_accepts_exact_referer_when_safari_omits_origin(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        identifier = 'A' * 43
        handler.path = '/request/' + identifier
        handler.headers.add_header('Referer',
                                   'https://test.duckdns.org:8443' + handler.path)
        handler.headers.add_header('Content-Type', 'application/x-www-form-urlencoded')
        body = b'name=Visitor&email=guest%40example.test'
        handler.headers.add_header('Content-Length', str(len(body)))
        handler.rfile = BytesIO(body)
        handler.command = 'POST'
        response = Mock(status=listener.HTTPStatus.ACCEPTED)
        response.read.return_value = b'{"received":true}'
        with (patch.object(listener.QR_ROUTES, 'allows', return_value=True),
              patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener.QR_SOURCE_LIMIT, 'allow', return_value=True),
              patch.object(listener.QR_IDENTIFIER_LIMIT, 'allow', return_value=True),
              patch.object(listener.QR_GLOBAL_LIMIT, 'allow', return_value=True),
              patch.object(listener, 'HTTPConnection') as connection):
            connection.return_value.getresponse.return_value = response
            handler._proxy('POST')
        self.assertEqual(connection.return_value.request.call_args.kwargs['headers']['Origin'],
                         'https://test.duckdns.org:8443')
        handler._deny.assert_not_called()

    def test_qr_post_rejects_missing_origin_without_exact_referer(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.path = '/request/' + 'A' * 43
        handler.headers.add_header('Referer', 'https://attacker.example/request/' + 'A' * 43)
        handler.headers.add_header('Content-Type', 'application/x-www-form-urlencoded')
        handler.headers.add_header('Content-Length', '10')
        handler.command = 'POST'
        handler.rfile = Mock()
        with (patch.object(listener.QR_ROUTES, 'allows', return_value=True),
              patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener, 'HTTPConnection') as connection,
              patch.object(listener.sys, 'stderr')):
            handler._proxy('POST')
        handler._deny.assert_called_once_with(listener.HTTPStatus.FORBIDDEN)
        handler.rfile.read.assert_not_called()
        connection.assert_not_called()

    def test_qr_post_rejects_cross_site_even_with_matching_referer(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.path = '/request/' + 'A' * 43
        handler.headers.add_header('Referer',
                                   'https://test.duckdns.org:8443' + handler.path)
        handler.headers.add_header('Sec-Fetch-Site', 'cross-site')
        handler.headers.add_header('Content-Type', 'application/x-www-form-urlencoded')
        handler.headers.add_header('Content-Length', '10')
        handler.command = 'POST'
        handler.rfile = Mock()
        with (patch.object(listener.QR_ROUTES, 'allows', return_value=True),
              patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener, 'HTTPConnection') as connection,
              patch.object(listener.sys, 'stderr')):
            handler._proxy('POST')
        handler._deny.assert_called_once_with(listener.HTTPStatus.FORBIDDEN)
        handler.rfile.read.assert_not_called()
        connection.assert_not_called()

    def test_enabled_qr_rejects_foreign_origin_without_body_or_backend(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.path = '/request/' + 'A' * 43
        handler.headers.add_header('Origin', 'https://attacker.example')
        handler.headers.add_header('Content-Type', 'application/x-www-form-urlencoded')
        handler.headers.add_header('Content-Length', '10')
        handler.rfile = Mock()
        with (patch.object(listener.QR_ROUTES, 'allows', return_value=True),
              patch.object(listener, 'QR_REQUEST_TOKEN', 'private-test-token'),
              patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener, 'HTTPConnection') as connection):
            handler._proxy('POST')
        handler._deny.assert_called_once_with(listener.HTTPStatus.FORBIDDEN)
        handler.rfile.read.assert_not_called()
        connection.assert_not_called()

    def test_local_listener_rejects_upstream_header_splitting(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        response = Mock()
        response.read.return_value = b'ok'
        response.getheader.side_effect = lambda name: (
            'session=ok\r\nX-Injected: yes' if name == 'Set-Cookie' else None
        )
        with (patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener, '_routes', return_value={'page-a': '127.77.0.2'}),
              patch.object(listener, 'HTTPConnection') as upstream):
            upstream.return_value.getresponse.return_value = response
            handler._proxy('GET')
        upstream.return_value.request.assert_called_once()
        handler._deny.assert_called_once()
        handler.send_response.assert_not_called()
        handler.send_header.assert_not_called()

    def test_local_listener_forwards_safe_response_headers(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        response = Mock(status=200)
        response.read.return_value = b'ok'
        response.getheader.side_effect = lambda name: 'text/plain' if name == 'Content-Type' else None
        with (patch.object(listener, 'local_dns_allowed', return_value=True),
              patch.object(listener, '_routes', return_value={'page-a': '127.77.0.2'}),
              patch.object(listener, 'HTTPConnection') as upstream):
            upstream.return_value.getresponse.return_value = response
            handler._proxy('GET')
        handler._deny.assert_not_called()
        handler.send_response.assert_called_once_with(200)
        self.assertIn(('Content-Type', 'text/plain'),
                      [call.args for call in handler.send_header.call_args_list])

    def test_local_listener_rechecks_dns_and_certificate_after_body_read(self):
        listener = self._local_listener()
        for expired in (False, True):
            with self.subTest(expired=expired):
                handler = self._handler(listener)
                handler.headers.add_header('Content-Length', '1')
                def read_body(_size):
                    if expired:
                        handler.server.expiry = time.time() - 1
                    return b'x'
                handler.rfile = Mock(read=Mock(side_effect=read_body))
                dns = [True, False] if not expired else [True, True]
                with (patch.object(listener, 'local_dns_allowed', side_effect=dns),
                      patch.object(listener, '_routes', return_value={'page-a': '127.77.0.2'}),
                      patch.object(listener, 'HTTPConnection') as upstream):
                    handler._proxy('POST')
                handler._deny.assert_called_once()
                upstream.assert_not_called()

    def test_local_listener_rechecks_dns_before_upstream_response(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        response = Mock()
        response.read.return_value = b'private response'
        response.getheader.return_value = None
        with (patch.object(listener, 'local_dns_allowed', side_effect=[True, True, False]),
              patch.object(listener, '_routes', return_value={'page-a': '127.77.0.2'}),
              patch.object(listener, 'HTTPConnection') as upstream):
            upstream.return_value.getresponse.return_value = response
            handler._proxy('GET')
        upstream.return_value.request.assert_called_once()
        handler._deny.assert_called_once()
        handler.send_response.assert_not_called()

    def test_local_listener_limits_connections_before_tls_handshake(self):
        listener = self._local_listener()
        server = object.__new__(listener.LocalGuestServer)
        connection = Mock()
        server.socket = Mock()
        server.socket.accept.side_effect = [
            (connection, ('192.168.1.2', 5000)), OSError('stop')]
        server.tls_context = Mock()
        server.refresh_certificate = Mock()
        slots = threading.BoundedSemaphore(1)
        slots.acquire()
        with patch.object(listener, 'CONNECTION_SLOTS', slots):
            with self.assertRaises(OSError):
                server.get_request()
        connection.close.assert_called_once()
        server.tls_context.wrap_socket.assert_not_called()

        accepted = Mock()
        server.socket.accept.side_effect = None
        server.socket.accept.return_value = (accepted, ('192.168.1.2', 5001))
        available = threading.BoundedSemaphore(1)
        with (patch.object(listener, 'CONNECTION_SLOTS', available),
              patch.object(listener, 'local_dns_allowed', return_value=True)):
            request, _address = server.get_request()
            self.assertIs(request, server.tls_context.wrap_socket.return_value)
            self.assertFalse(available.acquire(blocking=False))
            available.release()
        server.tls_context.wrap_socket.assert_called_once_with(
            accepted, server_side=True, do_handshake_on_connect=False)

    def test_local_listener_bounds_slow_http_connection_lifetime(self):
        listener = self._local_listener()
        server = object.__new__(listener.LocalGuestServer)
        for phase in ('handshake', 'http'):
            with self.subTest(phase=phase):
                connection = Mock()
                expired = threading.Event()
                connection.shutdown.side_effect = lambda _how: expired.set()
                if phase == 'handshake':
                    connection.do_handshake.side_effect = lambda: expired.wait(1)
                slots = threading.BoundedSemaphore(1)
                slots.acquire()
                with (patch.object(listener, 'CONNECTION_SLOTS', slots),
                      patch.object(listener, 'CONNECTION_LIFETIME_SECONDS', 0.02),
                      patch.object(listener.ThreadingHTTPServer, 'process_request_thread',
                                   side_effect=lambda *_: expired.wait(1))):
                    server.process_request_thread(connection, ('192.168.1.2', 5000))
                    self.assertTrue(expired.is_set())
                    self.assertTrue(slots.acquire(blocking=False))
                connection.do_handshake.assert_called_once()

    def test_local_listener_closes_http_11_after_one_request(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.raw_requestline = b'GET /g/page-a/grant_abcdefghijklmnop/ HTTP/1.1\r\n'
        handler.rfile = BytesIO(b'Host: test.duckdns.org:8443\r\n\r\n')
        self.assertTrue(handler.parse_request())
        self.assertTrue(handler.close_connection)

    def test_local_listener_does_not_process_pipelined_keepalive_request(self):
        listener = self._local_listener()
        handled = []
        def respond(handler, _method):
            handled.append(handler.path)
            handler.send_response(200)
            handler.send_header('Content-Length', '0')
            handler.send_header('Connection', 'close')
            handler.end_headers()
        with patch.object(listener.LocalGuestHandler, '_proxy', respond):
            server = listener.ThreadingHTTPServer(('127.0.0.1', 0), listener.LocalGuestHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with socket.create_connection(server.server_address, timeout=2) as client:
                    client.settimeout(2)
                    client.sendall(b'GET /first HTTP/1.1\r\nHost: test.duckdns.org\r\n\r\n'
                                   b'GET /second HTTP/1.1\r\nHost: test.duckdns.org\r\n\r\n')
                    response = bytearray()
                    while chunk := client.recv(4096):
                        response.extend(chunk)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(2)
        self.assertEqual(handled, ['/first'])
        self.assertEqual(response.count(b'HTTP/1.1 200 OK'), 1)

    def test_local_listener_rejects_oversized_request_headers(self):
        listener = self._local_listener()
        handler = self._handler(listener)
        handler.raw_requestline = b'GET /g/page-a/grant_abcdefghijklmnop/ HTTP/1.1\r\n'
        handler.rfile = BytesIO(b'Host: test.duckdns.org:8443\r\nX-Pad: '
                                + b'a' * 17_000 + b'\r\n\r\n')
        handler.send_error = Mock()
        self.assertFalse(handler.parse_request())
        handler.send_error.assert_called_once_with(431)
        self.assertTrue(handler.close_connection)

    def test_certificate_check_requires_tls_12_or_newer(self):
        with (patch('guest_access.ssl.SSLContext'),
              patch('guest_access.ssl.create_default_context') as create_client,
              patch('guest_access.socket.socketpair') as socketpair,
              patch('guest_access.threading.Thread')):
            left, right = Mock(), Mock()
            socketpair.return_value = (left, right)
            create_client.return_value.wrap_socket.side_effect = ssl.SSLError('stop')
            with self.assertRaises(ssl.SSLError):
                certificate_expiry(self.root / 'cert', self.root / 'key', 'test.duckdns.org')
            self.assertEqual(create_client.return_value.minimum_version,
                             ssl.TLSVersion.TLSv1_2)
            left.close.assert_called_once()
            right.close.assert_called_once()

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
        for email in ('a' * 120 + '@' + 'b' * 120 + '!@example.com',
                      'owner\r\n@example.com', 'owner@example..com'):
            with self.subTest(email=email[:20]), self.assertRaises(ValueError):
                validate_local_config({**config, 'acme_email': email})


if __name__ == '__main__':
    unittest.main()
