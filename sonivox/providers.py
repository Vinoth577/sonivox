"""Interfaces for offline speech recognition and audio input adapters."""

from collections.abc import AsyncIterator
from typing import Protocol


class SpeechRecognizer(Protocol):
    """Transcribe audio chunks into text without prescribing a model."""

    async def transcribe(self, audio: bytes) -> str: ...


class AudioSource(Protocol):
    """Yield audio frames from a microphone or another local source."""

    def frames(self) -> AsyncIterator[bytes]: ...
