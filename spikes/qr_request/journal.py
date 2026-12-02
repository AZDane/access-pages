"""Non-production request-to-grant journal prototype; never imported by the app."""

from contextlib import contextmanager
from pathlib import Path
import secrets
import sqlite3


class RequestJournal:
    def __init__(self, path: Path):
        self.path = Path(path)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS requests (
                id TEXT PRIMARY KEY, page_id TEXT NOT NULL, generation TEXT NOT NULL,
                expires_at REAL NOT NULL, status TEXT NOT NULL,
                grant_id TEXT UNIQUE, duration_seconds INTEGER,
                delivery TEXT NOT NULL DEFAULT 'none',
                delivery_attempt INTEGER NOT NULL DEFAULT 0,
                replacement_old_hash TEXT)""")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def submit_for_test(self, request_id, page_id, generation, now):
        """Seed pending state; the spike deliberately has no public form."""
        with self.transaction() as db:
            count = db.execute("""SELECT count(*) FROM requests WHERE page_id=?
                AND generation=? AND status='pending' AND expires_at>?""",
                (page_id, generation, now)).fetchone()[0]
            if count >= 10:
                raise ValueError("Pending limit reached")
            db.execute("""INSERT INTO requests (id, page_id, generation, expires_at, status)
                VALUES (?, ?, ?, ?, 'pending')""", (request_id, page_id, generation, now + 86400))

    def reserve(self, request_id, page_id, generation, now, duration_seconds):
        if not 60 <= duration_seconds <= 30 * 86400:
            raise ValueError("Invalid duration")
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if (row is None or row["page_id"] != page_id or row["generation"] != generation
                    or row["expires_at"] <= now or row["status"] not in {"pending", "reserved"}):
                raise ValueError("Request is not approvable")
            if row["status"] == "reserved":
                return row["grant_id"], False
            grant_id = "grant_" + secrets.token_urlsafe(12)
            db.execute("""UPDATE requests SET status='reserved', grant_id=?,
                duration_seconds=? WHERE id=?""", (grant_id, duration_seconds, request_id))
            return grant_id, True

    def reconcile(self, request_id, *, grant_exists, grant_active, now,
                  generation_current=True, local_mode=True):
        """Recognize a committed grant or stop a stale request; never create one."""
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if row is None:
                raise ValueError("Unknown request")
            status = row["status"]
            if status == "reserved" and grant_exists:
                status = "approved" if grant_active else "ended"
            elif status == "approved" and not grant_active:
                status = "ended"
            elif status in {"pending", "reserved"} and (
                    not generation_current or not local_mode):
                status = "invalidated"
            elif status in {"pending", "reserved"} and row["expires_at"] <= now:
                status = "expired"
            db.execute("UPDATE requests SET status=? WHERE id=?", (status, request_id))
            return status

    def invalidate_after_backup_rollback(self):
        """Model the pre-start rollback fence after restored grants are revoked."""
        with self.transaction() as db:
            db.execute("""UPDATE requests SET status='invalidated'
                WHERE status IN ('pending', 'reserved')""")

    def start_delivery(self, request_id, *, grant_active, link_available):
        """Admin-triggered email attempt uses the current link for one live grant."""
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if (row is None or row["status"] != "approved" or not grant_active
                    or not link_available or row["delivery"] not in {"none", "uncertain"}):
                raise ValueError("Invitation cannot be sent")
            attempt = row["delivery_attempt"] + (row["delivery"] != "uncertain")
            db.execute("UPDATE requests SET delivery='sending', delivery_attempt=? WHERE id=?",
                (attempt, request_id))
            return row["grant_id"], f'<{request_id}.{attempt}@access-pages.invalid>'

    def reserve_link_replacement(self, request_id, *, grant_active, renewable,
                                 current_hash):
        """Reserve an explicit replacement; the caller rotates PageStore under its page lock."""
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if (row is None or row["status"] != "approved" or not grant_active
                    or not renewable):
                raise ValueError("Grant cannot be replaced")
            if row["delivery"] == "replacement_reserved":
                return row["grant_id"], False
            if row["delivery"] == "sending":
                raise ValueError("Wait for the current email attempt")
            db.execute("""UPDATE requests SET delivery='replacement_reserved',
                replacement_old_hash=? WHERE id=?""", (current_hash, request_id))
            return row["grant_id"], True

    def reconcile_link_replacement(self, request_id, *, grant_active,
                                   current_hash, link_available):
        """Reconcile a crash against the authoritative PageStore credential."""
        with self.transaction() as db:
            row = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            if row is None or row["delivery"] != "replacement_reserved":
                raise ValueError("No replacement reserved")
            if not grant_active:
                raise ValueError("Grant ended")
            if current_hash == row["replacement_old_hash"] or not link_available:
                return False
            db.execute("""UPDATE requests SET delivery='none',
                replacement_old_hash=NULL WHERE id=?""", (request_id,))
            return True

    def recover_delivery_after_restart(self, request_id):
        with self.transaction() as db:
            db.execute("""UPDATE requests SET delivery='uncertain'
                WHERE id=? AND delivery='sending'""", (request_id,))

    def accepted_by_smtp(self, request_id):
        with self.transaction() as db:
            result = db.execute("""UPDATE requests SET delivery='accepted'
                WHERE id=? AND status='approved' AND delivery='sending'""", (request_id,))
            if result.rowcount != 1:
                raise ValueError("No active email attempt")

    def row(self, request_id):
        with sqlite3.connect(self.path) as db:
            db.row_factory = sqlite3.Row
            result = db.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
            return dict(result) if result else None
