"""Unprivileged Access Pages guest HTTP boundary."""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from localization import LANGUAGES, translate

import json
import http.client
import mimetypes
import os
import re
import socket
import socketserver
import stat
import struct
import time
from http.server import BaseHTTPRequestHandler
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

import guest_diagnostics as diagnostics
import guest_request as lifetime
from themes import render_guest_provider, render_theme


SOCKET_PATH = Path(os.environ.get(
    "GUEST_SERVICE_SOCKET", "/run/access-pages/guest/http.sock"
))
GUEST_UID = 2101
GUEST_GID = 2101
TRANSPORT_GID = 2004
BROKER_SOCKET = Path(os.environ.get(
    "HA_BROKER_GUEST_SOCKET", "/run/access-pages/ha-guest/http.sock"
))
STATIC_DIR = Path("/app/static")
TABLET_ROUTE = re.compile(r"/t/([a-z0-9][a-z0-9_-]{0,63})/(tablet_[A-Za-z0-9_-]{16})/(.*)")
GUEST_ROUTE = re.compile(r"/g/([a-z0-9][a-z0-9_-]{0,63})/(grant_[A-Za-z0-9_-]{16})/(.*)")
ASSETS = frozenset({
    "vendor/qrcodegen.js", "guest-i18n.js", "guest-translations.json", "noto-sans-thai.ttf", "access.css", "themes.css", "access.js", "access-api.js", "home-assistant.png",
    "access-pages-mark.png", "access-pages-wordmark.png",
    "guest-access-lockup.png", "guest-access-mark-transparent.png",
    "layerv.png", "layerv-wordmark.png",
})
PUBLIC_GUEST_ERRORS = {
    "session_rate_limit": "Too many new guest sessions; try again in a minute",
    "verification_required": "Email verification is required",
    "verification_invalid": "The verification code is invalid or expired",
    "access_ended": "This access link has expired or been revoked",
    "access_denied": "Guest access is unavailable",
    "resource_unavailable": "This resource is not available on this page",
    "camera_unavailable": "This camera is not available on this page",
    "camera_refresh_wait": "Camera image is not ready to refresh",
    "camera_refresh_limit": "Camera image refresh limit reached",
    "action_unavailable": "This action is not permitted",
    "action_rate_limit": "Too many action requests; try again shortly",
    "request_limit": "Too many requests; try again shortly",
    "proximity_required": "A location reading is required",
    "proximity_inaccurate": "Location is not accurate enough",
    "proximity_expired": "Location reading expired; try again",
    "proximity_out_of_range": "Location is outside the allowed area",
    "proximity_invalid": "Invalid location reading",
    "invalid_parameters": "Invalid action parameters",
    "control_unavailable": "This control is not available for that value",
    "ha_unavailable": "Home Assistant could not complete the request",
    "temporarily_unavailable": "Guest access temporarily unavailable",
    "action_uncertain": "The command may have been sent. Check refreshed state before trying again.",
    "action_deadline": "This command timed out before dispatch. Refresh state before trying again.",
}
GUEST_REQUEST_SLOTS = BoundedSemaphore(64)
GUEST_MODE = os.environ.get("ACCESS_PAGES_GUEST_MODE", "layerv")


def _connector_healthy() -> bool:
    broker = http.client.HTTPConnection("127.0.0.1", 8083, timeout=2)
    try:
        broker.request("GET", "/health")
        response = broker.getresponse()
        response.read(1024)
        return response.status == 200
    finally:
        broker.close()


def _unique_object_pairs(pairs):
    entries = {}
    for key, value in pairs:
        if key in entries:
            raise ValueError("Duplicate guest request field")
        entries[key] = value
    return entries


def _check_directory(path: Path, uid: int, gid: int, mode: int) -> None:
    metadata = path.lstat()
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or (metadata.st_uid, metadata.st_gid) != (uid, gid)
        or stat.S_IMODE(metadata.st_mode) != mode
    ):
        raise RuntimeError(f"Unsafe guest service directory: {path}")


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/broker-health":
            try:
                _broker_health()
            except (OSError, RuntimeError, ValueError, json.JSONDecodeError):
                self.send_error(503)
                return
            body = b'{"status":"ready","broker":"guest"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path != "/health":
            self.send_error(404)
            return
        body = json.dumps({
            "status": "ready", "uid": os.getuid(), "gid": os.getgid(),
        }).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *_args: object) -> None:
        pass


class GuestHandler(HealthHandler):
    def send_response(self, code, message=None) -> None:
        # The public Go endpoint owns fixed guest response headers. Retain
        # no-store locally too, without a version-bearing Server header.
        self.send_response_only(code, message)
        self.send_header("Date", self.date_time_string())
        self.send_header("Cache-Control", "no-store")

    def send_error(self, code, message=None, explain=None) -> None:
        self._json(code, {"error": "Guest request denied"})

    def end_headers(self) -> None:
        diagnostics.boundary(6, "service")
        stages = diagnostics.stage_header()
        if stages:
            self.send_header(diagnostics.STAGES, stages)
        super().end_headers()

    def _send(self, status: int, body: bytes, content_type: str,
              headers: dict[str, str] | None = None) -> None:
        try:
            if status >= 500 and diagnostics.detailed():
                diagnostics.record("service", status=status)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            if body and self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # The peer has gone away; a second response cannot reach it.
            self.close_connection = True
            diagnostics.failure(4)
            diagnostics.record("service", status=status)

    def _json(self, status: int, payload: dict,
              headers: dict[str, str] | None = None) -> None:
        if isinstance(payload.get("error"), str):
            from localization import browser_language, translate
            payload = {**payload, "error": translate(payload["error"], browser_language(self.headers.get("Accept-Language", "en")))}
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json", headers)

    def _cookie(self) -> str:
        values = self.headers.get_all("Cookie", [])
        if len(values) != 1:
            return ""
        cookies = SimpleCookie()
        try:
            cookies.load(values[0])
        except (CookieError, ValueError):
            return ""
        token = cookies.get("access_pages_tablet" if urlsplit(self.path).path.startswith("/t/") else "access_pages_guest")
        return token.value if token and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", token.value) else ""

    def _asset(self, filename: str) -> None:
        if filename not in ASSETS:
            self._json(404, {"error": "not found"})
            return
        body = (STATIC_DIR / filename).read_bytes()
        self._send(200, body, mimetypes.guess_type(filename)[0] or "application/octet-stream")

    def _payload(self) -> dict:
        if self.headers.get("Transfer-Encoding") or self.headers.get("Content-Type", "").split(";", 1)[0] != "application/json":
            raise ValueError("Invalid request body")
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= 4096:
            raise ValueError("Invalid request body")
        payload = json.loads(
            self.rfile.read(int(lengths[0])), object_pairs_hook=_unique_object_pairs,
        )
        if not isinstance(payload, dict):
            raise ValueError("Invalid request body")
        return payload

    def do_GET(self) -> None:
        if self.path in {"/health", "/broker-health"}:
            super().do_GET()
            return
        self._guest("GET")

    def do_POST(self) -> None:
        self._guest("POST")

    def _guest(self, method: str) -> None:
        parsed = urlsplit(self.path)
        operation = lifetime.guest_operation(method, parsed.path, "bootstrap" in parse_qs(parsed.query))
        try:
            timing = lifetime.timing_from_headers(self.headers, operation, required=operation == "action")
        except ValueError:
            self._json(400, {"error": "Invalid request timing"})
            return
        token = lifetime.CURRENT.set(timing)
        try:
            diagnostics.boundary(0, "service")
            self._guest_scoped(method)
        finally:
            lifetime.CURRENT.reset(token)

    def _guest_scoped(self, method: str) -> None:
        if not GUEST_REQUEST_SLOTS.acquire(blocking=False):
            self._json(503, {"error": "Guest access temporarily unavailable"})
            return
        try:
            lifetime.action_remaining(20)
            self._serve_guest(method)
        except lifetime.ActionDeadlineExceeded:
            diagnostics.failure(3)
            timing = lifetime.CURRENT.get()
            code = "action_deadline" if timing and timing.stages[10] == 1 else "action_uncertain"
            self._json(503, {"error": PUBLIC_GUEST_ERRORS[code]})
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
            diagnostics.failure(4)
            diagnostics.record("service")
        except TimeoutError:
            diagnostics.failure(2)
            self._json(503, {"error": "Guest access temporarily unavailable"})
        except (ValueError, TypeError, json.JSONDecodeError):
            self._json(400, {"error": "Invalid guest request"})
        except Exception:
            diagnostics.failure(1)
            self._json(503, {"error": "Guest access temporarily unavailable"})
        finally:
            GUEST_REQUEST_SLOTS.release()

    def _serve_guest(self, method: str) -> None:
        parsed = urlsplit(self.path)
        if method == "GET" and parsed.path.startswith("/static/") and not parsed.query:
            self._asset(parsed.path.removeprefix("/static/"))
            return
        # The LayerV broker remains listening in administrative recovery, but
        # no existing guest session may be used while its Agent is invalid.
        if GUEST_MODE == "layerv" and not _connector_healthy():
            self._json(503, {"error": "Guest access temporarily unavailable"})
            return
        if parsed.path.startswith("/t/"):
            self._serve_tablet(method, parsed)
            return
        match = GUEST_ROUTE.fullmatch(parsed.path)
        if (not match or not parsed.path.isascii() or "%" in parsed.path or
                "\\" in parsed.path or any(part in {".", "..", ""}
                for part in parsed.path.split("/")[1:-1])):
            self._json(404, {"error": "not found"})
            return
        page_id, grant_id, suffix = match.groups()
        claims = self.headers.get_all("X-Access-Pages-Page-ID", [])
        capabilities = self.headers.get_all("X-Page-Capability", [])
        if len(claims) != 1 or claims[0] != page_id or len(capabilities) != 1:
            self._json(401, {"error": "Invalid page identity"})
            return
        capability = capabilities[0]
        prefix = f"/g/{page_id}/{grant_id}/"
        query = parse_qs(parsed.query, keep_blank_values=True)
        if "bootstrap" in query:
            if method != "GET" or suffix or set(query) != {"bootstrap"} or len(query["bootstrap"]) != 1:
                raise ValueError("Invalid bootstrap request")
            session = self._cookie()
            if session:
                status, _ = _broker_guest_auth("/broker-bootstrap-resume", {
                    "capability": capability, "page_id": page_id,
                    "grant_id": grant_id, "session": session,
                    "bootstrap": query["bootstrap"][0],
                })
                if status == 200:
                    self._send(303, b"", "text/plain", {"Location": prefix})
                    return
                if status >= 500:
                    self._json(status, {"error": "Guest access temporarily unavailable"})
                    return
                if status != 401:
                    self._json(status, {"error": "Invitation unavailable"})
                    return
                # A stale browser cookie must not block a reusable invitation.
                # The broker validates the secret and enforces single-use grants.
            status, result = _broker_guest_auth("/broker-bootstrap", {
                "capability": capability, "page_id": page_id,
                "grant_id": grant_id, "bootstrap": query["bootstrap"][0],
            })
            if status == 200 and result.get("status") == "not_started":
                language = result["language"]
                starts = datetime.fromtimestamp(result["starts_at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                heading = escape(translate("Your access has not started yet", language))
                message = escape(translate("Your access starts on {start}. Please open this same link then.", language, start=starts))
                html = (f'<!doctype html><html lang="{language}"><head><meta name="viewport" content="width=device-width, initial-scale=1">'
                        f'<title>{heading}</title></head><body><main><h1>{heading}</h1><p>{message}</p></main></body></html>')
                self._send(403, html.encode(), "text/html; charset=utf-8")
                return
            if status != 200:
                headers = ({"Retry-After": str(result["retry_after"])}
                           if result.get("retry_after") else None)
                message = (PUBLIC_GUEST_ERRORS["session_rate_limit"]
                           if result.get("code") == "session_rate_limit"
                           else "Invitation unavailable")
                self._json(status, {"error": message}, headers)
                return
            max_age = max(0, result["expires_at"] - int(time.time()))
            self._send(303, b"", "text/plain", {
                "Location": prefix,
                "Set-Cookie": f"access_pages_guest={result['session']}; Path={prefix}; Secure; HttpOnly; SameSite=Lax; Max-Age={max_age}",
            })
            return
        if query and not (method == "GET" and suffix.startswith("api/access/") and set(query) == {"frame"}):
            raise ValueError("Unsupported guest query")
        session = self._cookie()
        if not session:
            self._json(401, {"error": "A valid guest session is required"})
            return
        request = {"capability": capability, "page_id": page_id,
                   "grant_id": grant_id, "session": session}
        if method == "GET" and (not suffix or suffix.startswith("static/")):
            status, result = _broker_guest_auth("/broker-session-status", request)
            if status != 200:
                code = result.get("code") if isinstance(result, dict) else None
                code = code if isinstance(code, str) else None
                self._json(status, {"error": PUBLIC_GUEST_ERRORS.get(
                    code, "Guest session unavailable",
                )})
                return
            if not suffix:
                body = (STATIC_DIR / "access.html").read_text(encoding="utf-8").replace(
                    '<html lang="en">', f'<html lang="en" data-page-id="{page_id}">', 1)
                body = render_guest_provider(body, GUEST_MODE)
                body = body.replace('src="/static/', f'src="{prefix}static/')
                body = body.replace('href="/static/', f'href="{prefix}static/')
                body = body.replace('<head>', f'<head><base href="{prefix}">', 1)
                self._send(200, render_theme(body).encode("utf-8"), "text/html; charset=utf-8")
            else:
                self._asset(suffix.removeprefix("static/"))
            return
        api = f"api/access/{page_id}"
        if suffix != api and not suffix.startswith(api + "/"):
            self._json(404, {"error": "not found"})
            return
        tail = suffix[len(api):].strip("/").split("/") if suffix != api else []
        if method == "GET":
            if not tail:
                route = "/broker-page-view"
            elif len(tail) == 2 and tail[0] == "camera" and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", tail[1]):
                route = "/broker-camera"
                request["resource_id"] = tail[1]
            else:
                self._json(404, {"error": "not found"})
                return
        else:
            if self.headers.get("X-Guest-Request") != "1":
                self._json(403, {"error": "Invalid guest request"})
                return
            payload = self._payload()
            if tail == ["verification", "send"] and set(payload) == {"replace"} and type(payload["replace"]) is bool:
                route = "/broker-verification-challenge"
                request["replace"] = payload["replace"]
            elif tail == ["verification", "verify"] and set(payload) == {"code"}:
                route = "/broker-verification-verify"
                request["code"] = payload["code"]
            elif len(tail) == 2 and all(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", part) for part in tail):
                route = "/broker-action"
                request.update({"resource_id": tail[0], "action_id": tail[1],
                                "parameters": {key: value for key, value in payload.items() if key != "proximity"},
                                "proximity": payload.get("proximity")})
            else:
                self._json(404, {"error": "not found"})
                return
        status, result = _broker_guest_auth(route, request)
        if status != 200:
            code = result.get("code") if isinstance(result, dict) else None
            code = code if isinstance(code, str) else None
            if route == "/broker-page-view" and status == 403:
                self._json(403, {"error": "Email verification is required", "verification_required": True})
            else:
                headers = ({"Retry-After": str(result["retry_after"])}
                           if result.get("retry_after") else None)
                self._json(status, {"error": PUBLIC_GUEST_ERRORS.get(code, "Guest request denied")}, headers)
            return
        if route == "/broker-camera":
            self._send(200, result["body"], result["content_type"])
        else:
            self._json(200, result)


    def _serve_tablet(self, method, parsed):
        match = TABLET_ROUTE.fullmatch(parsed.path)
        if GUEST_MODE != "local" or not match or parsed.query or "%" in parsed.path or "\\" in parsed.path:
            self._json(404, {"error": "not found"})
            return
        page, tablet, suffix = match.groups()
        claims = self.headers.get_all("X-Access-Pages-Page-ID", [])
        caps = self.headers.get_all("X-Page-Capability", [])
        if claims != [page] or len(caps) != 1:
            self._json(401, {"error": "Invalid page identity"})
            return
        prefix = f"/t/{page}/{tablet}/"
        session = self._cookie()
        def cookie(value):
            return f"access_pages_tablet={value}; Path={prefix}; Secure; HttpOnly; SameSite=Strict; Max-Age=34560000"
        if method == "POST" and suffix == "pair":
            if self.headers.get("X-Guest-Request") != "1":
                raise ValueError("Invalid pairing request")
            body = self._payload()
            if set(body) != {"pair"}:
                raise ValueError("Invalid pairing request")
            status, result = _broker_tablet(caps[0], page, {"tablet_id": tablet, "secret": body["pair"], "operation": "pair"})
            if status == 200:
                self._json(200, {"paired": True}, {"Set-Cookie": cookie(result["session"])})
            else:
                self._json(status, {"error": "Pairing expired, already used or revoked. Ask the owner to pair this tablet again."})
            return
        if method == "GET" and suffix == "static/tablet-pair.js":
            self._send(200, (STATIC_DIR / "tablet-pair.js").read_bytes(), "text/javascript")
            return
        if method == "GET" and not suffix and not session:
            html = ('<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width, initial-scale=1">'
                    f'<base href="{prefix}"><title>Pair wall tablet</title></head><body>'
                    '<h1>Pair wall tablet</h1><p id="pair-status">Open the one-time pairing link supplied by the owner.</p>'
                    '<button id="pair-tablet" hidden>Pair this tablet</button><script type="module" src="static/tablet-pair.js"></script></body></html>')
            self._send(200, html.encode(), "text/html; charset=utf-8")
            return
        request = {"tablet_id": tablet, "secret": session, "operation": "status"}
        if method == "GET" and (not suffix or suffix.startswith("static/")):
            status, _ = _broker_tablet(caps[0], page, request)
            if status != 200:
                self._json(status, {"error": "Tablet enrollment unavailable. Ask the owner to pair again."})
                return
            if not suffix:
                html = (STATIC_DIR / "access.html").read_text().replace('<html lang="en">', f'<html lang="en" data-page-id="{page}" data-wall-tablet="true">', 1)
                html = render_guest_provider(html, "local").replace('src="/static/', f'src="{prefix}static/').replace('href="/static/', f'href="{prefix}static/')
                html = html.replace('<head>', f'<head><base href="{prefix}">', 1)
                self._send(200, render_theme(html).encode(), "text/html; charset=utf-8", {"Set-Cookie": cookie(session)})
            elif suffix == "static/vendor/qrcodegen.js":
                self._send(200, (STATIC_DIR / "vendor/qrcodegen.js").read_bytes(), "text/javascript")
            else:
                self._asset(suffix.removeprefix("static/"))
            return
        api = f"api/access/{page}"
        if method == "GET" and suffix == api:
            request['operation'] = 'view'
        elif method == "POST" and suffix.startswith(api + '/'):
            tail = suffix[len(api) + 1:].split('/')
            if len(tail) != 2 or not all(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', x) for x in tail) or self.headers.get('X-Guest-Request') != '1':
                raise ValueError('Invalid tablet action')
            body = self._payload()
            request.update(operation='action', visit=body.get('visit'), resource_id=tail[0], action_id=tail[1], parameters=body.get('parameters', {}), proximity=body.get('proximity'))
        else:
            self._json(404, {'error': 'not found'})
            return
        status, result = _broker_tablet(caps[0], page, request)
        self._json(status, result if status == 200 else {'error': 'Tablet access unavailable'}, {"Set-Cookie": cookie(session)} if status == 200 else None)


class GuestSocketServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def _connect_broker() -> socket.socket:
    _check_directory(BROKER_SOCKET.parent.parent, 0, 0, 0o755)
    _check_directory(BROKER_SOCKET.parent, 2102, 2101, 0o2750)
    metadata = BROKER_SOCKET.lstat()
    if (
        not stat.S_ISSOCK(metadata.st_mode)
        or (metadata.st_uid, metadata.st_gid, stat.S_IMODE(metadata.st_mode))
        != (2102, 2101, 0o660)
    ):
        raise RuntimeError("Unsafe guest broker socket")
    if not hasattr(socket, "SO_PEERCRED"):
        raise RuntimeError("Unix peer credentials unavailable")
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        connection.settimeout(lifetime.action_remaining(2))
        connection.connect(str(BROKER_SOCKET))
        credentials = connection.getsockopt(
            socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
        )
        _pid, uid, gid = struct.unpack("3i", credentials)
        if (uid, gid) != (2102, 2001):
            raise RuntimeError("Guest broker peer has unexpected identity")
        return connection
    except Exception:
        connection.close()
        raise


def _broker_health() -> None:
    with _connect_broker() as connection:
        connection.sendall(b"GET /guest/v1/health HTTP/1.1\r\nHost: guest-broker\r\n\r\n")
        response = http.client.HTTPResponse(connection)
        response.begin()
        body = response.read(1024)
        if response.status != 200 or json.loads(body) != {
            "status": "ok", "authority": "guest",
        }:
            raise RuntimeError("Guest broker readiness failed")


def _broker_guest_auth(path: str, payload: dict) -> tuple[int, dict]:
    timing = lifetime.CURRENT.get()
    operation = {"/broker-action": "action", "/broker-camera": "camera",
                 "/broker-verification-challenge": "verification",
                 "/broker-verification-verify": "verification"}.get(path)
    if timing and operation:
        # Refine ambiguous public routes only after existing payload validation.
        timing.operation = operation
        timing.action_deadline = path == "/broker-action"
    if path == "/broker-action":
        if timing is None:
            raise ValueError("Missing action request lifetime")
        lifetime.action_remaining(20)
    try:
        return _broker_guest_auth_scoped(path, payload)
    except (OSError, http.client.HTTPException):
        diagnostics.failure(6, "service")
        raise


def _broker_guest_auth_scoped(path: str, payload: dict) -> tuple[int, dict]:
    routes = {
        "/broker-bootstrap": ("/guest/v1/bootstrap", "bootstrap"),
        "/broker-bootstrap-resume": ("/guest/v1/bootstrap-resume", "session"),
        "/broker-session-status": ("/guest/v1/session-status", "session"),
        "/broker-verification-challenge": (
            "/guest/v1/verification-challenge", "session",
        ),
        "/broker-verification-verify": (
            "/guest/v1/verification-verify", "session",
        ),
        "/broker-resource-state": ("/guest/v1/resource-state", "session"),
        "/broker-page-view": ("/guest/v1/page-view", "session"),
        "/broker-camera": ("/guest/v1/camera", "session"),
        "/broker-action": ("/guest/v1/action", "session"),
    }
    route, field_name = routes[path]
    capability = payload["capability"]
    page_id = payload["page_id"]
    grant_id = payload["grant_id"]
    secret = payload[field_name]
    if (
        not isinstance(capability, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", capability)
        or not isinstance(page_id, str)
        or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", page_id)
        or not isinstance(grant_id, str)
        or not re.fullmatch(r"grant_[A-Za-z0-9_-]{16}", grant_id)
        or not isinstance(secret, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", secret)
    ):
        raise ValueError("Invalid scoped credentials")
    scoped = {"grant_id": grant_id, field_name: secret}
    if path == "/broker-verification-challenge":
        if type(payload["replace"]) is not bool:
            raise ValueError("Invalid replacement request")
        scoped["replace"] = payload["replace"]
    elif path == "/broker-verification-verify":
        if not isinstance(payload["code"], str) or len(payload["code"]) > 32:
            raise ValueError("Invalid verification code")
        scoped["code"] = payload["code"]
    elif path == "/broker-bootstrap-resume":
        if not isinstance(payload["bootstrap"], str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{43}", payload["bootstrap"]
        ):
            raise ValueError("Invalid bootstrap request")
        scoped["bootstrap"] = payload["bootstrap"]
    elif path in {"/broker-resource-state", "/broker-camera"}:
        if not isinstance(payload["resource_id"], str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9_-]{0,63}", payload["resource_id"]
        ):
            raise ValueError("Invalid resource ID")
        scoped["resource_id"] = payload["resource_id"]
    elif path == "/broker-action":
        if (
            not isinstance(payload["resource_id"], str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", payload["resource_id"])
            or not isinstance(payload["action_id"], str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", payload["action_id"])
            or not isinstance(payload["parameters"], dict)
            or (payload["proximity"] is not None and (
                not isinstance(payload["proximity"], dict)
                or set(payload["proximity"]) != {
                    "latitude", "longitude", "accuracy_meters", "measured_at",
                }
            ))
        ):
            raise ValueError("Invalid action request")
        scoped.update({key: payload[key] for key in (
            "resource_id", "action_id", "parameters", "proximity",
        )})
    body = json.dumps(scoped).encode("ascii")
    timing = lifetime.CURRENT.get()
    timing_headers = timing.headers() if timing else ""
    if timing:
        timing.stages[9] = min(diagnostics.LIMIT, timing.stages[9] + 1)
    diagnostics.boundary(1, "service")
    with _connect_broker() as connection:
        connection.settimeout(lifetime.action_remaining(20))
        # The broker peer is verified before any capability or session is sent.
        if timing and path == "/broker-action":
            timing.stages[10] = 0  # Broker dispatch is unknown until its response.
        connection.sendall((
            f"POST {route} HTTP/1.1\r\n"
            "Host: guest-broker\r\n"
            f"X-Page-Capability: {capability}\r\n"
            f"X-Access-Pages-Page-ID: {page_id}\r\n"
            f"{timing_headers}"
            f"Content-Length: {len(body)}\r\n\r\n"
        ).encode("ascii") + body)
        response = http.client.HTTPResponse(connection)
        response.begin()
        diagnostics.receive_stages(response.getheader(diagnostics.STAGES))
        if response.status in (400, 401, 403, 404, 429, 502, 503):
            raw = response.read(1025)
            if len(raw) > 1024:
                return response.status, {}
            try:
                denial = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                denial = {}
            code = denial.get("code") if isinstance(denial, dict) else None
            result = {"code": code} if isinstance(code, str) and code in PUBLIC_GUEST_ERRORS else {}
            retry_after = response.getheader("Retry-After")
            if (response.status == 429 and retry_after and retry_after.isdecimal()
                    and 0 < int(retry_after) <= 3600):
                result["retry_after"] = int(retry_after)
            return response.status, result
        if response.status != 200:
            raise RuntimeError("Guest broker rejected scoped request")
        limit = (5 * 1024 * 1024 if path == "/broker-camera" else
                 256 * 1024 if path == "/broker-page-view" else
                 128 * 1024 if path == "/broker-resource-state" else 1024)
        body = response.read(limit + 1)
        if len(body) > limit:
            raise RuntimeError("Guest broker response is too large")
        if path == "/broker-camera":
            content_type = response.getheader("Content-Type")
            if not body or content_type not in {"image/jpeg", "image/jpg", "image/png", "image/webp"}:
                raise RuntimeError("Guest broker returned invalid camera image")
            return 200, {"body": body, "content_type": content_type}
        result = json.loads(body)
        if path == "/broker-page-view":
            if (not isinstance(result, dict) or result.get("id") != page_id or
                    not isinstance(result.get("resources"), list)):
                raise RuntimeError("Guest broker returned invalid page view")
            return 200, result
        if path == "/broker-action":
            if (
                not isinstance(result, dict)
                or set(result) != {"success", "page", "resource", "action"}
                or result != {
                    "success": True, "page": page_id,
                    "resource": payload["resource_id"],
                    "action": payload["action_id"],
                }
            ):
                raise RuntimeError("Guest broker returned invalid action status")
            return 200, result
        if path == "/broker-resource-state":
            if (
                not isinstance(result, dict)
                or set(result) != {"resource_id", "state", "state_attributes"}
                or result["resource_id"] != payload["resource_id"]
                or not isinstance(result["state_attributes"], dict)
            ):
                raise RuntimeError("Guest broker returned invalid resource state")
            return 200, result
        if path == "/broker-verification-challenge":
            if (
                not isinstance(result, dict)
                or set(result) != {"sent", "pending"}
                or type(result["sent"]) is not bool
                or result["pending"] is not True
            ):
                raise RuntimeError("Guest broker returned invalid challenge status")
            return 200, result
        if path == "/broker-bootstrap" and isinstance(result, dict) and result.get("status") == "not_started":
            if (set(result) != {"status", "starts_at", "language"}
                    or type(result["starts_at"]) is not int or not 0 < result["starts_at"] < 253402300800
                    or result["language"] not in LANGUAGES):
                raise RuntimeError("Guest broker returned invalid pending invitation")
            return 200, result
        expected = {"page_id", "grant_id", "expires_at", "status"}
        if field_name == "bootstrap":
            expected.add("session")
        if (
            not isinstance(result, dict)
            or set(result) != expected
            or result["page_id"] != page_id
            or result["grant_id"] != grant_id
            or type(result["expires_at"]) is not int
            or result["status"] not in {"session_ready", "verification_required"}
            or (field_name == "bootstrap" and not re.fullmatch(
                r"[A-Za-z0-9_-]{16,128}", result["session"]
            ))
        ):
            raise RuntimeError("Guest broker returned invalid scoped status")
        return 200, result


def main() -> None:
    if (os.getuid(), os.getgid(), os.getgroups()) != (GUEST_UID, GUEST_GID, []):
        raise RuntimeError("Guest service requires its dedicated identity")
    _check_directory(SOCKET_PATH.parent.parent, 0, 0, 0o755)
    _check_directory(SOCKET_PATH.parent, GUEST_UID, TRANSPORT_GID, 0o2710)
    if SOCKET_PATH.exists() or SOCKET_PATH.is_symlink():
        raise RuntimeError("Guest service socket already exists")
    os.umask(0o077)
    with GuestSocketServer(str(SOCKET_PATH), GuestHandler) as server:
        metadata = SOCKET_PATH.lstat()
        if (
            not stat.S_ISSOCK(metadata.st_mode)
            or (metadata.st_uid, metadata.st_gid) != (GUEST_UID, TRANSPORT_GID)
        ):
            raise RuntimeError("Guest service socket has unsafe ownership")
        SOCKET_PATH.chmod(0o660)
        server.serve_forever()



def _broker_tablet(capability, page_id, payload):
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", capability):
        raise ValueError("Invalid page capability")
    action = payload.get("operation") == "action"
    timing = lifetime.CURRENT.get()
    if action:
        if timing is None:
            raise ValueError("Missing action lifetime")
        timing.operation = "action"
        timing.action_deadline = True
        lifetime.action_remaining(20)
    body = json.dumps(payload).encode('ascii')
    route = '/guest/v1/tablet-action' if action else '/guest/v1/tablet'
    with _connect_broker() as connection:
        connection.settimeout(lifetime.action_remaining(20))
        connection.sendall((f"POST {route} HTTP/1.1\r\nHost: guest-broker\r\n"
                            f"X-Page-Capability: {capability}\r\nX-Access-Pages-Page-ID: {page_id}\r\n"
                            + (timing.headers() if timing else '')
                            + f"Content-Length: {len(body)}\r\n\r\n").encode('ascii') + body)
        response = http.client.HTTPResponse(connection)
        response.begin()
        diagnostics.receive_stages(response.getheader(diagnostics.STAGES))
        raw = response.read(262145)
        if len(raw) > 262144:
            raise ValueError('Tablet response too large')
        result = json.loads(raw, object_pairs_hook=_unique_object_pairs)
        if not isinstance(result, dict):
            raise ValueError('Invalid tablet broker response')
        if response.status == 200 and payload.get('operation') == 'pair':
            if set(result) != {'session'} or not isinstance(result['session'], str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}', result['session']):
                raise ValueError('Invalid tablet pairing response')
        return response.status, result

if __name__ == "__main__":
    main()
