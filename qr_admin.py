"""Authenticated owner controls for Local Only guest access requests."""

from __future__ import annotations

import json
import re
import time
import unicodedata

from qr_request_store import validate_recipient_email


QR_ADMIN_PATH = re.compile(
    r"/api/admin/pages/([a-z0-9][a-z0-9_-]{0,63})/qr-requests(?:/(enable|disable|regenerate|deny|approve|retry-email))?\Z"
)


def _local_ready(handler, runtime) -> bool:
    if (runtime.QR_REQUEST_STORE is None or runtime.GUEST_MODE != "local"
            or runtime.GUEST_ACCESS.mode() != "local"):
        handler._send_json(404, {"error": "not found"})
        return False
    return True


def _qr_url(runtime, identifier: str) -> str:
    local = runtime.GUEST_ACCESS.local_config()
    port = "" if local["host_port"] == 443 else f":{local['host_port']}"
    return f"https://{local['hostname']}{port}/request/{identifier}"


def _grant(page: dict, grant_id: str | None) -> dict | None:
    return next((item for item in page["access_grants"] if item["id"] == grant_id), None)


def _send_invitation(runtime, request_id: str, grant: dict, recipient: str) -> bool:
    store = runtime.QR_REQUEST_STORE
    active = runtime.parse_time(grant["expires_at"]) > runtime.utc_now()
    _, message_id = store.start_delivery(
        request_id, grant_active=active, link_available=bool(grant["qurl_link"]))
    accepted = False
    try:
        with runtime.SMTP_SETTINGS_LOCK:
            config = runtime.SMTP_CONFIG_STORE.load()
            if not runtime.SMTP_TEST_RECEIPT_STORE.verified_configuration(config):
                raise runtime.EmailConfigError("A recent SMTP test is required")
            text, html = runtime.guest_invitation_email_content(
                grant["qurl_link"], verification_required=False)
            runtime.send_email(config, recipient, "Your Access Pages invitation",
                               text, html_body=html, message_id=message_id)
        accepted = True
    except (runtime.EmailConfigError, OSError):
        runtime.audit("qr_guest_invitation_failed", grant_id=grant["id"])
    store.delivery_result(request_id, accepted=accepted)
    return accepted


def _approve(handler, runtime, page_id: str, payload: dict) -> None:
    store = runtime.QR_REQUEST_STORE
    with runtime.SMTP_SETTINGS_LOCK:
        config = runtime.SMTP_CONFIG_STORE.load()
        if not runtime.SMTP_TEST_RECEIPT_STORE.verified_configuration(config):
            raise runtime.QRRequestError("Send a successful SMTP test before approving requests")
    request_id = payload.get("request_id")
    lifetime, duration = runtime.parse_qurl_lifetime(payload.get("lifetime", "24h"))
    label = payload.get("label", "")
    if (not isinstance(label, str) or not 1 <= len(label.strip()) <= 120
            or any(unicodedata.category(char).startswith("C") for char in label)):
        raise runtime.QRRequestError("Enter a guest name")
    label = label.strip()
    recipient_email = validate_recipient_email(payload.get("recipient_email"))
    page = runtime.PAGE_STORE.load(page_id)
    identifier = store.active_identifier(page_id)
    row = store.row(request_id)
    if not identifier or not row or row["page_id"] != page_id:
        raise runtime.QRRequestError("Request is no longer approvable")
    existing = _grant(page, row["grant_id"])
    if existing:
        if (row["recipient_email"] != recipient_email
                or row["duration_seconds"] != int(duration.total_seconds())
                or existing.get("label") != label):
            raise runtime.QRRequestError(
                "This request already created a guest with different details; review the saved guest")
        status = store.reconcile(request_id, grant_exists=True,
                                 grant_active=runtime.parse_time(existing["expires_at"]) > runtime.utc_now(),
                                 current_identifier=identifier, local_mode=True,
                                 now=time.time())
        if status != "approved":
            raise runtime.QRRequestError("Grant is no longer active")
        handler._send_json(200, {"grant_id": existing["id"],
                                 "email_delivery": store.row(request_id)["delivery"]})
        return
    if row["status"] not in {"pending", "reserved"} or row["identifier"] != identifier:
        raise runtime.QRRequestError("Request is no longer approvable")
    grant_id, _ = store.reserve(
        request_id, page_id=page_id, identifier=identifier,
        duration_seconds=int(duration.total_seconds()), recipient_email=recipient_email,
        now=time.time())
    row = store.row(request_id)
    local = runtime.GUEST_ACCESS.local_config()
    token = runtime.secrets.token_urlsafe(32)
    port = "" if local["host_port"] == 443 else f":{local['host_port']}"
    link = (f"https://{local['hostname']}{port}/g/{page_id}/{grant_id}/"
            f"?bootstrap={token}")
    created_at = runtime.utc_now()
    grant = runtime.invitation_grant(
        {"qurl_link": link}, grant_id=grant_id, secret=token,
        created_at=created_at, expires_at=created_at + duration,
        label=label, lifetime=lifetime, one_time_use=False,
        verification_required=False, notifications=None,
    )
    grant["transport"] = "local"
    # The page action lock and guest-mode lock are held by the caller. A retry
    # always checks PageStore first and never inserts the same grant twice.
    page = runtime.PAGE_STORE.load(page_id)
    if _grant(page, grant_id):
        raise runtime.QRRequestError("Approval changed; reload")
    page["access_grants"].insert(0, grant)
    runtime.PAGE_STORE.replace(page_id, page)
    try:
        runtime.ACTIVITY_STORE.register_guest(page_id, grant)
    except (OSError, runtime.sqlite3.Error):
        runtime.audit("guest_activity_storage_failed", operation="register",
                      page_id=page_id, grant_id=grant_id)
    store.reconcile(request_id, grant_exists=True, grant_active=True,
                    current_identifier=identifier, local_mode=True,
                    now=time.time())
    sent = _send_invitation(runtime, request_id, grant, row["recipient_email"])
    runtime.audit("qr_request_approved", page_id=page_id, grant_id=grant_id,
                  invitation_sent=sent)
    handler._send_json(201, {"grant_id": grant_id,
                             "email_delivery": "accepted" if sent else "failed"})


def _retry_email(handler, runtime, page_id: str, payload: dict) -> None:
    store = runtime.QR_REQUEST_STORE
    request_id = payload.get("request_id")
    row = store.row(request_id)
    if not row or row["page_id"] != page_id or row["status"] != "approved":
        raise runtime.QRRequestError("Invitation cannot be sent")
    page = runtime.PAGE_STORE.load(page_id)
    grant = _grant(page, row["grant_id"])
    if not grant or runtime.parse_time(grant["expires_at"]) <= runtime.utc_now():
        store.reconcile(request_id, grant_exists=bool(grant), grant_active=False,
                        current_identifier=store.active_identifier(page_id),
                        local_mode=True, now=time.time())
        raise runtime.QRRequestError("Invitation cannot be sent")
    sent = _send_invitation(runtime, request_id, grant, row["recipient_email"])
    handler._send_json(200, {"grant_id": grant["id"],
                             "email_delivery": "accepted" if sent else "failed"})


def handle_get(handler, path: str, runtime) -> bool:
    match = QR_ADMIN_PATH.fullmatch(path)
    if not match:
        return False
    if not handler._require_admin():
        return True
    page_id, action = match.groups()
    if action is not None:
        handler._send_json(404, {"error": "not found"})
        return True
    if runtime.GUEST_MODE == "local" and runtime.GUEST_ACCESS.mode() == "local" and runtime.QR_REQUEST_STORE is None:
        handler._send_json(200, {"available": False})
        return True
    if not _local_ready(handler, runtime):
        return True
    with runtime.page_action_lock(page_id):
        page = handler._load_page(page_id)
        if page is None:
            return True
        try:
            identifier = runtime.QR_REQUEST_STORE.active_identifier(page_id)
            pending = runtime.QR_REQUEST_STORE.pending(page_id, now=time.time())
            delivery_issues = []
            for issue in runtime.QR_REQUEST_STORE.delivery_issues(page_id):
                grant = _grant(page, issue["grant_id"])
                if not grant or runtime.parse_time(grant["expires_at"]) <= runtime.utc_now():
                    runtime.QR_REQUEST_STORE.reconcile(
                        issue["id"], grant_exists=bool(grant), grant_active=False,
                        current_identifier=identifier, local_mode=True, now=time.time())
                else:
                    delivery_issues.append(issue)
        except (OSError, runtime.sqlite3.Error):
            handler._send_json(503, {"error": "QR request settings are unavailable"})
            return True
        try:
            with runtime.SMTP_SETTINGS_LOCK:
                config = runtime.SMTP_CONFIG_STORE.load()
                smtp_ready = runtime.SMTP_TEST_RECEIPT_STORE.verified_configuration(config)
                enablement_ready = runtime.SMTP_TEST_RECEIPT_STORE.recent(config)
        except (runtime.EmailConfigError, OSError):
            smtp_ready = False
            enablement_ready = False
        try:
            runtime.GUEST_ACCESS.local_config()
            local_ready = True
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            local_ready = False
        try:
            qr_url = _qr_url(runtime, identifier) if identifier else ""
        except (OSError, ValueError, TypeError):
            qr_url = ""
        handler._send_json(200, {
            "available": True,
            "enabled": identifier is not None,
            "qr_url": qr_url,
            "pending": pending,
            "delivery_issues": delivery_issues,
            "smtp_ready": smtp_ready,
            "local_ready": local_ready,
            "enablement_ready": enablement_ready and local_ready,
        })
    return True


def handle_post(handler, path: str, payload: dict, runtime) -> bool:
    match = QR_ADMIN_PATH.fullmatch(path)
    if not match:
        return False
    if not handler._require_admin() or not _local_ready(handler, runtime):
        return True
    page_id, action = match.groups()
    if action not in {"enable", "disable", "regenerate", "deny", "approve", "retry-email"}:
        handler._send_json(404, {"error": "not found"})
        return True
    try:
        with runtime.page_action_lock(page_id), runtime.GUEST_ACCESS.locked():
            if runtime.GUEST_ACCESS.mode() != "local":
                handler._send_json(409, {"error": "Local Only mode changed"})
                return True
            if handler._load_page(page_id) is None:
                return True
            store = runtime.QR_REQUEST_STORE
            if action == "approve":
                _approve(handler, runtime, page_id, payload)
                return True
            if action == "retry-email":
                _retry_email(handler, runtime, page_id, payload)
                return True
            if action == "enable":
                runtime.GUEST_ACCESS.local_config()  # Verify setup before changing state.
                with runtime.SMTP_SETTINGS_LOCK:
                    config = runtime.SMTP_CONFIG_STORE.load()
                    if not runtime.SMTP_TEST_RECEIPT_STORE.recent(config):
                        handler._send_json(409, {"error": "Send a successful SMTP test to the configured administrator address first"})
                        return True
                browser_origin = handler.headers.get("Origin")
                fetch_site = handler.headers.get("Sec-Fetch-Site")
                try:
                    admin_url = runtime.qr_admin_panel_url(
                        payload.get("ha_origin"), payload.get("ha_panel_path"),
                        browser_origin, fetch_site, runtime.QR_APP_SLUG)
                except ValueError:
                    runtime.audit(
                        "qr_admin_link_validation_failed",
                        origin_present=browser_origin is not None,
                        origin_matches=browser_origin == payload.get("ha_origin"),
                        fetch_site=fetch_site if fetch_site in {
                            "same-origin", "same-site", "cross-site", "none"
                        } else "missing_or_other",
                        panel_path_matches=payload.get("ha_panel_path") in {
                            f"/app/{runtime.QR_APP_SLUG}",
                            f"/hassio/ingress/{runtime.QR_APP_SLUG}",
                        },
                    )
                    raise
                identifier = store.enable(page_id, now=time.time(), admin_url=admin_url)
            elif action == "disable":
                store.disable(page_id, now=time.time())
                identifier = None
            elif action == "regenerate":
                runtime.GUEST_ACCESS.local_config()
                identifier = store.regenerate(page_id, now=time.time())
            else:
                request_id = payload.get("request_id")
                if not store.deny(request_id, page_id=page_id, now=time.time()):
                    handler._send_json(409, {"error": "Request is no longer pending"})
                    return True
                identifier = store.active_identifier(page_id)
            runtime.QR_REGISTRY.publish(store.enabled_identifiers())
            handler._send_json(200, {
                "enabled": identifier is not None,
                "qr_url": _qr_url(runtime, identifier) if identifier else "",
                "pending": store.pending(page_id, now=time.time()),
            })
    except (runtime.QRRequestError, ValueError) as error:
        handler._send_json(400, {"error": str(error)})
    except (runtime.EmailConfigError, OSError, runtime.sqlite3.Error, json.JSONDecodeError):
        handler._send_json(503, {"error": "QR request settings are unavailable"})
    return True
