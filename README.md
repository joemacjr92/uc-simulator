# Simulator for UC integration drivers

This project simulates the Unfolded Circle Remote's WebSocket communication with integration drivers. It lets you:

- Launch the integration setup flow and enter configuration values.
- Inspect entities exposed by configured integrations, including media players, buttons, sensors, selects, switches, numbers and remotes.
- Observe real-time media-player, button, sensor, select, switch, number and remote updates.
- Send Button commands (push), Switch commands (on, off and advertised toggle), and Remote commands.
- Select between multiple exposed media players.
- Send media-player commands and Number commands (set value, increment and decrement).
- Test Number custom step values and transition durations.
- Test Remote simple commands, optional power commands, and command sequences.
- Browse and search media with pagination.

Button entity support follows the UC Button specification, including stateless `push` commands, initial discovery, dynamic availability, and common availability states.

Switch entity support follows the UC Switch specification, including:

- The default `on_off` feature and optional `toggle` feature.
- Readable and write-only switches, supported device classes and common unavailable/unknown states.
- Validated `on`, `off` and advertised `toggle` command payloads.
- Initial discovery, updated definitions and real-time state changes.

Number entity support follows the UC Number specification, including:

- Numeric bounds, step size and decimal precision.
- All documented Number device classes and default units.
- `auto`, `slider` and `stepper` display-mode behavior.
- A simulator-local display selector to switch between Auto, Slider and Stepper when bounds permit; slider release sends one `set_value` command.
- Readable and write-only values.
- Optional transition support and `set_value` duration.
- Validation of entity definitions, state updates and command parameters.
- Updated Number definitions through the `entity_available` event.

Remote entity support models the behavior needed to test real UC integrations, including:

- Default `send_cmd` support and optional `on_off` / `toggle` features.
- Definition-driven buttons for the advertised `simple_commands`.
- Exact preservation of integration-defined command strings, including spaces and names longer than 20 characters. This intentionally accommodates existing integrations accepted by the physical Remote, even where they exceed documented naming restrictions.
- Optional physical button mapping and default user-interface metadata.
- `send_cmd` and `send_cmd_sequence` payloads with optional repeat, delay and hold parameters.
- Initial discovery, dynamic `entity_available` updates, subscriptions and state changes.
- Validation of non-empty command values, reserved simple-command identifiers, duplicate names, parameter ranges, definitions and Remote states.

Run your integration driver first, then start the simulator:

```bash
python test_driver.py
```

Set `UC_INTEGRATION_INTERFACE` and `UC_INTEGRATION_HTTP_PORT` to the IP address and port of the running integration driver. For example:

```bash
export UC_INTEGRATION_INTERFACE=192.168.1.60
export UC_INTEGRATION_HTTP_PORT=9090
```

Install dependencies first if needed:

```bash
python -m pip install -r requirements.txt
```

## Versioning

We use [SemVer](http://semver.org/) for versioning. For the versions available, see the
[tags and releases in this repository](https://github.com/albaintor/integration-kodi/releases).

## Changelog

The major changes found in each new release are listed in the [changelog](CHANGELOG.md)
and under the GitHub [releases](https://github.com/albaintor/integration-kodi/releases).

## Contributions

Please read our [contribution guidelines](CONTRIBUTING.md) before opening a pull request.

## License

This project is licensed under the [**Mozilla Public License 2.0**](https://choosealicense.com/licenses/mpl-2.0/).
See the [LICENSE](LICENSE) file for details.

## Web View entity support

Web View entities follow the UC Web View Integration-API definition. The simulator validates the URL and supported options, displays the entity and its state, and handles updated definitions through `entity_available` and state updates through `entity_change`.

Use **Open Web View** to open the integration-provided URL in a separate embedded browser window owned by the simulator. The initial preview window is 480 × 800 pixels in portrait orientation to approximate the Remote's screen dimensions. Only one preview process is launched per entity; clicking the button again while that preview is open does not create duplicates. Closing the preview allows it to be opened again.

The embedded preview uses pywebview (Edge WebView2 on Windows where available) in a separate process so its native browser event loop does not interfere with the simulator's Tkinter interface. Install it with the other dependencies using `python -m pip install -r requirements.txt`. Windows systems need the Microsoft Edge WebView2 Runtime.

The preview loads the entity URL directly; it does not send commands to the integration driver. It does not yet reproduce the Remote's Web View authentication/cookie injection, physical-button handling, or `window.deviceHost` device-state API. Use a Remote check for final browser compatibility.

The simulator never displays or logs Web View passwords, bearer tokens, header values or cookie values. Supported Web View options are validated before an entity is displayed.

For pages that use the Web View `device_api` option, Unfolded Circle also publishes a separate [Device API simulator](https://github.com/unfoldedcircle/core-api/tree/main/tools/device-api-simulator). It provides the `window.deviceHost`, battery, display and standby APIs in a desktop browser. It requires Node.js 18 or newer and can be run with `npm install` followed by `npm run dev` in that tool's directory. The simulator's browser preview does not currently bundle or launch this separate tool automatically.

