"""Unit tests for UC button entity support."""

import unittest

from button_entity import ButtonEntity, build_button_command


class ButtonEntityTests(unittest.TestCase):
    def setUp(self):
        self.definition = {
            "entity_id": "button.compare",
            "entity_type": "button",
            "name": {"en": "Compare", "de": "Vergleichen"},
        }

    def test_definition_and_localized_name(self):
        button = ButtonEntity.from_definition(self.definition)
        self.assertEqual(button.entity_id, "button.compare")
        self.assertEqual(button.name, "Compare")
        self.assertEqual(button.state, "AVAILABLE")

    def test_name_fallback(self):
        button = ButtonEntity.from_definition({"entity_id": "button.other", "name": {"fr": "Autre"}})
        self.assertEqual(button.name, "Autre")

    def test_invalid_definitions(self):
        for definition in (
            self.definition | {"entity_id": ""},
            self.definition | {"entity_type": "switch"},
            self.definition | {"state": "OFF"},
            [],
        ):
            with self.subTest(definition=definition):
                with self.assertRaises(ValueError):
                    ButtonEntity.from_definition(definition)

    def test_state_updates(self):
        button = ButtonEntity.from_definition(self.definition)
        button.update_attributes({"state": "ON"})
        self.assertEqual(button.state, "ON")
        button.update_attributes({"state": "unavailable"})
        self.assertEqual(button.state, "UNAVAILABLE")
        button.update_attributes({"state": "unknown"})
        self.assertEqual(button.state, "UNKNOWN")

    def test_invalid_state_and_attributes(self):
        button = ButtonEntity.from_definition(self.definition)
        for state in ("OFF", None, 1):
            with self.subTest(state=state):
                with self.assertRaises(ValueError):
                    button.update_attributes({"state": state})
        with self.assertRaises(ValueError):
            button.update_attributes([])

    def test_definition_update_preserves_state(self):
        button = ButtonEntity.from_definition(self.definition)
        button.update_attributes({"state": "UNAVAILABLE"})
        button.update_definition(self.definition | {"name": {"en": "Compare VP"}})
        self.assertEqual(button.name, "Compare VP")
        self.assertEqual(button.state, "UNAVAILABLE")

    def test_definition_update_rejects_entity_id_change(self):
        button = ButtonEntity.from_definition(self.definition)
        with self.assertRaisesRegex(ValueError, "retain its entity_id"):
            button.update_definition(self.definition | {"entity_id": "button.other"})
        self.assertEqual(button.entity_id, "button.compare")

    def test_push_command(self):
        self.assertEqual(
            build_button_command("button.compare"),
            {"cmd_id": "push", "entity_id": "button.compare", "entity_type": "button"},
        )

    def test_invalid_button_command(self):
        for entity_id in ("", None, []):
            with self.subTest(entity_id=entity_id):
                with self.assertRaises(ValueError):
                    build_button_command(entity_id)


if __name__ == "__main__":
    unittest.main()
