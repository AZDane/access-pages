"""Disposable browser fixture: real app, ingress proxy, Guest Service and broker.

HA responses, LayerV cleanup, Supervisor forwarding and policy transport are
synthetic. The local Unix connection runs as the test user; packaged tests own
UID/socket confinement. No external accounts, devices or production data.
"""

from contextlib import ExitStack
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import time
import secrets
from hashlib import sha256
import os
from pathlib import Path
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PREFIX = "/api/hassio_ingress/browser-test"
calls = []
states = [{"entity_id": f"switch.{name}", "state": "off",
           "attributes": {"friendly_name": label}}
          for name, label in (("garden", "Garden light"), ("patio", "Patio light"),
                              ("other", "Other light"))]
states.append({"entity_id": "light.test_lamp", "state": "off",
               "attributes": {"friendly_name": "Test lamp"}})
states.append({"entity_id": "remote.sony_tv", "state": "on",
               "attributes": {"friendly_name": "Sony remote"}})


class QuietHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def respond(self, body, content_type="application/json", status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SyntheticHA(QuietHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer synthetic-ha-token":
            self.send_error(401)
        elif self.path == "/api/states":
            self.respond(states)
        elif self.path == "/api/services":
            services = [{"domain": domain, "services": {
                name: {"target": {}, "fields": {}} for name in ("turn_on", "turn_off")}}
                for domain in ("switch", "light")]
            services.append({"domain": "remote", "services": {
                "send_command": {"target": {}, "fields": {"command": {}}}}})
            self.respond(services)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer synthetic-ha-token":
            self.send_error(401)
            return
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        if self.path == "/api/template":
            template = payload["template"]
            selected = (
                json.loads(template.split("{% for entity_id in ", 1)[1].split(" %}", 1)[0])
                if "{% for entity_id in " in template
                else [item["entity_id"] for item in states]
            )
            self.respond([{"entity_id": entity_id,
                           "area_id": "garden" if entity_id != "switch.other" else "hall",
                           "area_name": "Garden" if entity_id != "switch.other" else "Hall"}
                          for entity_id in selected] if "area_id" in template else [])
        elif self.path in ("/api/services/switch/turn_on", "/api/services/switch/turn_off"):
            entity = next((item for item in states if item["entity_id"] == payload.get("entity_id")), None)
            if entity is None or set(payload) != {"entity_id"}:
                self.send_error(400)
                return
            calls.append({"path": self.path, **payload})
            entity["state"] = "on" if self.path.endswith("turn_on") else "off"
            self.respond([])
        elif self.path in ("/api/services/light/turn_on", "/api/services/light/turn_off"):
            entity = next((item for item in states if item["entity_id"] == payload.get("entity_id")), None)
            if entity is None or set(payload) != {"entity_id"}:
                self.send_error(400)
                return
            calls.append({"path": self.path, **payload})
            entity["state"] = "on" if self.path.endswith("turn_on") else "off"
            if entity["state"] == "on":
                entity["attributes"]["brightness"] = 181
            else:
                entity["attributes"].pop("brightness", None)
            self.respond([])
        else:
            self.send_error(404)


def serve(stack, http_server):
    thread = threading.Thread(target=http_server.serve_forever, daemon=True)
    thread.start()

    def close():
        http_server.shutdown()
        thread.join(timeout=5)
        http_server.server_close()

    stack.callback(close)
    return http_server.server_address[1]


def main():
    with ExitStack() as stack:
        directory = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="access-pages-browser-")))
        # Never inherit installed application endpoints, tokens or data paths.
        for key in list(os.environ):
            if key.startswith(("HA_", "GATEWAY_", "ACCESS_PAGES_", "LAYERV_", "SMTP_",
                               "POLICY_", "INGRESS_", "CONNECTOR_", "ACTIVITY_",
                               "ALERT_", "VERIFICATION_", "ADMIN_")):
                del os.environ[key]
        ha_port = serve(stack, ThreadingHTTPServer(("127.0.0.1", 0), SyntheticHA))
        os.environ.update(GATEWAY_DATA_DIR=str(directory),
                          HA_BASE_URL=f"http://127.0.0.1:{ha_port}",
                          HA_TOKEN="synthetic-ha-token", ADMIN_TOKEN="synthetic-owner-token",
                          HA_BROKER_TOKEN="synthetic-broker-token",
                          HA_BROKER_ADMIN_TOKEN="synthetic-admin-broker-token",
                          INGRESS_ADMIN_TOKEN="synthetic-owner-token",
                          TRUSTED_INGRESS_PROXIES="127.0.0.1")

        import server
        import ha_broker
        import guest_service
        from tests import test_broker_guest_sessions, test_guest_cutover

        broker = test_broker_guest_sessions.BrokerGuestSessionTests()
        broker.setUp()
        stack.callback(broker.tearDown)
        guest = test_guest_cutover.GuestCutoverTests()
        guest.setUp()
        stack.callback(guest.tearDown)
        # UI cases deliberately bootstrap many isolated browsers in one minute.
        # Production rate limits are covered by broker tests, not this fixture.
        from rate_limit import SlidingWindowRateLimiter
        stack.enter_context(patch.object(ha_broker, "GUEST_SESSION_RATE_LIMITER",
                                         SlidingWindowRateLimiter(1000, 60)))
        page = broker.pages.load("page-a")
        page["description"] = "Welcome! Use the approved guest controls below."
        page["resources"] = [item for item in page["resources"] if item["id"] == "garden"]
        page["resources"][0]["actions"] = [
            {"id": "turn_on", "name": "Turn on", "service": "turn_on"}]
        page["access_grants"] = [dict(page["access_grants"][0], label="Browser guest",
                                      qurl_id="synthetic-qurl", resource_id="synthetic-resource")]
        broker.pages.replace("page-a", page)
        broker.policy.replace("page-a", {**page, "access_grants": []})
        stack.enter_context(patch.object(server, "PAGE_STORE", broker.pages))
        stack.enter_context(patch.object(ha_broker, "HA_CLIENT", server.HA_CLIENT))
        admin_broker_port = serve(stack, ThreadingHTTPServer(("127.0.0.1", 0), ha_broker.Handler))
        stack.enter_context(patch.object(server, "HA_CLIENT", server.BrokerHomeAssistantClient(
            f"http://127.0.0.1:{admin_broker_port}", "synthetic-admin-broker-token", broker_role="admin")))
        stack.enter_context(patch.object(server, "LAYERV_CLIENT", Mock(configured=False,
                                                                      delete_qurl=Mock(return_value=False))))

        def publish(page):
            policy = {**page, "access_grants": []}
            if broker.policy._path(page["id"]).exists():
                broker.policy.replace(page["id"], policy)
            else:
                broker.policy.create(policy)

        stack.enter_context(patch.object(server.POLICY_PUBLISHER, "publish", side_effect=publish))

        def connect_broker():
            connection = socket.socket(socket.AF_UNIX)
            connection.settimeout(5)
            connection.connect(str(broker.socket_path))
            return connection

        stack.enter_context(patch.object(guest_service, "_connect_broker", side_effect=connect_broker))
        admin_port = serve(stack, server.GatewayHTTPServer(("127.0.0.1", 0), server.Handler))
        os.environ["INGRESS_UPSTREAM"] = f"http://127.0.0.1:{admin_port}"
        spec = importlib.util.spec_from_file_location("browser_ingress", ROOT / "homeassistant-app/ingress_proxy.py")
        ingress = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ingress)
        ingress_port = serve(stack, ThreadingHTTPServer(("127.0.0.1", 0), ingress.Handler))

        from guest_access import GuestAccessState
        from wall_tablet import TabletStore
        wall_template = broker.pages.load("page-a")
        wall_store = TabletStore(broker.pages.directory)
        wall_state = GuestAccessState(broker.pages.directory)
        stack.enter_context(patch.object(server, "GUEST_ACCESS", wall_state))
        saved_managed_mode, saved_guest_mode = server.MANAGED_GUEST_MODE, server.GUEST_MODE
        stack.enter_context(patch.object(ha_broker, "local_dns_allowed", return_value=True))
        stack.enter_context(patch.object(ha_broker, "local_certificate_allowed", return_value=True))
        wall_cap = "wall-room-fixture-capability-123456"
        wall_projection = None
        wall_tablet = None
        wall_refresh = True
        stop_wall = threading.Event()
        def refresh_wall():
            while not stop_wall.wait(2):
                if wall_projection and wall_refresh:
                    wall_store.publish('wall-room', {**wall_projection, 'issued_at': time.time(), 'valid_until': time.time() + 15})
        thread = threading.Thread(target=refresh_wall, daemon=True)
        thread.start()
        stack.callback(stop_wall.set)

        class Frontend(QuietHandler):
            def proxy(self):
                nonlocal wall_projection, wall_tablet, wall_refresh
                path = urlsplit(self.path).path
                if self.command == "GET" and path == "/__ready":
                    self.respond({"ready": True})
                    return
                if self.command == "GET" and path == "/__calls":
                    self.respond(calls)
                    return
                if self.command == "POST" and path == "/__reset-session-budget":
                    # Test isolation only: keep the real rate limiter and its
                    # limits, but don't share previous tests' attempt counters.
                    limiter = ha_broker.GUEST_SESSION_RATE_LIMITER
                    with limiter._lock:
                        limiter._events.clear()
                    self.respond({"reset": True})
                    return
                if self.command == "GET" and path == "/ha":
                    self.respond(f'<html><body><iframe title="Access Pages" src="{PREFIX}/" '
                                 'style="width:100%;height:calc(100dvh - 16px);border:0"></iframe></body></html>'.encode(),
                                 "text/html")
                    return
                if self.command == 'POST' and path.startswith('/__wall/'):
                    if path.endswith('/setup'):
                        wall_state.set_local_config(dict(hostname='test.duckdns.org', private_ip='192.168.1.5', host_port=8443,
                            source_networks=['192.168.1.0/24'], acme_email='owner@example.test', accept_lets_encrypt_terms=True))
                        wall_state.set_mode('local')
                        guest_service.GUEST_MODE = 'local'
                        server.MANAGED_GUEST_MODE, server.GUEST_MODE = True, 'local'
                        page = json.loads(json.dumps(wall_template))
                        page.update(id='wall-room', title='Guestroom', wall_tablet=True, tablet_wifi_enabled=True,
                                    tablet_wifi_between_visits=True, columns='3')
                        secret = secrets.token_urlsafe(32)
                        grant = dict(page['access_grants'][0], transport='local', wall_tablet=True,
                                     token_hash=sha256(secret.encode()).hexdigest(), one_time_use=False, verification_required=False)
                        page['access_grants'] = [grant]
                        if broker.pages._path('wall-room').exists():
                            broker.pages.replace('wall-room', page)
                        else:
                            broker.pages.create(page)
                        publish(page)
                        registry = json.loads(broker.registry.read_text())
                        registry['wall-room'] = {'hash': sha256(wall_cap.encode()).hexdigest(), 'transport': 'local'}
                        broker.registry.write_text(json.dumps(registry))
                        wall_store.revoke('wall-room')
                        wall_tablet, pair = wall_store.enroll('wall-room', 'Browser tablet', time.time())
                        wall_store.wifi('wall-room', dict(ssid='Room Wi-Fi', password='synthetic-password', security='WPA', hidden=False))
                        wall_projection = dict(visit='browser-visit', grant_id=grant['id'], token_hash=grant['token_hash'],
                            start=time.time()-1, end=time.time()+3600, url=f'https://127.0.0.1:18765/g/wall-room/{grant["id"]}/?bootstrap={secret}',
                            issued_at=time.time(), valid_until=time.time()+15)
                        wall_store.publish('wall-room', wall_projection)
                        wall_refresh = True
                        self.respond({'url': f'/t/wall-room/{wall_tablet}/#pair={pair}', 'guest_url': wall_projection['url']})
                    elif path.endswith('/early') or path.endswith('/start-early'):
                        from datetime import datetime, timezone
                        page = broker.pages.load('wall-room')
                        page['wall_tablet'] = False
                        grant = page['access_grants'][0]
                        grant.pop('wall_tablet', None)
                        grant['one_time_use'] = True
                        grant['expires_at'] = datetime.fromtimestamp(time.time()+7200, timezone.utc).isoformat(timespec='seconds')
                        grant['not_before'] = datetime.fromtimestamp(time.time() + (3600 if path.endswith('/early') else -1), timezone.utc).isoformat(timespec='seconds')
                        broker.pages.replace('wall-room', page)
                        publish(page)
                        wall_refresh = False
                        wall_store.publish('wall-room', None)
                        self.respond({'ok':True})
                    elif path.endswith('/inactive'):
                        wall_refresh = False
                        wall_store.publish('wall-room', None)
                        self.respond({'ok': True})
                    elif path.endswith('/revoke'):
                        wall_store.revoke('wall-room', wall_tablet)
                        self.respond({'ok': True})
                    elif path.endswith('/stop-refresh'):
                        wall_refresh = False
                        self.respond({'ok': True})
                    else:
                        wall_refresh = False
                        wall_projection = None
                        wall_state.set_mode('layerv')
                        guest_service.GUEST_MODE = 'layerv'
                        server.MANAGED_GUEST_MODE, server.GUEST_MODE = saved_managed_mode, saved_guest_mode
                        self.respond({'ok': True})
                    return
                headers = {key: value for key, value in self.headers.items()
                           if key.lower() in {"content-type", "cookie", "x-guest-request"}}
                target = self.path
                if path.startswith(PREFIX + "/"):
                    connection = http.client.HTTPConnection("127.0.0.1", ingress_port, timeout=10)
                    target = self.path[len(PREFIX):]
                    headers["X-Ingress-Path"] = PREFIX
                elif path.startswith(("/g/", "/t/", "/static/")):
                    connection = test_guest_cutover.UnixHTTPConnection(guest.socket_path)
                    headers.update({"X-Access-Pages-Page-ID": "wall-room" if path.startswith(("/t/wall-room/", "/g/wall-room/")) else "page-a", "X-Page-Capability": wall_cap if path.startswith(("/t/wall-room/", "/g/wall-room/")) else broker.cap_a,
                                    "X-Access-Pages-Request-ID": "a" * 32})
                    import guest_request
                    headers[guest_request.STARTED_NS] = str(guest_request.clock_ns())
                else:
                    # Direct requests receive no owner token.
                    connection = http.client.HTTPConnection("127.0.0.1", admin_port, timeout=10)
                body = self.rfile.read(int(self.headers.get("Content-Length", "0"))) or None
                try:
                    connection.request(self.command, target, body=body, headers=headers)
                    response = connection.getresponse()
                    payload = response.read()
                    self.send_response(response.status)
                    for key, value in response.getheaders():
                        if key.lower() not in {"connection", "transfer-encoding", "content-length"}:
                            self.send_header(key, value)
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                finally:
                    connection.close()

            do_GET = do_POST = do_DELETE = proxy

        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=localhost", "-keyout", str(directory / "key.pem"),
                        "-out", str(directory / "cert.pem")], check=True, capture_output=True)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        tls.load_cert_chain(directory / "cert.pem", directory / "key.pem")
        frontend = ThreadingHTTPServer(("127.0.0.1", 18765), Frontend)
        frontend.socket = tls.wrap_socket(frontend.socket, server_side=True)
        serve(stack, frontend)
        stopped = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        signal.signal(signal.SIGINT, lambda *_: stopped.set())
        stopped.wait()


if __name__ == "__main__":
    main()
