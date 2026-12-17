"""Optional offline speech recognition adapter backed by Vosk."""

import asyncio
import json
from pathlib import Path


class VoskSpeechRecognizer:
    """Turn microphone PCM frames into completed phrases using a local model."""

    def __init__(self, model_path: Path | str, sample_rate: int = 16000) -> None:
        try:
            from vosk import KaldiRecognizer, Model, SetLogLevel
        except ImportError as exc:
            raise RuntimeError(
                "Offline speech recognition is not installed. "
                "Install voice support with: uv sync --extra voice"
            ) from exc

        model_path = Path(model_path).expanduser().resolve()
        if not (model_path / "am" / "final.mdl").is_file():
            raise FileNotFoundError(f"Vosk model files not found in {model_path}")
        SetLogLevel(-1)
        self._model = Model(str(model_path))
        self._sample_rate = sample_rate
        from sonivox.parser import grammar_phrases

        # Grammar mode: restrict decoding to Sonivox phrases (+ [unk] for non-command
        # speech). This is the largest accuracy gain available for a small model.
        self._grammar = json.dumps(grammar_phrases())
        self._recognizer = KaldiRecognizer(self._model, sample_rate, self._grammar)

    def set_grammar_mode(self, enabled: bool) -> None:
        """Switch between command grammar and free recognition.

        Recreating the recognizer resets any partial utterance, so call this
        only between completed phrases (the runtime does). The loaded model
        is reused; switching is fast.
        """
        from vosk import KaldiRecognizer

        if enabled:
            self._recognizer = KaldiRecognizer(self._model, self._sample_rate, self._grammar)
        else:
            self._recognizer = KaldiRecognizer(self._model, self._sample_rate)

    async def transcribe(self, audio: bytes) -> str:
        """Return text only when Vosk completes an utterance for these frames."""
        return await asyncio.to_thread(self._transcribe, audio)

    def _transcribe(self, audio: bytes) -> str:
        if not self._recognizer.AcceptWaveform(audio):
            return ""
        return json.loads(self._recognizer.Result()).get("text", "").strip()

    async def finish(self) -> str:
        """Flush the recognizer's final utterance when audio input ends."""
        return await asyncio.to_thread(self._finish)

    def _finish(self) -> str:
        return json.loads(self._recognizer.FinalResult()).get("text", "").strip()
