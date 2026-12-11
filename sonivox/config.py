"""Load and validate project settings from the root config.json file."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"


@dataclass(frozen=True, slots=True)
class AppConfig:
    config_path: Path
    sample_rate: int
    channels: int
    chunk_frames: int
    input_device_index: int | None
    speech_backend: str
    model_path: Path


def load_config(path: Path | str | None = None) -> AppConfig:
    """Load settings, resolving relative model paths beside the config file."""
    config_path = Path(path).expanduser().resolve() if path else DEFAULT_CONFIG_PATH
    try:
        with config_path.open(encoding="utf-8") as config_file:
            raw: Any = json.load(config_file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Sonivox config file not found: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in config file {config_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError("config.json must contain a JSON object")
    audio = raw.get("audio", {})
    speech = raw.get("speech", {})
    if not isinstance(audio, dict) or not isinstance(speech, dict):
        raise ValueError("config.json 'audio' and 'speech' fields must be objects")

    sample_rate = audio.get("sample_rate", 16000)
    channels = audio.get("channels", 1)
    chunk_frames = audio.get("chunk_frames", 4000)
    device_index = audio.get("input_device_index")
    backend = speech.get("backend", "vosk")
    model_value = speech.get("model_path", "models/vosk-model-small-en-in-0.4")
    if type(sample_rate) is not int or sample_rate <= 0:
        raise ValueError("audio.sample_rate must be a positive integer")
    if type(channels) is not int or channels != 1:
        raise ValueError("audio.channels must be 1; the initial voice test uses mono audio")
    if type(chunk_frames) is not int or chunk_frames <= 0:
        raise ValueError("audio.chunk_frames must be a positive integer")
    if device_index is not None and (type(device_index) is not int or device_index < 0):
        raise ValueError("audio.input_device_index must be null or a non-negative integer")
    if backend != "vosk":
        raise ValueError("speech.backend must currently be 'vosk'")
    if not isinstance(model_value, str) or not model_value:
        raise ValueError("speech.model_path must be a non-empty path")

    model_path = Path(model_value).expanduser()
    if not model_path.is_absolute():
        model_path = config_path.parent / model_path

    return AppConfig(
        config_path=config_path,
        sample_rate=sample_rate,
        channels=channels,
        chunk_frames=chunk_frames,
        input_device_index=device_index,
        speech_backend=backend,
        model_path=model_path.resolve(),
    )
