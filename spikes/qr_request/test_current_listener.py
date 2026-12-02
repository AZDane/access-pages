"""Prove the current production listener has no QR route while disabled."""

from email.message import Message
import importlib.util
import json
import os
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[2]


class CurrentListenerTests(unittest.TestCase):
    def test_qr_shaped_requests_never_reach_existing_guest_proxy(self):
        config = {"hostname": "test.duckdns.org", "private_ip": "192.168.1.5",
                  "host_port": 8443, "source_networks": ["192.168.1.0/24"],
                  "acme_email": "owner@example.com", "accept_lets_encrypt_terms": True}
        spec = importlib.util.spec_from_file_location(
            "spike_local_listener", ROOT / "homeassistant-app/local_listener.py")
        listener = importlib.util.module_from_spec(spec)
        with patch.dict(os.environ, {"LOCAL_GUEST_CONFIG_JSON": json.dumps(config)}):
            spec.loader.exec_module(listener)
        for method in ("GET", "POST"):
            handler = object.__new__(listener.LocalGuestHandler)
            handler.server = Mock(expiry=time.time() + 300)
            handler.client_address = ("192.168.1.2", 5000)
            handler.path = "/r/" + "Q" * 32
            handler.headers = Message()
            handler.headers.add_header("Host", "test.duckdns.org:8443")
            handler._deny = Mock()
            with (patch.object(listener, "local_dns_allowed", return_value=True),
                  patch.object(listener, "_routes") as guest_routes,
                  patch.object(listener, "HTTPConnection") as upstream):
                handler._proxy(method)
            handler._deny.assert_called_once_with(listener.HTTPStatus.NOT_FOUND)
            guest_routes.assert_not_called()
            upstream.assert_not_called()


if __name__ == "__main__":
    unittest.main()
