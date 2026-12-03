"""Saved-page action validation and dispatch for administrative preview."""

import json
import math

from ha import HomeAssistantError, validate_action_state


def _matches_step(value, minimum, maximum, step):
    if math.isclose(value, maximum, abs_tol=1e-7):
        return True
    offset = (value - minimum) / step
    return math.isclose(offset, round(offset), abs_tol=1e-7)


def execute_public_action(
    handler,
    ha_client,
    page,
    resource_id,
    action_id,
    payload,
    normalize_capabilities,
    audit,
):
    if not handler._require_proximity(page, payload):
        return
    payload = {
        key: value
        for key, value in payload.items()
        if key != "proximity"
    }
    resource = next(
        (
            item
            for item in page["resources"]
            if item["id"] == resource_id
        ),
        None,
    )

    if resource is None:
        handler._send_json(404, {"error": "Resource not found"})
        return

    action = next(
        (
            item
            for item in resource["actions"]
            if item["id"] == action_id
        ),
        None,
    )

    if action is None:
        handler._send_json(404, {"error": "Action not permitted"})
        return

    # Sensors are deliberately read-only.  Their synthetic "view" action
    # exists only so an administrator can include them on a page.
    if resource["domain"] == "sensor" or action["service"] == "view":
        handler._send_json(403, {"error": "This resource is read-only"})
        return

    service_data = {}
    try:
        state = validate_action_state(
            resource["domain"], action["service"], resource["entity_id"],
            ha_client.get_states({resource["entity_id"]}),
        )
    except HomeAssistantError as error:
        handler._send_ha_error(error)
        return

    # Only accept tightly-scoped parameters for approved climate actions.
    # The client can never choose an entity, domain, or arbitrary service.
    if resource["domain"] == "climate":
        attributes = state.get("attributes") or {}
        capabilities = normalize_capabilities(
            "climate",
            state.get("state"),
            attributes,
            {item["service"] for item in resource["actions"]},
        ).get("climate", {})

        if action["service"] == "set_temperature":
            try:
                temperature = float(payload.get("temperature"))
            except (TypeError, ValueError):
                handler._send_json(400, {"error": "A numeric temperature is required"})
                return
            if not math.isfinite(temperature):
                handler._send_json(400, {"error": "A finite temperature is required"})
                return

            temperature_capability = capabilities.get("temperature")
            if not temperature_capability:
                handler._send_json(
                    409,
                    {"error": "Temperature control is not currently available"},
                )
                return
            minimum = temperature_capability["min"]
            maximum = temperature_capability["max"]
            step = temperature_capability["step"]
            if temperature < minimum or temperature > maximum:
                handler._send_json(
                    400,
                    {"error": f"Temperature must be between {minimum:g} and {maximum:g}"},
                )
                return
            if not _matches_step(temperature, minimum, maximum, step):
                handler._send_json(
                    400,
                    {"error": f"Temperature must use a step of {step:g}"},
                )
                return
            service_data["temperature"] = temperature

        elif action["service"] == "set_hvac_mode":
            hvac_mode = str(payload.get("hvac_mode", "")).strip()
            allowed_modes = capabilities.get("hvac_modes") or []
            if hvac_mode not in allowed_modes:
                handler._send_json(400, {"error": "Unsupported HVAC mode"})
                return
            service_data["hvac_mode"] = hvac_mode

    elif resource["domain"] in {"number", "input_number"}:
        try:
            value = float(payload.get("value"))
        except (TypeError, ValueError):
            handler._send_json(400, {"error": "A numeric value is required"})
            return
        if not math.isfinite(value):
            handler._send_json(400, {"error": "A finite value is required"})
            return
        attributes = state.get("attributes") or {}
        capability = normalize_capabilities(
            resource["domain"],
            state.get("state"),
            attributes,
            {item["service"] for item in resource["actions"]},
        ).get("number")
        if not capability:
            handler._send_json(
                409,
                {"error": "Value control is not currently available"},
            )
            return
        minimum = capability["min"]
        maximum = capability["max"]
        step = capability["step"]
        if value < minimum or value > maximum:
            handler._send_json(
                400,
                {"error": f"Value must be between {minimum:g} and {maximum:g}"},
            )
            return
        if not _matches_step(value, minimum, maximum, step):
            handler._send_json(
                400,
                {"error": f"Value must use a step of {step:g}"},
            )
            return
        service_data["value"] = value

    elif resource["domain"] in {"select", "input_select"}:
        option = str(payload.get("option", "")).strip()
        capability = normalize_capabilities(
            resource["domain"],
            state.get("state"),
            state.get("attributes") or {},
            {item["service"] for item in resource["actions"]},
        ).get("select")
        if not capability or option not in capability["options"]:
            handler._send_json(400, {"error": "Unsupported option"})
            return
        service_data["option"] = option

    elif resource["domain"] == "fan" and action["service"] == "set_percentage":
        try:
            percentage = int(payload.get("percentage"))
        except (TypeError, ValueError, OverflowError):
            handler._send_json(400, {"error": "A percentage is required"})
            return
        capability = normalize_capabilities(
            "fan",
            state.get("state"),
            state.get("attributes") or {},
            {item["service"] for item in resource["actions"]},
        ).get("fan_percentage")
        allowed_values = capability.get("values", []) if capability else []
        if percentage not in allowed_values:
            handler._send_json(
                400,
                {"error": "Unsupported fan percentage"},
            )
            return
        service_data["percentage"] = percentage

    elif resource["domain"] == "light" and action["service"] == "turn_on":
        if "brightness_pct" in payload:
            try:
                brightness = int(payload["brightness_pct"])
            except (TypeError, ValueError, OverflowError):
                handler._send_json(400, {"error": "A brightness percentage is required"})
                return
            if brightness < 1 or brightness > 100:
                handler._send_json(
                    400,
                    {"error": "Brightness must be between 1 and 100"},
                )
                return
            service_data["brightness_pct"] = brightness

    elif resource["domain"] == "media_player" and action["service"] == "volume_set":
        try:
            volume = float(payload.get("volume_level"))
        except (TypeError, ValueError):
            handler._send_json(400, {"error": "A volume level is required"})
            return
        if not math.isfinite(volume):
            handler._send_json(400, {"error": "A finite volume level is required"})
            return
        if volume < 0 or volume > 1:
            handler._send_json(400, {"error": "Volume must be between 0 and 1"})
            return
        service_data["volume_level"] = volume

    elif resource["domain"] == "media_player" and action["service"] in {"turn_on", "turn_off"}:
        if payload:
            handler._send_json(400, {"error": "This action takes no parameters"})
            return

    elif resource["domain"] == "media_player" and action["service"] == "volume_mute":
        if set(payload) != {"is_volume_muted"} or type(payload["is_volume_muted"]) is not bool:
            handler._send_json(400, {"error": "A boolean mute setting is required"})
            return
        service_data["is_volume_muted"] = payload["is_volume_muted"]

    elif resource["domain"] == "media_player" and action["service"] == "select_source":
        capability = normalize_capabilities(
            "media_player",
            state.get("state"),
            state.get("attributes") or {},
            {item["service"] for item in resource["actions"]},
        ).get("source", {})
        source = payload.get("source")
        if set(payload) != {"source"} or type(source) is not str or source not in capability.get("options", []):
            handler._send_json(400, {"error": "Unsupported media source"})
            return
        service_data["source"] = source

    elif resource["domain"] == "media_player" and payload:
        handler._send_json(400, {"error": "This action takes no parameters"})

    try:
        deadline = getattr(handler, "action_deadline", None)
        if deadline:
            from ha import validate_dispatch_deadline
            validate_dispatch_deadline(deadline)
        ha_client.call_service(
            resource["domain"],
            action["service"],
            resource["entity_id"],
            service_data,
            page_id=page["id"],
            resource_id=resource_id,
            action_id=action_id,
            **({"grant_deadline": deadline} if deadline else {}),
        )
    except HomeAssistantError as error:
        if (resource["domain"] == "remote"
                and str(error) == "Home Assistant broker rejected the request"):
            try:
                broker_error = json.loads(error.detail or "")
            except (TypeError, ValueError):
                broker_error = {}
            ha_status = broker_error.get("ha_status") if isinstance(broker_error, dict) else None
            if type(ha_status) is int and 400 <= ha_status <= 599:
                message = (f"Home Assistant rejected this remote command (HTTP {ha_status}). "
                           "Check the selected Remote integration and Home Assistant logs.")
            elif error.status == 502:
                message = ("Home Assistant could not send this remote command. "
                           "Check the selected Remote integration and Home Assistant logs.")
            else:
                message = f"Access Pages blocked this remote command (HTTP {error.status})."
            handler._send_json(502, {"error": message})
            return
        handler._send_ha_error(error)
        return

    grant_id = getattr(handler, "active_grant", {}).get("id", "preview")
    audit(
        "action_executed",
        page_id=page["id"],
        grant_id=grant_id,
        resource_id=resource_id,
        entity_id=resource["entity_id"],
        action_id=action_id,
        client_ip=handler.client_address[0],
    )
    handler._send_json(
        200,
        {
            "success": True,
            "page": page["id"],
            "resource": resource_id,
            "action": action_id,
        },
    )
