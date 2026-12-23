"""Authenticated schedule administration, separate from guest-facing routes."""

from contextlib import nullcontext
from datetime import datetime
from html import escape
import time
from zoneinfo import ZoneInfo, available_timezones

from email_delivery import EmailConfigError, guest_invitation_email_content, send_email, validate_email
from localization import translate
from schedules import QURL_MAX_LIFETIME_DAYS, Scheduler, schedule_mode, validate_schedule
from wall_tablet import check_schedules, guest_share


def handle(handler, path, runtime, payload=None):
    parts = path.removeprefix("/api/admin/pages/").split("/")
    if not path.startswith("/api/admin/pages/") or len(parts) not in (2, 3) or parts[1] != "schedules":
        return False
    if not handler._require_admin():
        return True
    page_id = parts[0]
    try:
        page = runtime.PAGE_STORE.load(page_id)
        store = runtime.SCHEDULE_STORE
        now = time.time()
        supported = schedule_mode(runtime) is not None
        if payload is None:
            rows = store.schedules(page_id)
            for row in rows:
                if page.get("wall_tablet"):
                    try:
                        share = guest_share(runtime, page, row["id"], now)
                        row["share_available_until"] = share["end"]
                    except ValueError:
                        pass
                row["impact"] = store.impact(page_id, row["id"], now=now)
                row["upcoming"] = store.upcoming(row["definition"], now, row["id"]) if row["status"] == "enabled" else []
            default_zone = runtime.SCHEDULE_TIMEZONE
            try:
                ZoneInfo(default_zone)
            except (ValueError, KeyError):
                default_zone = "UTC"
            store.link_activity(runtime.ACTIVITY_STORE, page_id)
            guests = store.guests(page_id)
            for guest in guests:
                delivery = store.delivery_timeline(page_id, guest["id"], None, (1e12, ""), limit=1, now=now)
                guest["latest_delivery"] = delivery[0] if delivery else None
                guest["impact"] = store.impact(page_id, guest_id=guest["id"], now=now)
                guest["needs_attention"] = store.needs_attention(page_id, guest["id"])
            associations = {row["grant_id"]: row["scheduled_guest_id"] for row in runtime.ACTIVITY_STORE.page_guests(page_id) if row.get("scheduled_guest_id")}
            handler._send_json(200, {"schedules": rows, "guests": guests, "scheduled_grants": associations,
                                     "active_invitations": [{key: grant[key] for key in ("id", "label", "expires_at", "not_before") if key in grant}
                                                            for grant in page["access_grants"] if grant["id"] in associations],
                                     "smtp_configured": runtime.SMTP_CONFIG_STORE.configured(),
                                     "supported": supported, "timezone": default_zone,
                                     "max_lifetime_days": QURL_MAX_LIFETIME_DAYS,
                                     "timezones": sorted(available_timezones())})
            return True
        if not isinstance(payload, dict):
            raise ValueError("Request must be an object")
        action = payload.get("action", "save")
        schedule_id = parts[2] if len(parts) == 3 else None
        if action == "availability":
            if not page.get("wall_tablet"):
                raise ValueError("Occupied dates are available for Wall Tablet pages")
            from wall_tablet import occupied_month
            handler._send_json(200, {"windows": occupied_month(store, page_id, payload.get("month"),
                payload.get("timezone", "UTC"), now, payload.get("exclude"))})
            return True
        if action == "timeline":
            guest_id = payload.get("guest_id")
            if not isinstance(guest_id, str):
                raise ValueError("Choose a guest")
            handler._send_json(200, store.timeline(runtime.ACTIVITY_STORE, page_id, guest_id,
                                                   occurrence_id=payload.get("occurrence_id"),
                                                   kind=payload.get("kind", "all"), cursor=payload.get("cursor"), now=now))
            return True
        if action in {"share_guest", "email_guest"}:
            if not schedule_id:
                raise ValueError("Choose a guest")
            # Capture only an authorized, current invitation. SMTP must not hold
            # either lock: slow delivery cannot stop renewal or owner revocation.
            with runtime.page_action_lock(page_id), runtime.GUEST_ACCESS.locked():
                page = runtime.PAGE_STORE.load(page_id)
                share = guest_share(runtime, page, schedule_id, time.time())
                if action == "email_guest":
                    if not runtime.SMTP_CONFIG_STORE.configured():
                        raise ValueError("Configure email before sending guest access")
                    recipient = validate_email(payload.get("email"))
                    config = runtime.SMTP_CONFIG_STORE.load()
            if action == "email_guest":
                zone = ZoneInfo(share["timezone"])
                start, end = (datetime.fromtimestamp(share[key], zone).strftime("%Y-%m-%d %H:%M %Z (%z)") for key in ("start", "end"))
                text, html = guest_invitation_email_content(share["url"], verification_required=False,
                    access_window=(start, end, share["timezone"]), language=share["language"])
                note = translate("Works only when connected to the local network that serves Access Pages.", share["language"])
                # Revocation/expiry can happen while SMTP is in flight. The
                # delivered URL still requires current server-side authorization;
                # sending it never restores or extends the captured invitation.
                send_email(config, recipient,
                    translate("Your Access Page", share["language"]), note + "\n\n" + text,
                    html_body=html.replace("</body>", "<p>" + escape(note) + "</p></body>"))
                runtime.audit("tablet_guest_invitation_shared", page_id=page_id, schedule_id=schedule_id, method="email")
                handler._send_json(200, {"sent": True})
            else:
                handler._send_json(200, share)
            return True
        with runtime.page_action_lock(page_id):
            # Sending/creation can hold this lock across network calls. Classify
            # future versus active access at mutation time, not request arrival.
            now = time.time()
            page = runtime.PAGE_STORE.load(page_id)
            if schedule_id:
                current = store.get(schedule_id)
                if current["page"] != page_id or current["status"] == "deleted":
                    raise ValueError("Schedule not found")
            if action == "resume" and bool(page.get("wall_tablet")) != (current["definition"].get("channel") == "tablet"):
                raise ValueError("This schedule belongs to the other page mode. Add a new guest in the current mode.")
            if action == "replace_invitation":
                if schedule_id or not runtime.SMTP_CONFIG_STORE.configured():
                    raise ValueError("Configure email before replacing an invitation")
                access = getattr(runtime, "GUEST_ACCESS", None)
                with access.locked() if access is not None else nullcontext():
                    mode = schedule_mode(runtime)
                    occurrence = store.replace_invitation(page_id, payload.get("occurrence_id"), now, mode,
                        {grant["id"] for grant in runtime.PAGE_STORE.load(page_id)["access_grants"]})
                    Scheduler(runtime, store).deny(occurrence)
                runtime.audit("scheduled_invitation_replacement_requested", page_id=page_id, occurrence_id=occurrence["id"])
                handler._send_json(200, {"success": True, "id": occurrence["id"]})
                return True
            if action == "revoke_guest":
                guest_id = payload.get("guest_id")
                if schedule_id or not isinstance(guest_id, str):
                    raise ValueError("Choose a guest")
                rows = store.revoke_guest(page_id, guest_id, now)
                worker = Scheduler(runtime, store)
                for row in rows:
                    worker.deny(row)
            elif action in {"pause", "resume", "delete"}:
                if not schedule_id:
                    raise ValueError("Choose a schedule")
                if action == "resume" and (schedule_mode(runtime) is None or (current["definition"].get("channel", "email") == "email" and not runtime.SMTP_CONFIG_STORE.configured())):
                    raise ValueError("Configure SMTP and guest access before resuming")
                if action == "resume" and page.get("wall_tablet"):
                    check_schedules(store, page_id, now, current["definition"], schedule_id)
                status = {"pause": "paused", "resume": "enabled", "delete": "deleted"}[action]
                if action == "pause" and current["status"] == "revoked":
                    status = "revoked"
                store.status(schedule_id, status, now,
                             revoke=payload.get("revoke_active") is True or page.get("wall_tablet", False))
            elif action == "pause_all":
                store.pause_page(page_id, now, revoke=payload.get("revoke_active") is True or page.get("wall_tablet", False))
            elif action == "preview":
                if schedule_id and payload.get("definition", {}).get("start_now"):
                    raise ValueError("Add a new guest to start now; existing stays keep their access window")
                definition = validate_schedule(payload.get("definition"), default_delivery=current["definition"].get("delivery", "at_start") if schedule_id else "day_before", now=now)
                if definition.get("channel") == "tablet" and (not page.get("wall_tablet") or schedule_mode(runtime) != "local"):
                    raise ValueError("Enable Wall Tablet mode with local-only access before scheduling tablet visits")
                if page.get("wall_tablet") and definition.get("channel") != "tablet":
                    raise ValueError("Wall Tablet pages use scheduled guests with shared QR access, not email invitations")
                if page.get("wall_tablet"):
                    check_schedules(store, page_id, now, definition, schedule_id)
                overlaps = [s for s in store.schedules(page_id)
                            if s["id"] != schedule_id and s["status"] == "enabled"
                            and s["definition"]["email"].casefold() == definition["email"].casefold()]
                handler._send_json(200, {"upcoming": store.upcoming(definition, now, schedule_id, editing=True),
                                         "impact": store.impact(page_id, schedule_id=None if any(definition[k] != current["definition"][k] for k in ("label", "email")) else schedule_id, guest_id=current["guest_id"], now=now) if schedule_id else {"future": 0, "active": 0},
                                         "warning": "Other schedules exist for this guest on this page; check for overlapping access." if overlaps else ""})
                return True
            elif action == "save":
                if schedule_id and payload.get("definition", {}).get("start_now"):
                    raise ValueError("Add a new guest to start now; existing stays keep their access window")
                if schedule_mode(runtime) is None:
                    raise ValueError("Configure the Home Assistant App guest access mode before scheduling")
                if not schedule_id and payload.get("definition", {}).get("channel", "email") == "email" and not runtime.SMTP_CONFIG_STORE.configured():
                    raise ValueError("Configure SMTP before scheduling invitations")
                definition = validate_schedule(payload.get("definition"), default_delivery=current["definition"].get("delivery", "at_start") if schedule_id else "day_before", now=now)
                if definition.get("channel") == "tablet" and (not page.get("wall_tablet") or schedule_mode(runtime) != "local"):
                    raise ValueError("Enable Wall Tablet mode with local-only access before scheduling tablet visits")
                if page.get("wall_tablet") and definition.get("channel") != "tablet":
                    raise ValueError("Wall Tablet pages use scheduled guests with shared QR access, not email invitations")
                if page.get("wall_tablet"):
                    check_schedules(store, page_id, now, definition, schedule_id)
                if definition["kind"] == "once" and not store.upcoming(definition, now, schedule_id, editing=True):
                    raise ValueError("Choose a future unprocessed date, or duplicate the schedule for another invitation")
                available = set(runtime.NOTIFICATION_TARGET_STORE.load())
                if runtime.SMTP_CONFIG_STORE.configured():
                    available.add("email")
                if any(target not in available for target in definition["notifications"]["targets"]):
                    raise ValueError("A guest activity notification target is not configured")
                guest_id = payload.get("guest_id")
                if guest_id is not None and not isinstance(guest_id, str):
                    raise ValueError("Choose a guest")
                schedule_id = store.save(page_id, definition, now, schedule_id, guest_id)
            else:
                raise ValueError("Unknown schedule action")
            if page.get("wall_tablet"):
                from wall_tablet import TabletStore
                TabletStore(runtime.PAGE_STORE.directory).publish(page_id, None)
            if action in {"save", "pause", "delete", "pause_all"} or payload.get("revoke_active") is True:
                worker = Scheduler(runtime, store)
                for row in store.work():
                    if row["page"] == page_id and row["state"] == "cancelling":
                        worker.deny(row)
        runtime.audit("schedule_changed", page_id=page_id, schedule_id=schedule_id, operation=action)
        handler._send_json(200, {"success": True, "id": schedule_id})
    except (ValueError, EmailConfigError, runtime.PageConfigError, runtime.PageNotFoundError) as error:
        handler._send_json(400, {"error": str(error)})
    except (OSError, runtime.sqlite3.Error):
        handler._send_json(503, {"error": "Schedule storage unavailable; reload before retrying"})
    return True
