"""Connect recognized phrases, normalized commands, and app plugins."""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from sonivox.commands import Command
from sonivox.parser import CommandParser
from sonivox.plugin_manager import PluginManager
from sonivox.providers import AudioSource, SpeechRecognizer


@dataclass(frozen=True, slots=True)
class VoiceCommandResult:
    phrase: str
    command: Command | None
    handled_by: str | None


class VoiceCommandService:
    """Listen to audio frames and dispatch completed commands to plugins."""

    def __init__(
        self,
        audio_source: AudioSource,
        recognizer: SpeechRecognizer,
        plugin_manager: PluginManager,
        parser: CommandParser | None = None,
    ) -> None:
        self.audio_source = audio_source
        self.recognizer = recognizer
        self.plugin_manager = plugin_manager
        self.parser = parser or CommandParser()

    async def run(self) -> AsyncIterator[VoiceCommandResult]:
        async for frame in self.audio_source.frames():
            phrase = (await self.recognizer.transcribe(frame)).strip()
            if phrase:
                yield await self._dispatch(phrase)

        finish = getattr(self.recognizer, "finish", None)
        if finish is not None:
            phrase = (await finish()).strip()
            if phrase:
                yield await self._dispatch(phrase)

    async def _dispatch(self, phrase: str) -> VoiceCommandResult:
        command = self.parser.parse(phrase)
        handled_by = await self.plugin_manager.execute(command) if command else None
        return VoiceCommandResult(phrase, command, handled_by)
