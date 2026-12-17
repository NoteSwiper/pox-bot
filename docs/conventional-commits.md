# Conventional Commits

Use [Conventional Commits](https://www.conventionalcommits.org/) for commit
messages. Choose the type that describes the change's main purpose and write
a short description of its effect.

```text
<type>[optional scope][!]: <description>
```

Use a scope when it helps identify the affected feature, such as
`fix(economy): correct withdrawal balance`. Mark breaking changes with `!`
or a `BREAKING CHANGE:` footer, explaining the impact and migration steps.

| Type       | Description                             | Example                                |
| ---------- | --------------------------------------- | -------------------------------------- |
| `feat`     | Add a new feature                       | `feat: add OpenRouter support`         |
| `fix`      | Fix a bug                               | `fix: fix retry handling`              |
| `docs`     | Documentation changes                   | `docs: update README`                  |
| `style`    | Formatting or style changes             | `style: format imports`                |
| `refactor` | Refactor code without changing behavior | `refactor: simplify provider handling` |
| `perf`     | Improve performance                     | `perf: optimize caching`               |
| `test`     | Add or modify tests                     | `test: add OpenRouter tests`           |
| `build`    | Build system or dependency changes      | `build: update dependencies`           |
| `ci`       | CI/CD configuration changes             | `ci: update GitHub Actions`            |
| `chore`    | Maintenance or miscellaneous changes    | `chore: remove unused code`            |
| `revert`   | Revert a previous commit                | `revert: feat: add OpenRouter support` |

Prefer specific descriptions such as `fix(cache): exclude expired disk entries`
over vague messages such as `fix: update files`. Use the commit body for
additional reasoning and validation when needed.

See [CONTRIBUTING.md](../CONTRIBUTING.md#commit-messages) for the contribution workflow.
