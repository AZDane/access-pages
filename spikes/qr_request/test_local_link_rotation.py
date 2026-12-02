"""Non-production proof of current Local Only bootstrap and session binding."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import os
import secrets
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("HA_BROKER_ADMIN_TOKEN", "synthetic-admin-broker-token")
os.environ.setdefault("HA_BASE_URL", "http://ha.invalid")
os.environ.setdefault("HA_TOKEN", "synthetic-ha-token")

import ha_broker
from guest_access import GuestAccessState
from invitations import invitation_grant
from pages import PageStore
from rate_limit import SlidingWindowRateLimiter
from verification import VerificationStore


class LocalLinkRotationTests(unittest.TestCase):
    def test_new_bootstrap_invalidates_old_link_and_session_without_new_grant(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pages = PageStore(root / "pages")
            access = GuestAccessState(pages.directory)
            access.set_local_config({
                "hostname": "test.duckdns.org", "private_ip": "192.168.1.5",
                "host_port": 8443, "source_networks": ["192.168.1.0/24"],
                "acme_email": "owner@example.com", "accept_lets_encrypt_terms": True,
            })
            access.set_mode("local")
            now = datetime.now(timezone.utc)
            expiry = now + timedelta(hours=2)
            grant_id = "grant_" + "a" * 16
            original_secret = secrets.token_urlsafe(32)
            old_link = f"https://test.duckdns.org:8443/g/guest/{grant_id}/?bootstrap={original_secret}"
            grant = invitation_grant(
                {"qurl_link": old_link}, grant_id=grant_id, secret=original_secret,
                created_at=now, expires_at=expiry, label="Visitor", lifetime="2h",
                one_time_use=False, verification_required=False, notifications=None,
            )
            grant["transport"] = "local"
            pages.create({"id": "guest", "title": "Guest", "resources": [],
                          "access_grants": [grant]})
            sessions = VerificationStore(root / "sessions.sqlite3")
            transport_token = ha_broker.GUEST_TRANSPORT.set("local")
            try:
                with (patch.object(ha_broker, "GUEST_GRANT_STORE", pages),
                      patch.object(ha_broker, "GUEST_SESSION_STORE", sessions),
                      patch.object(ha_broker, "GUEST_SESSION_RATE_LIMITER",
                                   SlidingWindowRateLimiter(12, 60, max_keys=1024)),
                      patch.object(ha_broker, "local_dns_allowed", return_value=True),
                      patch.object(ha_broker, "local_certificate_allowed", return_value=True)):
                    first = ha_broker._exchange_guest_bootstrap(
                        "guest", grant_id, original_secret)
                    self.assertIsNotNone(first)
                    self.assertIsNotNone(ha_broker._guest_session_status(
                        "guest", grant_id, first["session"]))

                    replacement_secret = secrets.token_urlsafe(32)
                    new_link = f"https://test.duckdns.org:8443/g/guest/{grant_id}/?bootstrap={replacement_secret}"
                    page = pages.load("guest")
                    page["access_grants"][0]["token_hash"] = sha256(
                        replacement_secret.encode()).hexdigest()
                    page["access_grants"][0]["qurl_link"] = new_link
                    pages.replace("guest", page)

                    self.assertIsNone(ha_broker._exchange_guest_bootstrap(
                        "guest", grant_id, original_secret))
                    self.assertIsNone(ha_broker._guest_session_status(
                        "guest", grant_id, first["session"]))
                    with (patch.object(ha_broker, "_emit_guest_event") as event,
                          patch.object(ha_broker.HA_CLIENT, "get_states") as states):
                        self.assertIsNone(ha_broker._guest_page_view(
                            "guest", grant_id, first["session"]))
                        event.assert_not_called()
                        states.assert_not_called()
                    second = ha_broker._exchange_guest_bootstrap(
                        "guest", grant_id, replacement_secret)
                    self.assertIsNotNone(second)
                    self.assertIsNotNone(ha_broker._guest_session_status(
                        "guest", grant_id, second["session"]))
                    current = pages.load("guest")["access_grants"]
                    self.assertEqual(len(current), 1)
                    self.assertEqual(current[0]["id"], grant_id)
                    self.assertEqual(current[0]["expires_at"], grant["expires_at"])
            finally:
                ha_broker.GUEST_TRANSPORT.reset(transport_token)


if __name__ == "__main__":
    unittest.main()
