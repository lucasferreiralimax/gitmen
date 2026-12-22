#!/usr/bin/env python3
"""Ponto de entrada: escolhe entre o CLI novo (subcomandos) e as flags antigas (-u, -g, ...)."""
import os
import sys

import i18n

from . import commands, ui
from .config import get_setting, i18nConfig
from .utils import split_list

DEFAULT_COMMIT_MESSAGE = "update: deps of project"

# Flags do formato antigo, mantidas por compatibilidade
LEGACY_FLAGS = {"-u", "-i", "-m", "-a", "-g", "-s", "-n", "--no-push"}
GLOBAL_WITH_VALUE = {"-b", "--base"}


class UsageError(Exception):
    pass


def first_command_index(argv):
    """Índice do primeiro token que não é opção global (-b <dir>), ou None."""
    i = 0
    while i < len(argv):
        if argv[i] in GLOBAL_WITH_VALUE:
            i += 2
            continue
        return i
    return None


def is_legacy(argv):
    i = first_command_index(argv)
    return i is not None and argv[i] in LEGACY_FLAGS


def raw_run_args(argv):
    """Argumentos de `gitmen run ...` exatamente como digitados (o Typer descarta `--`)."""
    i = first_command_index(argv)
    if i is None or argv[i] != "run":
        return None
    rest = argv[i + 1:]
    if not rest or rest[0] in ("-h", "--help"):
        return None
    return rest


def parse_args(argv):
    """
    Formato antigo. Converte a linha de comando em opções sem executar nada:
    a ordem dos argumentos (ex.: `-a -b dir`) não muda o resultado.
    """
    opts = {
        "base_directory": os.path.expanduser(get_setting("base_dir")),
        "project_directory": "",
        "ignored_dependencies": "",
        "type_update": "",
        "commit_message": DEFAULT_COMMIT_MESSAGE,
        "push": True,
        "actions": [],
        "script": None,
        "clone": None,
    }
    args = list(argv)

    def value(opt):
        if not args or args[0].startswith("-"):
            raise UsageError(i18n.t("main.missing_value", option=opt))
        return args.pop(0)

    def optional_project():
        if args and not args[0].startswith("-"):
            opts["project_directory"] = args.pop(0)

    while args:
        opt = args.pop(0)
        if opt in ("-h", "--help"):
            opts["actions"].append("help")
        elif opt in ("-v", "--version"):
            opts["actions"].append("version")
        elif opt in ("-b", "--base"):
            opts["base_directory"] = os.path.expanduser(value(opt))
        elif opt == "-u":
            opts["project_directory"] = value(opt)
        elif opt == "-i":
            opts["ignored_dependencies"] = value(opt)
        elif opt == "-m":
            opts["commit_message"] = value(opt)
        elif opt == "--no-push":
            opts["push"] = False
        elif opt == "-a":
            opts["actions"].append("check_outdated")
        elif opt == "-g":
            opts["actions"].append("check_status")
        elif opt == "-s":
            if not args:
                raise UsageError(i18n.t("main.missing_value", option=opt))
            opts["script"] = list(args)
            args.clear()
            opts["actions"].append("script")
        elif opt == "-n":
            opts["type_update"] = "ncu"
            opts["project_directory"] = value(opt)
        elif opt == "expo":
            opts["type_update"] = "expo"
            optional_project()
        elif opt == "ng":
            opts["type_update"] = "angular"
            optional_project()
        elif opt == "github":
            opts["actions"].append("github")
        elif opt == "clone":
            username = value(opt)
            repos = split_list(args.pop(0)) if args and not args[0].startswith("-") else None
            opts["clone"] = (username, repos)
            opts["actions"].append("clone")
        elif opt == "language":
            opts["actions"].append("language")
        else:
            raise UsageError(i18n.t("main.unknown_option", option=opt))

    if opts["type_update"] and not opts["project_directory"]:
        raise UsageError(i18n.t("main.missing_project"))

    return opts


def run_legacy(opts):
    base = opts["base_directory"]
    push = opts["push"]

    if "help" in opts["actions"]:
        run_cli(["--help"])
        return
    if "version" in opts["actions"]:
        ui.console.print(f"[brand]gitmen[/] {ui.version()}")
        return

    for action in opts["actions"]:
        if action == "check_outdated":
            commands.check_outdated(base, push=push)
        elif action == "check_status":
            commands.check_status(base)
        elif action == "script":
            commands.run_in_projects(base, opts["script"])
        elif action == "github":
            commands.check_github()
        elif action == "clone":
            username, repos = opts["clone"]
            commands.clone_repos(username, base, repos)
        elif action == "language":
            commands.language()

    project = opts["project_directory"]
    kind = opts["type_update"]
    message = opts["commit_message"]
    if kind == "ncu":
        commands.ncu_update(project, base, commit_message=message, push=push)
    elif kind == "expo":
        commands.expo_fix(project, base)
    elif kind == "angular":
        commands.angular_update(project, base, ignore=opts["ignored_dependencies"], commit_message=message, push=push)
    elif project:
        commands.update_projects(
            project, base, ignore=opts["ignored_dependencies"], commit_message=message, push=push
        )

    ui.console.print(f"[muted]{ui.t('legacy_hint')}[/]")


def run_cli(argv):
    from .cli import build_app

    obj = {}
    raw = raw_run_args(argv)
    if raw:
        obj["raw_run"] = raw
    build_app()(args=argv, prog_name="gitmen", obj=obj)


def app():
    try:
        i18nConfig()
        argv = sys.argv[1:]
        if is_legacy(argv):
            try:
                opts = parse_args(argv)
            except UsageError as e:
                ui.error(f"{e}")
                ui.console.print(f"[muted]{i18n.t('main.see_help')}[/]")
                sys.exit(2)
            run_legacy(opts)
        else:
            run_cli(argv)
    except KeyboardInterrupt:
        ui.console.print()
        ui.console.print(f"[brand]☠[/] [muted]{ui.t('interrupted')}[/]")
        sys.exit(130)
    except Exception as e:
        if os.environ.get("GITMEN_DEBUG"):
            raise
        from rich.markup import escape

        ui.error(f"{escape(type(e).__name__)}: {escape(str(e))}")
        ui.console.print(f"[muted]{ui.t('debug_hint')}[/]")
        sys.exit(1)


if __name__ == "__main__":
    app()
