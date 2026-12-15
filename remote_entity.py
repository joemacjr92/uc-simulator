"""Validation and command helpers for UC Remote entities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


REMOTE_STATES = {"ON", "OFF", "UNAVAILABLE", "UNKNOWN"}
REMOTE_FEATURES = {"send_cmd", "on_off", "toggle"}
RESERVED_COMMANDS = {"on", "off", "toggle", "send_cmd", "send_cmd_sequence"}
MAX_COMMAND_LENGTH = 20
MAX_REPEAT = 100
MAX_DELAY_MS = 10_000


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


def _validate_command(command: Any) -> str:
    """Validate a simple/free-text Remote command name against UC constraints."""
    if not isinstance(command, str) or not command:
        raise ValueError("Remote command must be a non-empty string")
    if len(command) > MAX_COMMAND_LENGTH:
        raise ValueError(f"Remote command must be at most {MAX_COMMAND_LENGTH} characters")
    if any(character.isspace() for character in command):
        raise ValueError("Remote command must not contain whitespace")
    if command.lower() in RESERVED_COMMANDS:
        raise ValueError(f"'{command}' is a reserved Remote command")
    return command


def _validate_optional_integer(value: Any, field: str, minimum: int, maximum: int) -> int | None:
    """Validate an optional integer command parameter."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"Remote {field} must be an integer from {minimum} to {maximum}")
    return value


@dataclass
class RemoteEntity:
    """Validated runtime representation of a UC Remote entity."""

    entity_id: str
    name: str
    simple_commands: tuple[str, ...] = ()
    features: tuple[str, ...] = ()
    state: str = "UNKNOWN"
    button_mapping: tuple[dict[str, Any], ...] = ()
    user_interface: dict[str, Any] | None = None

    @classmethod
    def from_definition(cls, definition: dict[str, Any]) -> "RemoteEntity":
        """Create and validate a Remote from an available-entity definition."""
        if not isinstance(definition, dict):
            raise ValueError("Remote entity definition must be an object")
        entity_id = definition.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValueError("Remote entity requires a non-empty entity_id")
        if definition.get("entity_type", "remote") != "remote":
            raise ValueError("Remote entity_type must be 'remote'")

        options = definition.get("options", {})
        if options is None:
            options = {}
        if not isinstance(options, dict):
            raise ValueError("Remote entity options must be an object")

        commands = options.get("simple_commands", [])
        if commands is None:
            commands = []
        if not isinstance(commands, list):
            raise ValueError("Remote simple_commands must be a list")
        normalized_commands = tuple(_validate_command(command) for command in commands)
        if len(set(normalized_commands)) != len(normalized_commands):
            raise ValueError("Remote simple_commands must not contain duplicates")

        features = definition.get("features", [])
        if features is None:
            features = []
        if not isinstance(features, list) or any(not isinstance(feature, str) for feature in features):
            raise ValueError("Remote features must be a list of strings")
        unknown_features = set(features) - REMOTE_FEATURES
        if unknown_features:
            raise ValueError(f"Unsupported Remote features: {', '.join(sorted(unknown_features))}")

        attributes = definition.get("attributes", {})
        if attributes is None:
            attributes = {}
        if not isinstance(attributes, dict):
            raise ValueError("Remote entity attributes must be an object")
        state = attributes.get("state", definition.get("state", "UNKNOWN"))
        if not isinstance(state, str) or state.upper() not in REMOTE_STATES:
            raise ValueError(f"Unsupported Remote state: {state}")

        button_mapping = options.get("button_mapping", [])
        if button_mapping is None:
            button_mapping = []
        if not isinstance(button_mapping, list) or any(not isinstance(item, dict) for item in button_mapping):
            raise ValueError("Remote button_mapping must be a list of objects")

        user_interface = options.get("user_interface", {})
        if user_interface is None:
            user_interface = {}
        if not isinstance(user_interface, dict):
            raise ValueError("Remote user_interface must be an object")

        return cls(
            entity_id=entity_id,
            name=_localized_name(definition.get("name")) or entity_id,
            simple_commands=normalized_commands,
            features=tuple(dict.fromkeys(["send_cmd", *features])),
            state=state.upper(),
            button_mapping=tuple(button_mapping),
            user_interface=user_interface,
        )

    @property
    def supports_send_cmd(self) -> bool:
        """The send_cmd feature is always available on a Remote entity."""
        return True

    @property
    def supports_power(self) -> bool:
        """Whether the Remote advertises the optional on/off feature."""
        return "on_off" in self.features

    @property
    def supports_toggle(self) -> bool:
        """Whether the Remote advertises the optional toggle feature."""
        return "toggle" in self.features

    def update_definition(self, definition: dict[str, Any]) -> None:
        """Refresh static metadata while preserving current state unless supplied."""
        if not isinstance(definition, dict) or definition.get("entity_id") != self.entity_id:
            raise ValueError("Updated Remote definition must retain its entity_id")
        updated = self.from_definition(definition)
        self.name = updated.name
        self.simple_commands = updated.simple_commands
        self.features = updated.features
        self.button_mapping = updated.button_mapping
        self.user_interface = updated.user_interface
        attributes = definition.get("attributes", {})
        if attributes is None:
            attributes = {}
        if not isinstance(attributes, dict):
            raise ValueError("Remote entity attributes must be an object")
        if "state" in attributes or "state" in definition:
            self.state = updated.state

    def update_attributes(self, attributes: dict[str, Any]) -> None:
        """Apply Remote entity state changes."""
        if not isinstance(attributes, dict):
            raise ValueError("Remote attributes must be an object")
        if "state" not in attributes:
            return
        state = attributes["state"]
        if not isinstance(state, str) or state.upper() not in REMOTE_STATES:
            raise ValueError(f"Unsupported Remote state: {state}")
        self.state = state.upper()


def build_remote_send_command(
    entity_id: str,
    command: str,
    repeat: int | None = None,
    delay: int | None = None,
    hold: int | None = None,
) -> dict[str, Any]:
    """Build a validated Integration-API send_cmd payload."""
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("Remote command requires a non-empty entity_id")
    params: dict[str, Any] = {"command": _validate_command(command)}
    for field, value, minimum, maximum in (
        ("repeat", repeat, 0, MAX_REPEAT),
        ("delay", delay, 0, MAX_DELAY_MS),
        ("hold", hold, 0, MAX_DELAY_MS),
    ):
        validated = _validate_optional_integer(value, field, minimum, maximum)
        if validated is not None:
            params[field] = validated
    return {"cmd_id": "send_cmd", "entity_id": entity_id, "entity_type": "remote", "params": params}


def build_remote_sequence_command(
    entity_id: str,
    sequence: list[str],
    repeat: int | None = None,
    delay: int | None = None,
    hold: int | None = None,
) -> dict[str, Any]:
    """Build a validated Integration-API send_cmd_sequence payload."""
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("Remote sequence requires a non-empty entity_id")
    if not isinstance(sequence, list) or not sequence:
        raise ValueError("Remote sequence must be a non-empty list of commands")
    params: dict[str, Any] = {"sequence": [_validate_command(command) for command in sequence]}
    for field, value, minimum, maximum in (
        ("repeat", repeat, 0, MAX_REPEAT),
        ("delay", delay, 0, MAX_DELAY_MS),
        ("hold", hold, 0, MAX_DELAY_MS),
    ):
        validated = _validate_optional_integer(value, field, minimum, maximum)
        if validated is not None:
            params[field] = validated
    return {"cmd_id": "send_cmd_sequence", "entity_id": entity_id, "entity_type": "remote", "params": params}


def build_remote_power_command(entity_id: str, command: str, features: tuple[str, ...] | list[str]) -> dict[str, Any]:
    """Build a validated on/off/toggle payload only when the feature is advertised."""
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("Remote power command requires a non-empty entity_id")
    if not isinstance(command, str):
        raise ValueError("Remote power command must be text")
    if not isinstance(features, (list, tuple)) or any(not isinstance(feature, str) for feature in features):
        raise ValueError("Remote features must be a list or tuple of strings")
    if command in {"on", "off"} and "on_off" in features:
        pass
    elif command == "toggle" and "toggle" in features:
        pass
    else:
        raise ValueError(f"Remote does not advertise support for '{command}'")
    return {"cmd_id": command, "entity_id": entity_id, "entity_type": "remote"}
