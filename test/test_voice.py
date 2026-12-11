"""Offline microphone transcription smoke test using the core providers."""

import argparse
import asyncio

from sonivox.audio import MicrophoneAudioSource
from sonivox.config import AppConfig, load_config
from sonivox.vosk_provider import VoskSpeechRecognizer


async def listen(config: AppConfig) -> None:
    recognizer = VoskSpeechRecognizer(config.model_path, config.sample_rate)
    source = MicrophoneAudioSource(
        config.sample_rate,
        config.channels,
        config.chunk_frames,
        config.input_device_index,
    )
    print(f"Listening offline with model: {config.model_path}")
    print("Speak into the microphone. Press Ctrl-C to stop.")
    async for frame in source.frames():
        phrase = await recognizer.transcribe(frame)
        if phrase:
            print(f"Recognized: {phrase}", flush=True)
    final_phrase = await recognizer.finish()
    if final_phrase:
        print(f"Recognized: {final_phrase}", flush=True)


def main() -> int:
    argument_parser = argparse.ArgumentParser(description="Offline microphone speech test")
    argument_parser.add_argument("--config", help="Path to config.json")
    args = argument_parser.parse_args()
    config = load_config(args.config)
    if not (config.model_path / "am" / "final.mdl").is_file():
        print(f"Vosk model files are missing from: {config.model_path}")
        print("Download and extract the configured model before running this offline test.")
        return 2

    try:
        asyncio.run(listen(config))
    except KeyboardInterrupt:
        print("\nStopped listening.")
    except (OSError, RuntimeError, FileNotFoundError) as exc:
        print(f"Could not start offline voice test: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
