# UC Simulator — Project Reference

_Last reviewed: 2026-12-15_

## Purpose

This document is the durable starting point for future work on the Unfolded Circle (UC) integration simulator. It records the verified GitHub state, current capabilities, branch relationships, validation boundaries, and operating rules.

Repository: https://github.com/joemacjr92/uc-simulator

## Repository state at review

Verified live branch heads:

| Branch | Head | Meaning at review |
|---|---|---|
| `main` | `aa8c50a41ea38d85e971c6f0eeece3a3b92dd238` | Current runtime baseline |
| `feature-validation` | `aa8c50a41ea38d85e971c6f0eeece3a3b92dd238` | Identical to `main` |
| `feature/webview-entity-support` | `184ad6bc350c0f9e2b79a749a0f2dc5b41518e37` | Older, diverged Web View implementation branch |
| `pr/number-entity-support-squashed` | `ffe424270763360f1496017d6802796846baf817` | Historical feature branch |

There was no `tests-and-docs` branch when this reference was prepared. It has now been created from the verified `main` head above, and this document is its first documentation commit. No runtime branch was changed.

### Important branch divergence

The GitHub compare endpoint reports `feature/webview-entity-support` versus `main` as diverged: 19 commits ahead and 56 behind, with a merge base at `46b2c7c831e2183a516b655c1d40381f445299ee`.

That branch contains Web View work (`webview_entity.py`, `webview_preview.py`, related driver changes and tests), but it is not the current `main` baseline. Do not merge or cherry-pick it wholesale. If Web View support is to be revived, first audit its commits and selectively port the required implementation onto a fresh branch from the current baseline, after confirming the desired scope with the user.

## Current runtime capabilities on `main`

The current README and repository tree establish the following:

- Simulator for the UC Remote WebSocket communication with integration drivers.
- Integration setup flow and configuration entry.
- Entity discovery and inspection for media players, buttons, sensors, selects, switches, numbers, and remotes.
- Real-time updates for the supported entity types.
- Media-player selection, commands, media browsing and search with pagination.
- Button `push` command support.
- Switch `on`, `off`, and advertised `toggle` support.
- Number `set_value`, increment and decrement commands; numeric bounds, step, precision, device classes, units, display modes, optional transition duration, and definition updates.
- Remote `send_cmd`, optional `on_off`/`toggle`, definition-driven simple commands, optional physical button mapping, and `send_cmd_sequence` with repeat/delay/hold parameters.
- Remote command strings are preserved as supplied by the integration, including spaces and names longer than 20 characters, to accommodate integrations accepted by the physical Remote.
- Validation for entity definitions, states, availability, and command payloads.

The simulator is started after the integration driver:

```bash
python test_driver.py
```

The driver interface and HTTP port are configured with `UC_INTEGRATION_INTERFACE` and `UC_INTEGRATION_HTTP_PORT`. Install dependencies with:

```bash
python -m pip install -r requirements.txt
```

See the live [README](https://github.com/joemacjr92/uc-simulator/blob/main/README.md) for current setup details.

## Web View status — do not assume it is in the current baseline

The older `feature/webview-entity-support` branch documents and implements a Web View entity and an embedded browser preview. That branch's README describes a 480×800 portrait preview using pywebview, with limitations around Remote authentication/cookie injection, physical-button handling, and `window.deviceHost`.

However, the current `main` README and root file listing do not include `webview_entity.py` or `webview_preview.py`. Therefore, Web View support is not verified as part of the current `main` runtime. Keep this distinction explicit in future discussions and validation. Do not report Web View as supported on the current baseline unless it is subsequently merged or ported and verified.

## Tests and CI

The current `main` tree includes focused tests for:

- `tests/test_button_entity.py`
- `tests/test_number_entity.py`
- `tests/test_remote_entity.py`
- `tests/test_switch_entity.py`

The repository has GitHub Actions workflows:

- `.github/workflows/python-tests.yml`
- `.github/workflows/python-code-format.yml`

A workflow's presence is not proof that a particular commit passed. Before claiming CI validation, inspect the run associated with the exact commit under test and record the result. Distinguish unit tests, formatting/lint checks, simulator execution, and testing against a physical Unfolded Circle Remote.

The user previously reported that the simulator work was exercised for the Symphony VP Remote integration and that the Remote presentation/behavior looked good. Treat that as user-reported practical validation, not as a substitute for a current CI result or a blanket certification of every entity type.

## Branch and documentation policy

The user has directed that project reference documents and ongoing engineering documentation be kept on `tests-and-docs`.

- `main`: runtime baseline. Do not add project-reference or development-only documentation here.
- `feature-validation`: validation/runtime working branch. It currently points to the same commit as `main`; do not assume that will remain true.
- `tests-and-docs`: project reference, engineering documentation, tests/fixtures and CI-only development support. This branch was created from the current `main` head on 2026-12-15.
- `feature/*`: focused implementation branches should be created from a freshly verified runtime baseline when a new feature is authorized.

Do not merge `tests-and-docs` into a runtime branch or treat it as a production release branch. Do not merge the old Web View branch without a deliberate review. Before any branch mutation, inspect current remote heads; GitHub remote state is authoritative.

No force-push, branch deletion, history rewrite, release/tag, or production promotion without explicit user approval. Do not silently change runtime behavior while preparing documentation.

## Related integration projects

This simulator is a development/test tool for Unfolded Circle integrations. Keep each integration's own repository, runtime, release process, and project documentation separate. In particular, do not mix this repository with the Symphony VP, HTP-1, Tesseract, Kodi, or CouchOS projects.

The Symphony VP integration has used the simulator to validate Remote entities and Web View behavior. Confirm the simulator branch and exact feature set before using it for any new integration test.

## Recommended next steps

1. Keep this reference as the starting point for simulator work.
2. When a simulator change is requested, verify branch heads and identify the exact runtime baseline first.
3. For Web View work, decide whether the older implementation is still desired; audit its divergence and dependencies before porting anything.
4. Run the relevant unit tests and formatting workflow against the exact candidate SHA.
5. Record physical Remote validation separately from simulator and CI results.
6. Update this document on `tests-and-docs` whenever durable project decisions, branch policy, or verified capabilities change.

## New-chat startup prompt

> We are continuing work on the Unfolded Circle integration simulator in https://github.com/joemacjr92/uc-simulator.
>
> Start by reading `docs/PROJECT_REFERENCE.md` on `tests-and-docs`, then inspect the live GitHub branch heads and relevant project files. GitHub remote state is authoritative; do not rely on stale local state or assumptions from an earlier chat.
>
> Keep project-reference and engineering documentation on `tests-and-docs`. Do not change `main`, publish releases, create tags, force-push, delete branches, or rewrite history without my explicit approval. Do not merge the diverged `feature/webview-entity-support` branch wholesale. Clearly distinguish implementation, unit/CI validation, simulator validation, and physical Remote validation.
>
> Before implementing, explain the proposed scope and identify the exact branch/base. Preserve unrelated work and ask before expanding scope.
