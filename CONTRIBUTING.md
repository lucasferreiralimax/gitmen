# Contributing to GitMen

Thanks for helping! Issues and pull requests are welcome.

## Setup

```bash
git clone https://github.com/lucasferreiralimax/gitmen.git
cd gitmen
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

`pip install -e .` makes the `gitmen` command use your working copy, so every change is live.

## Project layout

| Path | What is there |
| --- | --- |
| `gitmen/main.py` | Entry point. Sends old flags (`-u`, `-g`, ...) to the legacy parser and everything else to the CLI. |
| `gitmen/cli.py` | Typer subcommands and their options. |
| `gitmen/commands/` | One module per command. They print with `gitmen.ui`. |
| `gitmen/ui.py` | Theme, symbols, tables, spinners and the parallel progress bar. |
| `gitmen/pm.py` | npm, yarn, pnpm and bun: detection, outdated, install, test and audit commands. |
| `gitmen/gitutil.py` | Git status parsing, pull and branches. |
| `gitmen/utils/` | Running commands safely (Windows included) and parsing helpers. |
| `gitmen/translations/` | `cli.en.yml` and `cli.pt.yml`. |
| `tests/` | pytest suite. |

## Guidelines

- **Text shown to users** goes in both `cli.en.yml` and `cli.pt.yml` and is read with `t("key")`.
  `tests/test_i18n.py` fails when a key is missing in one language. Messages that take a
  `count` need `one:` and `many:` forms. Do not name a placeholder `%{key}`.
- **Run external programs** with `gitmen.utils.run` (or `gitutil.git`), never `subprocess`
  directly: it avoids running executables planted in a project folder on Windows.
- **Parsing goes in pure functions** with tests (see `tests/test_parsing.py`, `tests/test_pm.py`).
- Keep Python 3.9 compatible: no `match`, no `X | Y` type hints.
- Changes that touch a user's repositories (commit, push, install) must leave the repository as
  it was when they fail.

## Screenshots

The images in `docs/images/` are SVG exports of real runs (Rich `export_svg`) on demo
projects. Update them when the output changes.

## Release

1. Bump `version` in `pyproject.toml` and add an entry to `CHANGELOG.md`.
2. Merge to `master` and publish a GitHub release; the `Upload Python Package` workflow
   publishes to PyPI.
