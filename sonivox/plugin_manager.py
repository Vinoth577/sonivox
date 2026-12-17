"""Discover and load plugins installed under one shared directory."""

import importlib.util
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Protocol

from sonivox.commands import Command
from sonivox.plugin_api import PLUGIN_API_VERSION, Plugin, PluginContext

_VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_API_VERSION = tuple(int(part) for part in PLUGIN_API_VERSION.split("."))


@dataclass(frozen=True, slots=True)
class PluginManifest:
    plugin_id: str
    name: str
    version: str
    api_version: str
    entry_point: str
    description: str = ""
    update_source: str | None = None

    @property
    def version_key(self) -> tuple[int, int, int]:
        return _parse_version(self.version, "version")


@dataclass(frozen=True, slots=True)
class PluginRecord:
    directory: Path
    manifest: PluginManifest
    compatible: bool
    issue: str | None = None


@dataclass(frozen=True, slots=True)
class PluginUpdate:
    """Update metadata supplied by a configured local or remote update source."""

    plugin_id: str
    current_version: str
    latest_version: str
    source: str
    available: bool


class PluginUpdateProvider(Protocol):
    """Provide update manifests without coupling the core to a hosting service."""

    def latest_manifest(self, record: PluginRecord) -> PluginManifest | None: ...


class LocalDirectoryUpdateProvider:
    """Look for a newer plugin manifest in a local directory (works offline)."""

    def latest_manifest(self, record: PluginRecord) -> PluginManifest | None:
        source = record.manifest.update_source
        if not source:
            return None
        source_directory = Path(source).expanduser()
        if not source_directory.is_absolute():
            source_directory = record.directory / source_directory
        update_manifest = source_directory / "plugin.toml"
        try:
            with update_manifest.open("rb") as manifest_file:
                manifest = _manifest_from_toml(tomllib.load(manifest_file))
        except (OSError, tomllib.TOMLDecodeError, ValueError):
            return None
        return manifest if manifest.plugin_id == record.manifest.plugin_id else None


def default_plugin_directory() -> Path:
    """Return the shared plugin directory, with an environment override."""
    import os

    configured = os.environ.get("SONIVOX_PLUGIN_DIR")
    return Path(configured).expanduser() if configured else Path.home() / "Projects" / "sonivox-plugins"


def default_plugin_data_directory() -> Path:
    """Return the user data root for plugin state, with an environment override."""
    import os

    configured = os.environ.get("SONIVOX_DATA_DIR")
    if configured:
        return Path(configured).expanduser()
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        root = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        return root / "sonivox" / "plugins"
    return Path.home() / ".local" / "share" / "sonivox" / "plugins"


def _parse_version(value: str, field: str) -> tuple[int, int, int]:
    match = _VERSION.fullmatch(value)
    if match is None:
        raise ValueError(f"{field} must use MAJOR.MINOR.PATCH format: {value!r}")
    return tuple(int(part) for part in match.groups())


def _manifest_from_toml(data: dict[str, object]) -> PluginManifest:
    required = ("id", "name", "version", "api_version", "entry_point")
    missing = [key for key in required if not isinstance(data.get(key), str)]
    if missing:
        raise ValueError(f"manifest fields missing or invalid: {', '.join(missing)}")

    plugin_id = data["id"]
    name = data["name"]
    version = data["version"]
    api_version = data["api_version"]
    entry_point = data["entry_point"]
    description = data.get("description", "")
    update_source = data.get("update_source")
    if not isinstance(description, str) or (update_source is not None and not isinstance(update_source, str)):
        raise ValueError("description and update_source must be strings")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", plugin_id):
        raise ValueError(f"invalid plugin id: {plugin_id!r}")
    _parse_version(version, "version")
    _parse_version(api_version, "api_version")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_]*", entry_point):
        raise ValueError("entry_point must have the form 'module:ClassName'")
    return PluginManifest(plugin_id, name, version, api_version, entry_point, description, update_source)


class PluginManager:
    """Read manifests and load compatible plugins from a single directory."""

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = (directory or default_plugin_directory()).expanduser().resolve()
        self._loaded_modules: dict[str, ModuleType] = {}
        self._loaded_plugins: dict[str, Plugin] = {}

    def discover(self) -> list[PluginRecord]:
        if not self.directory.exists():
            return []
        records = []
        for manifest_path in sorted(self.directory.glob("*/plugin.toml")):
            try:
                with manifest_path.open("rb") as manifest_file:
                    manifest = _manifest_from_toml(tomllib.load(manifest_file))
                compatible = _parse_version(manifest.api_version, "api_version")[0] == _API_VERSION[0]
                issue = None if compatible else f"requires plugin API {manifest.api_version}; core has {PLUGIN_API_VERSION}"
                records.append(PluginRecord(manifest_path.parent, manifest, compatible, issue))
            except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
                # Invalid installs are surfaced as records instead of stopping discovery.
                records.append(
                    PluginRecord(manifest_path.parent, PluginManifest(
                        plugin_id=manifest_path.parent.name,
                        name=manifest_path.parent.name,
                        version="0.0.0",
                        api_version="0.0.0",
                        entry_point="invalid:Manifest",
                    ), False, str(exc))
                )
        return records

    async def load(self, record: PluginRecord, context: PluginContext) -> Plugin:
        """Import, instantiate, and initialize a compatible plugin."""
        if not record.compatible:
            raise ValueError(record.issue or f"plugin {record.manifest.plugin_id} is incompatible")
        plugin_id = record.manifest.plugin_id
        if plugin_id in self._loaded_plugins:
            return self._loaded_plugins[plugin_id]
        module_name, class_name = record.manifest.entry_point.split(":", maxsplit=1)
        relative_module = Path(*module_name.split("."))
        module_path = (record.directory / f"{relative_module}.py").resolve()
        if not module_path.is_relative_to(record.directory.resolve()) or not module_path.is_file():
            raise ValueError(f"plugin entry point does not exist inside {record.directory}")

        unique_name = f"sonivox_external_{plugin_id.replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(unique_name, module_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load plugin module at {module_path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[unique_name] = module
        try:
            spec.loader.exec_module(module)
            plugin_class = getattr(module, class_name)
            plugin = plugin_class()
            await plugin.initialize(context)
        except Exception:
            sys.modules.pop(unique_name, None)
            raise
        self._loaded_modules[plugin_id] = module
        self._loaded_plugins[plugin_id] = plugin
        return plugin

    async def load_discovered(self, data_directory: Path | None = None) -> list[str]:
        """Initialize all compatible plugins and return per-plugin load errors."""
        data_root = (data_directory or default_plugin_data_directory()).expanduser().resolve()
        errors = []
        for record in self.discover():
            if not record.compatible:
                continue
            plugin_data = data_root / record.manifest.plugin_id
            try:
                plugin_data.mkdir(parents=True, exist_ok=True)
                await self.load(record, PluginContext(str(plugin_data)))
            except Exception as exc:
                errors.append(f"{record.manifest.plugin_id}: {exc}")
        return errors

    async def execute(self, command: Command) -> str | None:
        """Route a command to the first loaded plugin that handles it."""
        for plugin_id, plugin in self._loaded_plugins.items():
            if await plugin.execute(command):
                return plugin_id
        return None

    async def unload(self, plugin_id: str) -> None:
        """Shut down an active plugin and release its imported module."""
        plugin = self._loaded_plugins.pop(plugin_id, None)
        module = self._loaded_modules.pop(plugin_id, None)
        try:
            if plugin is not None:
                await plugin.shutdown()
        finally:
            if module is not None:
                sys.modules.pop(module.__name__, None)

    async def shutdown_all(self) -> None:
        """Shut down every loaded plugin, even if one plugin fails cleanup."""
        errors = []
        for plugin_id in reversed(tuple(self._loaded_plugins)):
            try:
                await self.unload(plugin_id)
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise ExceptionGroup("one or more plugins failed to shut down", errors)

    @staticmethod
    def compare_update(record: PluginRecord, latest_version: str, source: str) -> PluginUpdate:
        """Compare installed and offered versions; downloading/installing is a separate service."""
        latest_key = _parse_version(latest_version, "latest_version")
        available = latest_key > record.manifest.version_key
        return PluginUpdate(record.manifest.plugin_id, record.manifest.version, latest_version, source, available)

    @staticmethod
    def check_update(record: PluginRecord, provider: PluginUpdateProvider) -> PluginUpdate | None:
        """Report a newer version from a provider; installation stays an explicit operation."""
        latest = provider.latest_manifest(record)
        if latest is None:
            return None
        if latest.plugin_id != record.manifest.plugin_id:
            raise ValueError("update source returned metadata for a different plugin")
        return PluginManager.compare_update(record, latest.version, record.manifest.update_source or "unknown")
