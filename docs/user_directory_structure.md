# Runtime directories

pox-bot uses `platformdirs` to resolve platform-specific directories through
[app_dir](../src/poxbot/shared/utils/app_path.py). The application name is
`pox-bot`, the Windows author directory is `p0x38`, and no version suffix is used.

## Default locations

These are typical defaults. XDG environment variables, Windows folder
redirection, and the host configuration can change the resolved paths.

| Purpose | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Persistent data | `~/.local/share/pox-bot` | `~/Library/Application Support/pox-bot` | `%LOCALAPPDATA%\p0x38\pox-bot` |
| Configuration directory | `~/.config/pox-bot` | `~/Library/Application Support/pox-bot` | `%LOCALAPPDATA%\p0x38\pox-bot` |
| Cache | `~/.cache/pox-bot` | `~/Library/Caches/pox-bot` | `%LOCALAPPDATA%\p0x38\pox-bot\Cache` |
| State | `~/.local/state/pox-bot` | `~/Library/Application Support/pox-bot` | `%LOCALAPPDATA%\p0x38\pox-bot` |
| Logs | `~/.local/state/pox-bot/log` | `~/Library/Logs/pox-bot` | `%LOCALAPPDATA%\p0x38\pox-bot\Logs` |
| Runtime | `$XDG_RUNTIME_DIR/pox-bot`, typically `/run/user/<uid>/pox-bot` | `~/Library/Caches/TemporaryItems/pox-bot` | `%LOCALAPPDATA%\Temp\p0x38\pox-bot` |

The configuration directory is available through `app_dir`, but
`ConfigManager` currently stores its default `config.json` in the **data**
directory. The `.env` file is read from the working directory. See
[configuration](bot-environment-variables.md) for overrides.

## Inspect resolved paths

Run this in the project's Python environment to inspect the paths for the
current user. Accessing a path can create its directory because `ensure_exists`
is enabled.

```python
from poxbot.shared.utils.app_path import app_dir

print('Data:', app_dir.user_data_path)
print('Config:', app_dir.user_config_path)
print('Cache:', app_dir.user_cache_path)
print('State:', app_dir.user_state_path)
print('Logs:', app_dir.user_log_path)
print('Runtime:', app_dir.user_runtime_path)
```

See [the repository structure](file-structure.md) for source-code locations.
