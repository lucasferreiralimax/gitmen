import os

from rich.markup import escape

from .. import gitutil, ui
from ..config import get_setting
from ..github_api import load_credentials
from ..ui import t
from ..utils import list_project_dirs, run, which

TOOLS = (
    # (nome, obrigatório, argumento de versão)
    ("git", True, "--version"),
    ("node", True, "--version"),
    ("npm", True, "--version"),
    ("npx", True, "--version"),
    ("gh", False, "--version"),
    ("yarn", False, "--version"),
    ("pnpm", False, "--version"),
    ("bun", False, "--version"),
)


def tool_version(name, arg):
    path = which(name)
    if not path:
        return None
    try:
        result = run([name, arg], capture_output=True, text=True, timeout=15)
        first = (result.stdout or result.stderr).strip().splitlines()
        return first[0] if first else "?"
    except Exception:
        return "?"


def doctor(base_dir=None):
    base_dir = base_dir or get_setting("base_dir")
    ui.header("doctor")
    problems = 0

    tbl = ui.table(t("col_check"), t("col_status"), (t("col_detail"), {"style": "muted"}))
    for name, required, arg in TOOLS:
        found = tool_version(name, arg)
        if found:
            tbl.add_row(name, "[ok]✔[/]", escape(found.replace(name, "").strip(" ,:")))
        elif required:
            problems += 1
            tbl.add_row(name, "[err]✖[/]", t("not_installed"))
        else:
            tbl.add_row(name, "[muted]–[/]", t("optional_missing"))

    user_name = gitutil.config_value("user.name")
    user_email = gitutil.config_value("user.email")
    if user_name and user_email:
        tbl.add_row("git user", "[ok]✔[/]", escape(f"{user_name} <{user_email}>"))
    else:
        problems += 1
        tbl.add_row("git user", "[err]✖[/]", t("git_user_missing"))

    _, token = load_credentials()
    if token:
        tbl.add_row("GitHub token", "[ok]✔[/]", t("token_ok"))
    else:
        tbl.add_row("GitHub token", "[muted]–[/]", t("token_missing"))

    if os.path.isdir(base_dir):
        repos = len(list_project_dirs(base_dir, ".git"))
        node = len(list_project_dirs(base_dir, "package.json"))
        tbl.add_row(
            t("base_dir"),
            "[ok]✔[/]",
            escape(ui.short_path(base_dir)) + " " + t("base_dir_counts", repos=repos, node=node),
        )
    else:
        problems += 1
        tbl.add_row(t("base_dir"), "[err]✖[/]", t("base_dir_missing", path=escape(ui.short_path(base_dir))))

    ui.console.print(tbl)
    ui.console.print()
    if problems:
        ui.warn(t("doctor_problems", count=problems))
    else:
        ui.ok(t("doctor_ok"))
    return problems
