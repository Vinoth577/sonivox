"""Connect recognized phrases, normalized commands, and app plugins."""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from sonivox.commands import Command, CommandType
from sonivox.parser import CommandParser
from sonivox.plugin_manager import PluginManager
from sonivox.providers import AudioSource, SpeechRecognizer


@dataclass(frozen=True, slots=True)
class VoiceCommandResult:
    phrase: str
    command: Command | None
    handled_by: str | None


class VoiceCommandService:
    """Listen to audio frames and dispatch completed commands to plugins.

    Search is two-step in voice mode: the bare trigger ("find") is heard in
    grammar mode, then the recognizer switches to free recognition for one
    utterance (the search text), then back to grammar mode. Recognizers
    without a ``set_grammar_mode`` method simply keep their normal mode, so
    inline "find <text>" phrases still work there.
    """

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
        awaiting_search_text = False
        async for frame in self.audio_source.frames():
            phrase = (await self.recognizer.transcribe(frame)).strip()
            if not phrase:
                continue
            result, awaiting_search_text = await self._handle_phrase(phrase, awaiting_search_text)
            yield result

        finish = getattr(self.recognizer, "finish", None)
        if finish is not None:
            phrase = (await finish()).strip()
            if phrase:
                result, _ = await self._handle_phrase(phrase, awaiting_search_text)
                yield result

    async def _handle_phrase(
        self, phrase: str, awaiting_search_text: bool
    ) -> tuple[VoiceCommandResult, bool]:
        if awaiting_search_text:
            self._set_grammar_mode(True)
            text = self.parser.parse_search_target(phrase)
            command = Command(CommandType.FIND_TEXT, text=text) if text else None
            handled_by = await self.plugin_manager.execute(command) if command else None
            return VoiceCommandResult(phrase, command, handled_by), False

        command = self.parser.parse(phrase)
        if command is not None and command.type is CommandType.FIND_TEXT and command.text == "":
            self._set_grammar_mode(False)
            return VoiceCommandResult(phrase, command, None), True
        handled_by = await self.plugin_manager.execute(command) if command else None
        return VoiceCommandResult(phrase, command, handled_by), False

    def _set_grammar_mode(self, enabled: bool) -> None:
        setter = getattr(self.recognizer, "set_grammar_mode", None)
        if setter is not None:
            setter(enabled)
