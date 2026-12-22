import re
import shlex
import subprocess
import sys

from ..utils import windowsOS

import inquirer
from rich.markup import escape

from .. import pm, ui
from ..ui import t
from ..utils import error_output, list_project_dirs
from .update import update_projects


def _check(item):
    name, path = item
    manager = pm.detect(path)
    try:
        return {"manager": manager, "outdated": pm.outdated(path, manager), "error": ""}
    except subprocess.CalledProcessError as e:
        lines = error_output(e).splitlines()
        return {"manager": manager, "outdated": {}, "error": lines[-1] if lines else str(e)}
    except (ValueError, OSError) as e:
        return {"manager": manager, "outdated": {}, "error": str(e)}


def bump_counts(outdated):
    counts = {"major": 0, "minor": 0, "patch": 0}
    for info in outdated.values():
        kind = ui.bump_kind(info.get("current"), info.get("latest"))
        if kind:
            counts[kind] += 1
    return counts


def check_outdated(base_dir, details=False, interactive=None, push=True):
    projects = list_project_dirs(base_dir, "package.json")
    ui.header("outdated", base_dir, t("projects_count", count=len(projects)))
    if not projects:
        ui.warn(t("no_node_projects", path=escape(ui.short_path(base_dir))))
        return {}

    results = ui.parallel_map(_check, projects, t("checking"), key=lambda p: p[0])

    found = {}
    tbl = ui.table(
        t("col_project"),
        (t("col_manager"), {"style": "muted"}),
        (t("col_outdated"), {"justify": "right"}),
        ("major", {"justify": "right"}),
        ("minor", {"justify": "right"}),
        ("patch", {"justify": "right"}),
    )
    for (name, _), result in zip(projects, results):
        if isinstance(result, Exception):
            result = {"manager": "?", "outdated": {}, "error": str(result)}
        if result["error"]:
            tbl.add_row(
                f"[pkg]{escape(name)}[/]", result["manager"], f"[err]{t('error')}[/]", "", "", ""
            )
            continue
        outdated = result["outdated"]
        if outdated:
            found[name] = result
            c = bump_counts(outdated)
            tbl.add_row(
                f"[pkg]{escape(name)}[/]",
                result["manager"],
                f"[warn]{len(outdated)}[/]",
                ui.count(c["major"], "major"),
                ui.count(c["minor"], "minor"),
                ui.count(c["patch"], "patch"),
            )
        else:
            tbl.add_row(f"[pkg]{escape(name)}[/]", result["manager"], "[ok]✔[/]", "", "", "")
    ui.console.print(tbl)

    errors = [(n, r) for (n, _), r in zip(projects, results) if isinstance(r, dict) and r["error"]]
    for name, result in errors:
        ui.error(f"[pkg]{escape(name)}[/] [muted]{escape(result['error'])}[/]")

    if details:
        for name, result in found.items():
            ui.section(name)
            _print_details(result["outdated"])

    total = sum(len(r["outdated"]) for r in found.values())
    ui.console.print()
    if not found:
        ui.ok(t("all_projects_up_to_date"))
        return found
    ui.info(t("outdated_total", packages=total, count=len(found)))
    if not details:
        ui.console.print(f"  [muted]{t('details_hint')}[/]")

    if interactive is None:
        interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if interactive:
        _interactive_update(base_dir, found, push)
    return found


def _print_details(outdated):
    tbl = ui.table(t("col_package"), (t("col_version"), {"no_wrap": True}), (t("col_bump"), {"style": "muted"}))
    for name, info in sorted(outdated.items()):
        kind = ui.bump_kind(info.get("current"), info.get("latest"))
        tbl.add_row(
            f"[pkg]{escape(name)}[/]",
            ui.styled_version(info.get("current"), info.get("latest")),
            f"[{kind}]{kind}[/]" if kind else "",
        )
    ui.console.print(tbl)


_PS_SAFE = re.compile(r"[A-Za-z0-9_.:\\/@,~+=-]+")
# O PowerShell trata as aspas tipográficas como aspas simples também
_PS_SINGLE_QUOTES = re.compile("(['\u2018\u2019\u201a\u201b])")


def powershell_quote(arg):
    """
    Aspas do PowerShell: entre aspas simples nada é expandido ($, ;, `, $(...)).
    Toda aspa simples (inclusive as tipográficas) dentro do texto é dobrada.
    fullmatch: uma quebra de linha no final não passa como "segura".
    """
    if _PS_SAFE.fullmatch(arg):
        return arg
    return "'" + _PS_SINGLE_QUOTES.sub(r"\1\1", arg) + "'"


def build_command(base_dir, projects, ignored, commit_message, windows=None):
    """
    Comando equivalente para mostrar e copiar (nunca é executado pelo gitmen).
    Usa as aspas do PowerShell no Windows e as do sh nos demais sistemas.
    """
    windows = windowsOS if windows is None else windows
    parts = ["gitmen", "-b", ui.short_path(base_dir), "update", ",".join(projects)]
    if ignored:
        parts += ["--ignore", ",".join(ignored)]
    if commit_message:
        parts += ["-m", commit_message]
    if windows:
        return " ".join(powershell_quote(p) for p in parts)
    # ~ sem aspas, para o shell expandir
    return " ".join(p if p.startswith("~") and " " not in p else shlex.quote(p) for p in parts)


def _prompt(questions):
    answers = inquirer.prompt(questions)
    if answers is None:
        raise KeyboardInterrupt
    return answers


def _interactive_update(base_dir, found, push):
    ui.console.print()
    if not _prompt([inquirer.Confirm("go", message=t("ask_update"), default=True)])["go"]:
        return
    selected = _prompt(
        [inquirer.Checkbox("projects", message=t("ask_projects"), choices=list(found))]
    )["projects"]
    if not selected:
        ui.warn(t("no_projects_selected"))
        return
    deps = sorted({d for p in selected for d in found[p]["outdated"]})
    ignored = _prompt(
        [inquirer.Checkbox("ignore", message=t("ask_ignore"), choices=deps)]
    )["ignore"]
    message = _prompt([inquirer.Text("message", message=t("ask_message"))])["message"].strip()
    message = message or "update: deps of project"

    command = build_command(base_dir, selected, ignored, message)
    ui.console.print()
    ui.console.print(f"  [accent]$[/] {escape(command)}")
    ui.console.print()

    if _prompt([inquirer.Confirm("run", message=t("ask_run"), default=True)])["run"]:
        update_projects(selected, base_dir, ignore=ignored, commit_message=message, push=push)
    else:
        try:
            import pyperclip

            pyperclip.copy(command)
            ui.ok(t("command_copied"))
        except Exception:
            pass
