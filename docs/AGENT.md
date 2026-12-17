# Project notes

The core package is `sonivox/` at the repository root. Run the CLI with `uv run sonivox` or `uv run python -m sonivox`; both load the project `config.json` by default. Pass `--config PATH` to override it. Relative model paths resolve beside the selected config. `uv run sonivox --listen` uses local Vosk recognition and the configured microphone, then dispatches parsed commands to loaded plugins.

Use `uv sync` for core development. Install microphone packages with `uv sync --extra voice` (or `uv pip install --python .venv/bin/python -r requirements-voice.txt` on Linux, `.venv\Scripts\python.exe` on Windows). The Vosk model must already exist locally; runtime never downloads it. Plugins load their private data from `~/.local/share/sonivox/plugins` on Linux and `%LOCALAPPDATA%\sonivox\plugins` on Windows by default; set `SONIVOX_DATA_DIR` to override. Run focused checks with `uv run python -m unittest discover -s test`.

Task states: `TODO` means ready, `IN_PROGRESS` means active, `BLOCKED` names a dependency and unblock action, and `DONE` means acceptance and verification are complete. See [task workflow](task-workflow.md) and [plugin API](plugins.md).
