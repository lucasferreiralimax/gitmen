# Changelog

## 0.6.0

### New

- Subcommands with their own `--help`: `update`, `outdated`, `audit`, `ncu`, `ng`, `expo`,
  `status`, `pull`, `run`, `clone`, `github`, `doctor`, `config`, `language`, `menu`.
- Shell completion: `gitmen --install-completion`.
- `gitmen install`: installs dependencies in every project (or the ones you list), in
  parallel, with the right package manager. `--missing`, `--frozen` (`npm ci`) and `--jobs`.
- `gitmen pull`: `git pull --ff-only` in every repository, in parallel.
- `gitmen audit`: vulnerabilities by severity for every npm/pnpm project.
- `gitmen doctor`: checks git, node, npm, gh, yarn, pnpm, bun, Git identity, GitHub token and base folder.
- `gitmen config`: saved defaults for `base_dir`, `ignore`, `commit_message`, `push` and `language`.
- `update --dry-run`, `--test` (undo when tests fail) and `--pr` (branch + pull request with gh).
- yarn, pnpm and bun support, detected from `packageManager` or the lockfile.
- `clone --ssh`, `--no-forks`, `--no-archived`.
- `github --not-following-back` and `--login`.
- `GITMEN_BASE` and `GITMEN_CONFIG` environment variables.

### Changed

- New look: one-line header, summary tables, spinners and progress bars, consistent colors.
  The ASCII art now shows only in the interactive menu.
- `outdated`, `status`, `pull` and `audit` check projects in parallel.
- `update` keeps each package in its section and keeps its version style (`^`, `~` or exact).
- `update` skips a project whose `package.json` or lockfile has uncommitted changes.
- Unexpected errors show one line; set `GITMEN_DEBUG=1` for the full traceback.
- Packaging moved from `setup.py` to `pyproject.toml`. New dependency: `typer`.
- The old flags (`-u`, `-n`, `-a`, `-g`, `-s`, ...) still work.

## 0.5.0

### Fixed

- `-u` installed the version already installed instead of the latest one.
- `-u` crashed when nothing was outdated.
- `-n` and `expo` also ran the `-u` update.
- Error messages crashed, and several messages printed `%{fullpath}` literally.
- The Portuguese translation of `clone` never loaded.
- `-g` only worked with Git in English.
- `-s` lost quoted arguments.

### Changed

- GitHub token file is created readable only by you; `GITHUB_TOKEN`/`GH_TOKEN` supported.
- `clone` skips existing folders and lists private repositories with your own token.
- `--no-push` and `--help`; options can come in any order.
- `ng` no longer downloads an unrelated `ng` package when `@angular/cli` is missing.
- On Windows, executables are never taken from the project folder.
- Tests and CI on Linux, macOS and Windows.
