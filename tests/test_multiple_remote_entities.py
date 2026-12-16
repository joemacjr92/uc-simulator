"""Regression tests for rendering and dispatching multiple Remote entities."""

import asyncio
import os
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import patch

# test_driver resolves its default interface address at import time. Keep the
# test isolated from host networking while importing the simulator UI code.
os.environ.setdefault("UC_INTEGRATION_INTERFACE", "127.0.0.1")

class FakeSocket:
    """Avoid opening a real network socket during test_driver import."""

    def __init__(self, *_args, **_kwargs):
        pass

    def connect(self, _address):
        pass

    def getsockname(self):
        return ("127.0.0.1", 0)

    def close(self):
        pass


with patch("socket.socket", FakeSocket):
    import test_driver

from remote_entity import RemoteEntity


class FakeWidget:
    """Small Tk widget double for exercising RemoteInterface.set_remote."""

    def __init__(self, master=None, **kwargs):
        self.master = master
        self.kwargs = dict(kwargs)
        self.children = []
        if master is not None and hasattr(master, "children"):
            master.children.append(self)

    def grid(self, **_kwargs):
        pass

    def configure(self, **kwargs):
        self.kwargs.update(kwargs)

    def winfo_children(self):
        return list(self.children)

    def destroy(self):
        if self.master is not None and hasattr(self.master, "children") and self in self.master.children:
            self.master.children.remove(self)


class MultipleRemoteUiTests(unittest.TestCase):
    """Each discovered Remote must get its own controls and command target."""

    def setUp(self):
        self.first = RemoteEntity.from_definition(
            {
                "entity_id": "remote.symphony_basement",
                "entity_type": "remote",
                "name": {"en": "Basement Symphony"},
                "options": {"simple_commands": ["UP", "OK"]},
            }
        )
        self.second = RemoteEntity.from_definition(
            {
                "entity_id": "remote.symphony_living_room",
                "entity_type": "remote",
                "name": {"en": "Living Room Symphony"},
                "options": {"simple_commands": ["DASHBOARD_OPEN", "BACK"]},
            }
        )

        self.interface = test_driver.RemoteInterface.__new__(test_driver.RemoteInterface)
        self.interface._left_frame = FakeWidget()
        self.interface._row = 0
        self.interface._remotes = {}
        self.interface._worker = SimpleNamespace(
            _remotes={self.first.entity_id: self.first, self.second.entity_id: self.second},
            _loop=object(),
        )
        self.interface.update = lambda: None
        self.sent_commands = []

        async def capture_command(command):
            self.sent_commands.append(command)

        self.interface.send_command = capture_command

    def test_two_remote_panels_and_buttons_dispatch_to_their_own_entity(self):
        with patch.multiple(
            test_driver.ttk,
            Label=FakeWidget,
            Frame=FakeWidget,
            Entry=FakeWidget,
            Button=FakeWidget,
        ):
            self.interface.set_remote(self.first.entity_id, self.first)
            self.interface.set_remote(self.second.entity_id, self.second)

            # Each entity gets an independent panel and its own advertised buttons.
            self.assertEqual(
                set(self.interface._remotes),
                {self.first.entity_id, self.second.entity_id},
            )
            first_buttons = self.interface._remotes[self.first.entity_id]["commands"].winfo_children()
            second_buttons = self.interface._remotes[self.second.entity_id]["commands"].winfo_children()
            self.assertEqual([button.kwargs["text"] for button in first_buttons], ["UP", "OK"])
            self.assertEqual(
                [button.kwargs["text"] for button in second_buttons],
                ["DASHBOARD_OPEN", "BACK"],
            )

            # Invoke a button belonging to the second panel and verify its entity ID
            # is retained by the callback rather than using the first/selected Remote.
            with patch(
                "test_driver.asyncio.run_coroutine_threadsafe",
                side_effect=lambda coroutine, _loop: asyncio.run(coroutine),
            ):
                second_buttons[0].kwargs["command"]()

        self.assertEqual(
            self.sent_commands,
            [
                {
                    "cmd_id": "send_cmd",
                    "entity_id": "remote.symphony_living_room",
                    "entity_type": "remote",
                    "params": {"command": "DASHBOARD_OPEN"},
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
