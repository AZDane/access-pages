"""Admin-only, durable scheduled invitations. No guest authorization lives here.

One process owns the worker lock. Page locks serialize owner cancellation with
grant commitment and sending. Interrupted mints are retired before a new attempt;
interrupted SMTP sends retry the SAME link (SMTP is not exactly-once).
"""

from contextlib import contextmanager, nullcontext
from datetime import date, datetime, time as wall_time, timedelta, timezone
import fcntl
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
from threading import Event, Thread
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from email_delivery import EmailConfigError, guest_invitation_email_content, send_email, validate_email
from invitations import invitation_grant
from localization import LANGUAGES, translate
from layerv import BrokerLayerVClient, LayerVError
from pages import PageConfigError, PageNotFoundError, validate_notifications, validate_page_id

UTC = timezone.utc
GRACE = 15 * 60
MAX_SCHEDULES = 200
# Preserve the application's configured horizon. Anonymous/no-sign-up accounts
# have a separate one-day provider limit; do not apply that to registered accounts.
QURL_MAX_LIFETIME_DAYS = min(30, int(os.getenv("QURL_MAX_LIFETIME_DAYS", "30")))
TERMINAL = {"accepted", "ended", "skipped", "failed", "cancelled"}
MAX_REPLACEMENTS = 3


def stamp(value):
    return datetime.fromtimestamp(value, UTC).isoformat(timespec="seconds")


def schedule_mode(runtime):
    """Return the active transport only when this App can issue its grants."""
    access = getattr(runtime, "GUEST_ACCESS", None)
    mode = access.mode() if access is not None else "layerv"
    if mode == "layerv" and isinstance(runtime.LAYERV_CLIENT, BrokerLayerVClient):
        return "layerv"
    if (mode == "local" and getattr(runtime, "MANAGED_GUEST_MODE", False)
            and getattr(runtime, "GUEST_MODE", None) == "local"):
        try:
            return "local" if access.local_config() else None
        except (OSError, ValueError, TypeError):
            return None
    return None


def local_schedule_ready(runtime, config):
    """Wait to email an invitation until the private guest listener is usable."""
    try:
        path = runtime.PAGES_DIR.parent / "admin-runtime" / "local-guest-status.json"
        status = json.loads(path.read_text(encoding="utf-8"))
        return (isinstance(status, dict) and status.get("configured") is True
                and status.get("hostname") == config["hostname"]
                and status.get("private_ip") == config["private_ip"]
                and status.get("host_port") == config["host_port"]
                and status.get("mapped_port") == config["host_port"]
                and status.get("port_mapping_matches") is True
                and status.get("listener_running") is True
                and status.get("dns_verified") is True
                and isinstance(status.get("certificate_expires_at"), (int, float))
                and status["certificate_expires_at"] > time.time() + 60)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def validate_schedule(payload, *, default_delivery="day_before", now=None):
    if not isinstance(payload, dict):
        raise ValueError("Schedule must be an object")
    label = str(payload.get("label", "")).strip()
    if not label or len(label) > 120:
        raise ValueError("Enter a guest name of at most 120 characters")
    zone = str(payload.get("timezone", ""))
    try:
        ZoneInfo(zone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Choose a valid IANA timezone, such as America/Phoenix") from None
    kind = payload.get("kind")
    if kind not in {"once", "weekly"}:
        raise ValueError("Choose a one-time or weekly schedule")
    channel = payload.get("channel", "email")
    if channel not in {"email", "tablet"}:
        raise ValueError("Choose email or Wall Tablet delivery")
    start_now = payload.get("start_now", False)
    if type(start_now) is not bool or (start_now and (channel != "tablet" or kind != "once" or now is None)):
        raise ValueError("Start now is available only for a one-time Wall Tablet guest")
    if start_now:
        local = datetime.fromtimestamp(now, ZoneInfo(zone))
        payload = {**payload, "date": local.date().isoformat(), "start_time": local.strftime("%H:%M")}
    result = {"channel": channel, "label": label, "email": validate_email(payload.get("email")) if channel == "email" else "",
              "timezone": zone, "kind": kind}
    if start_now:
        result["start_now_at"] = now
    language = payload.get("language", "en")
    if language not in LANGUAGES:
        raise ValueError("Unsupported guest language")
    result["language"] = language
    delivery = payload.get("delivery", default_delivery)
    if delivery not in {"immediate", "day_before", "hour_before", "at_start"} or (kind == "weekly" and delivery == "immediate"):
        raise ValueError("Choose a valid invitation delivery time")
    result["delivery"] = delivery
    if channel == "tablet" and delivery != "at_start":
        raise ValueError("Wall Tablet delivery starts with the visit")
    for key, default in (("next_day", False), ("verification_required", True), ("one_time_use", False)):
        value = payload.get(key, default)
        if type(value) is not bool:
            raise ValueError(f"Invalid {key}")
        result[key] = value
    if channel == "tablet" and (result["verification_required"] or result["one_time_use"]):
        raise ValueError("Wall Tablet visits require reusable invitations without email verification")
    for key in ("start_time", "end_time"):
        value = payload.get(key, "")
        if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Select start and end times")
        result[key] = value
    start = wall_time.fromisoformat(result["start_time"])
    end = wall_time.fromisoformat(result["end_time"])
    for key in ("date", "end_date", "first_date", "last_date"):
        value = payload.get(key) or ""
        if not isinstance(value, str) or (value and date.fromisoformat(value).isoformat() != value):
            raise ValueError("Invalid schedule date")
        result[key] = value
    if kind == "once" and not result["date"]:
        raise ValueError("Select the access date")
    offset = payload.get("end_day_offset", int(result["next_day"]))
    if type(offset) is not int or not 0 <= offset <= QURL_MAX_LIFETIME_DAYS:
        raise ValueError(f"End day must be 0 to {QURL_MAX_LIFETIME_DAYS} days after the start")
    if kind == "once" and result["end_date"]:
        offset = (date.fromisoformat(result["end_date"]) - date.fromisoformat(result["date"])).days
    result["end_day_offset"] = offset
    result["next_day"] = offset == 1  # Compatibility with existing overnight definitions.
    minutes = (end.hour - start.hour) * 60 + end.minute - start.minute + 1440 * offset
    if not 2 <= minutes <= QURL_MAX_LIFETIME_DAYS * 1440:
        raise ValueError(f"Access must last 2 minutes to {QURL_MAX_LIFETIME_DAYS} days, within the configured qURL lifetime")
    if kind == "once":
        try:
            result["end_date"] = (date.fromisoformat(result["date"]) + timedelta(days=offset)).isoformat()
        except OverflowError:
            raise ValueError("End date is outside the supported calendar range") from None
    else:
        result["end_date"] = ""
    if result["first_date"] and result["last_date"] and result["last_date"] < result["first_date"]:
        raise ValueError("The last date must be on or after the first date")
    weekdays = payload.get("weekdays", [])
    if not isinstance(weekdays, list) or any(type(x) is not int or not 0 <= x <= 6 for x in weekdays):
        raise ValueError("Invalid weekdays")
    if kind == "weekly" and not weekdays:
        raise ValueError("Select at least one weekday")
    result["weekdays"] = sorted(set(weekdays))
    result["notifications"] = validate_notifications(payload.get("notifications"))
    if now is not None:
        if kind == "once":
            window = occurrence_window(result, date.fromisoformat(result["date"]))
            if start_now and window["reason"]:
                raise ValueError(window["reason"])
            if window["start"] is not None and window["end"] is not None:
                send = max(now, intended_send(result, window["start"], now))
                if window["end"] - send > QURL_MAX_LIFETIME_DAYS * 86400:
                    raise ValueError(f"Scheduled invitations must expire within the configured {QURL_MAX_LIFETIME_DAYS}-day horizon after sending; choose delivery closer to access")
        elif minutes * 60 + delivery_lead(result) > QURL_MAX_LIFETIME_DAYS * 86400:
            raise ValueError(f"Scheduled invitations must expire within the configured {QURL_MAX_LIFETIME_DAYS}-day horizon after sending; choose delivery closer to access")
    # Persist one relative end boundary; the editor reconstructs the end date.
    result.pop("end_date")
    return result


def delivery_lead(definition):
    return {"day_before": 86400, "hour_before": 3600}.get(definition.get("delivery", "at_start"), 0)


def intended_send(definition, start, saved_at):
    return saved_at if definition.get("delivery") == "immediate" else start - delivery_lead(definition)


def local_instant(day, clock, zone):
    naive = datetime.combine(day, wall_time.fromisoformat(clock))
    candidates = set()
    for fold in (0, 1):
        instant = naive.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == naive:
            candidates.add(instant.timestamp())
    return next(iter(candidates)) if len(candidates) == 1 else None


def end_day_offset(definition):
    """Read legacy overnight schedules without rewriting their dates or timing."""
    return definition.get("end_day_offset", int(definition.get("next_day", False)))


def occurrence_window(definition, day):
    """None means not selected. Invalid DST boundaries are visible skipped rows."""
    d = definition
    key = day.isoformat()
    if d["kind"] == "once":
        if key != d["date"]:
            return None
    elif (day.weekday() not in d["weekdays"] or
          (d["first_date"] and key < d["first_date"]) or
          (d["last_date"] and key > d["last_date"])):
        return None
    zone = ZoneInfo(d["timezone"])
    start = d.get("start_now_at") if d["kind"] == "once" and d.get("start_now_at") is not None else local_instant(day, d["start_time"], zone)
    try:
        end = local_instant(day + timedelta(days=end_day_offset(d)), d["end_time"], zone)
    except OverflowError:
        return {"local_date": key, "start": start, "end": None, "reason": "Skipped: end date is outside the supported calendar range"}
    reason = ""
    if start is None or end is None:
        reason = "Skipped: ambiguous or nonexistent daylight-saving time"
    elif end - start < 120 or end - start > QURL_MAX_LIFETIME_DAYS * 86400:
        reason = "Skipped: elapsed duration exceeds the invitation limit"
    return {"local_date": key, "start": start, "end": end, "reason": reason}


def upcoming(definition, now, limit=5):
    day = datetime.fromtimestamp(now, ZoneInfo(definition["timezone"])).date()
    if definition["kind"] == "once":
        day = max(day, date.fromisoformat(definition["date"]))
    elif definition["first_date"]:
        day = max(day, date.fromisoformat(definition["first_date"]))
    rows = []
    for offset in range(370):
        candidate = occurrence_window(definition, day + timedelta(days=offset))
        if candidate and (candidate["start"] is None or candidate["start"] > now or candidate["start"] == now == definition.get("start_now_at")):
            rows.append(candidate)
            if len(rows) >= limit:
                break
    return rows


class ScheduleStore:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=10)
        self.path.chmod(0o600)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA synchronous=FULL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2, 3):
                raise ValueError("Unsupported schedule database version")
            db.execute("CREATE TABLE IF NOT EXISTS schedules (id TEXT PRIMARY KEY, page TEXT NOT NULL, definition TEXT NOT NULL, status TEXT NOT NULL, revision INTEGER NOT NULL, cursor REAL NOT NULL, guest_id TEXT NOT NULL DEFAULT '')")
            db.execute("CREATE TABLE IF NOT EXISTS scheduled_guests (id TEXT PRIMARY KEY, page TEXT NOT NULL, label TEXT NOT NULL, email TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS occurrences (id TEXT PRIMARY KEY, schedule TEXT NOT NULL, page TEXT NOT NULL, local_date TEXT NOT NULL, start REAL NOT NULL, end REAL NOT NULL, state TEXT NOT NULL, due REAL NOT NULL, record TEXT NOT NULL, UNIQUE(schedule,local_date))")
            db.execute("CREATE INDEX IF NOT EXISTS schedule_work ON occurrences(state,due)")
            db.execute("CREATE TABLE IF NOT EXISTS schedule_meta (key TEXT PRIMARY KEY, value REAL NOT NULL)")
            if version < 2:
                # One identity per old schedule. Never infer identity from contact details.
                db.execute("BEGIN IMMEDIATE")
                columns = {row[1] for row in db.execute("PRAGMA table_info(schedules)")}
                if "guest_id" not in columns:
                    db.execute("ALTER TABLE schedules ADD COLUMN guest_id TEXT NOT NULL DEFAULT ''")
                rows = db.execute("SELECT id,page,definition FROM schedules WHERE guest_id='' ").fetchall()
                for row in rows:
                    definition = json.loads(row["definition"])
                    guest_id = "guest_" + secrets.token_hex(12)
                    db.execute("INSERT INTO scheduled_guests VALUES(?,?,?,?)", (guest_id, row["page"], definition["label"], definition["email"]))
                    db.execute("UPDATE schedules SET guest_id=? WHERE id=?", (guest_id, row["id"]))
                db.execute("PRAGMA user_version=2")
                db.commit()
            if version < 3:
                db.execute("BEGIN IMMEDIATE")
                db.execute("ALTER TABLE occurrences RENAME TO occurrences_old")
                db.execute("CREATE TABLE occurrences (id TEXT PRIMARY KEY, schedule TEXT NOT NULL, page TEXT NOT NULL, local_date TEXT NOT NULL, start REAL NOT NULL, end REAL NOT NULL, state TEXT NOT NULL, due REAL NOT NULL, record TEXT NOT NULL, send_at REAL NOT NULL, revision INTEGER NOT NULL, UNIQUE(schedule,local_date,revision))")
                db.execute("INSERT INTO occurrences SELECT *,start,COALESCE(json_extract(record,'$.revision'),1) FROM occurrences_old")
                db.execute("DROP TABLE occurrences_old")
                db.execute("CREATE INDEX schedule_work ON occurrences(state,due)")
                db.execute("UPDATE schedules SET definition=json_set(definition,'$.delivery','at_start') WHERE json_extract(definition,'$.delivery') IS NULL")
                db.execute("PRAGMA user_version=3")
                db.commit()
            with db:
                yield db
        finally:
            db.close()

    def schedules(self, page=None):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM schedules WHERE (? IS NULL OR page=?) AND status!='deleted' ORDER BY id", (page, page)).fetchall()
        return [{**dict(row), "definition": json.loads(row["definition"])} for row in rows]

    def check_recovery(self, pages):
        """HA cold backups exclude the permit. Restored jobs require owner resume.

        Called by the supervisor before guest processes start. Copies made outside
        HA must omit the permit too. A missing/mismatched permit fails closed.
        """
        permit = self.path.with_name("schedule-authorization")
        with self.connect() as db:
            saved = db.execute("SELECT value FROM schedule_meta WHERE key='authorization'").fetchone()
            try:
                current = permit.read_text(encoding="ascii")
            except FileNotFoundError:
                current = ""
            recovering = bool(saved and current != saved[0])
            if recovering:
                db.execute("UPDATE schedules SET status='blocked' WHERE status='enabled'")
                db.execute("UPDATE occurrences SET state='cancelling',due=0 WHERE state NOT IN ('ended','skipped','failed','cancelled')")
        if recovering:
            for row in self.work():
                row["record"].update(reason="Backup recovery: review and resume future invitations", final_state="cancelled")
                self.put(row, "cancelling")
                grant_id = row["record"].get("grant_id")
                if grant_id:
                    try:
                        pages.remove_access_grant(row["page"], grant_id)
                    except PageNotFoundError:
                        pass
        # Also finish local denial after an ordinary restart interrupted an edit.
        for row in self.work():
            if row["state"] == "cancelling" and row["record"].get("grant_id"):
                try:
                    pages.remove_access_grant(row["page"], row["record"]["grant_id"])
                except PageNotFoundError:
                    pass
        token = "permit_" + secrets.token_hex(32)
        # A crash between the file and database writes causes safe recovery.
        temporary = permit.with_suffix(".tmp")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="ascii") as output:
            output.write(token)
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(permit)
        directory = os.open(permit.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        with self.connect() as db:
            db.execute("INSERT INTO schedule_meta VALUES('authorization',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (token,))
        return recovering

    def get(self, schedule_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM schedules WHERE id=?", (schedule_id,)).fetchone()
        if row is None:
            raise ValueError("Schedule not found")
        return {**dict(row), "definition": json.loads(row["definition"])}

    def upcoming(self, definition, now, schedule_id=None, *, editing=False):
        with self.connect() as db:
            used = {row[0] for row in db.execute("SELECT local_date FROM occurrences WHERE schedule=? AND start<=?", (schedule_id, now))}
        rows = [row for row in upcoming(definition, now, limit=6) if row["local_date"] not in used][:5]
        for row in rows:
            planned = intended_send(definition, row["start"], now) if row["start"] is not None else None
            row["send_at"] = max(now, planned) if planned is not None else None
            row["send_immediately"] = planned is not None and planned <= now
            row["delivery_overdue"] = planned is not None and planned < now and definition.get("delivery") != "immediate"
        return rows

    def impact(self, page, schedule_id=None, guest_id=None, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            rows = db.execute("""SELECT o.start,o.end FROM occurrences o JOIN schedules s ON s.id=o.schedule
                WHERE o.page=? AND (? IS NULL OR o.schedule=?) AND (? IS NULL OR s.guest_id=?)
                  AND o.state NOT IN ('ended','skipped','failed','cancelled')
                  AND json_extract(o.record,'$.grant_id') IS NOT NULL AND o.end>?""",
                (page, schedule_id, schedule_id, guest_id, guest_id, now)).fetchall()
        return {"future": sum(row["start"] > now for row in rows), "active": sum(row["start"] <= now for row in rows)}

    def save(self, page, definition, now, schedule_id=None, guest_id=None):
        validate_page_id(page)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if schedule_id:
                row = db.execute("SELECT * FROM schedules WHERE id=? AND page=? AND status!='deleted'", (schedule_id, page)).fetchone()
                if row is None:
                    raise ValueError("Schedule not found")
                if guest_id and guest_id != row["guest_id"]:
                    raise ValueError("A schedule cannot be moved to another guest")
                guest_id = row["guest_id"]
            if guest_id:
                guest = db.execute("SELECT * FROM scheduled_guests WHERE id=? AND page=?", (guest_id, page)).fetchone()
                if guest is None:
                    raise ValueError("Guest not found on this Access Page")
                if schedule_id and (guest["label"] != definition["label"] or guest["email"] != definition["email"]):
                    # Contact edits apply to future invitations only, under the page lock.
                    related = db.execute("SELECT id,definition FROM schedules WHERE guest_id=? AND status!='deleted'", (guest_id,)).fetchall()
                    for other in related:
                        updated = json.loads(other["definition"])
                        updated.update(label=definition["label"], email=definition["email"])
                        db.execute("UPDATE schedules SET definition=?,revision=revision+1,cursor=? WHERE id=?", (json.dumps(updated), now, other["id"]))
                        db.execute("UPDATE occurrences SET state='cancelling',due=0 WHERE schedule=? AND (state NOT IN ('accepted','ended','skipped','failed','cancelled') OR (state='accepted' AND start>?))", (other["id"], now))
                    db.execute("UPDATE scheduled_guests SET label=?,email=? WHERE id=?", (definition["label"], definition["email"], guest_id))
                elif not schedule_id:
                    definition = {**definition, "label": guest["label"], "email": guest["email"]}
            else:
                guest_id = "guest_" + secrets.token_hex(12)
                db.execute("INSERT INTO scheduled_guests VALUES(?,?,?,?)", (guest_id, page, definition["label"], definition["email"]))
            if schedule_id:
                db.execute("UPDATE schedules SET definition=?,revision=revision+1,cursor=? WHERE id=?", (json.dumps(definition), now, schedule_id))
                db.execute("UPDATE occurrences SET state='cancelling',due=0 WHERE schedule=? AND (state NOT IN ('accepted','ended','skipped','failed','cancelled') OR (state='accepted' AND start>?))", (schedule_id, now))
            else:
                if db.execute("SELECT count(*) FROM schedules WHERE status!='deleted'").fetchone()[0] >= MAX_SCHEDULES:
                    raise ValueError("Maximum of 200 schedules reached")
                schedule_id = "schedule_" + secrets.token_hex(12)
                db.execute("INSERT INTO schedules VALUES(?,?,?,'enabled',1,?,?)", (schedule_id, page, json.dumps(definition), now - 0.001 if definition.get("start_now_at") == now else now, guest_id))
        return schedule_id

    def status(self, schedule_id, status, now, revoke=False):
        if status not in {"enabled", "paused", "blocked", "deleted", "revoked"}:
            raise ValueError("Invalid schedule status")
        with self.connect() as db:
            db.execute("UPDATE schedules SET status=?,cursor=?,revision=revision+1 WHERE id=?", (status, now, schedule_id))
            db.execute("UPDATE occurrences SET state='cancelling',due=0 WHERE schedule=? AND (state NOT IN ('accepted','ended','skipped','failed','cancelled') OR (state='accepted' AND (? OR start>?)))", (schedule_id, revoke, now))

    def revoke_guest(self, page, guest_id, now):
        """Revoke all future schedules and journal current denial atomically.

        Deleted schedules stay deleted, but their outstanding invitations are
        included. The caller holds the page lock through synchronous local denial.
        """
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM scheduled_guests WHERE page=? AND id=?", (page, guest_id)).fetchone():
                raise ValueError("Guest not found on this Access Page")
            db.execute("UPDATE schedules SET status='revoked',cursor=?,revision=revision+1 WHERE page=? AND guest_id=? AND status!='deleted'", (now, page, guest_id))
            db.execute("""UPDATE occurrences SET state='cancelling',due=0
                          WHERE page=? AND schedule IN (SELECT id FROM schedules WHERE page=? AND guest_id=?)
                            AND state NOT IN ('ended','skipped','failed','cancelled')""", (page, page, guest_id))
            rows = db.execute("""SELECT * FROM occurrences WHERE page=? AND state='cancelling'
                                 AND schedule IN (SELECT id FROM schedules WHERE page=? AND guest_id=?)""", (page, page, guest_id)).fetchall()
        return [{**dict(row), "record": json.loads(row["record"])} for row in rows]

    def replace_invitation(self, page, occurrence_id, now, transport, active_grants):
        """Reserve one replacement of an accepted email under the owner's page lock."""
        if not isinstance(occurrence_id, str) or not re.fullmatch(r"occ_[0-9a-f]{32}", occurrence_id):
            raise ValueError("Choose a scheduled invitation")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT o.*,s.status AS schedule_status FROM occurrences o
                JOIN schedules s ON s.id=o.schedule WHERE o.id=? AND o.page=?""",
                (occurrence_id, page)).fetchone()
            if row is None or row["state"] != "accepted" or row["schedule_status"] not in {"enabled", "paused"}:
                raise ValueError("This invitation is not available for replacement")
            record = json.loads(row["record"])
            if record.get("channel") == "tablet":
                raise ValueError("Wall Tablet invitations are controlled by the calendar and cannot be replaced by email")
            if transport is None or record.get("transport", "layerv") != transport:
                raise ValueError("Guest access mode changed; this invitation cannot be replaced")
            if (row["end"] <= now + 60 or not record.get("accepted_at")
                    or record.get("grant_id") not in active_grants):
                raise ValueError("This invitation has ended or cannot be replaced")
            count = record.get("replacement_count", 0)
            if count >= MAX_REPLACEMENTS or now - record["accepted_at"] < 60:
                raise ValueError("Wait before replacing this invitation, or use a new schedule")
            record.setdefault("email_history", []).append({"accepted_at": record["accepted_at"],
                "email_attempts": record["email_attempts"], "replacement_count": count})
            record["replacement_count"] = count + 1
            record["replacement"] = True
            record["replacement_requested_at"] = now
            record.pop("accepted_at")
            record["reason"] = "Replacing accepted invitation; old access is being revoked"
            db.execute("UPDATE occurrences SET state='replacing',due=0,record=? WHERE id=?",
                       (json.dumps(record), occurrence_id))
        return {**dict(row), "state": "replacing", "record": record}

    def pause_page(self, page, now, revoke=False):
        # Page locks are held by owner routes and workers, including reset.
        if not self.path.exists():
            return
        for schedule in self.schedules(page):
            if schedule["status"] != "revoked":
                self.status(schedule["id"], "revoked" if revoke else "paused", now, revoke)

    def work(self):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM occurrences WHERE state NOT IN ('ended','skipped','failed','cancelled') ORDER BY due,start LIMIT 1000").fetchall()
        return [{**dict(row), "record": json.loads(row["record"])} for row in rows]

    def put(self, row, state, due=0):
        with self.connect() as db:
            db.execute("UPDATE occurrences SET state=?,due=?,record=? WHERE id=?", (state, due, json.dumps(row["record"]), row["id"]))
        row.update(state=state, due=due)

    def history(self, page):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM occurrences WHERE page=? ORDER BY start DESC LIMIT 100", (page,)).fetchall()
        # Never return stored grants, links, bootstrap hashes, or raw failures.
        result = []
        for row in rows:
            record = json.loads(row["record"])
            result.append({key: row[key] for key in ("id", "schedule", "local_date", "start", "end", "state", "due", "send_at", "revision")} |
                          {key: record.get(key) for key in ("label", "reason", "attempts", "email_attempts", "accepted_at", "timezone")})
        return result

    def guests(self, page):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM scheduled_guests WHERE page=? ORDER BY label,id", (page,))]

    def guest(self, page, guest_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM scheduled_guests WHERE page=? AND id=?", (page, guest_id)).fetchone()
        if row is None:
            raise ValueError("Guest not found on this Access Page")
        return dict(row)

    def link_activity(self, activity, page=None):
        """Recover metadata associations for pre-upgrade or interrupted commitments."""
        with self.connect() as db:
            rows = db.execute("SELECT occurrences.*, schedules.guest_id FROM occurrences JOIN schedules ON schedules.id=occurrences.schedule WHERE (? IS NULL OR occurrences.page=?)", (page, page)).fetchall()
        for item in rows:
            row = {**dict(item), "record": json.loads(item["record"])}
            if row["record"].get("grant_id"):
                activity.link_scheduled_guest(row["page"], row["record"]["grant_id"], row["guest_id"], row)

    def delivery_timeline(self, page, guest_id, occurrence_id, before, limit=51, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            rows = db.execute(
                """WITH deliveries AS (
                    SELECT occurrences.*, COALESCE(json_extract(record,'$.accepted_at'),json_extract(record,'$.replacement_requested_at'),start) AS at,
                           'delivery:' || occurrences.id AS key, NULL AS prior,
                           schedules.status AS schedule_status
                    FROM occurrences JOIN schedules ON schedules.id=occurrences.schedule
                    WHERE occurrences.page=? AND schedules.guest_id=?
                    UNION ALL
                    SELECT occurrences.*, json_extract(history.value,'$.accepted_at') AS at,
                           'delivery:' || occurrences.id || ':' || json_extract(history.value,'$.replacement_count') AS key,
                           history.value AS prior, schedules.status AS schedule_status
                    FROM occurrences JOIN schedules ON schedules.id=occurrences.schedule
                    JOIN json_each(occurrences.record,'$.email_history') AS history
                    WHERE occurrences.page=? AND schedules.guest_id=?
                ) SELECT * FROM deliveries WHERE (? IS NULL OR id=?)
                    AND (at<? OR (at=? AND key<?)) ORDER BY at DESC,key DESC LIMIT ?""",
                (page, guest_id, page, guest_id, occurrence_id, occurrence_id, before[0], before[0], before[1], limit),
            ).fetchall()
        result = []
        for row in rows:
            record = json.loads(row["record"])
            prior = json.loads(row["prior"]) if row["prior"] else None
            event = {key: row[key] for key in ("at", "key", "start", "end", "state", "due", "send_at")}
            event.update(type="delivery", channel=record.get("channel", "email"), occurrence_id=row["id"], label=record.get("label"),
                         reason=record.get("reason"), attempts=record.get("attempts"),
                         email_attempts=record.get("email_attempts"), accepted_at=record.get("accepted_at"),
                         timezone=record.get("timezone"), can_replace=False)
            if prior:
                event.update(state="accepted", due=0, reason="Accepted by email server; link later replaced",
                             email_attempts=prior["email_attempts"], accepted_at=prior["accepted_at"])
            else:
                event["can_replace"] = (record.get("channel", "email") == "email" and row["state"] == "accepted" and row["schedule_status"] in {"enabled", "paused"}
                    and row["end"] > now + 60 and record.get("replacement_count", 0) < MAX_REPLACEMENTS
                    and record.get("accepted_at", 0) <= now - 60)
            result.append(event)
        return result

    def needs_attention(self, page, guest_id):
        with self.connect() as db:
            return bool(db.execute(
                """SELECT 1 FROM occurrences o JOIN schedules s ON s.id=o.schedule
                   WHERE o.page=? AND s.guest_id=? AND o.state IN ('failed','skipped')
                     AND NOT EXISTS (SELECT 1 FROM occurrences newer
                                     WHERE newer.schedule=o.schedule AND newer.start>o.start)
                   LIMIT 1""", (page, guest_id),
            ).fetchone())

    def timeline(self, activity, page, guest_id, *, occurrence_id=None, kind="all", cursor=None, now=None):
        self.guest(page, guest_id)
        if not isinstance(kind, str) or kind not in {"all", "activity", "delivery"}:
            raise ValueError("Unknown history filter")
        if occurrence_id is not None and (not isinstance(occurrence_id, str) or len(occurrence_id) > 80):
            raise ValueError("Invalid access window")
        before = (1e12, "")
        if cursor is not None:
            if (not isinstance(cursor, dict) or not isinstance(cursor.get("at"), (float, int))
                    or not -1e12 < cursor["at"] < 1e12 or not math.isfinite(cursor["at"])
                    or not isinstance(cursor.get("key"), str)
                    or len(cursor["key"]) > 100):
                raise ValueError("Invalid history cursor")
            before = (cursor["at"], cursor["key"])
        self.link_activity(activity, page)
        rows = [] if kind == "activity" else self.delivery_timeline(page, guest_id, occurrence_id, before, now=now)
        if kind != "delivery":
            rows += activity.scheduled_timeline(page, guest_id, occurrence_id, before)
        rows.sort(key=lambda row: (row["at"], row["key"]), reverse=True)
        selected = rows[:50]
        return {"events": selected, "next_cursor": {key: selected[-1][key] for key in ("at", "key")} if len(rows) > 50 else None}

    def plan(self, schedule, now):
        d = schedule["definition"]
        zone = ZoneInfo(d["timezone"])
        today = datetime.fromtimestamp(now, zone).date()
        first = max(datetime.fromtimestamp(schedule["cursor"], zone).date() - timedelta(days=1), today - timedelta(days=30))
        last = today + timedelta(days=2)  # 24-hour lead across timezone/DST boundaries.
        if d["kind"] == "once":
            first = last = date.fromisoformat(d["date"])
        with self.connect() as db:
            for offset in range((last - first).days + 1):
                window = occurrence_window(d, first + timedelta(days=offset))
                if not window:
                    continue
                start, end = window["start"], window["end"]
                if start is None or end is None:
                    start = datetime.combine(first + timedelta(days=offset), wall_time.fromisoformat(d["start_time"]), zone).timestamp()
                    end = start
                if start <= schedule["cursor"]:
                    continue
                # A previously opened occurrence cannot be reissued by an edit/resume.
                if db.execute("SELECT 1 FROM occurrences WHERE schedule=? AND local_date=? AND start<=?", (schedule["id"], window["local_date"], now)).fetchone():
                    continue
                reason = window["reason"]
                if not reason and (now >= start + GRACE or end - now < 60):
                    reason = "Skipped: start grace period passed while unavailable"
                send_at = intended_send(d, start, schedule["cursor"])
                if send_at > now:
                    continue
                record = {**d, "revision": schedule["revision"], "attempts": 0, "email_attempts": 0, "reason": reason}
                occurrence_id = "occ_" + sha256(f'{schedule["id"]}:{window["local_date"]}:{schedule["revision"]}'.encode()).hexdigest()[:32]
                db.execute("INSERT OR IGNORE INTO occurrences VALUES(?,?,?,?,?,?,?,?,?,?,?)", (occurrence_id, schedule["id"], schedule["page"], window["local_date"], start, end, "skipped" if reason else "pending", max(send_at, schedule["cursor"]), json.dumps(record), send_at, schedule["revision"]))
            # Cursor is the revision's authorization boundary, not a polling watermark.

    def housekeeping(self, now):
        with self.connect() as db:
            previous = db.execute("SELECT value FROM schedule_meta WHERE key='last_tick'").fetchone()
            if previous and now < previous[0] - 60:
                db.execute("UPDATE schedules SET status='blocked' WHERE status='enabled'")
                db.execute("UPDATE occurrences SET state='cancelling',due=0 WHERE state NOT IN ('ended','skipped','failed','cancelled')")
            db.execute("INSERT INTO schedule_meta VALUES('last_tick',?) ON CONFLICT(key) DO UPDATE SET value=MAX(value,excluded.value)", (now,))
            db.execute("DELETE FROM occurrences WHERE end<? AND state IN ('ended','skipped','failed','cancelled')", (now - 30 * 86400,))
            db.execute("DELETE FROM schedules WHERE status IN ('deleted','revoked') AND cursor<? AND NOT EXISTS (SELECT 1 FROM occurrences WHERE occurrences.schedule=schedules.id)", (now - 30 * 86400,))
            db.execute("DELETE FROM scheduled_guests WHERE NOT EXISTS (SELECT 1 FROM schedules WHERE schedules.guest_id=scheduled_guests.id)")


class Scheduler:
    def __init__(self, runtime, store, clock=time.time):
        self.r = runtime
        self.store = store
        self.clock = clock
        self.stop = Event()
        self.lock_file = None
        self.creation_after = 0
        self.email_after = 0

    def deny(self, row):
        """Synchronous local denial, also used by the owner's revoke action."""
        grant_id = row["record"].get("grant_id")
        if not grant_id:
            return
        try:
            page = self.r.PAGE_STORE.load(row["page"])
            grant = next((g for g in page["access_grants"] if g["id"] == grant_id), None)
            if grant:
                self.r.ACTIVITY_STORE.link_scheduled_guest(row["page"], grant_id, self.store.get(row["schedule"])["guest_id"], row)
                self.r.PAGE_STORE.remove_access_grant(row["page"], grant_id)
                self.r.ACTIVITY_STORE.mark_revoked(row["page"], grant, revoked_at=datetime.fromtimestamp(min(self.clock(), row["end"]), UTC))
        except PageNotFoundError:
            pass
        self.r.cleanup_guest_sessions(row["page"], grant_id)
        self.r.VERIFICATION_RECIPIENTS.delete(row["page"], grant_id)

    def retire(self, row):
        """Local denial first; keep durable work until upstream owns cleanup."""
        grant_id = row["record"].get("grant_id")
        if not grant_id:
            return
        self.deny(row)
        if row["record"].get("transport", "layerv") == "layerv":
            self.r.LAYERV_CLIENT.retire_grant(page_id=row["page"], grant_id=grant_id)
        row["record"].pop("grant", None)
        row["record"].pop("grant_id", None)

    def abandon(self, row, state, reason):
        row["record"].update(final_state=state, reason=reason)
        self.store.put(row, "cancelling")
        self.retire(row)
        self.store.put(row, state)

    def tick(self, delivery=False):
        now = self.clock()
        mode = schedule_mode(self.r)
        if mode is None:
            return
        if not delivery:
            self.store.housekeeping(now)
            for schedule in self.store.schedules():
                access = getattr(self.r, "GUEST_ACCESS", None)
                with self.r.page_action_lock(schedule["page"]), (access.locked() if access is not None else nullcontext()):
                    if schedule_mode(self.r) != mode:
                        return
                    schedule = self.store.get(schedule["id"])
                    if schedule["status"] != "enabled":
                        continue
                    if schedule["definition"].get("channel", "email") == "email" and not self.r.SMTP_CONFIG_STORE.configured():
                        self.store.status(schedule["id"], "blocked", now)
                        continue
                    try:
                        self.r.PAGE_STORE.load(schedule["page"])
                    except PageNotFoundError:
                        self.store.status(schedule["id"], "deleted", now, True)
                        continue
                    self.store.plan(schedule, now)
        for old in self.store.work():
            if (old["state"] in {"ready", "sending"}) != delivery:
                continue
            access = getattr(self.r, "GUEST_ACCESS", None)
            with self.r.page_action_lock(old["page"]), (access.locked() if access is not None else nullcontext()):
                if schedule_mode(self.r) != mode:
                    return
                # Owner edits may have cancelled the row while this worker waited.
                row = next((item for item in self.store.work() if item["id"] == old["id"]), None)
                if row is None or (row["state"] in {"ready", "sending"}) != delivery:
                    continue
                if (mode != "layerv" and
                        (row["record"].get("transport") == "layerv" or
                         ("transport" not in row["record"] and row["state"] != "pending"))):
                    # Leave LayerV cleanup journaled until its broker is available.
                    continue
                now = self.clock()
                try:
                    self.process(row, now, delivery)
                except (OSError, sqlite3.Error, LayerVError, EmailConfigError, PageConfigError, ValueError):
                    # Keep the pre-call journal state; retry/reconcile on the next tick.
                    self.r.audit("scheduled_invitation_worker_failed", occurrence_id=row["id"])

    def process(self, row, now, delivery):
        record = row["record"]
        if row["state"] == "cancelling":
            self.retire(row)
            self.store.put(row, record.get("final_state", "cancelled"))
            return
        if row["state"] == "replacing":
            # Keep the old grant ID journaled until remote retirement succeeds.
            # Owner handling already denied it locally before returning success.
            self.retire(row)
            record["attempts"] = 0
            record["email_attempts"] = 0
            self.store.put(row, "pending")
            return
        if row["state"] == "accepted":
            if "grant" in record and record.get("channel") != "tablet":
                try:
                    self.r.PAGE_STORE.remove_saved_guest_link(row["page"], record["grant_id"])
                except PageNotFoundError:
                    pass
                record.pop("grant", None)
                self.store.put(row, "accepted")
            if now >= row["end"]:
                self.abandon(row, "ended", "Access window ended")
            return
        schedule = self.store.get(row["schedule"])
        valid_status = schedule["status"] == "enabled" or (record.get("replacement") and schedule["status"] == "paused")
        if not valid_status or (schedule["revision"] != record["revision"] and not record.get("replacement")):
            self.abandon(row, "cancelled", "Schedule changed or paused before delivery")
            return
        deadline = row["end"] - 60 if record.get("replacement") else min(row["start"] + GRACE, row["end"] - 60)
        if now >= deadline:
            self.abandon(row, "failed", "Delivery deadline passed; original access end preserved")
            return
        if record.get("channel", "email") == "email" and not self.r.SMTP_CONFIG_STORE.configured():
            self.store.status(schedule["id"], "blocked", now)
            self.abandon(row, "failed", "Email configuration unavailable; resume after configuring SMTP")
            return
        if row["due"] > now:
            return
        if row["record"].get("transport") == "local":
            config = self.r.GUEST_ACCESS.local_config()
            if not config or not local_schedule_ready(self.r, config):
                return
        if record.get("channel") == "tablet":
            page = self.r.PAGE_STORE.load(row["page"])
            if schedule_mode(self.r) != "local" or not page.get("wall_tablet"):
                self.abandon(row, "cancelled", "Wall Tablet mode unavailable")
                return
        if delivery:
            if record.get("channel") == "tablet":
                self.store.put(row, "accepted")
                return
            if now >= self.email_after:
                self.deliver(row, now)
            return
        if row["state"] == "creating":
            # A previous call/process failed before persisting a definitive result.
            # No local grant was committed; resource ownership is already journaled.
            self.retire(row)
            self.store.put(row, "pending", now + 5)
            return
        if row["state"] == "created":
            self.commit(row, now)
            return
        if row["state"] == "committing":
            page = self.r.PAGE_STORE.load(row["page"])
            grant = next((g for g in page["access_grants"] if g["id"] == record["grant_id"]), None)
            if grant:
                self.r.ACTIVITY_STORE.register_guest(row["page"], grant)
                self.r.ACTIVITY_STORE.link_scheduled_guest(row["page"], grant["id"], self.store.get(row["schedule"])["guest_id"], row)
                self.store.put(row, "ready")
            else:
                self.abandon(row, "cancelled", "Interrupted commit or owner revocation; access was not restored")
            return
        if now < self.creation_after:
            return
        # Cancellation keeps its grant ID until retirement succeeds. A LayerV
        # cleanup left by a mode switch must not block unrelated local grants.
        transport = schedule_mode(self.r)
        for old in self.store.work():
            if (old["state"] == "cancelling" and old["record"].get("grant_id")
                    and old["record"].get("transport", "layerv") == transport
                    and self.store.get(old["schedule"])["guest_id"] == schedule["guest_id"]):
                return
        if transport == "local":
            config = self.r.GUEST_ACCESS.local_config()
            if not local_schedule_ready(self.r, config):
                return
        if row["end"] - now > QURL_MAX_LIFETIME_DAYS * 86400 or row["end"] - row["start"] > QURL_MAX_LIFETIME_DAYS * 86400:
            record["reason"] = "Skipped: invitation exceeds the configured qURL lifetime from creation to expiry"
            self.store.put(row, "skipped")
            return
        record["attempts"] += 1
        record["grant_id"] = "grant_" + secrets.token_urlsafe(12)
        secret = secrets.token_urlsafe(32)
        record["transport"] = transport
        self.store.put(row, "creating")
        duration = min(86400, row["end"] - row["start"])
        lifetime = f"{math.ceil((row["end"] - now) / 60)}m"
        target_path = f'/g/{row["page"]}/{record["grant_id"]}/?bootstrap={secret}'
        if record["transport"] == "local":
            port = "" if config["host_port"] == 443 else f':{config["host_port"]}'
            qurl = {"qurl_link": f'https://{config["hostname"]}{port}{target_path}'}
        else:
            try:
                qurl = self.r.LAYERV_CLIENT.create_qurl(
                    label=record["label"], expires_in=lifetime,
                    one_time_use=record["one_time_use"], page_id=row["page"],
                    grant_id=record["grant_id"], target_path=target_path,
                    target_path_supported=True, session_duration=f"{int(duration)}s",
                    not_before=stamp(row["start"]) if row["start"] > self.clock() else None, expires_at=stamp(row["end"]),
                )
            except LayerVError as error:
                delay = error.retry_after or min(300, 5 * 2 ** min(record["attempts"], 6))
                self.creation_after = self.clock() + max(5, delay) + secrets.randbelow(5)
                record["reason"] = str(error) if error.status in {400, 401, 403, 404, 422} else "LayerV creation failed; reconciling before retry"
                self.store.put(row, "creating", self.creation_after)
                if error.status in {400, 401, 403, 404, 422}:
                    self.store.status(schedule["id"], "blocked", self.clock())
                return
        grant = invitation_grant(qurl, grant_id=record["grant_id"], secret=secret,
                                 created_at=datetime.fromtimestamp(now, UTC),
                                 expires_at=datetime.fromtimestamp(row["end"], UTC),
                                 label=record["label"], lifetime=lifetime,
                                 one_time_use=record["one_time_use"],
                                 verification_required=record["verification_required"],
                                 language=record.get("language", "en"),
                                 notifications=record["notifications"], not_before=stamp(row["start"]))
        grant["transport"] = record["transport"]
        if record.get("channel") == "tablet":
            grant["wall_tablet"] = True
        record["grant"] = grant
        self.store.put(row, "created")
        self.commit(row, self.clock())

    def commit(self, row, now):
        record = row["record"]
        grant = record["grant"]
        deadline = row["end"] - 60 if record.get("replacement") else min(row["start"] + GRACE, row["end"] - 60)
        if now >= deadline or datetime.fromisoformat(grant["expires_at"]).timestamp() <= now + 60:
            self.abandon(row, "failed", "Creation finished too late for delivery")
            return
        page = self.r.PAGE_STORE.load(row["page"])
        self.store.put(row, "committing")
        if record["verification_required"]:
            self.r.VERIFICATION_RECIPIENTS.set(row["page"], grant["id"], record["email"])
        if not any(g["id"] == grant["id"] for g in page["access_grants"]):
            page["access_grants"].insert(0, grant)
            self.r.PAGE_STORE.replace(row["page"], page)
        self.r.ACTIVITY_STORE.register_guest(row["page"], grant)
        self.r.ACTIVITY_STORE.link_scheduled_guest(row["page"], grant["id"], self.store.get(row["schedule"])["guest_id"], row)
        self.store.put(row, "ready")

    def deliver(self, row, now):
        record = row["record"]
        page = self.r.PAGE_STORE.load(row["page"])
        grant = next((g for g in page["access_grants"] if g["id"] == record["grant_id"]), None)
        if grant is None or datetime.fromisoformat(grant["expires_at"]).timestamp() <= now + 60:
            self.abandon(row, "cancelled", "Invitation revoked or expired before delivery")
            return
        record["email_attempts"] += 1
        self.store.put(row, "sending")
        zone = ZoneInfo(record["timezone"])
        date_format = "%b %d, %Y at %I:%M %p %Z (%z)" if record.get("language", "en") == "en" else "%Y-%m-%d %H:%M %Z (%z)"
        start, end = (datetime.fromtimestamp(row[key], zone).strftime(date_format) for key in ("start", "end"))
        text, html = guest_invitation_email_content(
            record["grant"]["qurl_link"], verification_required=record["verification_required"],
            access_window=(start, end, record["timezone"]),
            language=record.get("language", "en"),
        )
        try:
            message_id = (f'<{row["id"]}.r{record["replacement_count"]}@access-pages.invalid>'
                          if record.get("replacement_count") else f'<{row["id"]}@access-pages.invalid>')
            send_email(self.r.SMTP_CONFIG_STORE.load(), record["email"], translate("Your scheduled Access Pages invitation", record.get("language", "en")), text, html_body=html,
                       message_id=message_id)
        except EmailConfigError as error:
            if getattr(error, "permanent", False):
                self.abandon(row, "failed", "Email server rejected the invitation")
            else:
                delay = min(300, 10 * 2 ** min(record["email_attempts"], 5)) + secrets.randbelow(5)
                self.email_after = self.clock() + delay
                record["reason"] = "Email delivery uncertain or unavailable; retrying the same link"
                self.store.put(row, "ready", self.email_after)
            return
        record.update(accepted_at=self.clock(), reason="Accepted by email server; inbox delivery is not confirmed")
        self.store.put(row, "accepted")
        # Retain only the authority hash and cleanup IDs after SMTP acceptance.
        self.r.PAGE_STORE.remove_saved_guest_link(row["page"], grant["id"])
        record.pop("grant", None)
        self.store.put(row, "accepted")
        self.r.audit("scheduled_invitation_accepted", occurrence_id=row["id"])

    def start(self):
        if not (isinstance(self.r.LAYERV_CLIENT, BrokerLayerVClient)
                or (getattr(self.r, "MANAGED_GUEST_MODE", False)
                    and getattr(self.r, "GUEST_MODE", None) == "local")):
            return
        self.store.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_file = open(self.store.path.with_suffix(".lock"), "a", encoding="utf-8")
        os.fchmod(self.lock_file.fileno(), 0o600)
        fcntl.flock(self.lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.store.link_activity(self.r.ACTIVITY_STORE)
        for delivery in (False, True):
            Thread(target=self.loop, args=(delivery,), daemon=True, name="schedule-email" if delivery else "schedule-create").start()

    def loop(self, delivery):
        while not self.stop.is_set():
            try:
                self.tick(delivery)
                if not delivery and schedule_mode(self.r) == "local":
                    from wall_tablet import publish_projection
                    publish_projection(self.r, self.clock())
            except (OSError, sqlite3.Error, ValueError, PageConfigError):
                self.r.audit("schedule_storage_unavailable")
            self.stop.wait(5)
