"""Unit tests for UC Remote entity support."""

import unittest

from remote_entity import (
    RemoteEntity,
    build_remote_power_command,
    build_remote_send_command,
    build_remote_sequence_command,
)


class RemoteEntityTests(unittest.TestCase):
    def setUp(self):
        self.definition = {
            "entity_id": "remote.symphony",
            "entity_type": "remote",
            "name": {"en": "Symphony OSD Remote", "de": "Symphony OSD-Fernbedienung"},
            "features": ["send_cmd"],
            "options": {
                "simple_commands": [
                    "MENU_OPEN",
                    "MENU_CLOSE",
                    "UP",
                    "DOWN",
                    "LEFT",
                    "RIGHT",
                    "OK",
                    "BACK",
                    "MENU",
                ],
                "button_mapping": [{"button": "DPAD_UP", "short_press": {"cmd_id": "UP"}}],
                "user_interface": {"pages": [{"page_id": "osd", "name": "OSD", "items": []}]},
            },
        }

    def test_definition_and_options(self):
        remote = RemoteEntity.from_definition(self.definition)
        self.assertEqual(remote.entity_id, "remote.symphony")
        self.assertEqual(remote.name, "Symphony OSD Remote")
        self.assertEqual(remote.simple_commands[0], "MENU_OPEN")
        self.assertEqual(remote.state, "UNKNOWN")
        self.assertFalse(remote.supports_power)
        self.assertFalse(remote.supports_toggle)
        self.assertEqual(len(remote.button_mapping), 1)
        self.assertIn("pages", remote.user_interface)

    def test_remote_without_optional_features_is_valid(self):
        remote = RemoteEntity.from_definition(self.definition | {"features": []})
        self.assertEqual(remote.features, ("send_cmd",))
        self.assertTrue(remote.supports_send_cmd)
        self.assertEqual(remote.simple_commands[-1], "MENU")

    def test_simple_commands_preserve_human_readable_identifiers(self):
        commands = ["Mute Toggle", "Mode Dolby Sur", "Seat Shaker Mute Toggle"]
        definition = self.definition | {"options": {"simple_commands": commands}}
        remote = RemoteEntity.from_definition(definition)
        self.assertEqual(remote.simple_commands, tuple(commands))

    def test_power_features_and_state(self):
        definition = self.definition | {
            "features": ["on_off", "toggle"],
            "attributes": {"state": "on"},
        }
        remote = RemoteEntity.from_definition(definition)
        self.assertTrue(remote.supports_power)
        self.assertTrue(remote.supports_toggle)
        self.assertEqual(remote.state, "ON")
        remote.update_attributes({"state": "off"})
        self.assertEqual(remote.state, "OFF")
        self.assertEqual(
            build_remote_power_command(remote.entity_id, "on", remote.features),
            {"cmd_id": "on", "entity_id": "remote.symphony", "entity_type": "remote"},
        )
        self.assertEqual(build_remote_power_command(remote.entity_id, "toggle", remote.features)["cmd_id"], "toggle")

    def test_invalid_definitions(self):
        invalid = (
            self.definition | {"entity_id": ""},
            self.definition | {"entity_type": "button"},
            self.definition | {"features": ["power"]},
            self.definition | {"options": {"simple_commands": "UP"}},
            self.definition | {"options": {"simple_commands": ["send_cmd"]}},
            self.definition | {"options": {"simple_commands": ["UP", "UP"]}},
            self.definition | {"attributes": {"state": "IDLE"}},
        )
        for definition in invalid:
            with self.subTest(definition=definition):
                with self.assertRaises(ValueError):
                    RemoteEntity.from_definition(definition)

    def test_state_updates_and_validation(self):
        remote = RemoteEntity.from_definition(self.definition)
        remote.update_attributes({"state": "unavailable"})
        self.assertEqual(remote.state, "UNAVAILABLE")
        remote.update_attributes({"state": "unknown"})
        self.assertEqual(remote.state, "UNKNOWN")
        for state in ("IDLE", None, 1):
            with self.subTest(state=state):
                with self.assertRaises(ValueError):
                    remote.update_attributes({"state": state})
        with self.assertRaises(ValueError):
            remote.update_attributes([])

    def test_definition_update_preserves_state(self):
        remote = RemoteEntity.from_definition(self.definition)
        remote.update_attributes({"state": "ON"})
        updated = self.definition | {
            "name": {"en": "Updated remote"},
            "options": {"simple_commands": ["POWER", "MENU"]},
        }
        remote.update_definition(updated)
        self.assertEqual(remote.name, "Updated remote")
        self.assertEqual(remote.simple_commands, ("POWER", "MENU"))
        self.assertEqual(remote.state, "ON")

    def test_send_command_payload_and_parameters(self):
        self.assertEqual(
            build_remote_send_command("remote.symphony", "UP"),
            {
                "cmd_id": "send_cmd",
                "entity_id": "remote.symphony",
                "entity_type": "remote",
                "params": {"command": "UP"},
            },
        )
        self.assertEqual(
            build_remote_send_command("remote.symphony", "VOLUME_DOWN", repeat=5, delay=100, hold=250)["params"],
            {"command": "VOLUME_DOWN", "repeat": 5, "delay": 100, "hold": 250},
        )

    def test_send_and_sequence_payloads_preserve_human_readable_commands(self):
        command = "Seat Shaker Mute Toggle"
        self.assertEqual(
            build_remote_send_command("remote.htp1", command)["params"]["command"],
            command,
        )
        sequence = ["Mute Toggle", "Mode Dolby Sur"]
        self.assertEqual(
            build_remote_sequence_command("remote.htp1", sequence)["params"]["sequence"],
            sequence,
        )

    def test_sequence_payload(self):
        self.assertEqual(
            build_remote_sequence_command("remote.symphony", ["MENU_OPEN", "DOWN", "OK"], delay=200),
            {
                "cmd_id": "send_cmd_sequence",
                "entity_id": "remote.symphony",
                "entity_type": "remote",
                "params": {"sequence": ["MENU_OPEN", "DOWN", "OK"], "delay": 200},
            },
        )

    def test_invalid_command_parameters(self):
        for command in ("", "   ", None):
            with self.subTest(command=command):
                with self.assertRaises(ValueError):
                    build_remote_send_command("remote.symphony", command)
        for field, value in (("repeat", -1), ("repeat", 101), ("delay", 10001), ("hold", True), ("delay", 1.5)):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    build_remote_send_command("remote.symphony", "UP", **{field: value})
        with self.assertRaises(ValueError):
            build_remote_sequence_command("remote.symphony", [])
        with self.assertRaises(ValueError):
            build_remote_sequence_command("remote.symphony", ["UP", ""])

    def test_power_command_requires_advertised_feature(self):
        with self.assertRaises(ValueError):
            build_remote_power_command("remote.symphony", "on", [])
        with self.assertRaises(ValueError):
            build_remote_power_command("remote.symphony", "toggle", ["on_off"])


if __name__ == "__main__":
    unittest.main()
