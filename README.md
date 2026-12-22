# GitMen

[![PyPI](https://img.shields.io/pypi/v/gitmen)](https://pypi.org/project/gitmen/)
[![Python](https://img.shields.io/pypi/pyversions/gitmen)](https://pypi.org/project/gitmen/)
[![Tests](https://github.com/lucasferreiralimax/gitmen/actions/workflows/tests.yml/badge.svg)](https://github.com/lucasferreiralimax/gitmen/actions/workflows/tests.yml)

**Manage many Git and Node.js projects at once.** GitMen looks at every project in a folder
(`~/Documents` by default) and lets you update dependencies, check Git status, pull, audit
and clone, all with one command and one readable table.

[Português](README.pt-BR.md)

![gitmen status](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/status.en.svg)

## Contents

- [Install](#install)
- [Quick start](#quick-start)
- [Commands](#commands)
- [Updating dependencies](#updating-dependencies)
- [Settings](#settings)
- [GitHub token](#github-token)
- [Old flags](#old-flags)
- [Development](#development)

## Install

GitMen needs Python 3.9+, Git and Node.js/npm. [pipx](https://pipx.pypa.io) keeps it isolated:

```bash
pipx install gitmen        # or: pip install gitmen
gitmen doctor              # checks git, node, npm, gh, yarn, pnpm, bun
```

Shell completion (bash, zsh, fish, PowerShell):

```bash
gitmen --install-completion
```

## Quick start

```bash
gitmen                     # interactive menu
gitmen install             # install dependencies in every project
gitmen status              # branch, ahead/behind and changes of every repository
gitmen outdated            # outdated dependencies of every Node project
gitmen update my-app       # update my-app to the latest versions, commit and push
gitmen pull                # git pull --ff-only everywhere
```

Projects are folder names inside the base folder. Use `-b` for another folder, before the command:

```bash
gitmen -b ~/code status
```

## Commands

| Command | What it does |
| --- | --- |
| `gitmen install [projects]` | Install dependencies everywhere (npm, yarn, pnpm or bun per project), in parallel. `--missing` only where `node_modules` is missing, `--frozen` installs exactly the lockfile (`npm ci`). |
| `gitmen update <projects>` | Update dependencies to their latest version, commit and push. |
| `gitmen outdated` | Table of outdated packages per project (`--details` for each package), then offers to update. |
| `gitmen audit` | Vulnerabilities by severity for every npm/pnpm project. |
| `gitmen ncu <projects>` | `npm-check-updates -u`, install and commit. |
| `gitmen ng <projects>` | `ng update` for Angular projects, then commit. |
| `gitmen expo <projects>` | `expo install --fix` (no commit, so you can review). |
| `gitmen status` | Branch, sync (↑ ahead, ↓ behind) and changes. `--fetch` refreshes first, `--dirty` hides clean repositories, `--files` lists the changed files. |
| `gitmen pull` | `git pull --ff-only` in every repository, in parallel. |
| `gitmen run <command>` | Run a command in every project with a `package.json`, e.g. `gitmen run npm test`. |
| `gitmen clone <user> [repos]` | Clone a user's repositories. Existing folders are skipped. `--ssh`, `--no-forks`, `--no-archived`. |
| `gitmen github [user]` | Who you follow and who follows you back. |
| `gitmen doctor` | Check tools, Git identity, GitHub token and base folder. |
| `gitmen config` | Show or change settings. |
| `gitmen language [en\|pt]` | Interface language. |

Every command has its own help: `gitmen update --help`.

## Updating dependencies

![gitmen update --dry-run](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/update.en.svg)

```bash
gitmen update api,web                    # several projects, separated by commas
gitmen update api --dry-run              # only show what would change
gitmen update api -i react,typescript    # skip some packages
gitmen update api -m "chore: deps"       # custom commit message
gitmen update api --test                 # run the test script first; undo if it fails
gitmen update api --pr                   # commit on a new branch and open a pull request (needs gh)
gitmen update api --no-push              # commit only
```

How it works, for each project:

1. Detects the package manager from `packageManager` in `package.json` or from the lockfile (npm, yarn, pnpm or bun).
2. Lists outdated direct dependencies and installs their **latest** version.
   Each package stays in its section (`dependencies` or `devDependencies`) and keeps its
   version style: `^1.0.0` becomes `^2.0.0`, `~1.0.0` becomes `~2.0.0` and an exact `1.0.0` stays exact.
3. Commits only `package.json` and the lockfile. If those files already had uncommitted
   changes, the project is skipped so your work is never mixed into the update commit.
4. Pushes, or opens a pull request with `--pr`.

If the install or the tests fail, `package.json` and the lockfile are restored.

Latest versions can include major updates with breaking changes. Use `--dry-run` or
`gitmen outdated --details` first, and `--test` when the project has tests.

![gitmen outdated](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/outdated.en.svg)

## Settings

Settings live in `~/.gitmen_config.json` (or the file in `GITMEN_CONFIG`):

```bash
gitmen config                                  # show everything
gitmen config set base_dir ~/code              # default folder for every command
gitmen config set ignore react,typescript      # always skip these packages
gitmen config set commit_message "chore: deps" # default commit message
gitmen config set push false                   # commit without pushing by default
gitmen config unset ignore                     # back to the default
```

`-b` and the `GITMEN_BASE` variable override `base_dir` for one run.

## GitHub token

`gitmen clone` and `gitmen github` work without a token, but GitHub then allows only
60 requests per hour and only public repositories are listed. GitMen uses, in this order:

1. `GITHUB_TOKEN` or `GH_TOKEN`
2. the token saved by `gitmen github --login` in `~/.gitmen_github.json` (readable only by you)

With a token of your own account, `clone` also lists your private repositories.

## Old flags

The flags from GitMen 0.4 and 0.5 still work:

| Old | New |
| --- | --- |
| `gitmen -u app -i react -m "msg"` | `gitmen update app -i react -m "msg"` |
| `gitmen -n app` | `gitmen ncu app` |
| `gitmen -a` | `gitmen outdated` |
| `gitmen -g` | `gitmen status` |
| `gitmen -s npm test` | `gitmen run npm test` |
| `gitmen -v` | `gitmen --version` |

## Development

```bash
git clone https://github.com/lucasferreiralimax/gitmen.git
cd gitmen
pipx install -e . --force   # or: pip install -e ".[dev]"
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).

## Contact

### :performing_arts: Com quem você pode conversar sobre o projeto?

#### Who can you talk to about the project?

#### ¿Con quién puedes hablar sobre el proyecto?

#### С кем вы можете поговорить о проекте?

#### 誰がプロジェクトについて話すことができますか？

#### À qui pouvez-vous parler du projet?

#### Proje ile ilgili kiminle konuşabilirsin ?

#### 你能谈谈这个项目吗？

- :ghost: [@lucasferreiralimax](https://github.com/lucasferreiralimax)
- :email: [lucasferreiralimax@gmail.com](mailto:lucasferreiralimax@gmail.com)
