"""HTTPS-only local admission edge for page-specific guest endpoints."""

from __future__ import annotations

import base64
import hashlib
from http import HTTPStatus
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

from guest_access import certificate_expiry, local_dns_allowed, validate_local_config
from rate_limit import SlidingWindowRateLimiter
from qr_registry import QRRegistry


ROOT = Path(os.environ.get("LOCAL_GUEST_DIR", "/data/local-guest"))
ROUTES = Path(os.environ.get("LOCAL_GUEST_ROUTES", "/run/access-pages/local/routes.json"))
QR_ROUTES = QRRegistry(Path(os.environ.get(
    "LOCAL_QR_ROUTES", "/run/access-pages/local/qr/enabled.json")))
QR_REQUEST_TOKEN = os.environ.get("QR_REQUEST_TOKEN", "")
CERT = ROOT / "tls" / "certificate.pem"
KEY = ROOT / "tls" / "private-key.pem"
DNS_STATUS = ROOT / "dns-status.json"
CONFIG = validate_local_config(json.loads(os.environ["LOCAL_GUEST_CONFIG_JSON"]))
HOSTNAME = CONFIG["hostname"]
PORT = CONFIG["host_port"]
NETWORKS = tuple(ipaddress.ip_network(item) for item in CONFIG["source_networks"])
GUEST_PATH = re.compile(r"^/g/([a-z0-9][a-z0-9_-]{0,63})/(grant_[A-Za-z0-9_-]{16})/.*$")
QR_PATH = re.compile(r"^/request/([A-Za-z0-9_-]{32,64})$")
REQUEST_SLOTS = threading.BoundedSemaphore(64)
CONNECTION_SLOTS = threading.BoundedSemaphore(32)
CONNECTION_LIFETIME_SECONDS = 45
MAX_HEADER_BYTES = 16_384
BOOTSTRAP_LIMIT = SlidingWindowRateLimiter(30, 60, max_keys=4096)
QR_SOURCE_LIMIT = SlidingWindowRateLimiter(5, 600, max_keys=4096)
QR_IDENTIFIER_LIMIT = SlidingWindowRateLimiter(25, 3600, max_keys=256)
QR_GLOBAL_LIMIT = SlidingWindowRateLimiter(100, 3600, max_keys=1)
QR_REQUEST_SLOTS = threading.BoundedSemaphore(8)
QR_DIAGNOSTIC_LIMIT = SlidingWindowRateLimiter(5, 3600, max_keys=16)
QR_STYLE = b"""
:root{font-family:ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color-scheme:dark}
*{box-sizing:border-box}
body{min-height:100svh;margin:0;padding:28px 16px;display:grid;place-items:center;color:#f4f8ff;background:radial-gradient(circle at 12% 0%,#123b62 0,transparent 42%),radial-gradient(circle at 100% 100%,#261a62 0,transparent 40%),#07142c}
main{width:min(100%,520px);padding:clamp(26px,6vw,44px);border:1px solid #31547b;border-radius:26px;background:#0d203e;box-shadow:0 24px 70px #02081780}
.mark{display:grid;place-items:center;width:54px;height:54px;margin-bottom:28px;border-radius:15px;background:linear-gradient(135deg,#12bce5,#7435ed);font-size:19px;font-weight:800;letter-spacing:-.06em}
.eyebrow{margin:0 0 12px;color:#39c9ed;font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase}
h1{margin:0;font-size:clamp(29px,7vw,40px);line-height:1.12;letter-spacing:-.035em}
.intro{margin:16px 0 30px;color:#b9cbe3;font-size:16px;line-height:1.55}
form{display:grid;gap:20px}
label{display:grid;gap:9px;font-size:15px;font-weight:700}
input{width:100%;min-height:54px;padding:13px 15px;border:1px solid #426185;border-radius:13px;background:#071831;color:#f4f8ff;font:inherit;font-size:16px;outline:none}
input::placeholder{color:#829cba}
input:focus-visible{border-color:#38c9ef;box-shadow:0 0 0 3px #38c9ef38}
button{min-height:56px;margin-top:5px;padding:14px 20px;border:1px solid #64d9f6;border-radius:14px;background:linear-gradient(105deg,#12bce5,#7335ed);color:white;font:inherit;font-size:17px;font-weight:800;cursor:pointer}
button:hover{filter:brightness(1.08)}
button:focus-visible{outline:3px solid #b9edff;outline-offset:3px}
.note{margin:24px 0 0;padding-top:21px;border-top:1px solid #284466;color:#a8bdd7;font-size:14px;line-height:1.5}
@media(max-width:420px){body{padding:16px}main{border-radius:21px}.mark{margin-bottom:24px}}
"""
QR_STYLE_HASH = base64.b64encode(hashlib.sha256(QR_STYLE).digest()).decode("ascii")
QR_HEAD = (b'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           b'<meta name="viewport" content="width=device-width,initial-scale=1">'
           b'<meta name="theme-color" content="#07142c">')
QR_FRAME = b'<div class="mark" aria-hidden="true">AP</div><p class="eyebrow">Access Pages</p>'
QR_FORM = (QR_HEAD + b'<title>Request guest access</title><style>' + QR_STYLE +
           b'</style></head><body><main>' + QR_FRAME +
           b'<h1>Request guest access</h1>'
           b'<p class="intro">Enter your details to ask the owner for temporary access. '
           b'Submitting this form does not open any controls.</p>'
           b'<form method="post"><label for="visitor-name">Your name'
           b'<input id="visitor-name" name="name" required maxlength="80" '
           b'autocomplete="name" placeholder="Name"></label>'
           b'<label for="visitor-email">Your email'
           b'<input id="visitor-email" name="email" type="email" required '
           b'maxlength="254" autocomplete="email" inputmode="email" '
           b'autocapitalize="off" spellcheck="false" placeholder="you@example.com">'
           b'</label><button type="submit">Send request</button></form>'
           b'<p class="note">The owner reviews each request. If approved, you will '
           b'receive a separate private invitation by email.</p></main></body></html>')
QR_RECEIVED = (QR_HEAD + b'<title>Request received</title><style>' + QR_STYLE +
               b'</style></head><body><main>' + QR_FRAME +
               b'<h1>Request received</h1>'
               b'<p class="intro">The owner can now review your request. If approved, '
               b'a separate private invitation will be sent to your email.</p>'
               b'<p class="note">This request does not give you access yet.</p>'
               b'</main></body></html>')


def _routes() -> dict[str, str]:
    data = json.loads(ROUTES.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid local route registry")
    for page_id, address in data.items():
        if (not isinstance(page_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", page_id)
                or not isinstance(address, str)
                or ipaddress.ip_address(address) not in ipaddress.ip_network("127.77.0.0/16")):
            raise ValueError("Invalid local route")
    return data


class _HeaderLimitExceeded(Exception):
    pass


class _BoundedHeaderReader:
    def __init__(self, stream):
        self.stream = stream
        self.remaining = MAX_HEADER_BYTES

    def readline(self, size=-1):
        limit = self.remaining + 1 if size < 0 else min(size, self.remaining + 1)
        line = self.stream.readline(limit)
        self.remaining -= len(line)
        if self.remaining < 0:
            raise _HeaderLimitExceeded
        return line


class LocalGuestServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def __init__(self):
        self.expiry = 0.0
        self.cert_mtime = 0
        self.tls_context = None
        self.refresh_certificate()
        super().__init__(("0.0.0.0", 8443), LocalGuestHandler)

    def refresh_certificate(self):
        mtime = max(CERT.stat().st_mtime_ns, KEY.stat().st_mtime_ns)
        if mtime == self.cert_mtime and time.time() < self.expiry:
            return
        expiry = certificate_expiry(CERT, KEY, HOSTNAME)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(str(CERT), str(KEY))

        def check_sni(_socket, server_name, _context):
            if server_name != HOSTNAME:
                raise ssl.SSLError("Unknown guest hostname")

        context.set_servername_callback(check_sni)
        self.tls_context = context
        self.expiry = expiry
        self.cert_mtime = mtime

    def get_request(self):
        while True:
            connection, address = self.socket.accept()
            if not CONNECTION_SLOTS.acquire(blocking=False):
                connection.close()
                continue
            try:
                connection.settimeout(6)
                source = ipaddress.ip_address(address[0])
                if source.version != 4 or not any(source in network for network in NETWORKS):
                    raise ValueError("Guest source is not allowed")
                if not local_dns_allowed(DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                    raise ValueError("Local guest DNS is unavailable")
                self.refresh_certificate()
                return self.tls_context.wrap_socket(
                    connection, server_side=True, do_handshake_on_connect=False,
                ), address
            except (OSError, ValueError, ssl.SSLError):
                try:
                    connection.close()
                finally:
                    CONNECTION_SLOTS.release()

    def process_request(self, request, client_address):
        try:
            super().process_request(request, client_address)
        except Exception:
            CONNECTION_SLOTS.release()
            raise

    def process_request_thread(self, request, client_address):
        # Bound both handshakes and slow/incomplete HTTP requests from accept.
        def expire_connection():
            try:
                request.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        deadline = threading.Timer(CONNECTION_LIFETIME_SECONDS, expire_connection)
        deadline.daemon = True
        try:
            deadline.start()
            request.do_handshake()
            super().process_request_thread(request, client_address)
        except (OSError, ssl.SSLError):
            self.shutdown_request(request)
        except Exception:
            self.shutdown_request(request)
            raise
        finally:
            deadline.cancel()
            CONNECTION_SLOTS.release()


class LocalGuestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "AccessPagesLocal/1"

    def log_message(self, _format, *_args):
        # The request URL may contain a bearer invitation secret.
        pass

    def parse_request(self):
        if len(self.raw_requestline) > 8192:
            self.close_connection = True
            return False
        stream = self.rfile
        self.rfile = _BoundedHeaderReader(stream)
        try:
            try:
                parsed = super().parse_request()
            except _HeaderLimitExceeded:
                self.send_error(HTTPStatus.REQUEST_HEADER_FIELDS_TOO_LARGE)
                return False
            return parsed
        finally:
            self.rfile = stream
            # A new TLS connection is required for every request. Existing
            # sockets cannot retain an earlier certificate, DNS, or grant decision.
            self.close_connection = True

    def _deny(self, code=HTTPStatus.SERVICE_UNAVAILABLE):
        body = b"Guest access unavailable"
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._proxy("GET")

    def do_POST(self):
        self._proxy("POST")

    def _proxy(self, method: str):
        # A disabled QR feature has no route into the guest service or admin
        # gateway. The small, metadata-free projection is checked before any
        # request slot, body read, or backend connection is allocated.
        parsed_qr = urlsplit(self.path)
        qr_path = QR_PATH.fullmatch(parsed_qr.path)
        if qr_path:
            if not QR_REQUEST_TOKEN or not QR_ROUTES.allows(qr_path.group(1)):
                self._deny(HTTPStatus.NOT_FOUND)
                return
            self._qr_request(method, parsed_qr, qr_path.group(1))
            return
        if not REQUEST_SLOTS.acquire(blocking=False):
            self._deny()
            return
        try:
            if time.time() >= self.server.expiry or not local_dns_allowed(
                    DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                self._deny()
                return
            parsed = urlsplit(self.path)
            match = GUEST_PATH.fullmatch(parsed.path)
            allowed_host = {HOSTNAME, f"{HOSTNAME}:{PORT}"} if PORT == 443 else {f"{HOSTNAME}:{PORT}"}
            hosts = self.headers.get_all("Host", [])
            if (len(hosts) != 1 or hosts[0] not in allowed_host
                    or not match or parsed.scheme or parsed.netloc
                    or not parsed.path.isascii() or "%" in parsed.path or "\\" in parsed.path):
                self._deny(HTTPStatus.NOT_FOUND)
                return
            page_id = match.group(1)
            if "bootstrap=" in parsed.query and not BOOTSTRAP_LIMIT.allow(self.client_address[0]):
                self._deny(HTTPStatus.TOO_MANY_REQUESTS)
                return
            if self.headers.get("Transfer-Encoding") or self.headers.get("Expect"):
                self._deny(HTTPStatus.BAD_REQUEST)
                return
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) > 1:
                self._deny(HTTPStatus.BAD_REQUEST)
                return
            try:
                size = int(lengths[0]) if lengths else 0
            except ValueError:
                self._deny(HTTPStatus.BAD_REQUEST)
                return
            if size < 0 or size > 512_000 or (method == "GET" and size):
                self._deny(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            target = _routes().get(page_id)
            if not target:
                self._deny(HTTPStatus.NOT_FOUND)
                return
            headers = {"Host": HOSTNAME}
            for name in ("Cookie", "Content-Type", "Accept", "X-Guest-Request"):
                values = self.headers.get_all(name, [])
                if len(values) > 1:
                    self._deny(HTTPStatus.BAD_REQUEST)
                    return
                if values:
                    headers[name] = values[0]
            body = self.rfile.read(size) if size else None
            if time.time() >= self.server.expiry or not local_dns_allowed(
                    DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                self._deny()
                return
            upstream = HTTPConnection(target, 8080, timeout=25)
            try:
                upstream.request(method, self.path, body=body, headers=headers)
                response = upstream.getresponse()
                payload = response.read(2_000_001)
                if len(payload) > 2_000_000:
                    self._deny()
                    return
                location = response.getheader("Location")
                if location is not None and not location.startswith(f"/g/{page_id}/"):
                    self._deny()
                    return
                response_headers = []
                for name in ("Content-Type", "Cache-Control", "Referrer-Policy",
                             "Content-Security-Policy", "X-Content-Type-Options",
                             "Set-Cookie", "Location", "Retry-After", "X-Access-Pages-Request-ID"):
                    value = response.getheader(name)
                    if value is not None:
                        if "\r" in value or "\n" in value:
                            self._deny()
                            return
                        response_headers.append((name, value))
                if time.time() >= self.server.expiry or not local_dns_allowed(
                        DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                    self._deny()
                    return
                self.send_response(response.status)
                for name, value in response_headers:
                    # Keep the sink safe even if header parsing or validation changes.
                    self.send_header(name, value.replace("\r", "").replace("\n", ""))
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(payload)
            finally:
                upstream.close()
        except (OSError, ValueError, ssl.SSLError):
            self._deny()
        finally:
            REQUEST_SLOTS.release()

    def _qr_html(self, status: int, body: bytes, *, form: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # The form needs an exact same-origin Referer fallback for browsers
        # that omit Origin on a same-origin form POST. Nothing is sent off-site.
        self.send_header("Referrer-Policy", "same-origin" if form else "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'sha256-" + QR_STYLE_HASH + "'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _qr_deny(self, code: int, reason: str) -> None:
        # During the private trial, record only a bounded reason code. The
        # request path contains a QR identifier and must never enter logs.
        if getattr(self, "command", None) == "POST" and QR_DIAGNOSTIC_LIMIT.allow(reason):
            print(json.dumps({"event": "qr_request_rejected", "reason": reason,
                              "status": int(code)}), file=sys.stderr, flush=True)
        self._deny(code)

    def _qr_request(self, method: str, parsed, identifier: str) -> None:
        """The only public request path; never forwards guest cookies or actions."""
        if not QR_REQUEST_TOKEN or not QR_REQUEST_SLOTS.acquire(blocking=False):
            self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, "listener_unavailable")
            return
        try:
            allowed_host = (HOSTNAME if PORT == 443 else f"{HOSTNAME}:{PORT}")
            hosts = self.headers.get_all("Host", [])
            if (hosts != [allowed_host] or parsed.query or parsed.fragment
                    or parsed.scheme or parsed.netloc):
                self._qr_deny(HTTPStatus.NOT_FOUND, "host_or_path")
                return
            if time.time() >= self.server.expiry or not local_dns_allowed(
                    DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, "local_admission")
                return
            if method == "GET":
                if self.headers.get("Content-Length") or self.headers.get("Transfer-Encoding"):
                    self._qr_deny(HTTPStatus.BAD_REQUEST, "get_body")
                    return
                self._qr_html(HTTPStatus.OK, QR_FORM, form=True)
                return
            if method != "POST" or self.headers.get("Transfer-Encoding") or self.headers.get("Expect"):
                self._qr_deny(HTTPStatus.BAD_REQUEST, "method_or_transfer")
                return
            origins = self.headers.get_all("Origin", [])
            expected_origin = f"https://{allowed_host}"
            same_origin_referer = self.headers.get_all("Referer", []) == [
                f"{expected_origin}{parsed.path}"]
            fetch_site = self.headers.get_all("Sec-Fetch-Site", [])
            origin_fallback = (origins in ([], ["null"]) and same_origin_referer
                               and fetch_site in ([], ["same-origin"]))
            if origins != [expected_origin] and not origin_fallback:
                reason = ("origin_missing" if not origins else
                          "origin_null" if origins == ["null"] else "origin_mismatch")
                self._qr_deny(HTTPStatus.FORBIDDEN, reason)
                return
            if self.headers.get_all("Content-Type", []) != ["application/x-www-form-urlencoded"]:
                self._qr_deny(HTTPStatus.BAD_REQUEST, "content_type")
                return
            lengths = self.headers.get_all("Content-Length", [])
            try:
                size = int(lengths[0]) if len(lengths) == 1 else -1
            except ValueError:
                size = -1
            if not 1 <= size <= 1024:
                self._qr_deny(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "body_length")
                return
            source = self.client_address[0]
            if (not QR_SOURCE_LIMIT.allow(source)
                    or not QR_IDENTIFIER_LIMIT.allow(identifier)
                    or not QR_GLOBAL_LIMIT.allow("all")):
                self._qr_deny(HTTPStatus.TOO_MANY_REQUESTS, "rate_limit")
                return
            try:
                fields = parse_qs(self.rfile.read(size).decode("utf-8"),
                                  strict_parsing=True, max_num_fields=2,
                                  keep_blank_values=True)
            except (UnicodeError, ValueError):
                self._qr_deny(HTTPStatus.BAD_REQUEST, "form_encoding")
                return
            if set(fields) != {"name", "email"} or any(len(value) != 1 for value in fields.values()):
                self._qr_deny(HTTPStatus.BAD_REQUEST, "form_fields")
                return
            if time.time() >= self.server.expiry or not local_dns_allowed(
                    DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, "local_admission")
                return
            body = json.dumps({"name": fields["name"][0], "email": fields["email"][0]}).encode("utf-8")
            backend = HTTPConnection("127.0.0.1", 8081, timeout=20)
            try:
                backend.request("POST", f"/api/qr/requests/{identifier}", body=body,
                                headers={"Content-Type": "application/json",
                                         "Origin": expected_origin,
                                         "X-QR-Request-Token": QR_REQUEST_TOKEN})
                result = backend.getresponse()
                result.read(2048)
                if time.time() >= self.server.expiry or not local_dns_allowed(
                        DNS_STATUS, HOSTNAME, CONFIG["private_ip"]):
                    self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, "local_admission")
                    return
                if result.status == HTTPStatus.ACCEPTED:
                    self._qr_html(HTTPStatus.ACCEPTED, QR_RECEIVED)
                else:
                    self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, f"backend_{result.status}")
            except OSError:
                self._qr_deny(HTTPStatus.SERVICE_UNAVAILABLE, "backend_connection")
            finally:
                backend.close()
        finally:
            QR_REQUEST_SLOTS.release()


if __name__ == "__main__":
    if os.getuid() != 2110 or os.getgid() != 2110:
        raise RuntimeError("Local guest listener requires its own identity")
    LocalGuestServer().serve_forever()
