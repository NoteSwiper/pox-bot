# Bot configuration and environment variables

Configuration is defined by [the Pydantic settings schema](../src/poxbot/config/schema.py)
and loaded by [ConfigManager](../src/poxbot/config/manager.py). The tables below
list schema defaults; bundled or user JSON configuration can override them.

## Loading and precedence

Settings are loaded in this order, from highest to lowest priority:

1. Process environment variables.
2. The `.env` file in the working directory.
3. Supplied configuration values, including JSON loaded by `ConfigManager`.
4. File secrets and schema defaults.

For the default configuration path, the manager loads `config.json` from the
application's user data directory, falling back to the bundled configuration.
When a user JSON file exists, it is merged over bundled defaults. Set
`POXBOT_CONFIG_PATH` to select a custom JSON file at bot startup. See
[runtime directories](user_directory_structure.md) for the default data location.

Use either the flat `POXBOT_*` alias or the nested field path with double
underscores. For example, `POXBOT_DISCORD_TOKEN` and
`TOKEN_CONFIG__DISCORD_TOKEN` address the same field. Within one source, the
flat alias takes precedence if both are supplied. Prefer one spelling consistently.

Booleans can be written as `true` or `false`. Set list values in JSON configuration;
the current environment loader does not decode list-valued leaf settings.
Tokens and passwords use `SecretStr` in Python but accept plain strings in
environment variables and JSON. Keep credentials out of version control.

## Tokens

All token fields default to an empty string. Supply credentials for the
integrations you use; Discord requires a valid bot token to connect.

| Environment alias | Nested environment key | Purpose |
| --- | --- | --- |
| `POXBOT_DISCORD_TOKEN` | `TOKEN_CONFIG__DISCORD_TOKEN` | Discord bot authentication. |
| `POXBOT_LMSTUDIO_TOKEN` | `TOKEN_CONFIG__LMSTUDIO_TOKEN` | LM Studio authentication. |
| `POXBOT_OPENAI_API_KEY` | `TOKEN_CONFIG__OPENAI_API_KEY` | OpenAI authentication. |
| `POXBOT_OPENROUTER_API_KEY` | `TOKEN_CONFIG__OPENROUTER_API_KEY` | OpenRouter authentication. |
| `POXBOT_ROBLOX_OPEN_CLOUD_API_KEY` | `TOKEN_CONFIG__ROBLOX_OPEN_CLOUD_API_KEY` | [Roblox Open Cloud access](roblox-opencloud-api-guide.md). |

## Database

PostgreSQL with `asyncpg` is the default backend. Credentials must match an
existing database and role. Changing the driver alone does not guarantee that
all features work with another SQL dialect.

| Environment alias | Nested environment key | Type | Default |
| --- | --- | --- | --- |
| `POXBOT_DATABASE_HOST` | `DATABASE_CONFIG__HOST` | `str` | `127.0.0.1` |
| `POXBOT_DATABASE_PORT` | `DATABASE_CONFIG__PORT` | `int` | `5432` |
| `POXBOT_DATABASE_USER` | `DATABASE_CONFIG__USER` | `str` | `postgres` |
| `POXBOT_DATABASE_PASSWORD` | `DATABASE_CONFIG__PASSWORD` | `SecretStr` | `postgres` |
| `POXBOT_DATABASE_NAME` | `DATABASE_CONFIG__NAME` | `str` | `postgres` |
| `POXBOT_DATABASE_DRIVER` | `DATABASE_CONFIG__DRIVER` | `str` | `postgresql+asyncpg` |

## Telemetry

OTLP exporters use gRPC. Dedicated trace and metric endpoints override the
shared endpoint; `insecure=true` selects plaintext transport. The Prometheus
endpoint is scraped separately. See [the Docker guide](metrics-server-docker-compose.md)
for the surrounding services.

| Environment alias | Nested environment key | Default | Purpose |
| --- | --- | --- | --- |
| `POXBOT_TRACE_ENABLED` | `TRACE_CONFIG__ENABLED` | `true` | Enable telemetry integrations. |
| `POXBOT_TRACE_OPENTELEMETRY_ENDPOINT` | `TRACE_CONFIG__OPENTELEMETRY_ENDPOINT` | `http://127.0.0.1:4317` | Shared OTLP endpoint. |
| `POXBOT_TRACE_OTLP_TRACES_ENDPOINT` | `TRACE_CONFIG__OTLP_TRACES_ENDPOINT` | `None` | Optional trace endpoint. |
| `POXBOT_TRACE_OTLP_METRICS_ENDPOINT` | `TRACE_CONFIG__OTLP_METRICS_ENDPOINT` | `None` | Optional metric endpoint. |
| `POXBOT_TRACE_LOKI_URL` | `TRACE_CONFIG__LOKI_URL` | `http://127.0.0.1:3100/loki/api/v1/push` | Loki log ingestion; an empty string disables this handler. |
| `POXBOT_TRACE_PROMETHEUS_HOST` | `TRACE_CONFIG__PROMETHEUS_HOST` | `0.0.0.0` | Metrics bind address; use `127.0.0.1` for local access only. |
| `POXBOT_TRACE_PROMETHEUS_SERVER_PORT` | `TRACE_CONFIG__PROMETHEUS_SERVER_PORT` | `8001` | Metrics HTTP port. |
| `POXBOT_TRACE_INSECURE` | `TRACE_CONFIG__INSECURE` | `true` | Use plaintext OTLP transport. |
| `POXBOT_TRACE_SAMPLING_RATIO` | `TRACE_CONFIG__SAMPLING_RATIO` | `1.0` | Root trace sampling ratio, from `0.0` to `1.0`. |
| `POXBOT_TRACE_EXPORT_INTERVAL_MS` | `TRACE_CONFIG__EXPORT_INTERVAL_MS` | `15000` | Trace batch delay and metric export interval in milliseconds. |
| `POXBOT_TRACE_MAX_BATCH_SIZE` | `TRACE_CONFIG__MAX_BATCH_SIZE` | `512` | Maximum spans per export batch; the trace queue is four times this size. |

## Logging

Log levels accept `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`.

| Environment alias | Nested environment key | Default |
| --- | --- | --- |
| `POXBOT_LOG_ENABLED` | `LOGGER__ENABLED` | `true` |
| `POXBOT_LOG_LEVEL` | `LOGGER__LEVEL` | `DEBUG` |
| `POXBOT_LOG_FILE_ENABLED` | `LOGGER__FILE_LOGGING__ENABLED` | `true` |
| `POXBOT_LOG_FILE_DIRECTORY` | `LOGGER__FILE_LOGGING__DIRECTORY` | Application user log directory. |
| `POXBOT_LOG_FILE_ENCODING` | `LOGGER__FILE_LOGGING__ENCODING` | `utf-8` |
| `POXBOT_LOG_FILE_FORMAT` | `LOGGER__FILE_LOGGING__FORMAT` | `json` |
| `POXBOT_LOG_CONSOLE_ENABLED` | `LOGGER__CONSOLE_LOGGING__ENABLED` | `true` |
| `POXBOT_LOG_CONSOLE_FORMAT` | `LOGGER__CONSOLE_LOGGING__FORMAT` | `rich` |
| `POXBOT_LOG_CONSOLE_LEVEL` | `LOGGER__CONSOLE_LOGGING__LEVEL` | `INFO` |
| `POXBOT_LOG_CONSOLE_RICH_TRACEBACKS` | `LOGGER__CONSOLE_LOGGING__RICH_TRACEBACKS` | `true` |
| `POXBOT_LOG_CONSOLE_MARKUP` | `LOGGER__CONSOLE_LOGGING__MARKUP` | `true` |
| `POXBOT_LOG_CONSOLE_SOFT_WRAP` | `LOGGER__CONSOLE_LOGGING__SOFT_WRAP` | `false` |

File logging writes `main.log`, rotates at midnight UTC, and retains up to 30
rotated files. Runtime activity and external storage management affect actual retention.

Console formats are `rich`, `plain`, and `json`. File formats are `plain` and
`json`. JSON console output is JSON Lines: one JSON object per physical line.
Set `POXBOT_LOG_CONSOLE_SOFT_WRAP=true` to disable Rich word wrapping and
terminal-width fitting. This setting does not affect plain or JSON output.

## Language models

| Environment alias | Nested environment key | Default | Accepted values |
| --- | --- | --- | --- |
| `POXBOT_LLM_PROVIDER` | `LLM_CONFIG__PROVIDER_TYPE` | `openrouter` | `openrouter`, `ollama`, `gemini`, `openai` |
| `POXBOT_LLM_MODEL` | `LLM_CONFIG__MODEL_ID` | Empty string. | Provider-specific model ID. |

These fields select the backend and model; credentials and installed optional
dependencies must also match the integration.

## Bot settings

| Environment alias | Nested environment key | Default |
| --- | --- | --- |
| `POXBOT_BOT_NAME` | `BOT_CONFIG__BOT_NAME` | `p0x38's bot` |
| `POXBOT_DEFAULT_LANGUAGE` | `BOT_CONFIG__DEFAULT_LANGUAGE` | `en_US` |
| `POXBOT_BOT_PREFIX` | `BOT_CONFIG__BOT_PREFIX` | `pox/` |
| `POXBOT_ENVIRONMENT` | `BOT_CONFIG__ENVIRONMENT` | `dev` |

The prefix controls text commands. Discord mentions are also accepted by the
standard bootstrap. The configured bot name does not change the Discord account's username.

## Piper TTS

| Environment alias | Nested environment key | Default |
| --- | --- | --- |
| `POXBOT_PIPER_DEFAULT_VOICE` | `PIPER_TTS__DEFAULT_VOICE` | `en_US-john-medium` |
| `POXBOT_PIPER_ALLOWED_VOICES` | `PIPER_TTS__ALLOWED_VOICES` | See the settings schema. |

The allowed list must be nonempty, contain valid voice IDs, and include the
default voice. Configure the list in JSON; both environment spellings for
`allowed_voices` currently pass a string through to validation and are rejected.
For example, merge this section into your configuration:

```json
{
  "piper_tts": {
    "default_voice": "en_US-john-medium",
    "allowed_voices": ["en_US-john-medium", "en_US-ryan-high"]
  }
}
```

## Startup controls

These variables are read directly by the application rather than stored as
settings fields:

| Variable | Purpose |
| --- | --- |
| `POXBOT_CONFIG_PATH` | Custom JSON configuration path used by the bot bootstrap. |
| `POXBOT_PROFILE_EXTENSIONS` | Set to `1` to enable extension profiling. |

## Examples

A local `.env` can contain:

```dotenv
POXBOT_DISCORD_TOKEN=replace-with-your-bot-token
POXBOT_DATABASE_HOST=127.0.0.1
POXBOT_DATABASE_PORT=5432
POXBOT_DATABASE_USER=poxbot
POXBOT_DATABASE_PASSWORD=replace-with-your-database-password
POXBOT_DATABASE_NAME=poxbot
POXBOT_TRACE_ENABLED=false
```

JSON uses nested field names:

```json
{
  "database_config": {
    "host": "127.0.0.1",
    "port": 5432,
    "name": "poxbot"
  },
  "trace_config": {
    "enabled": false
  },
  "bot_config": {
    "bot_prefix": "pox/",
    "default_language": "en_US"
  }
}
```

From the repository root, check environment names and values without connecting
to Discord:

```shell
uv run poxbot config env_check
uv run poxbot config validate
```

These checks validate configuration syntax and values, not token validity or
database connectivity. The configuration CLI currently loads the default JSON
path; `POXBOT_CONFIG_PATH` is applied by the bot bootstrap.
