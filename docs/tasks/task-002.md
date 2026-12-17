# TASK-002: Build the Sonivox core in the project root

**Status:** DONE (2026-12-17)

**Current step:** Phase 0 DONE (2026-12-17). Phase 1 nearly done: voice extra installed, Vosk model present locally, parser handles punctuation/filler/number words, synthetic-speech chain test passes ("go to page three" → page 3), microphone verified at 16 kHz. User live mic test passed (~85% recognition, 2026-12-17) — Phase 1 DONE. Grammar mode then enabled in `vosk_provider.py` (phrase grammar from `parser.grammar_phrases()`, incl. page numbers 1–100 and `[unk]`); synthetic chain 11/11 commands correct, unknown speech rejected. Awaiting user mic re-test to measure the gain. Phase 2 DONE: sample plugin in `~/Projects/sonivox-plugins/sample` verified via typed and synthetic-voice dispatch (`handled by sample`), runtime/config hardening tests added (11/11 pass). User grammar re-test: ~95% recognition. Ready to close this task once committed. Phase 3 DONE (2026-12-17): MS Word COM plugin in `~/Projects/sonivox-plugins/microsoft-word/` — live page/zoom verified through the real core, synthetic voice→Word verified; user's live voice→Word test PASSED 2026-12-17 (saw pages move directly). All task-002 acceptance criteria verified, including commits: core `37b48af` (plus this closing docs commit) and plugins repo `ab6f41b` (new git repo in `~/Projects/sonivox-plugins`). Push: `gh` is not installed on this PC, so pushing is left to the user (`git push` in the core repo; the plugins repo has no remote yet). Note: page navigation in Word is NOT done yet — no plugin exists; the core only parses the command internally.

Continue the project in the repository root (this task file is in `docs/tasks/`). The root project uses Python 3.12+, `uv`, and a root-level `sonivox/` package.

## Scope

- Build a modular, offline-first Python core for voice control of document/office apps. No training data is available. Keep recognition behind a provider interface; do not use cloud services.
- Put all application plugins outside the core repo in `~/Projects/sonivox-plugins` (override with `SONIVOX_PLUGIN_DIR`). Do not build app plugins yet.
- Define one shared, versioned core-plugin API for command execution and plugin lifecycle. Discover `plugin.toml` metadata from the shared plugin directory; report plugin version and API compatibility. Support offline update checks from local metadata. Keep downloading/replacing plugins behind a separate installer boundary.
- Add a compact project `AGENT.md` and concise docs, including `docs/AGENT.md`, plugin manifest/API, task states, and setup.
- Add project `config.json` and load it when the CLI starts. Support config path overrides and relative model paths.
- Add `test/test_voice.py`: capture microphone audio, run offline speech recognition, and print recognized text in the terminal. Use Vosk initially; default model path `models/vosk-model-small-en-in-0.4`. Model/dependencies must be installed before offline runtime; never download automatically.

## Existing starter work to port/adapt

The misplaced draft formerly in `task-manager/tasks/` has been merged into the root project and removed (Phase 0, see `docs/PLAN.md`). The root-level `sonivox/` package, `config.json`, `test/test_voice.py`, and docs are the single source of truth.

## Acceptance criteria

- The root project runs through `uv` and loads `config.json` at startup.
- Voice smoke test prints recognized speech using only local audio/model/runtime resources.
- Core/plugin API, manifest discovery, compatibility reporting, and local update-version checks are documented and separated from app integrations.
- Add focused tests for config, parser, and plugin metadata/lifecycle. Run the relevant checks and report results.
- Initialize Git in the project root if needed; commit the completed setup. Push only if a GitHub remote is configured and `gh` authentication works.
