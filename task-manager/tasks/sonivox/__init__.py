"""Offline-first voice command core for document applications."""

from sonivox.commands import Command, CommandType
from sonivox.parser import CommandParser
from sonivox.plugin_api import PLUGIN_API_VERSION, Plugin, PluginContext
from sonivox.plugin_manager import PluginManager, PluginManifest, PluginRecord, PluginUpdate

__all__ = [
    "Command",
    "CommandParser",
    "CommandType",
    "PLUGIN_API_VERSION",
    "Plugin",
    "PluginContext",
    "PluginManager",
    "PluginManifest",
    "PluginRecord",
    "PluginUpdate",
]
