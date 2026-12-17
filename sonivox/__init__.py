"""Offline-first voice command core for document applications."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sonivox.commands import Command, CommandType
from sonivox.parser import CommandParser
from sonivox.plugin_api import PLUGIN_API_VERSION, Plugin, PluginContext
from sonivox.plugin_manager import PluginManager, PluginManifest, PluginRecord, PluginUpdate

if TYPE_CHECKING:
    from sonivox.config import AppConfig

__all__ = [
    "Command", "CommandParser", "CommandType", "PLUGIN_API_VERSION", "Plugin",
    "PluginContext", "PluginManager", "PluginManifest", "PluginRecord", "PluginUpdate",
    "main",
]


def main() -> None:
    """Start the local command prompt or offline microphone command loop."""
    import argparse
    import asyncio

    from sonivox.config import load_config

    argument_parser = argparse.ArgumentParser(description="Sonivox offline voice command core")
    argument_parser.add_argument("--config", help="Path to config.json")
    argument_parser.add_argument("--plugins", action="store_true", help="List discovered plugins")
    argument_parser.add_argument("--listen", action="store_true", help="Listen for offline voice commands")
    args = argument_parser.parse_args()
    config = load_config(args.config)

    from sonivox.plugin_manager import LocalDirectoryUpdateProvider, PluginManager

    manager = PluginManager()
    print(f"Loaded config: {config.config_path}")
    if args.plugins:
        records = manager.discover()
        if not records:
            print(f"No plugins found in {manager.directory}")
        for record in records:
            state = "compatible" if record.compatible else f"incompatible ({record.issue})"
            print(
                f"{record.manifest.plugin_id} {record.manifest.version} "
                f"(plugin API {record.manifest.api_version}: {state})"
            )
            update = manager.check_update(record, LocalDirectoryUpdateProvider())
            if update is not None:
                latest = f"update available: {update.latest_version}" if update.available else "up to date"
                print(f"  local update metadata: {latest}")
        return

    if args.listen:
        asyncio.run(_run_voice(config, manager))
        return

    asyncio.run(_run_prompt(manager))


async def _activate_plugins(manager: PluginManager) -> None:
    errors = await manager.load_discovered()
    for error in errors:
        print(f"Could not load plugin: {error}")


async def _run_prompt(manager: PluginManager) -> None:
    from sonivox.parser import CommandParser

    await _activate_plugins(manager)
    parser = CommandParser()
    print("Sonivox core is ready. Type a command; press Ctrl-D to exit.")
    try:
        while phrase := input("> "):
            command = parser.parse(phrase)
            if command is None:
                print("Unrecognized command")
                continue
            if command.type is CommandType.FIND_TEXT and command.text == "":
                text = parser.parse_search_target(input("Text to search: "))
                if text is None:
                    print("Search cancelled")
                    continue
                command = Command(CommandType.FIND_TEXT, text=text)
            handled_by = await manager.execute(command)
            print(f"{command} (handled by {handled_by})" if handled_by else f"{command} (no plugin handled it)")
    except EOFError:
        print()
    finally:
        try:
            await manager.shutdown_all()
        except Exception as exc:
            print(f"Plugin shutdown error: {exc}")


async def _run_voice(config: AppConfig, manager: PluginManager) -> None:
    from sonivox.audio import MicrophoneAudioSource
    from sonivox.runtime import VoiceCommandService
    from sonivox.vosk_provider import VoskSpeechRecognizer

    try:
        await _activate_plugins(manager)
        recognizer = VoskSpeechRecognizer(config.model_path, config.sample_rate)
        audio_source = MicrophoneAudioSource(
            config.sample_rate,
            config.channels,
            config.chunk_frames,
            config.input_device_index,
        )
        service = VoiceCommandService(audio_source, recognizer, manager)
        print(f"Listening offline with model: {config.model_path}")
        print("Speak a command. Press Ctrl-C to stop.")
        async for result in service.run():
            print(f"Recognized: {result.phrase}")
            if result.command is not None and result.command.type is CommandType.FIND_TEXT and result.command.text == "":
                print("Listening for search text... speak now")
            elif result.command is None:
                print("Unrecognized command")
            elif result.handled_by is None:
                print(f"{result.command} (no plugin handled it)")
            else:
                print(f"{result.command} (handled by {result.handled_by})")
    except KeyboardInterrupt:
        print("\nStopped listening.")
    except (OSError, RuntimeError, FileNotFoundError) as exc:
        print(f"Could not start offline voice control: {exc}")
    finally:
        try:
            await manager.shutdown_all()
        except Exception as exc:
            print(f"Plugin shutdown error: {exc}")
