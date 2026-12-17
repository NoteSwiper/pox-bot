# Repository structure

The application uses a `src` layout. Importable code lives in
[src/poxbot/](../src/poxbot/), and tests live in [tests/](../tests/).
This guide describes the main areas rather than listing every file.

## Application code

Paths in this table are relative to `src/poxbot/`.

| Path | Purpose |
| --- | --- |
| [__main__.py](../src/poxbot/__main__.py) and [cli.py](../src/poxbot/cli.py) | Package and `poxbot` command entry points. |
| [bootstrap.py](../src/poxbot/bootstrap.py) | Configuration loading and application context construction. |
| [application/](../src/poxbot/application/) | Bot orchestration, startup, shutdown, and context. |
| [config/](../src/poxbot/config/) | Pydantic settings, environment aliases, and configuration management. |
| [core/](../src/poxbot/core/) | Core utilities, including caches and resource resolution. |
| [dsl/](../src/poxbot/dsl/) | Predicate and template expression parsers. |
| [features/](../src/poxbot/features/) | Feature implementations and domain logic. |
| [infrastructure/](../src/poxbot/infrastructure/) | Logging, metrics, web integrations, and runtime dashboards. |
| [persistence/](../src/poxbot/persistence/) | Database access, models, and migration code. |
| [platforms/discord/extensions/](../src/poxbot/platforms/discord/extensions/) | Discord cogs and command handlers. |
| [services/](../src/poxbot/services/) | Services and managers used by the application. |
| [shared/](../src/poxbot/shared/) | Shared helpers and application path definitions. |
| [assets/](../src/poxbot/assets/) | Bundled resources, default configuration, and locales. |

## Development files

- [tests/](../tests/) contains tests organized by application area and feature.
- [dev_scripts/](../dev_scripts/) contains development scripts.
- [pyproject.toml](../pyproject.toml) defines dependencies, Python support, and packaging.
- [ruff.toml](../ruff.toml), [pyrightconfig.json](../pyrightconfig.json), and
  [pytest.toml](../pytest.toml) configure linting, type checking, and tests.
- [CONTRIBUTING.md](../CONTRIBUTING.md) describes the development workflow.
- [AGENTS.md](../AGENTS.md) provides repository instructions for coding agents.

## Legacy extensions

[cogs-legacy/](../cogs-legacy/) and
[src/poxbot/legacy_cogs/](../src/poxbot/legacy_cogs/) contain legacy extensions.
Use the current Discord extensions directory for new cogs.

## Runtime files

Generated data, configuration, caches, and logs are separate from the source
layout. See [runtime directories](user_directory_structure.md) and
[configuration](bot-environment-variables.md) for their locations and overrides.

## Documentation map

- Development: [code style](codestyle-guide.md),
  [commit messages](conventional-commits.md), and
  [translation style](i18n/style-guide.md).
- Setup: [configuration](bot-environment-variables.md),
  [FFmpeg](installing-ffmpeg.md), [telemetry](metrics-server-docker-compose.md),
  and [Roblox Open Cloud](roblox-opencloud-api-guide.md).
- Text processing: [DSL quick start](inline-dsl-generation-2.md) and
  [DSL reference](inline-dsl-generation-1.md).
- User information: [privacy policy](privacy-policy.md).