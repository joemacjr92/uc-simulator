"""Validation and command helpers for UC button entities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

_BUTTON_STATES = {"ON", "AVAILABLE", "UNAVAILABLE", "UNKNOWN"}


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
class ButtonEntity:
    """Validated runtime representation of a stateless UC button entity."""

    entity_id: str
    name: str
    state: str = "AVAILABLE"

    @classmethod
    def from_definition(cls, definition: dict[str, Any]) -> "ButtonEntity":
        """Create a button from an available-entity definition."""
        if not isinstance(definition, dict):
            raise ValueError("Button entity definition must be an object")
        entity_id = definition.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValueError("Button entity requires a non-empty entity_id")
        if definition.get("entity_type", "button") != "button":
            raise ValueError("Button entity_type must be 'button'")
        name = _localized_name(definition.get("name")) or entity_id
        state = definition.get("state", "AVAILABLE")
        if not isinstance(state, str) or state.upper() not in _BUTTON_STATES:
            raise ValueError(f"Unsupported button state: {state}")
        return cls(entity_id=entity_id, name=name, state=state.upper())

    def update_definition(self, definition: dict[str, Any]) -> None:
        """Refresh static metadata while preserving runtime state."""
        updated = self.from_definition(definition)
        if updated.entity_id != self.entity_id:
            raise ValueError("Updated button definition must retain its entity_id")
        self.name = updated.name

    def update_attributes(self, attributes: dict[str, Any]) -> None:
        """Apply common entity state updates."""
        if not isinstance(attributes, dict):
            raise ValueError("Button attributes must be an object")
        if "state" not in attributes:
            return
        state = attributes["state"]
        if not isinstance(state, str) or state.upper() not in _BUTTON_STATES:
            raise ValueError(f"Unsupported button state: {state}")
        self.state = state.upper()


def build_button_command(entity_id: str) -> dict[str, Any]:
    """Build a validated entity_command payload for pressing a UC button."""
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("Button command requires a non-empty entity_id")
    return {"cmd_id": "push", "entity_id": entity_id, "entity_type": "button"}
