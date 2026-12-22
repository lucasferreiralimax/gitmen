import shlex
import subprocess
import i18n
import inquirer
from inquirer import Checkbox, Text, Confirm
from rich.console import Console
from rich.rule import Rule
from rich.table import Table

from ..codeArt import gitmenArt
from ..utils import list_project_dirs, npm_outdated
from .projects_update import projects_update_from_check

console = Console()


# Função para verificar dependências desatualizadas em todos os projetos
def check_outdated(base_dir, push=True):
    # Estado local: chamar duas vezes pelo menu não acumula resultados
    all_dependencies = {}

    for name, full_path in list_project_dirs(base_dir, "package.json"):
        console.print(
            f":file_folder: {i18n.t('check_outdated.entering_directory', fullpath=f'[bold cyan]{full_path}[/bold cyan]')}"
        )
        try:
            outdated = npm_outdated(full_path)
        except (subprocess.CalledProcessError, ValueError) as e:
            console.print(i18n.t("check_outdated.error", fullpath=full_path))
            console.print(str(getattr(e, "stderr", None) or e), markup=False)
            console.print(Rule(style="grey11"))
            continue

        if outdated:
            all_dependencies[name] = outdated
            print_outdated_table(outdated)
        else:
            console.print(
                f":white_check_mark: [bold]{i18n.t('check_outdated.no_outdated_dependencies', fullpath=f'[bold white]{name}[/bold white]')}[/bold]"
            )
        console.print(Rule(style="grey11"))

    if not all_dependencies:
        console.print(f":warning: {i18n.t('check_outdated.no_projects_update')}")
        console.print(Rule(style="grey11"))
        finish()
        return

    if not confirm_update():
        finish()
        return

    selected_projects = select_projects_to_update(list(all_dependencies))
    console.print(Rule(style="grey11"))
    if not selected_projects:
        console.print(f":x: {i18n.t('check_outdated.no_projects_selected')}")
        finish()
        return

    all_selected_dependencies = sorted(
        {dep for project in selected_projects for dep in all_dependencies[project]}
    )
    ignored_dependencies = select_dependencies_to_ignore(all_selected_dependencies)
    console.print(Rule(style="grey11"))

    projects = {}
    for project in selected_projects:
        outdated = all_dependencies[project]
        projects[project] = [
            [f"{dep}@{info['latest']}" for dep, info in sorted(outdated.items()) if dep not in ignored_dependencies],
            [dep for dep in sorted(outdated) if dep in ignored_dependencies],
        ]

    commit_message = capture_commit_message() or "update: deps of project"
    command = build_command(base_dir, selected_projects, ignored_dependencies, commit_message)

    console.print(Rule(style="grey11"))
    console.print(command, style="turquoise2", markup=False)
    console.print(Rule(style="grey11"))

    if confirm_execution():
        projects_update_from_check(projects, commit_message, base_dir, push=push)
        console.print(
            f":white_check_mark: {i18n.t('check_outdated.command_executed_successfully')}"
        )
    else:
        copy_to_clipboard(command)

    console.print(Rule(style="grey11"))
    finish()


def finish():
    console.print(f"[bold red]{gitmenArt}[/bold red]")
    console.print(f":white_check_mark: {i18n.t('check_outdated.complete_check')}")


def print_outdated_table(outdated):
    table = Table(show_header=True, header_style="bold")
    table.add_column("Package", style="cyan")
    table.add_column("Current")
    table.add_column("Wanted", style="yellow")
    table.add_column("Latest", style="green")
    for name, info in sorted(outdated.items()):
        table.add_row(name, info.get("current") or "-", info.get("wanted") or "-", info.get("latest") or "-")
    console.print(table)


def build_command(base_dir, projects, ignored, commit_message):
    parts = ["gitmen", "-b", base_dir, "-u", ",".join(projects)]
    if ignored:
        parts += ["-i", ",".join(ignored)]
    if commit_message:
        parts += ["-m", commit_message]
    return " ".join(shlex.quote(p) for p in parts)


def copy_to_clipboard(text):
    try:
        import pyperclip

        pyperclip.copy(text)
        console.print(f":clipboard: {i18n.t('check_outdated.command_copied')}")
    except Exception:
        # Sem área de transferência (ex.: Linux sem xclip/SSH): só mostra o comando
        pass


def _prompt(questions, key, default):
    answers = inquirer.prompt(questions)
    if answers is None:  # Ctrl+C dentro do inquirer
        raise KeyboardInterrupt
    return answers.get(key, default)


# Função para capturar a mensagem do commit
def capture_commit_message():
    questions = [Text("commit_message", message=i18n.t("check_outdated.commit_message_prompt"))]
    return (_prompt(questions, "commit_message", "") or "").strip()


# Função para selecionar projetos que precisam ser atualizados
def select_projects_to_update(projects):
    questions = [
        Checkbox(
            "projects",
            message=i18n.t("check_outdated.select_projects_message"),
            choices=projects,
        )
    ]
    return _prompt(questions, "projects", [])


# Função para exibir as dependências e permitir a seleção para ignorar
def select_dependencies_to_ignore(dependencies):
    questions = [
        Checkbox(
            "ignore_dependencies",
            message=i18n.t("check_outdated.select_ignore_dependencies"),
            choices=dependencies,
        )
    ]
    return _prompt(questions, "ignore_dependencies", [])


# Função para perguntar se o usuário deseja executar o comando
def confirm_execution():
    questions = [
        Confirm("execute", message=i18n.t("check_outdated.confirm_execute_command"), default=True)
    ]
    return _prompt(questions, "execute", False)


# Função para perguntar se o usuário deseja criar o update
def confirm_update():
    questions = [
        Confirm("update", message=i18n.t("check_outdated.confirm_update"), default=True)
    ]
    return _prompt(questions, "update", False)
