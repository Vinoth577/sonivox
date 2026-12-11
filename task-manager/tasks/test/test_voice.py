"""Offline microphone transcription smoke test; prints recognized speech."""

import json
import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from sonivox.config import load_config  # noqa: E402


def main() -> int:
    argument_parser = argparse.ArgumentParser(description="Offline microphone speech test")
    argument_parser.add_argument("--config", help="Path to config.json")
    args = argument_parser.parse_args()
    config = load_config(args.config)
    if not config.model_path.is_dir():
        print(f"Vosk model not found: {config.model_path}")
        print("Download and extract the configured model before running this offline test.")
        return 2

    try:
        import pyaudio
        from vosk import KaldiRecognizer, Model, SetLogLevel
    except ImportError as exc:
        print(f"Missing voice-test dependency: {exc.name}")
        print("Install dependencies with: uv sync --extra voice-test")
        return 2

    SetLogLevel(-1)
    model = Model(str(config.model_path))
    recognizer = KaldiRecognizer(model, config.sample_rate)
    audio = pyaudio.PyAudio()
    stream = None
    print(f"Listening offline with model: {config.model_path}")
    print("Speak into the microphone. Press Ctrl-C to stop.")
    try:
        stream = audio.open(
            format=pyaudio.paInt16,
            channels=config.channels,
            rate=config.sample_rate,
            input=True,
            input_device_index=config.input_device_index,
            frames_per_buffer=config.chunk_frames,
        )
        while True:
            audio_chunk = stream.read(config.chunk_frames, exception_on_overflow=False)
            if recognizer.AcceptWaveform(audio_chunk):
                phrase = json.loads(recognizer.Result()).get("text", "").strip()
                if phrase:
                    print(f"Recognized: {phrase}", flush=True)
            else:
                partial = json.loads(recognizer.PartialResult()).get("partial", "").strip()
                if partial:
                    print(f"\rListening: {partial:<72}", end="", flush=True)
    except KeyboardInterrupt:
        final_phrase = json.loads(recognizer.FinalResult()).get("text", "").strip()
        if final_phrase:
            print(f"\nRecognized: {final_phrase}")
        else:
            print("\nStopped listening.")
    except OSError as exc:
        print(f"Could not read from the microphone: {exc}")
        return 1
    finally:
        if stream is not None:
            stream.stop_stream()
            stream.close()
        audio.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
