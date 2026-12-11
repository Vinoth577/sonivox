# Sonivox agent guidance

Sonivox is an offline-first Python core for voice control of document and office apps. Keep the core app-neutral: integrations live in `/home/vinoth/Projects/sonivox-plugins` or `SONIVOX_PLUGIN_DIR`, outside this repository.

- Keep Python modules in the project-specific `sonivox/` package.
- Keep speech recognition behind provider interfaces. Do not add cloud services or assume training data exists.
- Keep command parsing deterministic and app integrations behind `sonivox.plugin_api`; route parsed commands through loaded plugins.
- Keep Vosk and microphone dependencies optional and local. The CLI voice mode must never download models or contact cloud services.
- Keep plugin discovery and metadata in the core; downloading/replacing plugins belongs to a separate installer.
- Use Python 3.12+, `uv`, type hints, focused tests, and update docs when public contracts change.
- Use task states `TODO`, `IN_PROGRESS`, `BLOCKED`, and `DONE`. `BLOCKED` names a dependency and next step; only mark `DONE` after acceptance criteria and requested verification are complete.
