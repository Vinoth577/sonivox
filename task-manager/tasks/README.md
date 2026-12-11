# Sonivox

An offline-first, plugin-based Python core for controlling document and office applications with voice commands.

## Current stage

This repository starts with the core boundaries and a deterministic command parser. Speech recognition and audio capture are provider interfaces; no training data or cloud service is required by the core. A concrete offline recognizer can be selected after comparing model size, supported platforms, command accuracy, and latency.

## Development

```sh
uv sync
uv run python -m sonivox
```

The initial command parser accepts navigation phrases such as `next page`, `previous page`, and `go to page 12`. Application plugins and audio/model adapters are not implemented yet.

## Voice detection smoke test

The first microphone test uses Vosk locally and prints recognized speech in the terminal. It needs a microphone, the optional Python dependencies, and a Vosk model already present on disk. The model is not downloaded automatically, so runtime recognition remains offline.

```sh
uv sync --extra voice-test
# Download once, then extract the model under ./models/:
curl -L https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip -o /tmp/vosk-model.zip
unzip /tmp/vosk-model.zip -d models/
uv run python test/test_voice.py
```

Project settings live in `config.json`; both the core CLI and the voice test load it at startup. Relative model paths are resolved from the directory containing the config file. Set `audio.input_device_index` to a PortAudio input device number if the default microphone is not correct. The configured Indian English small model is listed as 36 MB by Vosk; other language models can be selected by changing `speech.model_path`.

## Plugin layout

Plugins are installed outside this repository in one shared directory, defaulting to `/home/vinoth/Projects/sonivox-plugins`. Set `SONIVOX_PLUGIN_DIR` to override it. Each plugin lives in its own child directory and provides a `plugin.toml` manifest. The core discovers manifests, reports versions and plugin API compatibility, and loads compatible plugins through the shared API in `sonivox.plugin_api`.

The API has its own version (`PLUGIN_API_VERSION`); plugins should declare that version in their manifest. Update metadata may point to a local directory containing a newer `plugin.toml`, so version checks work offline. The core reports available versions but leaves copying/installing an update to a separate explicit installer operation.

Example manifest:

```toml
id = "libreoffice-writer"
name = "LibreOffice Writer"
version = "0.1.0"
api_version = "1.0.0"
entry_point = "plugin:LibreOfficeWriterPlugin"
description = "Controls Writer documents"
update_source = "/home/vinoth/Projects/sonivox-plugin-updates/libreoffice-writer"
```

See [docs/plugins.md](docs/plugins.md) for the shared contract, lifecycle, and metadata fields.
