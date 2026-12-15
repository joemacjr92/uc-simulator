"""Validation and command helpers for UC switch entities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


_SWITCH_STATES = {"ON", "OFF", "UNAVAILABLE", "UNKNOWN"}
_DEVICE_CLASSES = {"outlet", "switch"}


def _localized_name(name: Any) -> str | None:
    """Return an English name when available, otherwise the first translation."""
    if isinstance(name, str):
        return name or None
    if not isinstance(name, dict) or not name:
        return None
    if name.get("en"):
        return name["en"]
    for language, value in name.items():
        if language.startswith("en_") and value:
            return value
    return next((value for value in name.values() if value), None)


@dataclass
class SwitchEntity:
    """Validated runtime representation of a UC switch entity."""

    entity_id: str
    name: str
    device_class: str | None
    features: tuple[str, ...]
    readable: bool = True
    state: str = "UNKNOWN"

    @classmethod
    def from_definition(cls, definition: dict[str, Any]) -> "SwitchEntity":
        """Create a switch from an available-entity definition."""
        if not isinstance(definition, dict):
            raise ValueError("Switch entity definition must be an object")
        entity_id = definition.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValueError("Switch entity requires a non-empty entity_id")
        entity_type = definition.get("entity_type", "switch")
        if entity_type != "switch":
            raise ValueError("Switch entity_type must be 'switch'")

        name = _localized_name(definition.get("name")) or entity_id
        device_class = definition.get("device_class")
        if device_class is not None and (not isinstance(device_class, str) or device_class not in _DEVICE_CLASSES):
            raise ValueError(f"Unsupported switch device class: {device_class}")

        features = definition.get("features", [])
        if not isinstance(features, list) or any(not isinstance(item, str) for item in features):
            raise ValueError("Switch features must be a list of strings")
        unsupported = set(features) - {"on_off", "toggle"}
        if unsupported:
            raise ValueError(f"Unsupported switch features: {', '.join(sorted(unsupported))}")

        options = definition.get("options", {})
        if not isinstance(options, dict):
            raise ValueError("Switch options must be an object")
        readable = options.get("readable", True)
        if not isinstance(readable, bool):
            raise ValueError("Switch readable option must be a boolean")

        return cls(
            entity_id=entity_id,
            name=name,
            device_class=device_class,
            features=tuple(dict.fromkeys(("on_off", *features))),
            readable=readable,
        )

    @property
    def supports_toggle(self) -> bool:
        """Whether the integration explicitly supports the toggle command."""
        return "toggle" in self.features

    def update_definition(self, definition: dict[str, Any]) -> None:
        """Refresh static metadata while preserving the current runtime state."""
        updated = self.from_definition(definition)
        if updated.entity_id != self.entity_id:
            raise ValueError("Updated switch definition must retain its entity_id")
        self.name = updated.name
        self.device_class = updated.device_class
        self.features = updated.features
        self.readable = updated.readable
        if not self.readable:
            self.state = "UNKNOWN"

    def update_attributes(self, attributes: dict[str, Any]) -> None:
        """Apply a switch state update from entity_states/entity_change."""
        if not isinstance(attributes, dict):
            raise ValueError("Switch attributes must be an object")
        if "state" not in attributes or not self.readable:
            return
        value = attributes["state"]
        if not isinstance(value, str):
            raise ValueError("Switch state must be a string")
        normalized = value.upper()
        if normalized not in _SWITCH_STATES:
            raise ValueError(f"Unsupported switch state: {value}")
        self.state = normalized


def build_switch_command(entity_id: str, cmd_id: str, *, supports_toggle: bool = False) -> dict[str, Any]:
    """Build a validated entity_command payload for a UC switch."""
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("Switch command requires a non-empty entity_id")
    if not isinstance(cmd_id, str) or cmd_id not in {"on", "off", "toggle"}:
        raise ValueError(f"Unsupported switch command: {cmd_id}")
    if cmd_id == "toggle" and not supports_toggle:
        raise ValueError("This switch does not advertise the toggle feature")
    return {
        "cmd_id": cmd_id,
        "entity_id": entity_id,
        "entity_type": "switch",
    }
