# Contributing to pox-bot

Thank you for your interest in contributing to pox-bot!

This guide explains the basic workflow and conventions used when contributing to the project.

## Development Environment

pox-bot currently targets Python 3.12 and 3.13.

The project uses [uv](https://docs.astral.sh/uv/) for dependency and environment management.

Clone the repository and install the development dependencies with:

```bash
uv sync
```

The default uv configuration installs the project's development dependency groups as configured in `pyproject.toml`.

## Code Style

pox-bot uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting.

Run the linter with:

```bash
uv run ruff check .
```

Check formatting with:

```bash
uv run ruff format --check .
```

To format the code automatically:

```bash
uv run ruff format .
```

New code should use appropriate type annotations and follow the existing project structure and conventions.

## Testing

Tests are written with pytest.

Run the test suite with:

```bash
uv run pytest
```

When fixing a bug or adding a feature, add or update tests when practical.

## Database migrations

The database stack is PostgreSQL, SQLAlchemy's async ORM, and `asyncpg`.
The examples below match Alembic 1.20.1, SQLAlchemy 2.1.10, and asyncpg 0.32.0,
the installed versions when this guide was written. Use the project's resolved
dependencies through `uv`; dependency requirements are in [pyproject.toml](pyproject.toml).

### Configuration and model registration

The async migration environment already exists in [alembic/env.py](alembic/env.py).
Do not run `alembic init` again. It loads the database URL through
[ConfigManager](src/poxbot/config/manager.py), including JSON configuration,
environment overrides, and `POXBOT_CONFIG_PATH`. The `sqlalchemy.url` entry in
[alembic.ini](alembic.ini) is not used by this environment.

Set the database driver to `postgresql+asyncpg`. The migration environment does
not use the application's automatic conversion of synchronous driver names.
See [configuration](docs/bot-environment-variables.md#database) for connection
settings. Keep credentials in local configuration, outside version control.

Online migrations use an async engine with `NullPool`, execute Alembic operations
through `connection.run_sync()`, and dispose the engine even if a migration fails.
Offline mode produces SQL without connecting to the database; it still loads
application configuration. Run Alembic as a separate CLI process, rather than
calling its `asyncio.run()` entry point inside the running bot's event loop.

Alembic reads `orm.Base.metadata` after importing the
[ORM registry](src/poxbot/persistence/models/orm/__init__.py). Import every new ORM
model into that registry; importing `Base` alone does not discover model modules.
The registry uses explicit `Name as Name` re-exports, following the existing style.

### Organizing models

Group models by their role, and keep related tables together within a domain.
The intended layout is shown below; some existing modules have not yet moved:

```text
src\poxbot\persistence\models\
    __init__.py
    orm\
        __init__.py
        economy.py
        giveaway.py
        guild_settings.py
        stats.py
        user_profile.py
        user_settings.py
        global_chat_message_reference.py
        global_chat_moderation.py
        metrics.py
        moderation.py
    dataclass\
        economy.py
        giveaway.py
        stats.py
        ticket.py
    pydantic\
        guild_settings.py
        user_settings.py
        contributor.py
        text_transformer.py
```

Use `orm/` for SQLAlchemy table mappings, `dataclass/` for plain data containers,
and `pydantic/` for validation schemas. Keep the root package's existing public
exports working when moving modules. Four related economy tables can remain in
one module; a separate file for every table is not required.

All table mappings must continue to inherit from the existing
[shared Base](src/poxbot/shared/bases/base_orm_model.py). When moving a model,
preserve its class, table names, column definitions, and constraints; update
callers and the registry imports. A module move alone should leave metadata
unchanged and require no schema migration. Check it against a matching development
database with `uv run alembic check`.

### Establishing a baseline

Run commands from the repository root. First inspect the existing history:

```powershell
uv run alembic history --verbose
```

If the repository already has an initial revision, use that history. Generate
an initial revision only when no baseline exists, against an existing, empty
development database. Alembic creates tables inside a database; it does not
create the PostgreSQL database or role for you.

For example, after creating a disposable database named `poxbot_migrations_dev`,
select it in a dedicated PowerShell terminal:

```powershell
$env:POXBOT_DATABASE_NAME = 'poxbot_migrations_dev'
uv run alembic revision --autogenerate -m "create initial schema"
```

Other connection settings still come from your configuration. Keep the bot
stopped against this database: startup currently calls `create_all()`, which
would create tables before Alembic can generate their creation operations.
Close this terminal when finished to discard its database-name override.

Review the generated revision under [alembic/versions/](alembic/versions/).
Against an empty database, it should create the intended tables and indexes.
Check the existing [SQL scripts](src/poxbot/persistence/migrations/) separately;
autogeneration does not automatically include their views or other custom SQL.

Apply the revision and check the result:

```powershell
uv run alembic upgrade head
uv run alembic current
uv run alembic check
```

For an existing database with data, compare its schema with a fresh database
built from the baseline. Reconcile differences first. Only when the schemas
match should you record the baseline revision, using its actual revision ID:

```powershell
uv run alembic stamp BASELINE_REVISION
```

Replace `BASELINE_REVISION` with the reviewed revision ID. `stamp` records a
version without executing migrations; it does not create missing tables or
repair a mismatched schema. Apply any later revisions with `upgrade head`.

### Example: adding an economy column

After establishing the baseline, suppose you want to track consecutive daily
rewards. Add `text` to the SQLAlchemy imports in
[economy_orm.py](src/poxbot/persistence/models/economy_orm.py), then add this field
inside `EconomyUser`:

```python
daily_streak: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
    server_default=text('0'),
)
```

`Mapped[int]` makes the column non-nullable by default. `default=0` supplies a
value for SQLAlchemy inserts; `server_default` supplies a database default,
including for existing rows when the column is added.

Generate a draft revision against an up-to-date development database:

```powershell
uv run alembic revision --autogenerate -m "add economy daily streak"
```

Keep Alembic's generated revision identifiers. The operations should resemble:

```python
import sqlalchemy as sa

from alembic import op


def upgrade() -> None:
    op.add_column(
        'economy_users',
        sa.Column(
            'daily_streak',
            sa.BigInteger(),
            server_default=sa.text('0'),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column('economy_users', 'daily_streak')
```

Review the draft before applying it. Autogeneration can interpret a rename as a
drop and an addition, and tables missing from model metadata can appear as drops.
Keep old revisions self-contained; do not import current application models into
them. Include any data backfill needed before introducing a non-null constraint.

Custom SQLAlchemy `TypeDecorator` classes need particular care: autogeneration
can render application-qualified names without importing them. For schema-only
operations, replace those references with their underlying storage types.
In this project, `GuildConfigType` stores PostgreSQL `JSONB` and
`SettingsDataType` stores `TEXT`:

```python
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

sa.Column('config', postgresql.JSONB(astext_type=sa.Text()), nullable=False)
sa.Column('data', sa.Text(), nullable=False)
```

These types preserve the database schema; serialization remains the ORM's job.
Do not resolve generated references by importing live application models into
old revisions. A data migration needing conversion logic must define or preserve
that logic independently.

Validate on disposable development data:

```powershell
uv run alembic upgrade head
uv run alembic check
uv run alembic downgrade -1
uv run alembic upgrade head
```

The example downgrade deletes the column and its values. Test the affected
application behavior as well. `alembic check` only reports whether autogeneration
would propose operations; it does not prove complete schema or data equivalence.
Server-default comparison is not enabled by the current environment.

For an initial history, preview SQL without a database connection using:

```powershell
uv run alembic upgrade head --sql
```

This emits SQL from the base revision through head, not just pending changes
in an existing database. Some data migrations require an online connection.

### Deployment

Run reviewed migrations once during deployment, before starting bot instances:

```powershell
uv run alembic upgrade head
```

Do not run migrations independently from every bot instance. The current
`create_all()` startup calls create missing tables but do not update existing
ones. Once migration-based setup has been verified for fresh and existing
databases, remove those calls as a separate application change so Alembic owns
schema creation. This guide does not change startup behavior.

## Cache inspection

Every live `poxbot.core.cache.Cache` automatically registers with `cache_manager`.
The info command's cached-values field shows the combined number of unexpired
entries in these caches, including disk-only entries. Each key is counted once per
cache even when it exists in both memory and disk. Separate cache instances are
counted separately, including instances sharing a disk directory. Closed or
garbage-collected caches are excluded; untracked dictionaries and Discord's own
caches are not included.

```python
from poxbot.core.cache import cache_manager

total_items = cache_manager.get_count()
per_cache = cache_manager.snapshot()
```

Snapshots include each cache's ID, namespace, directory, memory count, disk count,
and combined count. Inspection scans and deserializes disk cache files on demand;
use `await asyncio.to_thread(cache_manager.snapshot)` in async code. Counts are
sampled per cache, rather than as one atomic snapshot of the entire process.
The existing `Cache.get_count()` still counts only in-memory entries.

## Background tasks

Use `bot.tasks` (a `poxbot.services.task.TaskManager`) for background coroutines
owned by the bot:

```python
task = bot.tasks.create('refresh-cache', refresh_cache())
```

The manager keeps tasks alive, removes completed tasks, and logs failures.
Use `bot.tasks.cancel('refresh-cache')` to request cancellation of tasks with that
name. Application shutdown cancels and awaits managed tasks before closing
databases and resources. `await bot.tasks.cancel_all()` cancels the currently
tracked tasks, excluding the calling task if it is managed itself.

## Pull Requests

Before opening a pull request:

1. Install the development dependencies with `uv sync`.
2. Run `uv run ruff check .`.
3. Run `uv run ruff format --check .`.
4. Run `uv run pytest`.
5. Review your changes with `git diff`.
6. Make sure your commits have meaningful messages.

Pull requests should briefly explain:

- What was changed
- Why it was changed
- How it was tested
- Any known limitations or breaking changes

Keep pull requests focused when possible. Unrelated changes are usually easier to review when submitted separately.

## Commit Messages

pox-bot follows the [Conventional Commits](https://www.conventionalcommits.org/) format:

```text
<type>[optional scope]: <description>
```

Examples:

```text
feat(markov): add MarkovTokenizer
fix(ai): improve error handling
docs: improve accuracy of docstrings
refactor: strengthen type safety
test(openrouter): add error handling tests
chore(ruff): use explicit rule names for ignores
```

Common types include:

- `feat` — add a new feature
- `fix` — fix a bug
- `docs` — documentation changes
- `refactor` — code restructuring without changing intended behavior
- `test` — add or modify tests
- `perf` — performance improvements
- `build` — build system or dependency changes
- `ci` — CI/CD changes
- `chore` — miscellaneous maintenance

The commit type should describe the main purpose of the commit, not necessarily the number of lines changed.

Prefer descriptions that explain the purpose of the change rather than simply listing files that were modified.

For example:

```text
fix(memory): avoid logging when no objects are collected
```

is generally more useful than:

```text
fix: change memory_manager.py
```

## Issues

When reporting a bug, include enough information to reproduce it whenever possible.

Useful information includes:

- What happened
- What you expected to happen
- Steps to reproduce the problem
- Relevant error messages or logs
- Python and pox-bot versions
- Relevant environment information

For feature requests, describe the problem or use case the feature would solve rather than only proposing a particular implementation.

## Code of Conduct

Please be respectful and constructive when participating in the project.

Contributions, issue reports, and discussions should focus on improving pox-bot and helping other contributors.

## Questions

If you are unsure about a change, feel free to open an issue or discussion before making a large change.
