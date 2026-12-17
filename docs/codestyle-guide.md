# Code style guide

Follow [PEP 8] and the [Google Python style guide], with the repository's
[Ruff configuration](../ruff.toml) taking precedence for automated formatting
and lint rules.

## Formatting and naming

- Use four spaces for indentation and a target line length of 88 characters.
- Use single-quoted strings; let Ruff choose quotes when escaping is needed.
- Use `snake_case` for filenames, functions, and variables, `CapWords` for
  classes, and `UPPER_SNAKE_CASE` for constants.
- Follow existing import patterns and let Ruff sort imports.
- Write docstrings in Google format. Add comments only to clarify non-obvious logic.

## Types, errors, and async code

- Add precise type annotations to new or changed interfaces. Prefer concrete
  types and guards over `Any` or casts that hide a type error.
- Keep code compatible with the Python range in [pyproject.toml](../pyproject.toml).
- Catch specific exceptions. Do not use bare `except:` clauses or silently
  discard failures; use the existing logging and user-response patterns.
- Keep blocking work off the event loop, using existing async APIs or
  `asyncio.to_thread` when appropriate.
- Use the bot's task manager for bot-owned background coroutines, as described
  in [the contributor guide](../CONTRIBUTING.md#background-tasks).

## Checks

Run these commands from the repository root:

```shell
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

To apply formatting, run `uv run ruff format <paths>` for the changed files.
Run relevant tests as described in [CONTRIBUTING.md](../CONTRIBUTING.md#testing).

[PEP 8]: https://peps.python.org/pep-0008/
[Google Python style guide]: https://google.github.io/styleguide/pyguide.html