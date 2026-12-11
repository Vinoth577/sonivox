# TASK-002: Build the Sonivox core in the project root

**Status:** IN_PROGRESS

**Current step:** Core implementation and setup docs are complete. Per the user's direction, verification and live microphone testing will happen after implementation review; Git commit processing remains skipped.

Continue the project in `/home/vinoth/Projects/sonivox` (this task file is in `task-manager/tasks`). Merge the starter work from that directory into the existing project; do not replace its `pyproject.toml`, `.venv`, or existing package blindly. The root project uses Python 3.12+, `uv`, and a root-level `sonivox/` package.

## Scope

- Build a modular, offline-first Python core for voice control of document/office apps. No training data is available. Keep recognition behind a provider interface; do not use cloud services.
- Put all application plugins outside the core repo in `/home/vinoth/Projects/sonivox-plugins` (override with `SONIVOX_PLUGIN_DIR`). Do not build app plugins yet.
- Define one shared, versioned core-plugin API for command execution and plugin lifecycle. Discover `plugin.toml` metadata from the shared plugin directory; report plugin version and API compatibility. Support offline update checks from local metadata. Keep downloading/replacing plugins behind a separate installer boundary.
- Add a compact project `AGENT.md` and concise docs, including `docs/AGENT.md`, plugin manifest/API, task states, and setup.
- Add project `config.json` and load it when the CLI starts. Support config path overrides and relative model paths.
- Add `test/test_voice.py`: capture microphone audio, run offline speech recognition, and print recognized text in the terminal. Use Vosk initially; default model path `models/vosk-model-small-en-in-0.4`. Model/dependencies must be installed before offline runtime; never download automatically.

## Existing starter work to port/adapt

The misplaced draft is in `/home/vinoth/Projects/sonivox/task-manager/tasks`: `sonivox/{commands,config,parser,plugin_api,plugin_manager,providers}.py`, `config.json`, `test/test_voice.py`, `docs/plugins.md`, `docs/task-workflow.md`, and optional `voice-test` dependencies in its `pyproject.toml`. Adapt package imports and configuration for the root-level `sonivox/` package, and keep docs compact. Use the draft as a reference; resolve any mismatches with the root project rather than copying wholesale.

## Acceptance criteria

- The root project runs through `uv` and loads `config.json` at startup.
- Voice smoke test prints recognized speech using only local audio/model/runtime resources.
- Core/plugin API, manifest discovery, compatibility reporting, and local update-version checks are documented and separated from app integrations.
- Add focused tests for config, parser, and plugin metadata/lifecycle. Run the relevant checks and report results.
- Initialize Git in the project root if needed; commit the completed setup. Push only if a GitHub remote is configured and `gh` authentication works.
