"""Durable QR request association. PageStore remains the only grant authority."""

from __future__ import annotations

from contextlib import contextmanager
import os
import re
import secrets
import sqlite3
import stat
import unicodedata
from pathlib import Path

from email_delivery import validate_email


PAGE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
QR_ID = re.compile(r"[A-Za-z0-9_-]{32,64}\Z")
REQUEST_ID = re.compile(r"req_[A-Za-z0-9_-]{16}\Z")
VISITOR_EMAIL = re.compile(
    r"([A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64})@([A-Za-z0-9.-]{1,253})\Z"
)
PENDING_SECONDS = 24 * 60 * 60
CLOSED_RETENTION_SECONDS = 7 * 24 * 60 * 60
MAX_QR_CODES = 256
MAX_PENDING_PER_QR = 10
MAX_PENDING_GLOBAL = 200
MAX_ROWS = 5000
MAX_NOTICES_PER_QR_DAY = 12
MAX_NOTICES_GLOBAL_DAY = 100


class QRRequestError(ValueError):
    pass


def validate_recipient_email(email: object) -> str:
    if not isinstance(email, str):
        raise QRRequestError("Invalid request")
    try:
        address = validate_email(email, "Visitor email")
    except ValueError as error:
        raise QRRequestError("Invalid request") from error
    match = VISITOR_EMAIL.fullmatch(address)
    if not match or len(address) > 254:
        raise QRRequestError("Invalid request")
    local, domain = match.groups()
    if (local.startswith(".") or local.endswith(".") or ".." in local
            or any(not 1 <= len(label) <= 63 or label.startswith("-")
                   or label.endswith("-") for label in domain.split("."))
            or "." not in domain or ".." in domain):
        raise QRRequestError("Invalid request")
    return address


def validate_visitor(name: object, email: object) -> tuple[str, str]:
    if not isinstance(name, str):
        raise QRRequestError("Invalid request")
    name = unicodedata.normalize("NFC", name.strip())
    if (not 1 <= len(name) <= 80 or any(unicodedata.category(char).startswith("C")
                                      for char in name)):
        raise QRRequestError("Invalid request")
    address = validate_recipient_email(email)
    return name, address


class QRRequestStore:
    """Bounded request inbox and idempotent request-to-grant reservation.

    Callers must hold the page action lock and check current Local Only mode
    when enabling, disabling, regenerating, submitting, or reserving. This
    store records intent and association; its rows can never authorize access.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            metadata = self.path.lstat()
            if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) != 0o600:
                raise QRRequestError("Unsafe QR request store")
        else:
            os.close(descriptor)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS codes (
                    page_id TEXT PRIMARY KEY,
                    identifier TEXT NOT NULL UNIQUE,
                    enabled_at REAL NOT NULL,
                    admin_url TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS requests (
                    id TEXT PRIMARY KEY,
                    page_id TEXT NOT NULL,
                    identifier TEXT NOT NULL,
                    visitor_name TEXT NOT NULL,
                    visitor_email TEXT NOT NULL,
                    recipient_email TEXT NOT NULL DEFAULT '',
                    normalized_email TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    status TEXT NOT NULL CHECK (
                        status IN ('pending','reserved','approved','denied',
                                   'expired','invalidated','ended')
                    ),
                    grant_id TEXT UNIQUE,
                    duration_seconds INTEGER,
                    delivery TEXT NOT NULL DEFAULT 'none' CHECK (
                        delivery IN ('none','sending','uncertain','failed','accepted')
                    ),
                    delivery_attempt INTEGER NOT NULL DEFAULT 0,
                    notification TEXT NOT NULL DEFAULT 'none' CHECK (
                        notification IN ('none','sending','uncertain','failed','accepted','budgeted')
                    ),
                    closed_at REAL
                );
                CREATE INDEX IF NOT EXISTS request_page_status
                    ON requests(page_id, status, expires_at);
                CREATE INDEX IF NOT EXISTS request_identifier_email
                    ON requests(identifier, normalized_email, status);
                CREATE TABLE IF NOT EXISTS notices (
                    request_id TEXT PRIMARY KEY,
                    identifier TEXT NOT NULL,
                    attempted_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS notice_identifier_time
                    ON notices(identifier, attempted_at);
            """)
            if "admin_url" not in {row[1] for row in db.execute("PRAGMA table_info(codes)")}:
                db.execute("ALTER TABLE codes ADD COLUMN admin_url TEXT NOT NULL DEFAULT ''")
            if "recipient_email" not in {row[1] for row in db.execute("PRAGMA table_info(requests)")}:
                db.execute("ALTER TABLE requests ADD COLUMN recipient_email TEXT NOT NULL DEFAULT ''")
                db.execute("""UPDATE requests SET recipient_email=visitor_email
                    WHERE status IN ('reserved','approved')""")

    @contextmanager
    def transaction(self):
        db = self._connect(isolation_level=None)
        db.row_factory = sqlite3.Row
        began = False
        try:
            db.execute("BEGIN IMMEDIATE")
            began = True
            yield db
            db.execute("COMMIT")
        except BaseException:
            if began and db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def _connect(self, *, isolation_level: str | None = "DEFERRED"):
        # mode=rw fails closed if the owner-only database disappears. SQLite's
        # default connect behavior would silently create a new, empty store.
        return sqlite3.connect(
            self.path.absolute().as_uri() + "?mode=rw",
            uri=True, timeout=10, isolation_level=isolation_level,
        )

    @staticmethod
    def _page(page_id: str) -> None:
        if not isinstance(page_id, str) or not PAGE_ID.fullmatch(page_id):
            raise QRRequestError("Invalid page")

    @staticmethod
    def _identifier(identifier: str) -> None:
        if not isinstance(identifier, str) or not QR_ID.fullmatch(identifier):
            raise QRRequestError("Invalid identifier")

    @staticmethod
    def _request(request_id: str) -> None:
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise QRRequestError("Invalid request")

    @staticmethod
    def _expire_pending(db, now: float) -> None:
        db.execute("""UPDATE requests SET status='expired', visitor_name='',
            visitor_email='', recipient_email='', normalized_email='', closed_at=?
            WHERE status='pending' AND expires_at<=?""", (now, now))

    @staticmethod
    def _purge_closed(db, now: float) -> None:
        db.execute("""DELETE FROM requests WHERE status IN
            ('denied','expired','invalidated','ended') AND closed_at<=?""",
            (now - CLOSED_RETENTION_SECONDS,))

    def enable(self, page_id: str, *, now: float, admin_url: str = "") -> str:
        """Keep an existing identifier stable; explicit regeneration rotates it."""
        self._page(page_id)
        if (not isinstance(admin_url, str) or len(admin_url) > 512
                or any(unicodedata.category(char).startswith("C") for char in admin_url)):
            raise QRRequestError("Invalid administrator URL")
        with self.transaction() as db:
            row = db.execute("SELECT identifier FROM codes WHERE page_id=?",
                             (page_id,)).fetchone()
            if row:
                if admin_url:
                    db.execute("UPDATE codes SET admin_url=? WHERE page_id=?", (admin_url, page_id))
                return row["identifier"]
            if db.execute("SELECT count(*) FROM codes").fetchone()[0] >= MAX_QR_CODES:
                raise QRRequestError("QR code limit reached")
            identifier = secrets.token_urlsafe(32)
            db.execute("INSERT INTO codes VALUES (?,?,?,?)", (page_id, identifier, now, admin_url))
            return identifier

    def active_identifier(self, page_id: str) -> str | None:
        self._page(page_id)
        with self._connect() as db:
            row = db.execute("SELECT identifier FROM codes WHERE page_id=?",
                             (page_id,)).fetchone()
            return row[0] if row else None

    def enabled_identifiers(self) -> tuple[str, ...]:
        """Only opaque identifiers for the listener's fail-closed projection."""
        with self._connect() as db:
            return tuple(row[0] for row in db.execute(
                "SELECT identifier FROM codes ORDER BY identifier"))

    def enabled_codes(self) -> list[tuple[str, str]]:
        with self._connect() as db:
            return [(row[0], row[1]) for row in db.execute(
                "SELECT page_id, identifier FROM codes ORDER BY page_id")]

    def lookup(self, identifier: str) -> str | None:
        self._identifier(identifier)
        with self._connect() as db:
            row = db.execute("SELECT page_id FROM codes WHERE identifier=?",
                             (identifier,)).fetchone()
            return row[0] if row else None

    def admin_url(self, identifier: str) -> str | None:
        self._identifier(identifier)
        with self._connect() as db:
            row = db.execute("SELECT admin_url FROM codes WHERE identifier=?",
                             (identifier,)).fetchone()
            return row[0] if row else None

    def disable(self, page_id: str, *, now: float) -> None:
        self._page(page_id)
        with self.transaction() as db:
            self._invalidate_pending(db, now, page_id)
            db.execute("DELETE FROM codes WHERE page_id=?", (page_id,))

    def regenerate(self, page_id: str, *, now: float) -> str:
        self._page(page_id)
        with self.transaction() as db:
            self._invalidate_pending(db, now, page_id)
            identifier = secrets.token_urlsafe(32)
            updated = db.execute("UPDATE codes SET identifier=?, enabled_at=? WHERE page_id=?",
                                 (identifier, now, page_id))
            if updated.rowcount != 1:
                raise QRRequestError("QR requests are disabled")
            return identifier

    @staticmethod
    def _invalidate_pending(db, now: float, page_id: str | None = None) -> None:
        if page_id is None:
            db.execute("""UPDATE requests SET status='invalidated', visitor_name='',
                visitor_email='', recipient_email='', normalized_email='', closed_at=?
                WHERE status IN ('pending','reserved')""", (now,))
        else:
            db.execute("""UPDATE requests SET status='invalidated', visitor_name='',
                visitor_email='', recipient_email='', normalized_email='', closed_at=?
                WHERE status IN ('pending','reserved') AND page_id=?""",
                (now, page_id))

    def disable_all(self, *, now: float) -> None:
        """Clear identifiers and pending work without revoking approved guests."""
        with self.transaction() as db:
            self._invalidate_pending(db, now)
            db.execute("DELETE FROM codes")

    def invalidate_all_after_rollback(self, *, now: float) -> None:
        self.disable_all(now=now)

    def submit(self, identifier: str, name: object, email: object, *, now: float) -> tuple[str, bool]:
        """Return (request ID, newly created). Caller sends at most one notice."""
        self._identifier(identifier)
        with self.transaction() as db:
            page = db.execute("SELECT page_id FROM codes WHERE identifier=?",
                              (identifier,)).fetchone()
            if page is None:
                raise QRRequestError("QR request unavailable")
            visitor_name, visitor_email = validate_visitor(name, email)
            normalized = visitor_email.casefold()
            self._expire_pending(db, now)
            self._purge_closed(db, now)
            duplicate = db.execute("""SELECT id FROM requests WHERE identifier=?
                AND normalized_email=? AND status='pending' AND expires_at>?""",
                (identifier, normalized, now)).fetchone()
            if duplicate:
                return duplicate["id"], False
            counts = db.execute("""SELECT count(*) AS total,
                sum(CASE WHEN identifier=? THEN 1 ELSE 0 END) AS per_qr
                FROM requests WHERE status='pending' AND expires_at>?""",
                (identifier, now)).fetchone()
            if counts["total"] >= MAX_PENDING_GLOBAL or (counts["per_qr"] or 0) >= MAX_PENDING_PER_QR:
                raise QRRequestError("Pending request limit reached")
            if db.execute("SELECT count(*) FROM requests").fetchone()[0] >= MAX_ROWS:
                raise QRRequestError("Request storage limit reached")
            request_id = "req_" + secrets.token_urlsafe(12)
            db.execute("""INSERT INTO requests
                (id,page_id,identifier,visitor_name,visitor_email,normalized_email,
                 created_at,expires_at,status)
                VALUES (?,?,?,?,?,?,?,?, 'pending')""",
                (request_id, page["page_id"], identifier, visitor_name,
                 visitor_email, normalized, now, now + PENDING_SECONDS))
            return request_id, True

    def pending(self, page_id: str, *, now: float) -> list[dict]:
        self._page(page_id)
        with self.transaction() as db:
            self._expire_pending(db, now)
            return [dict(row) for row in db.execute("""SELECT id, visitor_name,
                visitor_email, created_at, expires_at, notification FROM requests
                WHERE page_id=? AND status='pending' ORDER BY created_at, id""",
                (page_id,))]

    def housekeeping(self, *, now: float) -> None:
        """Expire visitor claims even if neither owner nor visitor returns."""
        with self.transaction() as db:
            self._expire_pending(db, now)
            self._purge_closed(db, now)
            db.execute("DELETE FROM notices WHERE attempted_at<=?", (now - 86400,))

    def delivery_issues(self, page_id: str) -> list[dict]:
        self._page(page_id)
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("""SELECT id, grant_id,
                visitor_name, visitor_email, recipient_email, delivery FROM requests
                WHERE page_id=? AND status='approved'
                AND delivery IN ('none','failed','uncertain')
                ORDER BY created_at, id""", (page_id,))]

    def unsettled_associations(self) -> list[dict]:
        """Return only records whose grant state needs PageStore reconciliation.

        Startup recovery can inspect these rows, but must never create grants
        or send mail. The owning page and current mode remain authoritative.
        """
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("""SELECT id, page_id,
                identifier, grant_id, status, expires_at FROM requests
                WHERE status IN ('reserved','approved') ORDER BY created_at, id""")]

    def claim_notification(self, request_id: str, *, now: float) -> bool:
        """Bound administrator email attempts before contacting SMTP."""
        self._request(request_id)
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if row is None or row["status"] != "pending" or row["notification"] != "none":
                return False
            db.execute("DELETE FROM notices WHERE attempted_at<=?", (now - 86400,))
            global_count = db.execute("SELECT count(*) FROM notices").fetchone()[0]
            per_qr = db.execute("SELECT count(*) FROM notices WHERE identifier=?",
                                (row["identifier"],)).fetchone()[0]
            if global_count >= MAX_NOTICES_GLOBAL_DAY or per_qr >= MAX_NOTICES_PER_QR_DAY:
                db.execute("UPDATE requests SET notification='budgeted' WHERE id=?",
                           (request_id,))
                return False
            db.execute("INSERT INTO notices VALUES (?,?,?)",
                       (request_id, row["identifier"], now))
            db.execute("UPDATE requests SET notification='sending' WHERE id=?",
                       (request_id,))
            return True

    def notification_result(self, request_id: str, *, accepted: bool) -> None:
        self._request(request_id)
        with self.transaction() as db:
            result = db.execute("""UPDATE requests SET notification=?
                WHERE id=? AND notification='sending'""",
                ("accepted" if accepted else "failed", request_id))
            if result.rowcount != 1:
                raise QRRequestError("No active notification attempt")

    def recover_interrupted_notifications(self) -> None:
        """Keep the pending request visible without repeating the email."""
        with self.transaction() as db:
            db.execute("UPDATE requests SET notification='uncertain' WHERE notification='sending'")

    def deny(self, request_id: str, *, page_id: str, now: float) -> bool:
        self._page(page_id)
        self._request(request_id)
        with self.transaction() as db:
            self._expire_pending(db, now)
            result = db.execute("""UPDATE requests SET status='denied',
                visitor_name='', visitor_email='', recipient_email='', normalized_email='', closed_at=?
                WHERE id=? AND page_id=? AND status='pending'""",
                (now, request_id, page_id))
            return result.rowcount == 1

    def reserve(self, request_id: str, *, page_id: str, identifier: str,
                duration_seconds: int, recipient_email: str, now: float) -> tuple[str, bool]:
        """Reserve one stable grant ID before the caller writes PageStore."""
        self._page(page_id)
        self._identifier(identifier)
        self._request(request_id)
        if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, int) or not 60 <= duration_seconds <= 30 * 86400:
            raise QRRequestError("Invalid duration")
        recipient_email = validate_recipient_email(recipient_email)
        with self.transaction() as db:
            current = db.execute("SELECT identifier FROM codes WHERE page_id=?",
                                 (page_id,)).fetchone()
            row = db.execute("SELECT * FROM requests WHERE id=? AND page_id=?",
                             (request_id, page_id)).fetchone()
            if not current or current["identifier"] != identifier or not row or row["identifier"] != identifier or row["expires_at"] <= now:
                raise QRRequestError("Request is no longer approvable")
            if row["status"] == "reserved":
                if (row["duration_seconds"] != duration_seconds
                        or row["recipient_email"] != recipient_email):
                    raise QRRequestError("Approval details are already reserved")
                return row["grant_id"], False
            if row["status"] != "pending":
                raise QRRequestError("Request is no longer approvable")
            grant_id = "grant_" + secrets.token_urlsafe(12)
            db.execute("""UPDATE requests SET status='reserved', grant_id=?,
                duration_seconds=?, recipient_email=? WHERE id=?""",
                (grant_id, duration_seconds, recipient_email, request_id))
            return grant_id, True

    def reconcile(self, request_id: str, *, grant_exists: bool, grant_active: bool,
                  current_identifier: str | None, local_mode: bool, now: float) -> str:
        """Recognize a PageStore write; never create or restore a grant."""
        self._request(request_id)
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if row is None:
                raise QRRequestError("Unknown request")
            status = row["status"]
            if status == "reserved" and grant_exists:
                status = "approved" if grant_active else "ended"
            elif status == "approved" and not grant_active:
                status = "ended"
            elif status in {"pending", "reserved"} and (
                not local_mode or current_identifier != row["identifier"]
                or row["expires_at"] <= now
            ):
                status = "invalidated" if row["expires_at"] > now else "expired"
            if status in {"invalidated", "expired", "ended"}:
                db.execute("""UPDATE requests SET status=?, visitor_name='',
                    visitor_email='', recipient_email='', normalized_email='', closed_at=? WHERE id=?""",
                    (status, now, request_id))
            elif status != row["status"]:
                db.execute("UPDATE requests SET status=? WHERE id=?", (status, request_id))
            return status

    def row(self, request_id: str) -> dict | None:
        self._request(request_id)
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            return dict(row) if row else None

    def start_delivery(self, request_id: str, *, grant_active: bool,
                       link_available: bool) -> tuple[str, str]:
        """An administrator retry always reuses the already approved grant."""
        self._request(request_id)
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if (row is None or row["status"] != "approved" or not grant_active
                    or not link_available or row["delivery"] not in
                    {"none", "failed", "uncertain"}):
                raise QRRequestError("Invitation cannot be sent")
            attempt = row["delivery_attempt"] + (row["delivery"] != "uncertain")
            db.execute("""UPDATE requests SET delivery='sending', delivery_attempt=?
                WHERE id=?""", (attempt, request_id))
            return row["grant_id"], f"<{request_id}.{attempt}@access-pages.invalid>"

    def delivery_result(self, request_id: str, *, accepted: bool) -> None:
        self._request(request_id)
        with self.transaction() as db:
            result = db.execute("""UPDATE requests SET delivery=?
                WHERE id=? AND status='approved' AND delivery='sending'""",
                ("accepted" if accepted else "failed", request_id))
            if result.rowcount != 1:
                raise QRRequestError("No active invitation attempt")

    def recover_interrupted_delivery(self) -> None:
        """A crashed SMTP attempt may have been accepted; never auto-resend."""
        with self.transaction() as db:
            db.execute("UPDATE requests SET delivery='uncertain' WHERE delivery='sending'")
