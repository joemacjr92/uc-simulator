"""Unit tests for UC switch entity support."""

import unittest

from switch_entity import SwitchEntity, build_switch_command


class SwitchEntityTests(unittest.TestCase):
    def setUp(self):
        self.definition = {
            "entity_id": "outlet-1",
            "entity_type": "switch",
            "device_class": "outlet",
            "name": {"en": "Media outlet", "de": "Mediensteckdose"},
            "features": ["toggle"],
        }

    def test_definition_metadata_and_default_feature(self):
        entity = SwitchEntity.from_definition(self.definition)
        self.assertEqual(entity.entity_id, "outlet-1")
        self.assertEqual(entity.name, "Media outlet")
        self.assertEqual(entity.device_class, "outlet")
        self.assertEqual(entity.features, ("on_off", "toggle"))
        self.assertTrue(entity.readable)
        self.assertTrue(entity.supports_toggle)
        self.assertEqual(entity.state, "UNKNOWN")

    def test_defaults_and_localized_name_fallback(self):
        entity = SwitchEntity.from_definition({"entity_id": "switch-2", "name": {"fr": "Interrupteur"}})
        self.assertEqual(entity.name, "Interrupteur")
        self.assertEqual(entity.features, ("on_off",))
        self.assertFalse(entity.supports_toggle)

    def test_readable_option_must_be_boolean(self):
        with self.assertRaises(ValueError):
            SwitchEntity.from_definition(self.definition | {"options": {"readable": "false"}})

    def test_write_only_switch(self):
        entity = SwitchEntity.from_definition(self.definition | {"options": {"readable": False}})
        self.assertFalse(entity.readable)
        entity.update_attributes({"state": "ON"})
        self.assertEqual(entity.state, "UNKNOWN")

    def test_invalid_definition_is_rejected(self):
        invalid_definitions = [
            self.definition | {"entity_id": ""},
            self.definition | {"entity_type": "light"},
            self.definition | {"device_class": "unknown"},
            self.definition | {"device_class": []},
            self.definition | {"features": "toggle"},
            self.definition | {"features": ["dim"]},
            self.definition | {"options": []},
        ]
        for definition in invalid_definitions:
            with self.subTest(definition=definition):
                with self.assertRaises(ValueError):
                    SwitchEntity.from_definition(definition)

    def test_state_updates_are_case_insensitive(self):
        entity = SwitchEntity.from_definition(self.definition)
        entity.update_attributes({"state": "on"})
        self.assertEqual(entity.state, "ON")
        entity.update_attributes({"state": "OFF"})
        self.assertEqual(entity.state, "OFF")
        entity.update_attributes({"state": "unavailable"})
        self.assertEqual(entity.state, "UNAVAILABLE")
        entity.update_attributes({"state": "unknown"})
        self.assertEqual(entity.state, "UNKNOWN")

    def test_invalid_state_and_attributes_are_rejected(self):
        entity = SwitchEntity.from_definition(self.definition)
        for state in ("OPEN", None, 1):
            with self.subTest(state=state):
                with self.assertRaises(ValueError):
                    entity.update_attributes({"state": state})
        with self.assertRaises(ValueError):
            entity.update_attributes([])

    def test_definition_update_preserves_runtime_state(self):
        entity = SwitchEntity.from_definition(self.definition)
        entity.update_attributes({"state": "ON"})
        updated = self.definition | {
            "name": {"en": "Updated outlet"},
            "features": [],
            "device_class": "switch",
        }
        entity.update_definition(updated)
        self.assertEqual(entity.name, "Updated outlet")
        self.assertEqual(entity.device_class, "switch")
        self.assertEqual(entity.features, ("on_off",))
        self.assertEqual(entity.state, "ON")

    def test_definition_update_rejects_entity_id_change(self):
        entity = SwitchEntity.from_definition(self.definition)
        with self.assertRaisesRegex(ValueError, "retain its entity_id"):
            entity.update_definition(self.definition | {"entity_id": "outlet-2"})
        self.assertEqual(entity.entity_id, "outlet-1")

    def test_switch_command_payloads(self):
        self.assertEqual(
            build_switch_command("outlet-1", "on"),
            {"cmd_id": "on", "entity_id": "outlet-1", "entity_type": "switch"},
        )
        self.assertEqual(
            build_switch_command("outlet-1", "off"),
            {"cmd_id": "off", "entity_id": "outlet-1", "entity_type": "switch"},
        )
        self.assertEqual(
            build_switch_command("outlet-1", "toggle", supports_toggle=True),
            {"cmd_id": "toggle", "entity_id": "outlet-1", "entity_type": "switch"},
        )

    def test_invalid_switch_commands_are_rejected(self):
        for entity_id, command, supports_toggle in (
            ("", "on", False),
            ("outlet-1", "turn_on", False),
            ("outlet-1", "toggle", False),
            ("outlet-1", None, False),
            ("outlet-1", [], False),
        ):
            with self.subTest(entity_id=entity_id, command=command):
                with self.assertRaises(ValueError):
                    build_switch_command(entity_id, command, supports_toggle=supports_toggle)


if __name__ == "__main__":
    unittest.main()
