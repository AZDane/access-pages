"""Compatibility contracts; fixtures are simulated HA API responses, not live HA."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from ha import (
    ACTION_FEATURES, CURATED_ACTIONS, BrokerHomeAssistantClient,
    HomeAssistantClient, HomeAssistantError, action_supported,
    entity_display_name, public_resource_state, validate_action_state,
)


def cover(flags=112, state="open"):
    return {"entity_id": "cover.blind", "state": state,
            "attributes": {"supported_features": flags, "current_tilt_position": 40,
                           "friendly_name": "Old blind label"}}


class CompatibilityTests(unittest.TestCase):
    def test_remote_discovery_uses_send_command_and_saved_keys(self):
        client = HomeAssistantClient("http://ha.invalid", "test")
        state = {"entity_id": "remote.tv", "state": "on", "attributes": {}}
        services = [{"domain": "remote", "services": {
            "send_command": {"target": {}, "fields": {"command": {}}},
        }}]
        with (
            patch.object(client, "get_states", return_value=[state]),
            patch.object(client, "get_services", return_value=services),
            patch.object(client, "get_entity_areas", return_value={}),
            patch.object(client, "get_entity_names", return_value={}),
        ):
            entity = client.discover_entities(force=True)["entities"][0]
        self.assertEqual(entity["domain"], "remote")
        self.assertIn("command_select", {item["service"] for item in entity["actions"]})
        self.assertNotIn("send_command", {item["service"] for item in entity["actions"]})
        self.assertTrue(all(item["fields"] == {} for item in entity["actions"]))

        resource = {"id": "tv", "entity_id": "remote.tv", "domain": "remote",
                    "name": "TV", "actions": [
                        {"id": "command_up", "service": "command_up", "name": "Up"}]}
        self.assertEqual([item["id"] for item in public_resource_state(resource, state)["actions"]],
                         ["command_up"])
        self.assertFalse(action_supported("remote", "send_command", state))
        state["state"] = "unavailable"
        self.assertEqual(public_resource_state(resource, state)["actions"], [])
        state["state"] = "on"
        services[0]["services"] = {}
        with (
            patch.object(client, "get_states", return_value=[state]),
            patch.object(client, "get_services", return_value=services),
            patch.object(client, "get_entity_areas", return_value={}),
            patch.object(client, "get_entity_names", return_value={}),
        ):
            self.assertEqual(client.discover_entities(force=True)["entities"][0]["actions"], [
                {"service": "view", "name": "Display",
                 "description": "Show this entity as read-only", "fields": {}},
            ])

    def test_media_controls_require_saved_actions_and_live_feature_bits(self):
        state = {"entity_id": "media_player.tv", "state": "off",
                 "attributes": {"supported_features": 128 | 256 | 8,
                                "media_title": "Private title", "source": "HDMI 1"}}
        resource = {"id": "tv", "entity_id": "media_player.tv", "domain": "media_player",
                    "name": "TV", "actions": []}
        self.assertEqual(public_resource_state(resource, state)["actions"], [])
        resource["actions"] = [{"id": service, "service": service, "name": service}
                               for service in ("turn_on", "turn_off", "volume_mute")]
        self.assertEqual({item["id"] for item in public_resource_state(resource, state)["actions"]},
                         {"turn_on", "turn_off", "volume_mute"})
        state["attributes"]["supported_features"] = 128
        self.assertEqual({item["id"] for item in public_resource_state(resource, state)["actions"]},
                         {"turn_on"})

    def test_names_and_fallbacks_do_not_change_saved_labels(self):
        state = cover()
        for metadata, expected in [
            ({"device_name": "Bedroom blind", "entity_name": "Tilt"}, "Bedroom blind Tilt"),
            ({"device_name": "Bedroom blind", "entity_name": ""}, "Bedroom blind"),
            ({"device_name": None, "entity_name": "Blind"}, "Blind"),
            ({}, "Old blind label"),
            ({"device_name": [], "entity_name": 42}, "Old blind label"),
        ]:
            with self.subTest(metadata=metadata):
                self.assertEqual(entity_display_name(state, metadata), expected)
        self.assertEqual(entity_display_name({"entity_id": "cover.blind"}, {}), "cover.blind")
        resource = {"id": "blind", "entity_id": "cover.blind", "domain": "cover",
                    "name": "Owner label", "actions": [
                        {"id": "open_cover", "service": "open_cover", "name": "Open"}]}
        before = deepcopy(resource)
        view = public_resource_state(resource, state)
        self.assertEqual(view["name"], "Owner label")
        self.assertEqual(view["actions"], [])
        self.assertEqual(resource, before)  # no migration and no automatic tilt grant

    def test_each_feature_gated_action_requires_its_own_flag(self):
        for domain, actions in ACTION_FEATURES.items():
            for service, flag in actions.items():
                for flags, supported in [(flag, True), (0, False), (None, False),
                                         (str(flag), False), (-1, False), (True, False)]:
                    with self.subTest(domain=domain, service=service, flags=flags):
                        state = {"state": "on", "attributes": {
                            "supported_features": flags, "source_list": ["AUX 1"],
                            "fan_modes": ["auto"], "preset_modes": ["none"],
                            "swing_modes": ["off"],
                        }}
                        self.assertEqual(action_supported(domain, service, state), supported)

    def test_media_sources_and_mute_state_require_explicit_grants(self):
        state = {"entity_id": "media_player.receiver", "state": "playing", "attributes": {
            "supported_features": 2048 | 8 | 16 | 32,
            "source_list": ["AUX 1", "HDMI 1", "AUX 1", 7],
            "source": "AUX 1", "is_volume_muted": False,
        }}
        resource = {"id": "receiver", "entity_id": state["entity_id"],
                    "domain": "media_player", "name": "Receiver", "actions": []}
        self.assertNotIn("source", public_resource_state(resource, state)["capabilities"])
        self.assertNotIn("muted", public_resource_state(resource, state)["capabilities"])
        resource["actions"] = [{"id": service, "name": service, "service": service}
                               for service in ("select_source", "volume_mute",
                                               "media_previous_track", "media_next_track")]
        view = public_resource_state(resource, state)
        self.assertEqual(view["capabilities"]["source"], {
            "options": ["AUX 1", "HDMI 1"], "value": "AUX 1",
        })
        self.assertIs(view["capabilities"]["muted"], False)
        self.assertEqual(len(view["actions"]), 4)
        self.assertNotIn("source_list", view["state_attributes"])
        self.assertNotIn("is_volume_muted", view["state_attributes"])

    def test_missing_unavailable_and_changed_capabilities_fail_before_dispatch(self):
        for states in [[], [cover(0)], [cover(112, "unavailable")], [cover(112, "unknown")]]:
            with self.subTest(states=states), self.assertRaises(HomeAssistantError):
                validate_action_state("cover", "open_cover_tilt", "cover.blind", states)
        self.assertTrue(action_supported("button", "press", {"state": "unknown"}))
        self.assertFalse(action_supported("switch", "turn_on", {"state": "unknown"}))

    def discovery(self, client, states, areas, names=None, area_error=None, name_error=None):
        with (
            patch.object(client, "get_states", return_value=states),
            patch.object(client, "get_services", return_value=[{
                "domain": "cover", "services": {name: {"target": {}}
                                                  for name in CURATED_ACTIONS["cover"]}}]),
            patch.object(client, "get_entity_areas", return_value=areas, side_effect=area_error),
            patch.object(client, "get_entity_names", return_value=names or {}, side_effect=name_error),
        ):
            return client.discover_entities(force=True)

    def test_tilt_only_and_lift_discovery(self):
        client = HomeAssistantClient("http://ha.invalid", "test")
        for flags, expected in [(112, {"open_cover_tilt", "close_cover_tilt", "stop_cover_tilt"}),
                                (11, {"open_cover", "close_cover", "stop_cover"}),
                                (0, {"view"})]:
            result = self.discovery(client, [cover(flags)], {})
            self.assertEqual({a["service"] for a in result["entities"][0]["actions"]}, expected)

    def test_area_failure_or_partial_response_cannot_bypass_any_area_filter(self):
        for policy in [{"include_areas": {"bedroom"}}, {"exclude_areas": {"bedroom"}},
                       {"exclude_areas": {"bedroom"}, "include_entities": {"cover.blind"}}]:
            for areas, error in [({}, None), ({}, HomeAssistantError("offline"))]:
                with self.subTest(policy=policy, error=error), self.assertRaises(HomeAssistantError):
                    self.discovery(HomeAssistantClient("http://ha.invalid", "test", **policy),
                                   [cover()], areas, area_error=error)
        client = BrokerHomeAssistantClient("http://broker.invalid", "test", exclude_areas={"bedroom"})
        for available in [False, None]:
            with patch.object(client, "_request", return_value={
                "entities": [], "area_metadata_available": available,
            }), self.assertRaises(HomeAssistantError):
                client.discover_entities()

    def test_resolved_child_area_and_overrides_follow_ha_result(self):
        client = HomeAssistantClient("http://ha.invalid", "test", exclude_areas={"bedroom"})
        for resolved_area, allowed in [("bedroom", False), ("office", True), ("", True)]:
            # HA's area_id helper owns inheritance, including explicit overrides.
            result = self.discovery(client, [cover()], {"cover.blind": {
                "area_id": resolved_area, "area_name": resolved_area,
            }}, name_error=HomeAssistantError("optional naming unavailable"))
            self.assertEqual(bool(result["entities"]), allowed)
            self.assertTrue(result["area_metadata_available"])

    def test_area_template_and_response_validation(self):
        client = HomeAssistantClient("http://ha.invalid", "test")
        row = {"entity_id": "cover.blind", "area_id": "", "area_name": ""}
        with patch.object(client, "_request", return_value=[row]) as request:
            self.assertEqual(client.get_entity_areas()["cover.blind"]["area_id"], "")
            template = request.call_args.args[2]["template"]
            self.assertIn("area_id(state.entity_id)", template)
            self.assertNotIn("area_entities", template)
        for malformed in [{}, [row, row], [{"entity_id": "cover.blind"}], [None]]:
            with patch.object(client, "_request", return_value=malformed), self.assertRaises(HomeAssistantError):
                client.get_entity_areas()

    def test_selected_area_lookup_filters_response_and_uses_bounded_cache(self):
        client = HomeAssistantClient("http://ha.invalid", "test")
        requested = {"cover.blind", "light.kitchen"}
        rows = [
            {"entity_id": "cover.blind", "area_id": "office", "area_name": "Office"},
            {"entity_id": "light.kitchen", "area_id": "", "area_name": ""},
        ]
        with patch.object(client, "_request", return_value=rows) as request:
            self.assertEqual(client.get_selected_entity_areas(requested)["cover.blind"]["area_name"], "Office")
            self.assertEqual(client.get_selected_entity_areas(requested)["light.kitchen"]["area_id"], "")
            self.assertEqual(request.call_count, 1)
            template = request.call_args.args[2]["template"]
            self.assertIn('"cover.blind"', template)
            self.assertNotIn("states %}", template)
        with patch.object(client, "_request", return_value=rows + [
            {"entity_id": "sensor.private", "area_id": "bedroom", "area_name": "Bedroom"},
        ]), self.assertRaises(HomeAssistantError):
            client.get_selected_entity_areas({"cover.blind"})
        self.assertLessEqual(len(client._selected_area_cache), 32)
        with patch.object(client, "_request") as request, self.assertRaises(HomeAssistantError):
            client.get_selected_entity_areas({f"sensor.entity_{n}" for n in range(257)})
        request.assert_not_called()

    def test_optional_naming_failure_keeps_discovery_and_identity(self):
        client = HomeAssistantClient("http://ha.invalid", "test")
        names = {"cover.blind": {"device_name": "New device", "entity_name": "Tilt"}}
        result = self.discovery(client, [cover()], {}, names=names)
        self.assertEqual(result["entities"][0]["name"], "New device Tilt")
        self.assertEqual(result["entities"][0]["entity_id"], "cover.blind")
        result = self.discovery(client, [cover()], {}, name_error=HomeAssistantError("unsupported"))
        self.assertEqual(result["entities"][0]["name"], "Old blind label")


if __name__ == "__main__":
    unittest.main()
