# Sonivox

Offline-first Python core for voice control of document and office apps. The project-specific `sonivox/` package provides deterministic command parsing, offline speech interfaces, and a versioned plugin API. Application integrations are external plugins; none are included here.

## Setup

### One-line install (recommended)

Fastest way: copy-paste the one-line install command below — no manual setup needed. It downloads the installer from GitHub and runs it: clones both repos, installs Python/extras, downloads the Vosk model, puts a system-wide `sonivox` command on your PATH, and runs tests. After installing, open a **new terminal** and run `sonivox --listen` from any folder (there is no `run` subcommand: plain `sonivox` opens the typed prompt, `--listen` uses the microphone, `--plugins` lists plugins).

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/Vinoth577/sonivox/main/install.ps1 | iex
```

**Linux/macOS:**

```sh
curl -fsSL https://raw.githubusercontent.com/Vinoth577/sonivox/main/install.sh | bash
```

**Direct download links (alternative):**

- Core (zip): https://github.com/Vinoth577/sonivox/archive/refs/heads/main.zip
- Plugins (zip): https://github.com/Vinoth577/sonivox-plugins/archive/refs/heads/main.zip
- Installer only: [install.ps1](https://raw.githubusercontent.com/Vinoth577/sonivox/main/install.ps1) · [install.sh](https://raw.githubusercontent.com/Vinoth577/sonivox/main/install.sh)

Or run the installer from a clone:

Windows: `powershell -ExecutionPolicy Bypass -File .\install.ps1` — installs
uv/Python 3.12 if needed, clones core + plugins side by side into
`~/Projects`, syncs all extras (`voice`, `word`, `powerpoint`, `pdf`),
downloads the Vosk model into `models/`, and runs the tests.
Linux/macOS: `./install.sh` — same, with the `voice` extra only.

Manual setup:

```sh
uv sync
uv run sonivox
uv run sonivox --listen
uv run python -m unittest discover -s test
```

The CLI loads root `config.json`; use `uv run sonivox --config PATH` to override it. Relative model paths resolve beside that config. The default prompt accepts typed phrases and routes recognized commands to loaded plugins. Use `--listen` to capture microphone audio, recognize it locally with Vosk, parse the phrase, and dispatch it to the first plugin that handles it.

## Offline voice smoke test

Install microphone dependencies and place the Vosk model locally at `models/vosk-model-small-en-in-0.4` (or set another `speech.model_path` in config). Download the `vosk-model-small-en-in-0.4` archive from [Vosk's model page](https://alphacephei.com/vosk/models), then extract it under `models/`. The program never downloads models automatically. The model and runtime dependencies are optional and must be installed before `--listen` can run.

```sh
uv sync --extra voice
uv run python test/test_voice.py
```

On Windows the same commands work in PowerShell (`uv sync --extra voice`, then `uv run python test/test_voice.py`). `requirements-voice.txt` lists the same packages for `uv pip install` if preferred; on Windows pass `--python .venv\Scripts\python.exe` instead of `.venv/bin/python`.

## Plugins

Plugins belong outside this repository in `~/Projects/sonivox-plugins`; set `SONIVOX_PLUGIN_DIR` to override. Run `uv run sonivox --plugins` to report discovered plugin versions, API compatibility, and local update metadata. Compatible plugins load at command runtime and receive private state under `~/.local/share/sonivox/plugins` on Linux and `%LOCALAPPDATA%\sonivox\plugins` on Windows; set `SONIVOX_DATA_DIR` to override. Local update checks do not download or replace files; installation belongs to a separate installer. See [plugin API and lifecycle](docs/plugins.md) and [project notes](docs/AGENT.md).
