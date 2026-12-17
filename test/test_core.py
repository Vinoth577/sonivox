import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sonivox.commands import Command, CommandType
from sonivox.config import load_config
from sonivox.parser import CommandParser, grammar_phrases, number_words
from sonivox.plugin_api import PluginContext
from sonivox.plugin_manager import (
    LocalDirectoryUpdateProvider,
    PluginManager,
    default_plugin_data_directory,
    default_plugin_directory,
)
from sonivox.runtime import VoiceCommandService


class ConfigTests(unittest.TestCase):
    def test_config_override_and_relative_model_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "settings.json"
            config_path.write_text(json.dumps({"speech": {"model_path": "models/local"}}))
            config = load_config(config_path)
            self.assertEqual(config.model_path, (root / "models/local").resolve())

    def test_missing_config_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_config("does-not-exist.json")

    def test_invalid_config_values_raise(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bad_backend = root / "bad.json"
            bad_backend.write_text(json.dumps({"speech": {"backend": "cloud"}}))
            with self.assertRaises(ValueError):
                load_config(bad_backend)
            bad_channels = root / "bad2.json"
            bad_channels.write_text(json.dumps({"audio": {"channels": 2}}))
            with self.assertRaises(ValueError):
                load_config(bad_channels)


class DefaultDirectoryTests(unittest.TestCase):
    def test_plugin_directory_is_under_home(self):
        with mock.patch.dict(os.environ, {"SONIVOX_PLUGIN_DIR": ""}):
            directory = default_plugin_directory()
        self.assertTrue(directory.is_relative_to(Path.home()))
        self.assertEqual(directory.name, "sonivox-plugins")
        self.assertEqual(directory.parent.name, "Projects")

    def test_plugin_data_directory_ends_with_sonivox_plugins(self):
        with mock.patch.dict(os.environ, {"SONIVOX_DATA_DIR": ""}):
            directory = default_plugin_data_directory()
        self.assertEqual(directory.name, "plugins")
        self.assertIn("sonivox", directory.parts)


class ParserTests(unittest.TestCase):
    def test_normalizes_aliases_and_page_numbers(self):
        parser = CommandParser()
        self.assertEqual(parser.parse("  GO   NEXT ").type, CommandType.NEXT_PAGE)
        self.assertEqual(parser.parse("go to page 12").page, 12)
        self.assertIsNone(parser.parse("page zero"))

    def test_speech_variants(self):
        parser = CommandParser()
        self.assertEqual(parser.parse("next page.").type, CommandType.NEXT_PAGE)
        self.assertEqual(parser.parse("please go to next page").type, CommandType.NEXT_PAGE)
        self.assertEqual(parser.parse("zoom in please").type, CommandType.ZOOM_IN)
        self.assertEqual(parser.parse("go back").type, CommandType.PREVIOUS_PAGE)
        self.assertEqual(parser.parse("page two").page, 2)
        self.assertEqual(parser.parse("go to page twenty three").page, 23)
        self.assertEqual(parser.parse("go to page one hundred five").page, 105)
        self.assertEqual(parser.parse("go to 5").page, 5)
        self.assertIsNone(parser.parse("open settings"))

    def test_document_editing_commands(self):
        parser = CommandParser()
        cases = {
            "scroll down": CommandType.SCROLL_DOWN,
            "scroll up": CommandType.SCROLL_UP,
            "go to top": CommandType.GO_TO_START,
            "go to beginning": CommandType.GO_TO_START,
            "go to bottom": CommandType.GO_TO_END,
            "end of document": CommandType.GO_TO_END,
            "save document": CommandType.SAVE_DOCUMENT,
            "undo": CommandType.UNDO,
            "make it bold": CommandType.BOLD,
            "italic": CommandType.ITALIC,
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(parser.parse(phrase).type, expected)
        # New phrases are also available to grammar-mode recognition.
        self.assertIn("scroll down", grammar_phrases())
        self.assertIn("go to top", grammar_phrases())

    def test_find_text_commands(self):
        parser = CommandParser()
        inline = parser.parse("find elephant")
        self.assertEqual((inline.type, inline.text), (CommandType.FIND_TEXT, "elephant"))
        self.assertEqual(parser.parse("search for quarterly report").text, "quarterly report")
        bare = parser.parse("find")
        self.assertEqual((bare.type, bare.text), (CommandType.FIND_TEXT, ""))
        self.assertEqual(parser.parse_search_target("Quarterly Report."), "quarterly report")
        self.assertIsNone(parser.parse_search_target("  "))
        self.assertIn("find", grammar_phrases())
        self.assertIn("search for", grammar_phrases())
        with self.assertRaises(ValueError):
            Command(CommandType.FIND_TEXT)  # search text required
        with self.assertRaises(ValueError):
            Command(CommandType.NEXT_PAGE, text="nope")  # text only for find

    def test_grammar_recognizer_output(self):
        parser = CommandParser()
        self.assertEqual(parser.parse("[unk] next page").type, CommandType.NEXT_PAGE)
        self.assertIsNone(parser.parse("[unk]"))
        self.assertIsNone(parser.parse("go to"))

    def test_grammar_phrases_cover_commands_and_pages(self):
        phrases = grammar_phrases()
        self.assertIn("[unk]", phrases)
        self.assertIn("zoom out", phrases)
        self.assertIn("go to page twenty three", phrases)
        self.assertIn("page one hundred", phrases)
        self.assertNotIn("prev page", phrases)
        self.assertEqual(number_words(105), "one hundred five")
        self.assertIsNone(number_words(0))


class PluginTests(unittest.TestCase):
    def _install(self, root: Path, version: str = "1.0.0") -> Path:
        plugin_dir = root / "sample"
        plugin_dir.mkdir(parents=True)
        (plugin_dir / "plugin.toml").write_text(
            f'id = "sample"\nname = "Sample"\nversion = "{version}"\n'
            'api_version = "1.0.0"\nentry_point = "plugin:SamplePlugin"\n'
        )
        (plugin_dir / "plugin.py").write_text(
            "class SamplePlugin:\n"
            "    async def initialize(self, context): self.started = context.data_dir\n"
            "    async def execute(self, command): return True\n"
            "    async def shutdown(self): self.stopped = True\n"
        )
        return plugin_dir

    def test_discovery_update_and_lifecycle(self):
        async def run():
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                plugin_dir = self._install(root)
                updates = root / "updates/sample"
                updates.mkdir(parents=True)
                (updates / "plugin.toml").write_text(
                    'id = "sample"\nname = "Sample"\nversion = "1.1.0"\n'
                    'api_version = "1.0.0"\nentry_point = "plugin:SamplePlugin"\n'
                )
                manifest = plugin_dir / "plugin.toml"
                manifest.write_text(manifest.read_text() + f'update_source = "{updates.as_posix()}"\n')
                manager = PluginManager(root)
                record = manager.discover()[0]
                self.assertTrue(record.compatible)
                update = manager.check_update(record, LocalDirectoryUpdateProvider())
                self.assertTrue(update.available)
                plugin = await manager.load(record, PluginContext(str(root / "data")))
                self.assertEqual(plugin.started, str(root / "data"))
                await manager.unload("sample")

        asyncio.run(run())


class VoiceRuntimeTests(unittest.TestCase):
    def test_run_dispatches_phrases_to_plugin_manager(self):
        async def run():
            phrases = iter(["next page", "hello there", ""])

            class FakeAudio:
                async def frames(self):
                    for _ in range(3):
                        yield b"frame"

            class FakeRecognizer:
                async def transcribe(self, audio: bytes) -> str:
                    return next(phrases)

                async def finish(self) -> str:
                    return ""

            class FakeManager:
                def __init__(self):
                    self.commands = []

                async def execute(self, command):
                    self.commands.append(command)
                    return "fake"

            manager = FakeManager()
            service = VoiceCommandService(FakeAudio(), FakeRecognizer(), manager)  # type: ignore[arg-type]
            results = [result async for result in service.run()]

            self.assertEqual(len(results), 2)  # empty phrase is not dispatched
            self.assertEqual(results[0].command.type, CommandType.NEXT_PAGE)
            self.assertEqual(results[0].handled_by, "fake")
            self.assertIsNone(results[1].command)
            self.assertIsNone(results[1].handled_by)
            self.assertEqual(len(manager.commands), 1)

        asyncio.run(run())

    def test_find_two_step_switches_grammar_mode(self):
        async def run():
            phrases = iter(["find", "my invoice", "next page"])

            class FakeAudio:
                async def frames(self):
                    for _ in range(3):
                        yield b"frame"

            class FakeRecognizer:
                def __init__(self):
                    self.modes = []

                def set_grammar_mode(self, enabled: bool) -> None:
                    self.modes.append(enabled)

                async def transcribe(self, audio: bytes) -> str:
                    return next(phrases)

                async def finish(self) -> str:
                    return ""

            class FakeManager:
                def __init__(self):
                    self.commands = []

                async def execute(self, command):
                    self.commands.append(command)
                    return "fake"

            recognizer = FakeRecognizer()
            manager = FakeManager()
            service = VoiceCommandService(FakeAudio(), recognizer, manager)  # type: ignore[arg-type]
            results = [result async for result in service.run()]

            self.assertEqual(recognizer.modes, [False, True])  # free for target, then grammar
            self.assertEqual((results[0].command.type, results[0].command.text), (CommandType.FIND_TEXT, ""))
            self.assertIsNone(results[0].handled_by)  # trigger itself is not dispatched
            self.assertEqual((results[1].command.type, results[1].command.text), (CommandType.FIND_TEXT, "my invoice"))
            self.assertEqual(results[1].handled_by, "fake")
            self.assertEqual(results[2].command.type, CommandType.NEXT_PAGE)
            self.assertEqual(len(manager.commands), 2)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
