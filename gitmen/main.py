#!/usr/bin/env python3
import os
import sys
import i18n
import inquirer
from rich.console import Console
from rich.rule import Rule
from .config import i18nConfig, select_language
from .commands import (
    projects_update,
    ncu_update,
    angular_update,
    expo_fix,
    get_cli_version,
    check_outdated,
    check_status,
    check_github,
    script,
    clone_repos,
)
from .codeArt import gitmenArt
from .utils import split_list

console = Console()

DEFAULT_BASE_DIRECTORY = "~/Documents"
DEFAULT_COMMIT_MESSAGE = "update: deps of project"
USAGE_LINES = 16


class UsageError(Exception):
    pass


def parse_args(argv):
    """
    Converte a linha de comando em opções. Nada é executado aqui:
    a ordem dos argumentos (ex.: `-a -b dir`) não muda o resultado.
    """
    opts = {
        "base_directory": os.path.expanduser(DEFAULT_BASE_DIRECTORY),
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
        elif opt == "-b":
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


def print_usage():
    console.print(f"[bold red]{gitmenArt}[/bold red]")
    print(i18n.t("main.usage.description"))
    for i in range(1, USAGE_LINES + 1):
        key = f"main.usage.line{i}"
        text = i18n.t(key)
        if text != key:
            print(text)


def ask_clone_repos():
    try:
        repo_input = input(i18n.t("comman.enter_repos") + ": ")
    except EOFError:
        # Execução não interativa: clona todos
        return None
    return split_list(repo_input) or None


# Menu interativo (sem argumentos)
def interactive_menu(base_directory):
    print_usage()
    console.print(Rule(style="grey11"))

    while True:
        choices = {
            i18n.t("comman.check_outdated_deps"): "check_outdated",
            i18n.t("comman.check_git_status"): "check_status",
            i18n.t("comman.clone_repos"): "clone",
            i18n.t("comman.check_github"): "github",
            i18n.t("comman.select_language"): "language",
            i18n.t("comman.exit"): "exit",
        }
        answers = inquirer.prompt(
            [inquirer.List("choice", message=i18n.t("comman.select_operation"), choices=list(choices))]
        )
        choice = choices.get((answers or {}).get("choice"), "exit")

        if choice == "check_outdated":
            check_outdated(base_directory)
        elif choice == "check_status":
            check_status(base_directory)
        elif choice == "clone":
            answers = inquirer.prompt(
                [
                    inquirer.Text("username", message=i18n.t("comman.enter_username")),
                    inquirer.Text("repo_input", message=i18n.t("comman.enter_repos"), default=""),
                ]
            ) or {}
            username = (answers.get("username") or "").strip()
            selected = split_list(answers.get("repo_input")) or None
            clone_repos(username, base_directory, selected_repos=selected)
        elif choice == "github":
            check_github()
        elif choice == "language":
            select_language()
        else:
            console.print(f"[bold red]{gitmenArt}[/bold red]")
            console.print(":skull: [bold red3]" + i18n.t("comman.goodbye_message") + "[/bold red3]")
            return
        console.print(Rule(style="grey11"))


def run_commands(opts):
    base = opts["base_directory"]
    push = opts["push"]

    for action in opts["actions"]:
        if action == "help":
            print_usage()
            return
        if action == "version":
            get_cli_version()
            return

    for action in opts["actions"]:
        if action == "check_outdated":
            check_outdated(base, push=push)
        elif action == "check_status":
            check_status(base)
        elif action == "script":
            script(base, opts["script"])
        elif action == "github":
            check_github()
        elif action == "clone":
            username, repos = opts["clone"]
            if repos is None:
                repos = ask_clone_repos()
            clone_repos(username, base, selected_repos=repos)
        elif action == "language":
            select_language()

    project = opts["project_directory"]
    type_update = opts["type_update"]
    if type_update == "ncu":
        ncu_update(project, opts["commit_message"], base, push=push)
    elif type_update == "expo":
        expo_fix(project, base)
    elif type_update == "angular":
        angular_update(project, opts["ignored_dependencies"], opts["commit_message"], base, push=push)
    elif project:
        projects_update(project, opts["ignored_dependencies"], opts["commit_message"], base, push=push)


# Função principal do programa
def app():
    try:
        i18nConfig()

        if len(sys.argv) == 1:
            interactive_menu(os.path.expanduser(DEFAULT_BASE_DIRECTORY))
            sys.exit(0)

        try:
            opts = parse_args(sys.argv[1:])
        except UsageError as e:
            console.print(f":x: [bold red]{e}[/bold red]")
            print(i18n.t("main.usage.description"))
            print(i18n.t("main.see_help"))
            sys.exit(2)

        # Só `-b <dir>`: abre o menu interativo nesse diretório
        if not opts["actions"] and not opts["project_directory"]:
            interactive_menu(opts["base_directory"])
            sys.exit(0)

        run_commands(opts)

    except KeyboardInterrupt:
        console.print(f"[bold red]{gitmenArt}[/bold red]")
        console.print(":skull: [bold red3]" + i18n.t("comman.interrupted") + "[/bold red3]")
        sys.exit(130)

    except Exception as e:
        console.print(f":x: [bold red]{i18n.t('comman.error')}[/bold red] {e}", highlight=False)
        sys.exit(1)


if __name__ == "__main__":
    app()
