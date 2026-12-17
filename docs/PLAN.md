# Sonivox Plan

Last analyzed: 2026-12-17. Core built by Codex (Linux), now finishing on Windows.

**Decisions:** Windows first (code stays cross-platform) · First plugin: MS Word via COM ·
Remove the stale nested copy in `task-manager/tasks/`, keep the task files.

## Goal

Speak a command → Sonivox hears it offline → a plugin controls the app.
Example: say "next page" → Word goes to the next page. No internet, no cloud.

- **Core = the brain** (`sonivox/` in this repo): listening, understanding, plugin system.
- **Plugin = the hand** (in a separate `sonivox-plugins` folder): touches one app, e.g. Word.

## Status when this plan was made

- ✅ Core code written (~705 LOC, 11 modules); typed CLI works.
- ✅ Plugin system: discovery, version/API check, lifecycle, offline update check.
- ❌ 1 of 3 tests failed on Windows (backslash path inside `plugin.toml` is invalid TOML).
- ❌ Hardcoded Linux plugin path `/home/vinoth/...` → wrong folder on Windows.
- ❌ Voice never ran: `vosk`/`PyAudio` not installed, Vosk model file missing.
- ❌ No app plugin exists yet, so voice commands do nothing in any app.
- ❌ Stale duplicate copy of the whole project committed under `task-manager/tasks/`.
- ❌ Parser only understands exact phrases: "page two", "next page.", "please go to next page" fail.

## Total estimate

| Result | Time |
|---|---|
| Core fixed + voice works on this PC | ~1 working day |
| Voice controls MS Word | 3–5 working days total |
| Full original vision (custom trained model, many apps, installer) | 3–6 weeks part-time, later |

## Phases

### Phase 0 — Unbreak on Windows (~2–4 h) — DONE (2026-12-17)

Verified: 5/5 tests pass; `--plugins` shows `~/Projects/sonivox-plugins`;
typed prompt parses commands. Voice extra/model are Phase 1.

- [x] Platform-aware plugin/data directories (`plugin_manager.py`):
  plugins at `~/Projects/sonivox-plugins`; data at
  `%LOCALAPPDATA%\sonivox\plugins` (Windows) / `~/.local/share/sonivox/plugins` (Linux).
  `SONIVOX_PLUGIN_DIR` / `SONIVOX_DATA_DIR` overrides kept.
- [x] Fix failing test: write `update_source` with forward slashes (`as_posix()`);
  document in `docs/plugins.md` that TOML paths must use `/`, never `\`.
- [x] Voice deps as a `uv` optional extra: `uv sync --extra voice`
  (`pyproject.toml`); fix README install commands for Windows and Linux.
- [x] Remove nested duplicate `task-manager/tasks/` code from git;
  move `task-001.md` / `task-002.md` to `docs/tasks/`.
- [x] Update Linux-only paths in `README.md`, `AGENT.md`, `docs/AGENT.md`, `docs/plugins.md`.
- [x] **Done when:** `uv run python -m unittest discover -s test` passes (3/3 originally, 5/5 with new directory regression tests);
  `uv run sonivox --plugins` shows the correct Windows folder; typed prompt works.

### Phase 1 — Voice end-to-end (~½ day + mic time) — DONE (user live mic test: ~85% recognition, 2026-12-17; failures to be collected in the Phase 2 listen check)

Verified 2026-12-17 on this PC:

- `uv sync --extra voice` works on Windows (vosk 0.3.45 + PyAudio 0.2.14 wheel install cleanly).
- Model `vosk-model-small-en-in-0.4` downloaded to `models/` (gitignored, not committed;
  the program itself still never downloads anything).
- Parser: punctuation stripped, filler words removed, English number words parsed
  ("go to page twenty three" → 23, "one hundred five" → 105), `back`/`go back` aliases added.
- Synthetic speech through the real chain (SAPI wav → Vosk → parser → runtime):
  "next page" → `NEXT_PAGE`; "go to page three" → `GO_TO_PAGE page=3`.
- Microphone "Microphone Array (Senary Audio)" opens and reads 16 kHz mono frames fine.

Completed:

- [x] User live test: `uv run python test/test_voice.py` with the real microphone —
  recognition works (~85% first try).

Next check (Phase 2 prep): `uv run sonivox --listen` shows parsed commands, not just
words. Note which phrases fail (especially number words) for later tuning.

**Grammar mode enabled (2026-12-17):** `VoskSpeechRecognizer` now passes a phrase
grammar (`sonivox.parser.grammar_phrases`: aliases + "page N" for N=1–100 + `[unk]`)
to KaldiRecognizer. Biggest accuracy gain, smallest change. Evidence on synthetic
speech: without grammar "zoom out" was heard as "your mouth"; with grammar 11/11
commands correct through the real recognizer→parser→runtime chain, unknown speech
→ no command. Trade-off: free-speech transcription is intentionally gone —
`test_voice.py` now only prints command-like phrases. User mic re-test pending.
- **Done when:** speaking "next page" / "go to page 3" into the real microphone prints
  recognized, parsed commands.

### Phase 2 — Prove plugins + light hardening (~½ day) — DONE (2026-12-17)

- [x] Sibling folder `~/Projects/sonivox-plugins/sample/` created (outside core repo):
  `plugin.toml` + `plugin.py` (logs every handled command to its private data dir).
- [x] Verified: `--plugins` lists `sample 1.0.0 (plugin API 1.0.0: compatible)`;
  typed "go to page three" → `(handled by sample)`;
  synthetic voice "next page" / "go to page three" → `handled_by: sample`;
  log written to `%LOCALAPPDATA%\sonivox\plugins\sample\commands.log`.
- [x] Hardening tests added: fake audio/recognizer runtime dispatch, config errors
  (missing file, bad backend, bad channels). Total: **11/11 tests pass**.
- [x] Committed 2026-12-17: core `37b48af`, plugins repo `ab6f41b` (new repo in
  `~/Projects/sonivox-plugins`); `task-002` marked DONE. **Pushed 2026-12-17**:
  core → https://github.com/Vinoth577/sonivox and plugins →
  https://github.com/Vinoth577/sonivox-plugins (both public, in sync).

### Phase 3 — MS Word plugin (1–3 days) — DONE (2026-12-17, user live voice→Word test PASSED)

- [x] Location: `~/Projects/sonivox-plugins/microsoft-word/` (outside the core repo);
  `pywin32` in its `requirements.txt` plus a core `word` extra for `uv sync`.
- [x] COM spike verified: `Selection.GoTo(wdGoToPage, wdGoToAbsolute, n)` and current page via
  `Selection.Information(wdActiveEndPageNumber)`. Zoom is **not** `ActiveWindow.Zoom` in Word —
  it is `ActiveWindow.View.Zoom.Percentage` (verified 70 → 150 → 90).
- [x] `plugin.toml` + `plugin.py` (`WordPlugin`): attaches to running Word only — never launches
  or quits Word; zoom ±10 clamped 10–500; returns `False` when Word/a document is unavailable
  (then `sample` logs the command). COM calls stay on the caller thread (apartment-safe).
- [x] Fake-Word unit tests in the plugin folder (2/2 pass); core tests still 11/11;
  `--plugins` lists `microsoft-word` and `sample`, both compatible.
- [x] Live test through the real core + PluginManager against a real 6-page Word doc:
  next→2, next→3, previous→2, go to 5→5, zoom 70→80→70→60, all `handled_by: microsoft-word`;
  shutdown left Word open. Synthetic voice → Word: page 1 → "next page" → 2 → "go to page
  three" → 3.
- [x] User live test PASSED (2026-12-17): opened Word, spoke commands with `--listen`, saw pages move directly.
- **Done when:** `uv run sonivox --listen` → say "next page" → Word moves (user's real voice).

### Phase 4a — More Word commands — DONE (2026-12-17)

New core command types + parser aliases (grammar includes them automatically):
`scroll_up/down`, `go_to_start/end`, `save_document`, `undo`, `bold`, `italic`.
Word plugin implements them via COM (`SmallScroll`, `HomeKey/EndKey(wdStory)`,
`Document.Save/Undo`, `Selection.Font.Bold/Italic` deterministic toggle).
Verified: core tests 12/12, plugin fake tests 2/2, synthetic voice 8/8 phrases
recognized, live Word: top→page 1, bottom→page 6, save/undo/scroll handled,
bold/italic toggle −1↔0 on selected text. User live voice test pending.

### Phase 4b — Search command (find text) — DONE (2026-12-17)

Two-step voice flow: bare "find"/"search" trigger (grammar mode) →
`VoskSpeechRecognizer.set_grammar_mode(False)` free recognition for one
utterance → grammar restored. Core: `FIND_TEXT` command with `text` payload
(empty text = trigger sentinel), parser inline forms (`find elephant`,
`search for ...`) and `parse_search_target`, runtime state machine, CLI prompt.
Word plugin: `Selection.Find.Execute(text)` (with wrap-around retry from the
top); the found range is highlighted yellow (`Range.HighlightColorIndex=7`,
previous highlight cleared, persists in the document); not found → `False`
(sample logs). Live-verified 2026-12-17 incl. voice find with cursor at end.
Verified: core tests 14/14, plugin tests 2/2, synthetic voice→Word
(find→elephant→page 2, next page→3, find→zebra not found→sample), typed
two-step + inline. User live voice test pending. Note: pause briefly between
"find" and the search word — the CLI prints "Listening for search text...".

### Phase 4c — PowerPoint plugin — DONE (2026-12-17, user live test pending)

`~/Projects/sonivox-plugins/powerpoint/` via COM (attach-only, edit view):
next/prev/scroll→slide ±1, go to slide N (clamped), top/bottom slide,
zoom `View.Zoom` ±10 (10–400), save, find (scan shape texts, goto match),
bold/italic toggle (selected text range, else first text shape on slide),
undo best-effort (toolbar control 128, else Ctrl+Z). Core gained a
`powerpoint` uv extra (pywin32, same package as `word`).
Verified: plugin fake tests 2/2, core 14/14, discovery lists powerpoint;
live typed sequence handled by `powerpoint` with correct slide/zoom;
synthetic voice find→elephant→slide 3. User live voice test pending.

### Phase 4d — PowerPoint find color + PDF reader plugin — DONE (2026-12-17, user live tests pending)

- PowerPoint find now colors the matched word red (`TextRange.Characters(...)`
  + `Font.Color.RGB=255`, previous color restored on next search). Live-verified.
- New plugin `~/Projects/sonivox-plugins/pdf-reader/` (SumatraPDF primary,
  installed via Winget 3.6.1 per-user; Edge/Chrome/Acrobat/Firefox PDF windows
  also detected). Keyboard-driven: PageUp/Down, arrows, Home/End, Ctrl+G goto
  page, Ctrl+± zoom, Ctrl+F find (viewer highlights matches). Save/undo/bold/
  italic return False (read-only). Focus via SetForegroundWindow with
  AttachThreadInput fallback (live-verified; foreground lock blocks naive calls).
- Core gained a `pdf` uv extra (pywin32). Verified: plugin fake tests 2/2,
  core 14/14, live SumatraPDF window driven through the manager (typed + voice
  find), all commands `handled_by: pdf-reader`.

### Phase 4 — Later vision — BLOCKED

Custom tiny-vocabulary/wake-word training (task-001), plugin installer/updater,
more commands and apps. **Blocked by:** nothing technical — Phases 0–3 are proven;
re-scope with real microphone/Word experience (e.g. the ~5% grammar-mode misses,
more Word commands like scroll/save, LibreOffice/PDF plugins).

## Task states

Use `TODO` / `IN_PROGRESS` / `BLOCKED` / `DONE` (see `docs/task-workflow.md`).
`DONE` only after acceptance checks pass. Task files live in `docs/tasks/`.
