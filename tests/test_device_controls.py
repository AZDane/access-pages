"""Capability fixtures, including the LocalThings attributes supplied by Peter."""
import unittest
from unittest.mock import patch

from ha import (HomeAssistantClient, HomeAssistantError, action_supported,
                device_control_data, normalize_capabilities, public_resource_state)


PETER_CLIMATE = {
    "entity_id": "climate.test", "state": "off", "attributes": {
        "supported_features": 441,
        "hvac_modes": ["off", "auto", "cool", "dry", "fan_only"],
        "temperature_unit": "°C", "min_temp": 16, "max_temp": 30,
        "target_temp_step": 1, "temperature": 24, "current_temperature": 23,
        "fan_modes": ["auto", "low", "medium", "high", "turbo"],
        "preset_modes": ["none", "sleep", "quiet", "smart", "speed", "nano", "nanosleep", "drycomfort"],
        "swing_modes": ["off", "vertical", "horizontal", "both"],
        "fan_mode": "auto", "preset_mode": "none", "swing_mode": "off",
    },
}


class DeviceControlTests(unittest.TestCase):
    def test_dimming_uses_capability_independent_of_current_brightness(self):
        for mode in ("brightness", "color_temp", "hs", "xy", "rgb", "rgbw", "rgbww"):
            for current in (None, 0, "unknown", float("nan")):
                with self.subTest(mode=mode, current=current):
                    cap = normalize_capabilities("light", "off", {
                        "supported_color_modes": [mode], "brightness": current,
                    }, {"turn_on"})
                    self.assertIsNone(cap["brightness"]["value"])
                    self.assertEqual(device_control_data("light", "turn_on", {"brightness_pct": 50}, cap),
                                     {"brightness_pct": 50})
        self.assertEqual(normalize_capabilities("light", "on", {
            "supported_color_modes": ["onoff"], "brightness": 128,
        }, {"turn_on"}), {})
        self.assertEqual(normalize_capabilities("light", "off", {}, {"turn_on"}), {})
        self.assertEqual(normalize_capabilities("light", "on", {"brightness": 128}, {"turn_on"})["brightness"]["value"], 50)

    def test_peter_climate_options_are_raw_and_individually_approved(self):
        resource = {"id": "air", "name": "Air", "domain": "climate", "actions": [
            {"id": "set_temperature", "service": "set_temperature", "name": "Temperature"},
        ]}
        self.assertEqual(set(public_resource_state(resource, PETER_CLIMATE)["capabilities"]["climate"]), {"temperature"})
        for key in ("preset_mode", "fan_mode", "swing_mode"):
            service = "set_" + key
            self.assertTrue(action_supported("climate", service, PETER_CLIMATE))
            cap = normalize_capabilities("climate", "off", PETER_CLIMATE["attributes"], {service})
            self.assertEqual(set(cap["climate"]), {key})
            for value in PETER_CLIMATE["attributes"][key + "s"]:
                self.assertEqual(device_control_data("climate", service, {key: value}, cap), {key: value})
            for supplied in ({key: "WindFree"}, {key: "not-a-mode"}, {key: True}, {key: "none", "entity_id": "climate.private"}):
                with self.assertRaises(HomeAssistantError):
                    device_control_data("climate", service, supplied, cap)
            no_flags = {**PETER_CLIMATE, "attributes": {**PETER_CLIMATE["attributes"], "supported_features": 1}}
            self.assertFalse(action_supported("climate", service, no_flags))

    def test_color_and_temperature_require_separate_grants_and_live_bounds(self):
        attrs = {"supported_color_modes": ["rgb", "color_temp"], "color_mode": "rgb",
                 "rgb_color": [12, 34, 56], "min_color_temp_kelvin": 2200, "max_color_temp_kelvin": 6500}
        basic = normalize_capabilities("light", "off", attrs, {"turn_on", "turn_off"})
        self.assertEqual(set(basic), {"brightness"})
        cap = normalize_capabilities("light", "on", attrs, {"set_color", "set_color_temperature"})
        self.assertEqual(cap["color"]["value"], [12, 34, 56])
        self.assertIsNone(cap["color_temperature"]["value"])
        self.assertEqual(device_control_data("light", "set_color", {"rgb_color": [0, 128, 255]}, cap), {"rgb_color": [0, 128, 255]})
        self.assertEqual(device_control_data("light", "set_color_temperature", {"color_temp_kelvin": 2700}, cap), {"color_temp_kelvin": 2700})
        for rgb in ([0, 0], [0, 0, 256], [True, 0, 0], [1.5, 0, 0], "#ffffff"):
            with self.assertRaises(HomeAssistantError):
                device_control_data("light", "set_color", {"rgb_color": rgb}, cap)
        for kelvin in (True, 1000, 7000, 2700.5, "2700", float("nan")):
            with self.assertRaises(HomeAssistantError):
                device_control_data("light", "set_color_temperature", {"color_temp_kelvin": kelvin}, cap)
        for service, payload in (("set_color", {"rgb_color": [0, 0, 0]}), ("set_color_temperature", {"color_temp_kelvin": 2700})):
            with self.assertRaises(HomeAssistantError):
                device_control_data("light", service, payload, basic)
        for mode in ("hs", "xy", "rgbw", "rgbww"):
            self.assertTrue(action_supported("light", "set_color", {"state": "off", "attributes": {"supported_color_modes": [mode]}}))

    def test_discovery_exposes_separate_light_grants_using_real_turn_on_service(self):
        client = HomeAssistantClient("http://ha.invalid", "synthetic-token")
        states = [{"entity_id": "light.test", "state": "off", "attributes": {
            "supported_color_modes": ["rgb", "color_temp"],
            "min_color_temp_kelvin": 2000, "max_color_temp_kelvin": 6500,
        }}]
        with patch.object(client, "get_states", return_value=states), patch.object(client, "get_services", return_value=[{
            "domain": "light", "services": {"turn_on": {"target": {}}, "turn_off": {"target": {}}},
        }]), patch.object(client, "get_entity_areas", return_value={}), patch.object(client, "get_entity_names", return_value={}):
            discovered = client.discover_entities()
        self.assertEqual({action["service"] for action in discovered["entities"][0]["actions"]},
                         {"turn_on", "turn_off", "set_color", "set_color_temperature"})
