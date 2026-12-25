import json
import math
from collections import OrderedDict
from http.client import HTTPException
from datetime import datetime, timezone
from time import monotonic
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import guest_diagnostics as diagnostics
import guest_request as lifetime


def _http_error_detail(error):
    try:
        return error.read().decode("utf-8", errors="replace")
    except (OSError, HTTPException):
        return ""


CURATED_ACTIONS = {
    "lock": {
        "lock": "Lock",
        "unlock": "Unlock",
    },
    "cover": {
        "open_cover": "Open",
        "close_cover": "Close",
        "stop_cover": "Stop",
        "open_cover_tilt": "Open tilt",
        "close_cover_tilt": "Close tilt",
        "stop_cover_tilt": "Stop tilt",
    },
    "switch": {
        "turn_on": "Turn on",
        "turn_off": "Turn off",
    },
    "input_boolean": {
        "turn_on": "Turn on",
        "turn_off": "Turn off",
    },
    "sensor": {
        "view": "Display",
    },
    "light": {
        "turn_on": "Turn on",
        "turn_off": "Turn off",
        "set_color": "Set colour",
        "set_color_temperature": "Set colour temperature",
    },
    "climate": {
        "set_temperature": "Set temperature",
        "set_hvac_mode": "Set mode",
        "set_preset_mode": "Set preset",
        "set_fan_mode": "Set fan mode",
        "set_swing_mode": "Set swing mode",
    },
    "fan": {
        "turn_on": "Turn on",
        "turn_off": "Turn off",
        "set_percentage": "Set speed",
    },
    "button": {"press": "Press"},
    "input_button": {"press": "Press"},
    "number": {"set_value": "Set value"},
    "input_number": {"set_value": "Set value"},
    "select": {"select_option": "Select option"},
    "input_select": {"select_option": "Select option"},
    "vacuum": {
        "start": "Start",
        "pause": "Pause",
        "stop": "Stop",
        "return_to_base": "Return to base",
    },
    "media_player": {
        "turn_on": "Turn on",
        "turn_off": "Turn off",
        "media_play": "Play",
        "media_pause": "Pause",
        "media_stop": "Stop",
        "media_previous_track": "Previous",
        "media_next_track": "Next",
        "select_source": "Choose source",
        "volume_set": "Set volume",
        "volume_mute": "Mute or unmute",
    },
    "remote": {
        "command_up": "Up",
        "command_down": "Down",
        "command_left": "Left",
        "command_right": "Right",
        "command_select": "Select",
        "command_back": "Back",
        "command_home": "Home",
        "command_play_pause": "Play / pause",
        "command_volume_up": "Volume up",
        "command_volume_down": "Volume down",
        "command_mute": "Mute",
    },
    "script": {
        "turn_on": "Run",
    },
    "scene": {
        "turn_on": "Activate",
    },
}

# Each saved grant maps to one fixed short key press for the page owner's
# chosen integration. Guest input never supplies a command string, a long-press
# prefix, text, or an activity to launch.
REMOTE_COMMAND_PROFILES = {
    "android_tv": {
        "command_up": "DPAD_UP", "command_down": "DPAD_DOWN",
        "command_left": "DPAD_LEFT", "command_right": "DPAD_RIGHT",
        "command_select": "DPAD_CENTER", "command_back": "BACK",
        "command_home": "HOME", "command_play_pause": "MEDIA_PLAY_PAUSE",
        "command_volume_up": "VOLUME_UP", "command_volume_down": "VOLUME_DOWN",
        "command_mute": "VOLUME_MUTE",
    },
    "sony_bravia": {
        "command_up": "Up", "command_down": "Down",
        "command_left": "Left", "command_right": "Right",
        "command_select": "Confirm", "command_back": "Return",
        "command_home": "Home", "command_play_pause": "PlayPause",
        "command_volume_up": "VolumeUp", "command_volume_down": "VolumeDown",
        "command_mute": "Mute",
    },
    "apple_tv": {
        "command_up": "up", "command_down": "down",
        "command_left": "left", "command_right": "right",
        "command_select": "select", "command_back": "menu",
        "command_home": "home", "command_play_pause": "play_pause",
        "command_volume_up": "volume_up", "command_volume_down": "volume_down",
    },
}
REMOTE_COMMANDS = REMOTE_COMMAND_PROFILES["android_tv"]


def home_assistant_service(domain, service):
    if domain == "light" and service in {"set_color", "set_color_temperature"}:
        return "turn_on"
    return "send_command" if domain == "remote" and service in REMOTE_COMMANDS else service


CLIMATE_MODE_ACTIONS = {
    "set_preset_mode": "preset_mode",
    "set_fan_mode": "fan_mode",
    "set_swing_mode": "swing_mode",
}
LIGHT_COLOR_MODES = {"hs", "xy", "rgb", "rgbw", "rgbww"}
LIGHT_DIMMABLE_MODES = LIGHT_COLOR_MODES | {"brightness", "color_temp", "white"}


def _light_modes(attributes):
    modes = attributes.get("supported_color_modes")
    return {mode for mode in modes if isinstance(mode, str)} if isinstance(modes, list) else set()


def _mode_options(attributes, key):
    values = attributes.get(key)
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))[:100] if isinstance(values, list) else []

HIDDEN_STATES = {"unavailable", "unknown"}
# Public HA EntityFeature flags, stable across the supported HA versions.
# See docs/home-assistant-compatibility.md for upstream definitions.
ACTION_FEATURES = {
    "cover": {"open_cover": 1, "close_cover": 2, "stop_cover": 8,
              "open_cover_tilt": 16, "close_cover_tilt": 32, "stop_cover_tilt": 64},
    "fan": {"set_percentage": 1, "turn_off": 16, "turn_on": 32},
    "media_player": {"media_pause": 1, "volume_set": 4,
                     "volume_mute": 8, "media_previous_track": 16,
                     "media_next_track": 32, "turn_on": 128,
                     "turn_off": 256, "select_source": 2048,
                     "media_stop": 4096, "media_play": 16384},
    "vacuum": {"pause": 4, "stop": 8, "return_to_base": 16, "start": 8192},
    "climate": {"set_temperature": 1, "set_fan_mode": 8,
                "set_preset_mode": 16, "set_swing_mode": 32},
}


def action_supported(domain, service, state):
    """Intersect saved/curated authority with current entity capabilities."""
    if service == "view":
        return True
    if service not in CURATED_ACTIONS.get(domain, {}) or not state:
        return False
    if state.get("state") in {None, "unavailable"}:
        return False
    # Stateless actions can legitimately have no previous invocation time.
    if state.get("state") == "unknown" and domain not in {
        "button", "input_button", "scene", "script",
    }:
        return False
    attributes = state.get("attributes") or {}
    feature = ACTION_FEATURES.get(domain, {}).get(service)
    if feature is not None:
        flags = attributes.get("supported_features")
        if type(flags) is not int or flags < 0 or not flags & feature:
            return False
    if domain == "climate" and service == "set_hvac_mode":
        modes = attributes.get("hvac_modes")
        return isinstance(modes, list) and bool(modes) and all(
            isinstance(mode, str) for mode in modes
        )
    if domain == "climate" and service in CLIMATE_MODE_ACTIONS:
        return bool(_mode_options(attributes, CLIMATE_MODE_ACTIONS[service] + "s"))
    if domain == "light" and service == "set_color":
        return bool(_light_modes(attributes) & LIGHT_COLOR_MODES)
    if domain == "light" and service == "set_color_temperature":
        return "color_temperature" in normalize_capabilities(domain, state.get("state"), attributes, {service})
    if domain == "media_player" and service == "select_source":
        sources = attributes.get("source_list")
        return isinstance(sources, list) and any(
            isinstance(source, str) and source for source in sources
        )
    return True


def validate_action_state(domain, service, entity_id, states):
    state = next((item for item in states if item.get("entity_id") == entity_id), None)
    if state is None:
        raise HomeAssistantError("Assigned entity not found", status=404)
    if not action_supported(domain, service, state):
        raise HomeAssistantError("Action is not supported by this entity", status=409)
    return state


def entity_display_name(state, metadata):
    # Metadata is optional and never used to identify or authorize an entity.
    parts = [metadata.get("device_name"), metadata.get("entity_name")]
    name = " ".join(dict.fromkeys(part.strip() for part in parts
                                 if isinstance(part, str) and part.strip()))
    return name or (state.get("attributes") or {}).get("friendly_name") or state["entity_id"]

CAMERA_IMAGE_MAX_BYTES = 5 * 1024 * 1024
CAMERA_IMAGE_TYPES = frozenset({
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
})


def distance_meters(latitude_one, longitude_one, latitude_two, longitude_two):
    """Return the great-circle distance between two WGS84 coordinates."""
    earth_radius = 6371008.8
    lat_one = math.radians(latitude_one)
    lat_two = math.radians(latitude_two)
    lat_delta = lat_two - lat_one
    lon_delta = math.radians(longitude_two - longitude_one)
    value = (
        math.sin(lat_delta / 2) ** 2
        + math.cos(lat_one) * math.cos(lat_two)
        * math.sin(lon_delta / 2) ** 2
    )
    return earth_radius * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _finite_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _small_discrete_values(minimum, maximum, step, limit=6):
    count = round((maximum - minimum) / step)
    if count < 0 or count + 1 > limit:
        return []
    values = [
        round(minimum + (index * step), 9)
        for index in range(count + 1)
    ]
    if not math.isclose(values[-1], maximum, abs_tol=1e-7):
        return []
    return [
        int(value) if float(value).is_integer() else value
        for value in values
    ]


def normalize_capabilities(domain, state, attributes, action_services=()):
    """Return the safe, entity-specific controls advertised by HA."""
    attributes = attributes or {}
    action_services = set(action_services)
    capabilities = {}

    if domain in {"number", "input_number"} and "set_value" in action_services:
        minimum = _finite_number(attributes.get("min"))
        maximum = _finite_number(attributes.get("max"))
        step = _finite_number(attributes.get("step"))
        value = _finite_number(state)
        if (
            minimum is not None
            and maximum is not None
            and step is not None
            and step > 0
            and value is not None
            and minimum <= value <= maximum
        ):
            number = {
                "min": minimum,
                "max": maximum,
                "step": step,
                "value": value,
            }
            values = _small_discrete_values(minimum, maximum, step)
            if values:
                number["values"] = values
            capabilities["number"] = number

    if domain == "fan" and "set_percentage" in action_services:
        percentage = _finite_number(attributes.get("percentage"))
        percentage_step = _finite_number(attributes.get("percentage_step"))
        if (
            percentage is not None
            and percentage_step is not None
            and percentage_step > 0
        ):
            level_count = max(1, round(100 / percentage_step))
            values = (
                [
                    100 if index == level_count - 1
                    else math.floor(((index + 1) * 100) / level_count)
                    for index in range(level_count)
                ]
                if level_count <= 100
                else []
            )
            if values:
                capabilities["fan_percentage"] = {
                    "value": percentage,
                    "values": values,
                }

    if domain == "climate":
        climate = {}
        if "set_temperature" in action_services:
            minimum = _finite_number(attributes.get("min_temp"))
            maximum = _finite_number(attributes.get("max_temp"))
            raw_step = attributes.get("target_temp_step")
            step = 1.0 if raw_step is None else _finite_number(raw_step)
            value = _finite_number(attributes.get("temperature"))
            if (
                minimum is not None
                and maximum is not None
                and step is not None
                and step > 0
                and value is not None
                and minimum <= value <= maximum
            ):
                climate["temperature"] = {
                    "min": minimum,
                    "max": maximum,
                    "step": step,
                    "value": value,
                    "unit": attributes.get("temperature_unit") or "°",
                }
        modes = attributes.get("hvac_modes")
        if (
            "set_hvac_mode" in action_services
            and isinstance(modes, list)
            and all(isinstance(mode, str) for mode in modes)
            and modes
        ):
            climate["hvac_modes"] = modes
        for service, key in CLIMATE_MODE_ACTIONS.items():
            options = _mode_options(attributes, key + "s")
            if service in action_services and options:
                climate[key] = {"options": options,
                                "value": attributes.get(key) if attributes.get(key) in options else None}
        if climate:
            capabilities["climate"] = climate

    if domain in {"select", "input_select"} and "select_option" in action_services:
        options = attributes.get("options")
        if (
            isinstance(options, list)
            and options
            and all(isinstance(option, str) for option in options)
        ):
            capabilities["select"] = {
                "value": state,
                "options": options,
            }

    if domain == "light" and "turn_on" in action_services:
        brightness = _finite_number(attributes.get("brightness"))
        known_brightness = brightness is not None and 0 < brightness <= 255
        # Older integrations may omit color modes. Never override an explicit
        # on/off-only capability with a stray brightness attribute.
        dimmable = bool(_light_modes(attributes) & LIGHT_DIMMABLE_MODES)
        if dimmable or ("supported_color_modes" not in attributes and known_brightness):
            capabilities["brightness"] = {
                "min": 1,
                "max": 100,
                "step": 1,
                "value": max(1, round((brightness / 255) * 100)) if known_brightness else None,
            }

    if domain == "light" and "set_color" in action_services and _light_modes(attributes) & LIGHT_COLOR_MODES:
        rgb = attributes.get("rgb_color")
        known = (isinstance(rgb, (list, tuple)) and len(rgb) == 3
                 and all(type(value) is int and 0 <= value <= 255 for value in rgb)
                 and attributes.get("color_mode") in LIGHT_COLOR_MODES)
        capabilities["color"] = {"value": list(rgb) if known else None}

    if domain == "light" and "set_color_temperature" in action_services and "color_temp" in _light_modes(attributes):
        minimum = _finite_number(attributes.get("min_color_temp_kelvin"))
        maximum = _finite_number(attributes.get("max_color_temp_kelvin"))
        value = _finite_number(attributes.get("color_temp_kelvin"))
        if minimum is not None and maximum is not None and 0 < minimum < maximum:
            known = (value is not None and minimum <= value <= maximum
                     and attributes.get("color_mode") == "color_temp")
            capabilities["color_temperature"] = {
                "min": math.ceil(minimum), "max": math.floor(maximum), "step": 1,
                "value": round(value) if known else None,
            }

    if domain == "media_player" and "volume_set" in action_services:
        volume = _finite_number(attributes.get("volume_level"))
        if volume is not None and 0 <= volume <= 1:
            capabilities["volume"] = {
                "min": 0,
                "max": 100,
                "step": 1,
                "value": round(volume * 100),
            }

    if domain == "media_player" and "volume_mute" in action_services:
        muted = attributes.get("is_volume_muted")
        if type(muted) is bool:
            capabilities["muted"] = muted

    if domain == "media_player" and "select_source" in action_services:
        sources = attributes.get("source_list")
        if isinstance(sources, list):
            options = list(dict.fromkeys(
                source for source in sources
                if isinstance(source, str) and source
            ))[:100]
            if options:
                current = attributes.get("source")
                capabilities["source"] = {
                    "options": options,
                    "value": current if current in options else None,
                }

    if domain == "cover":
        position = _finite_number(attributes.get("current_position"))
        capabilities["cover"] = {
            "position": position if position is not None else None,
            "tilt_position": _finite_number(attributes.get("current_tilt_position")),
            "operations": [
                service for service in CURATED_ACTIONS["cover"]
                if service in action_services
            ],
        }

    return capabilities


# The existing guest page serializer and the isolated broker read route share
# this allowlist. Raw HA attributes never cross the guest broker boundary.
PUBLIC_STATE_ATTRIBUTES = (
    "friendly_name", "device_class", "unit_of_measurement",
    "current_position", "current_tilt_position", "supported_features",
    "percentage", "percentage_step", "temperature",
    "current_temperature", "temperature_unit", "min_temp", "max_temp",
    "target_temp_step", "target_temp_low", "target_temp_high",
    "hvac_modes", "hvac_action", "last_triggered", "options", "min",
    "max", "step", "brightness", "volume_level", "media_title",
    "media_artist", "source", "latitude", "longitude", "location_name",
    "message", "start_time", "end_time", "forecast",
)


def device_control_data(domain, service, supplied, capabilities):
    """Validate additional device controls identically in preview and broker.

    Return None for controls handled by the existing validators. Light colour
    grants are deliberately separate from turn_on even though HA uses turn_on
    for all three: an existing on/off grant cannot acquire colour authority.
    """
    if domain == "climate" and service in CLIMATE_MODE_ACTIONS:
        key = CLIMATE_MODE_ACTIONS[service]
        value = supplied.get(key)
        options = capabilities.get("climate", {}).get(key, {}).get("options", [])
        if set(supplied) != {key} or type(value) is not str or value not in options:
            raise HomeAssistantError("Unsupported climate option", status=400)
        return {key: value}
    if domain == "light" and service == "set_color":
        value = supplied.get("rgb_color")
        if (set(supplied) != {"rgb_color"} or "color" not in capabilities
                or not isinstance(value, list) or len(value) != 3
                or any(type(channel) is not int or not 0 <= channel <= 255 for channel in value)):
            raise HomeAssistantError("Unsupported light colour", status=400)
        return {"rgb_color": value}
    if domain == "light" and service == "set_color_temperature":
        value = supplied.get("color_temp_kelvin")
        cap = capabilities.get("color_temperature", {})
        if (set(supplied) != {"color_temp_kelvin"} or type(value) is not int
                or not cap or not cap["min"] <= value <= cap["max"]):
            raise HomeAssistantError("Colour temperature is outside live capability", status=400)
        return {"color_temp_kelvin": value}
    if domain == "light" and service == "turn_on" and "brightness_pct" in supplied:
        value = supplied.get("brightness_pct")
        if (set(supplied) != {"brightness_pct"} or "brightness" not in capabilities
                or type(value) is not int or not 1 <= value <= 100):
            raise HomeAssistantError("Brightness is outside live capability", status=400)
        return {"brightness_pct": value}
    return None


def public_state_fields(state_record):
    """Filter raw HA state to the fields exposed by the guest UI."""
    attributes = state_record.get("attributes") or {}
    return {
        "state": state_record.get("state", "unavailable"),
        "state_attributes": {key: attributes.get(key) for key in PUBLIC_STATE_ATTRIBUTES},
    }


def public_resource_state(resource, state_record):
    """Serialize only fields already exposed by the Access Pages guest UI."""
    attributes = state_record.get("attributes") or {}
    supported_actions = [item for item in resource["actions"]
                         if action_supported(resource["domain"], item["service"], state_record)]
    action_services = {item["service"] for item in supported_actions}
    result = {
        "id": resource["id"],
        "name": resource["name"] or attributes.get("friendly_name") or resource["entity_id"],
        "domain": resource["domain"],
        **public_state_fields(state_record),
        "capabilities": normalize_capabilities(
            resource["domain"], state_record.get("state"), attributes,
            action_services,
        ),
        "actions": [
            {"id": item["id"], "name": item["name"]}
            for item in supported_actions
        ],
    }
    if resource["domain"] == "camera":
        result["camera_refresh_interval"] = resource.get("camera_refresh_interval", 30)
    return result


class HomeAssistantError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        detail: str | None = None,
    ):
        super().__init__(message)
        self.status = status
        self.detail = detail


def validate_dispatch_deadline(value):
    try:
        deadline = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if deadline.tzinfo is None or deadline <= datetime.now(timezone.utc):
            raise ValueError("Expired deadline")
    except (ValueError, TypeError, AttributeError, OverflowError) as error:
        raise HomeAssistantError("Guest authorization expired before action dispatch") from error


class HomeAssistantClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: int = 10,
        *,
        include_areas: frozenset[str] = frozenset(),
        include_domains: frozenset[str] = frozenset(),
        include_device_classes: frozenset[str] = frozenset(),
        include_entities: frozenset[str] = frozenset(),
        exclude_areas: frozenset[str] = frozenset(),
        exclude_domains: frozenset[str] = frozenset(),
        exclude_device_classes: frozenset[str] = frozenset(),
        exclude_entities: frozenset[str] = frozenset(),
    ):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.include_areas = include_areas
        self.include_domains = include_domains
        self.include_device_classes = include_device_classes
        self.include_entities = include_entities
        self.exclude_areas = exclude_areas
        self.exclude_domains = exclude_domains
        self.exclude_device_classes = exclude_device_classes
        self.exclude_entities = exclude_entities
        self._discovery_cache = None
        self._discovery_cached_at = 0.0
        self._selected_area_cache = OrderedDict()
        self._selected_area_cache_lock = Lock()

    @property
    def policy_restricted(self) -> bool:
        return bool(
            self.include_areas
            or self.include_domains
            or self.include_device_classes
            or self.include_entities
        )

    def entity_allowed(
        self,
        entity_id: str,
        domain: str,
        device_class: str = "",
        area_id: str = "",
    ) -> bool:
        if (
            (self.include_domains and domain not in self.include_domains)
            or entity_id in self.exclude_entities
            or domain in self.exclude_domains
            or (area_id and area_id in self.exclude_areas)
            or (
                device_class
                and device_class in self.exclude_device_classes
            )
        ):
            return False

        # Area, entity, and device-class filters narrow the enabled domains;
        # none can enable another domain implicitly.
        if not (
            self.include_areas
            or self.include_device_classes
            or self.include_entities
        ):
            return True

        return bool(
            entity_id in self.include_entities
            or (area_id and area_id in self.include_areas)
            or (
                device_class
                and device_class in self.include_device_classes
            )
        )

    def _request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
    ) -> dict | list:
        data = None
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers=headers,
        )

        try:
            # The base URL is administrator-controlled Home Assistant config.
            timeout = lifetime.action_remaining(self.timeout)
            with diagnostics.ha_request(method == "POST" and path.startswith("/api/services/")), urlopen(  # nosec B310
                request, timeout=timeout,
            ) as response:
                body = response.read()
                if not body:
                    return {}
                return json.loads(body.decode("utf-8"))

        except HTTPError as error:
            detail = _http_error_detail(error)
            raise HomeAssistantError(
                "Home Assistant returned an error",
                status=error.code,
                detail=detail,
            ) from error

        except URLError as error:
            raise HomeAssistantError(
                "Could not reach Home Assistant",
                detail=str(error.reason),
            ) from error
        except (OSError, HTTPException) as error:
            raise HomeAssistantError(
                "Home Assistant connection was interrupted",
            ) from error

        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise HomeAssistantError(
                "Home Assistant returned invalid JSON",
                detail=str(error),
            ) from error

    def call_service(
        self,
        domain: str,
        service: str,
        entity_id: str,
        service_data: dict | None = None,
        *,
        page_id: str = "",
        resource_id: str = "",
        action_id: str = "",
        grant_deadline=None,
    ) -> dict | list:
        payload = {"entity_id": entity_id}
        if service_data:
            payload.update(service_data)

        if grant_deadline is not None:
            validate_dispatch_deadline(grant_deadline)

        return self._request(
            "POST",
            f"/api/services/{domain}/{service}",
            payload,
        )

    def get_camera_image(self, entity_id, **_policy):
        if not isinstance(entity_id, str) or not entity_id.startswith("camera."):
            raise HomeAssistantError("Camera entity is invalid")
        request = Request(
            f"{self.base_url}/api/camera_proxy/{quote(entity_id, safe='')}",
            method="GET",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "image/jpeg,image/png,image/webp",
            },
        )
        try:
            with diagnostics.ha_request(), urlopen(  # nosec B310
                request, timeout=lifetime.action_remaining(self.timeout),
            ) as response:
                content_type = response.headers.get_content_type().lower()
                if content_type not in CAMERA_IMAGE_TYPES:
                    raise HomeAssistantError(
                        "Home Assistant returned an unsupported camera image"
                    )
                length = response.headers.get("Content-Length")
                if length:
                    try:
                        if int(length) > CAMERA_IMAGE_MAX_BYTES:
                            raise HomeAssistantError("Camera image is too large")
                    except ValueError as error:
                        raise HomeAssistantError(
                            "Home Assistant returned an invalid camera image"
                        ) from error
                body = response.read(CAMERA_IMAGE_MAX_BYTES + 1)
                if not body or len(body) > CAMERA_IMAGE_MAX_BYTES:
                    raise HomeAssistantError("Camera image is too large")
                return body, content_type
        except HTTPError as error:
            raise HomeAssistantError(
                "Home Assistant returned an error",
                status=error.code,
            ) from error
        except URLError as error:
            raise HomeAssistantError(
                "Could not reach Home Assistant",
                detail=str(error.reason),
            ) from error
        except (OSError, HTTPException) as error:
            raise HomeAssistantError(
                "Home Assistant connection was interrupted",
            ) from error

    def get_states(
        self,
        entity_ids: set[str] | frozenset[str] | None = None,
    ) -> list[dict]:
        result = self._request("GET", "/api/states")
        if not isinstance(result, list):
            raise HomeAssistantError("Home Assistant returned an invalid state list")
        if entity_ids is None:
            return result
        return [
            state
            for state in result
            if state.get("entity_id") in entity_ids
        ]

    def get_services(self) -> list[dict]:
        result = self._request("GET", "/api/services")
        if not isinstance(result, list):
            raise HomeAssistantError("Home Assistant returned an invalid service list")
        return result

    def get_location(self) -> dict:
        result = self._request("GET", "/api/config")
        if not isinstance(result, dict):
            raise HomeAssistantError("Home Assistant returned invalid configuration")
        latitude = _finite_number(result.get("latitude"))
        longitude = _finite_number(result.get("longitude"))
        if (
            latitude is None
            or longitude is None
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            raise HomeAssistantError("Home Assistant has no valid registered location")
        return {"latitude": latitude, "longitude": longitude}

    def verify_proximity(self, page_id, reading, radius_meters):
        home = self.get_location()
        distance = distance_meters(
            float(reading["latitude"]),
            float(reading["longitude"]),
            home["latitude"],
            home["longitude"],
        )
        return distance <= radius_meters

    def get_entity_areas(self) -> dict[str, dict]:
        # HA resolves entity overrides, device areas and inherited child-device
        # areas. Include unassigned entities so a missing row is never confused
        # with an authoritative "no area" result.
        template = """
{% set ns = namespace(items=[]) %}
{% for state in states %}
  {% set area = area_id(state.entity_id) %}
  {% set ns.items = ns.items + [{
    "entity_id": state.entity_id,
    "area_id": area or "",
    "area_name": area_name(area) if area else ""
  }] %}
{% endfor %}
{{ ns.items | to_json }}
""".strip()
        result = self._request("POST", "/api/template", {"template": template})
        if not isinstance(result, list):
            raise HomeAssistantError("Home Assistant returned invalid area metadata")
        areas = {}
        for item in result:
            if (not isinstance(item, dict)
                    or not all(isinstance(item.get(key), str)
                               for key in ("entity_id", "area_id", "area_name"))
                    or not item["entity_id"] or item["entity_id"] in areas):
                raise HomeAssistantError("Home Assistant returned invalid area metadata")
            areas[item["entity_id"]] = {
                "area_id": item["area_id"], "area_name": item["area_name"],
            }
        return areas

    def get_selected_entity_areas(self, entity_ids: set[str]) -> dict[str, dict]:
        """Resolve only page-assigned entities; never return unrelated HA Areas."""
        ids = tuple(sorted(entity_ids))
        if not ids:
            return {}
        # Bound both the HA template and the per-process cache. Oversized pages
        # use the normal ungrouped guest view instead.
        if len(ids) > 256:
            raise HomeAssistantError("Too many entities for Area grouping")
        now = monotonic()
        with self._selected_area_cache_lock:
            cached = self._selected_area_cache.get(ids)
            if cached and now - cached[0] < 60:
                self._selected_area_cache.move_to_end(ids)
                return cached[1]
            self._selected_area_cache.pop(ids, None)
        template = (
            "{% set ns = namespace(items=[]) %}"
            "{% for entity_id in " + json.dumps(ids) + " %}"
            "{% set area = area_id(entity_id) %}"
            "{% set ns.items = ns.items + [{"
            "'entity_id': entity_id, 'area_id': area or '', "
            "'area_name': area_name(area) if area else ''}] %}"
            "{% endfor %}{{ ns.items | to_json }}"
        )
        result = self._request("POST", "/api/template", {"template": template})
        if not isinstance(result, list) or len(result) != len(ids):
            raise HomeAssistantError("Home Assistant returned incomplete Area metadata")
        areas = {}
        for item in result:
            if (not isinstance(item, dict)
                    or not isinstance(item.get("entity_id"), str)
                    or item["entity_id"] not in entity_ids
                    or item["entity_id"] in areas
                    or not isinstance(item.get("area_id"), str)
                    or not isinstance(item.get("area_name"), str)
                    or len(item["area_id"]) > 128
                    or len(item["area_name"]) > 120):
                raise HomeAssistantError("Home Assistant returned invalid Area metadata")
            areas[item["entity_id"]] = {
                "area_id": item["area_id"], "area_name": item["area_name"],
            }
        with self._selected_area_cache_lock:
            self._selected_area_cache[ids] = (monotonic(), areas)
            self._selected_area_cache.move_to_end(ids)
            while len(self._selected_area_cache) > 32:
                self._selected_area_cache.popitem(last=False)
        return areas

    def get_page_areas(self, page_id: str, entity_ids: set[str]) -> dict[str, dict]:
        return self.get_selected_entity_areas(entity_ids)


    def get_entity_names(self):
        # Feature detection preserves older releases. Keep this optional request
        # separate from the area lookup used by discovery policy.
        template = """
{% set ns = namespace(items=[]) %}
{% if entity_name is defined and device_name is defined %}
  {% for state in states %}
    {% set ns.items = ns.items + [{
      "entity_id": state.entity_id,
      "entity_name": entity_name(state.entity_id),
      "device_name": device_name(state.entity_id)
    }] %}
  {% endfor %}
{% endif %}
{{ ns.items | to_json }}
""".strip()
        result = self._request("POST", "/api/template", {"template": template})
        if not isinstance(result, list):
            raise HomeAssistantError("Home Assistant returned invalid name metadata")
        return {item["entity_id"]: item for item in result
                if isinstance(item, dict) and isinstance(item.get("entity_id"), str)}

    def discover_entities(self, *, force: bool = False) -> dict:
        if (
            not force
            and self._discovery_cache is not None
            and monotonic() - self._discovery_cached_at < 30
        ):
            return self._discovery_cache

        states = self.get_states()
        try:
            entity_areas = self.get_entity_areas()
        except HomeAssistantError:
            entity_areas = {}
        area_metadata_available = all(
            state.get("entity_id") in entity_areas for state in states
        )
        if (self.include_areas or self.exclude_areas) and not area_metadata_available:
            raise HomeAssistantError(
                "Area metadata is unavailable; area-filtered discovery is blocked"
            )
        try:
            entity_names = self.get_entity_names()
        except HomeAssistantError:
            entity_names = {}
        service_domains = {
            item.get("domain"): item.get("services", {})
            for item in self.get_services()
            if isinstance(item, dict) and item.get("domain")
        }

        entities = []

        for state in states:
            entity_id = state.get("entity_id", "")
            if "." not in entity_id:
                continue

            domain, _ = entity_id.split(".", 1)
            attributes = state.get("attributes") or {}
            device_class = str(attributes.get("device_class") or "")
            area = entity_areas.get(entity_id, {})

            if not self.entity_allowed(
                entity_id,
                domain,
                device_class,
                area.get("area_id", ""),
            ):
                continue

            entity_state = state.get("state")
            if (
                entity_state in HIDDEN_STATES
                and domain not in {"button", "input_button"}
            ):
                continue

            available_services = service_domains.get(domain, {})
            curated_services = CURATED_ACTIONS.get(domain, {})
            actions = []

            for service_name, display_name in curated_services.items():
                # Sensors are read-only.  The synthetic "view" action allows
                # the admin UI to include them without exposing a HA service.
                if domain == "sensor" and service_name == "view":
                    actions.append(
                        {
                            "service": "view",
                            "name": display_name,
                            "description": "Show this sensor as read-only",
                            "fields": {},
                        }
                    )
                    continue

                service_definition = available_services.get(
                    home_assistant_service(domain, service_name)
                )

                if not isinstance(service_definition, dict):
                    continue

                # Home Assistant uses target metadata for services that can be
                # applied to an entity, device, or area.
                if service_definition.get("target") is None:
                    continue
                if not action_supported(domain, service_name, state):
                    continue

                actions.append(
                    {
                        "service": service_name,
                        "name": display_name,
                        "description": (
                            "Send this one key using the selected remote command profile"
                            if domain == "remote" else service_definition.get("description", "")
                        ),
                        "fields": {} if domain == "remote" else service_definition.get("fields", {}),
                    }
                )

            # Every available HA entity can be deliberately shared read-only.
            # Only curated domains gain service actions.
            if not actions:
                actions.append(
                    {
                        "service": "view",
                        "name": "Display",
                        "description": "Show this entity as read-only",
                        "fields": {},
                    }
                )

            entities.append(
                {
                    "entity_id": entity_id,
                    "domain": domain,
                    "name": entity_display_name(state, entity_names.get(entity_id, {})),
                    "state": entity_state,
                    "device_class": device_class,
                    "type": device_class or domain,
                    "area_id": area.get("area_id", ""),
                    "area_name": area.get("area_name", ""),
                    "attributes": attributes,
                    "actions": actions,
                }
            )

        entities.sort(key=lambda entity: (entity["domain"], entity["name"].lower()))

        domain_counts = {}
        for entity in entities:
            domain_counts[entity["domain"]] = (
                domain_counts.get(entity["domain"], 0) + 1
            )

        result = {
            "area_metadata_available": area_metadata_available,
            "entity_count": len(entities),
            "domain_count": len(domain_counts),
            "domain_counts": domain_counts,
            "allowed_domains": sorted(domain_counts),
            "policy": {
                "restricted": self.policy_restricted,
                "include_areas": sorted(self.include_areas),
                "include_domains": sorted(self.include_domains),
                "include_device_classes": sorted(
                    self.include_device_classes
                ),
                "include_entities": sorted(self.include_entities),
                "exclude_domains": sorted(self.exclude_domains),
                "exclude_areas": sorted(self.exclude_areas),
                "exclude_device_classes": sorted(
                    self.exclude_device_classes
                ),
                "exclude_entities": sorted(self.exclude_entities),
            },
            "entities": entities,
        }
        self._discovery_cache = result
        self._discovery_cached_at = monotonic()
        return result


def public_page_area_resources(client, page, resources):
    """Return a safe ungrouped view when optional Area metadata is unavailable."""
    if not page.get("group_by_area"):
        return False, resources
    try:
        areas = client.get_page_areas(page["id"], {
            resource["entity_id"] for resource in page["resources"]
        })
        return True, [
            {**resource, **areas[assigned["entity_id"]]}
            for resource, assigned in zip(resources, page["resources"])
        ]
    except Exception:
        # Area metadata is optional presentation data. A template, broker, or
        # malformed response failure must never block an authorized page.
        return False, resources


class BrokerHomeAssistantClient(HomeAssistantClient):
    """Credential-free client for the policy-enforcing HA broker."""

    def __init__(
        self,
        broker_url: str,
        broker_token: str,
        *,
        broker_role: str = "guest",
        **policy,
    ):
        super().__init__(base_url=broker_url, token=broker_token, **policy)
        if broker_role not in {"guest", "admin"}:
            raise ValueError("Broker role must be guest or admin")
        self.broker_role = broker_role

    def _request(self, method, path, payload=None):
        data = None
        headers = {
            "X-Broker-Token": self.token,
            "X-Broker-Role": self.broker_role,
            "Accept": "application/json",
        }
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers=headers,
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:  # nosec B310
                body = response.read()
                return json.loads(body.decode("utf-8")) if body else {}
        except HTTPError as error:
            detail = _http_error_detail(error)
            raise HomeAssistantError(
                "Home Assistant broker rejected the request",
                status=error.code,
                detail=detail,
            ) from error
        except URLError as error:
            raise HomeAssistantError(
                "Could not reach Home Assistant broker",
                detail=str(error.reason),
            ) from error
        except (OSError, HTTPException) as error:
            raise HomeAssistantError(
                "Home Assistant broker connection was interrupted",
            ) from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise HomeAssistantError(
                "Home Assistant broker returned invalid JSON",
            ) from error

    def get_camera_image(self, entity_id, *, page_id="", resource_id=""):
        if not page_id or not resource_id:
            raise HomeAssistantError(
                "Broker camera requests require saved policy identifiers"
            )
        data = json.dumps({
            "page_id": page_id,
            "resource_id": resource_id,
        }).encode("utf-8")
        request = Request(
            f"{self.base_url}/v1/camera-image",
            data=data,
            method="POST",
            headers={
                "X-Broker-Token": self.token,
                "X-Broker-Role": self.broker_role,
                "Content-Type": "application/json",
                "Accept": "image/jpeg,image/png,image/webp",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:  # nosec B310
                content_type = response.headers.get_content_type().lower()
                if content_type not in CAMERA_IMAGE_TYPES:
                    raise HomeAssistantError(
                        "Home Assistant broker returned an unsupported camera image"
                    )
                body = response.read(CAMERA_IMAGE_MAX_BYTES + 1)
                if not body or len(body) > CAMERA_IMAGE_MAX_BYTES:
                    raise HomeAssistantError("Camera image is too large")
                return body, content_type
        except HTTPError as error:
            raise HomeAssistantError(
                "Home Assistant broker rejected the request",
                status=error.code,
            ) from error
        except URLError as error:
            raise HomeAssistantError(
                "Could not reach Home Assistant broker",
                detail=str(error.reason),
            ) from error
        except (OSError, HTTPException) as error:
            raise HomeAssistantError(
                "Home Assistant broker connection was interrupted",
            ) from error

    def get_states(self, entity_ids=None):
        if not entity_ids:
            raise HomeAssistantError(
                "Broker state requests require assigned entity IDs"
            )
        result = self._request(
            "POST",
            "/v1/states",
            {"entity_ids": sorted(entity_ids)},
        )
        if not isinstance(result, list):
            raise HomeAssistantError(
                "Home Assistant broker returned an invalid state list"
            )
        return result

    def get_page_areas(self, page_id: str, entity_ids: set[str]) -> dict[str, dict]:
        if not entity_ids:
            return {}
        result = self._request("POST", "/v1/page-areas", {"page_id": page_id})
        if (not isinstance(result, dict) or set(result) != entity_ids
                or any(not isinstance(area, dict)
                       or not isinstance(area.get("area_id"), str)
                       or not isinstance(area.get("area_name"), str)
                       for area in result.values())):
            raise HomeAssistantError("Broker returned invalid Area metadata")
        return result

    def call_service(
        self,
        domain,
        service,
        entity_id,
        service_data=None,
        *,
        page_id="",
        resource_id="",
        action_id="",
        grant_deadline=None,
    ):
        if not page_id or not resource_id or not action_id:
            raise HomeAssistantError(
                "Broker actions require saved policy identifiers"
            )
        return self._request(
            "POST",
            "/v1/page-action",
            {
                "page_id": page_id,
                "resource_id": resource_id,
                "action_id": action_id,
                "parameters": service_data or {},
                **({"grant_deadline": grant_deadline} if grant_deadline is not None else {}),
            },
        )

    def verify_proximity(self, page_id, reading, radius_meters):
        result = self._request(
            "POST",
            "/v1/proximity",
            {"page_id": page_id, "reading": reading},
        )
        if not isinstance(result, dict) or not isinstance(
            result.get("within_range"), bool
        ):
            raise HomeAssistantError(
                "Home Assistant broker returned invalid proximity data"
            )
        return result["within_range"]

    def notification_targets(self):
        return self._request(
            "POST",
            "/v1/notification-targets",
            {},
        ).get("targets", [])

    def send_notification(self, target, title, message):
        return self._request(
            "POST",
            "/v1/send-notification",
            {"target": target, "title": title, "message": message},
        )

    def revoke_guest_sessions(self, page_id, grant_id):
        if self.broker_role != "admin":
            raise HomeAssistantError("Guest session cleanup requires admin authority")
        return self._request(
            "POST", "/v1/revoke-guest-sessions",
            {"page_id": page_id, "grant_id": grant_id},
        )

    def discover_entities(self, *, force=False):
        result = self._request(
            "POST",
            "/v1/discovery",
            {"force": bool(force)},
        )
        if not isinstance(result, dict):
            raise HomeAssistantError(
                "Home Assistant broker returned invalid discovery data"
            )
        if (self.include_areas or self.exclude_areas) and result.get("area_metadata_available") is not True:
            raise HomeAssistantError(
                "Area metadata is unavailable; area-filtered discovery is blocked"
            )
        entities = [
            entity for entity in result["entities"]
            if self.entity_allowed(
                entity["entity_id"], entity["domain"],
                entity.get("device_class", ""), entity.get("area_id", ""),
            )
        ]
        domain_counts = {}
        for entity in entities:
            domain_counts[entity["domain"]] = (
                domain_counts.get(entity["domain"], 0) + 1
            )
        return {
            **result,
            "entities": entities,
            "entity_count": len(entities),
            "domain_count": len(domain_counts),
            "domain_counts": domain_counts,
            "allowed_domains": sorted(domain_counts),
            "policy": {
                "restricted": self.policy_restricted,
                "include_areas": sorted(self.include_areas),
                "include_domains": sorted(self.include_domains),
                "include_device_classes": sorted(self.include_device_classes),
                "include_entities": sorted(self.include_entities),
                "exclude_areas": sorted(self.exclude_areas),
                "exclude_domains": sorted(self.exclude_domains),
                "exclude_device_classes": sorted(self.exclude_device_classes),
                "exclude_entities": sorted(self.exclude_entities),
            },
        }
