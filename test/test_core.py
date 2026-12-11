import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from sonivox.commands import CommandType
from sonivox.config import load_config
from sonivox.parser import CommandParser
from sonivox.plugin_api import PluginContext
from sonivox.plugin_manager import LocalDirectoryUpdateProvider, PluginManager


class ConfigTests(unittest.TestCase):
    def test_config_override_and_relative_model_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "settings.json"
            config_path.write_text(json.dumps({"speech": {"model_path": "models/local"}}))
            config = load_config(config_path)
            self.assertEqual(config.model_path, (root / "models/local").resolve())


class ParserTests(unittest.TestCase):
    def test_normalizes_aliases_and_page_numbers(self):
        parser = CommandParser()
        self.assertEqual(parser.parse("  GO   NEXT ").type, CommandType.NEXT_PAGE)
        self.assertEqual(parser.parse("go to page 12").page, 12)
        self.assertIsNone(parser.parse("page zero"))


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
                manifest.write_text(manifest.read_text() + f'update_source = "{updates}"\n')
                manager = PluginManager(root)
                record = manager.discover()[0]
                self.assertTrue(record.compatible)
                update = manager.check_update(record, LocalDirectoryUpdateProvider())
                self.assertTrue(update.available)
                plugin = await manager.load(record, PluginContext(str(root / "data")))
                self.assertEqual(plugin.started, str(root / "data"))
                await manager.unload("sample")

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
