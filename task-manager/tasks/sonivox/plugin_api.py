"""Stable types imported by separately installed Sonivox plugins."""

from dataclasses import dataclass
from typing import Protocol

from sonivox.commands import Command

PLUGIN_API_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class PluginContext:
    """Small core-provided context shared with a plugin instance."""

    data_dir: str


class Plugin(Protocol):
    """Contract every application plugin implements."""

    async def initialize(self, context: PluginContext) -> None: ...

    async def execute(self, command: Command) -> bool:
        """Run a supported command and return whether it was handled."""
        ...

    async def shutdown(self) -> None: ...
