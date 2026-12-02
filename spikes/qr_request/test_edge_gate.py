"""Negative admission tests for the proposed QR edge; no production endpoint."""

import unittest

from edge_gate import LocalQREdgeGate, QRRoute


IDENTIFIER = "Q" * 32
NEW_IDENTIFIER = "R" * 32
NOW = 1000.0


class EdgeGateSpikeTests(unittest.TestCase):
    def setUp(self):
        self.side_effects = {name: 0 for name in (
            "pending", "notifications", "grants", "metadata", "ha_actions"
        )}

    def attempt(self, gate, *, identifier=IDENTIFIER, method="POST",
                origin="https://guest.example", current_mode="local"):
        admitted_identifier = gate.admit(method, f"/r/{identifier}", now=NOW,
                                          origin=origin, current_mode=current_mode)
        if admitted_identifier is not None:
            # A future backend is the sole owner of these operations. A denied
            # edge request must never invoke that backend at all.
            for name in self.side_effects:
                self.side_effects[name] += 1
        return admitted_identifier

    def assert_denied_without_side_effects(self, gate, **kwargs):
        self.assertIsNone(self.attempt(gate, **kwargs))
        self.assertEqual(self.side_effects, dict.fromkeys(self.side_effects, 0))

    def test_layer_v_listener_and_page_reject(self):
        route = QRRoute("guest", "generation-1", NOW + 30)
        self.assert_denied_without_side_effects(LocalQREdgeGate({IDENTIFIER: route}, listener_mode="layerv"))
        self.assert_denied_without_side_effects(LocalQREdgeGate({IDENTIFIER: route}), current_mode="layerv")
        self.assert_denied_without_side_effects(LocalQREdgeGate({IDENTIFIER: QRRoute(
            "guest", "generation-1", NOW + 30, page_mode="layerv")}))

    def test_no_qr_enabled_pages_rejects_before_route_match(self):
        gate = LocalQREdgeGate({})
        self.assertEqual(gate.routes, {})
        self.assert_denied_without_side_effects(gate)

    def test_disabled_page_rejects_without_registry_entry(self):
        gate = LocalQREdgeGate({IDENTIFIER: QRRoute(
            "guest", "generation-1", NOW + 30, enabled=False)})
        self.assertEqual(gate.routes, {})
        self.assert_denied_without_side_effects(gate)

    def test_invalid_expired_and_regenerated_identifier_reject(self):
        enabled = QRRoute("guest", "generation-2", NOW + 30)
        self.assert_denied_without_side_effects(LocalQREdgeGate({NEW_IDENTIFIER: enabled}))
        self.assert_denied_without_side_effects(LocalQREdgeGate({IDENTIFIER: QRRoute(
            "guest", "generation-1", NOW)}))
        self.assert_denied_without_side_effects(LocalQREdgeGate({NEW_IDENTIFIER: enabled}))

    def test_page_deleted_or_switched_to_layer_v_reject(self):
        self.assert_denied_without_side_effects(LocalQREdgeGate({}))
        self.assert_denied_without_side_effects(LocalQREdgeGate({IDENTIFIER: QRRoute(
            "guest", "generation-1", NOW + 30, page_mode="layerv")}))

    def test_rollback_rotates_registry_before_listener_admission(self):
        old = LocalQREdgeGate({IDENTIFIER: QRRoute("guest", "before-backup", NOW + 30)})
        self.assertEqual(old.admit("GET", f"/r/{IDENTIFIER}", now=NOW), IDENTIFIER)
        restored = LocalQREdgeGate({})
        self.assert_denied_without_side_effects(restored)

    def test_post_requires_exact_origin(self):
        gate = LocalQREdgeGate({IDENTIFIER: QRRoute("guest", "generation-1", NOW + 30)})
        for origin in (None, "https://other.example", "https://guest.example.evil"):
            self.assert_denied_without_side_effects(gate, origin=origin)
        self.assertEqual(self.attempt(gate), IDENTIFIER)


if __name__ == "__main__":
    unittest.main()
