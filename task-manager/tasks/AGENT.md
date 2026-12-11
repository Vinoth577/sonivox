# Sonivox agent guidance

## Project scope

Sonivox is an offline-first Python core for voice-driven control of document and office applications. The core owns audio capture, speech recognition, command normalization, routing, and plugin lifecycle. Application-specific integrations belong in plugins; keep app APIs out of the core.

## Architecture

- Keep modules small and focused under `sonivox/`.
- Keep speech recognition behind a provider interface. Do not require cloud services or assume training data exists.
- Keep command parsing deterministic and independent of any particular recognizer.
- Express app integrations through a plugin interface and typed commands/events.
- Keep all installed application plugins in the shared directory configured by `SONIVOX_PLUGIN_DIR` (default `/home/vinoth/Projects/sonivox-plugins`), outside this core repository.
- Treat `sonivox.plugin_api` as the shared core-plugin contract. Version that API separately from the core and check manifest compatibility before loading.
- Keep plugin discovery, metadata, and update checks centralized in the core. Keep update retrieval/install behind a provider or installer boundary; update checks must work with local metadata for offline use.
- Add third-party dependencies only when needed and manage them with `uv`.
- Keep platform-specific audio and model code behind adapters.

## Development

- Python 3.11 or newer.
- Use `uv` for environment and dependency management.
- Prefer type hints, focused functions, and explicit errors.
- Do not place unrelated functionality in one module.
- Update documentation when public commands, plugin contracts, or setup steps change.

## Task status

Use `TODO`, `IN_PROGRESS`, `BLOCKED`, and `DONE` consistently. A task is `DONE` only when its stated outcome is implemented and its requested verification is complete. A `BLOCKED` task must name the external dependency or decision and the next action needed to unblock it. Keep task files actionable and scoped.
