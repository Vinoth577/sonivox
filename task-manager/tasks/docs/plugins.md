# Plugin API and lifecycle

All application integrations live in one directory outside the core checkout:

```text
/home/vinoth/Projects/sonivox-plugins/
├── libreoffice-writer/
│   ├── plugin.toml
│   └── plugin.py
└── another-app/
    ├── plugin.toml
    └── plugin.py
```

Set `SONIVOX_PLUGIN_DIR` to use a different directory. Each immediate child directory is one plugin. The core reads its `plugin.toml`; it does not need to scan or import plugin code to list metadata.

## Manifest fields

| Field | Purpose |
| --- | --- |
| `id` | Stable, lowercase identifier used by the manager |
| `name` | Human-readable application/plugin name |
| `version` | Plugin release version in `MAJOR.MINOR.PATCH` form |
| `api_version` | Shared core-plugin API version required by the plugin |
| `entry_point` | Python module and class, such as `plugin:WriterPlugin` |
| `description` | Optional summary |
| `update_source` | Optional local directory containing a candidate `plugin.toml` |

The API is versioned separately from the Sonivox core. The loader accepts plugins with the same API major version and reports incompatible manifests during discovery. `PluginManager.check_update` compares versions from an update provider; `LocalDirectoryUpdateProvider` reads a local manifest and needs no network. Fetching, validating, replacing, and rolling back plugin files belong to a later installer component.

## Shared contract

Plugins import `Command`, `Plugin`, and `PluginContext` from `sonivox.plugin_api`. The core initializes a plugin once with its private data directory, routes normalized commands through `execute`, then calls `shutdown` when unloading. Plugins return `False` for commands they do not handle. They should not import core internals beyond this public API.

```python
from sonivox.plugin_api import PluginContext
from sonivox.commands import Command, CommandType


class WriterPlugin:
    async def initialize(self, context: PluginContext) -> None:
        self.data_dir = context.data_dir

    async def execute(self, command: Command) -> bool:
        if command.type is CommandType.NEXT_PAGE:
            # Call the connected application adapter here.
            return True
        return False

    async def shutdown(self) -> None:
        pass
```
