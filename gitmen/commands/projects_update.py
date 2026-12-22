import os
import subprocess
import i18n
from rich.console import Console
from rich.rule import Rule
from ..utils import (
    deps_logs,
    log_exception,
    npm_outdated,
    run,
    split_list,
    git_commit_and_push,
)

console = Console()


def select_packages(outdated, ignored):
    """Devolve (['pkg@latest', ...], ['ignorados presentes', ...])."""
    ignored_set = set(ignored)
    to_update = [
        f"{name}@{info['latest']}"
        for name, info in sorted(outdated.items())
        if name not in ignored_set
    ]
    skipped = [name for name in sorted(outdated) if name in ignored_set]
    return to_update, skipped


# Função para atualizar dependências de um projeto
def projects_update(projects, ignored_deps, commit_message, base_dir, push=True):
    ignored = split_list(ignored_deps)

    for project_dir in split_list(projects):
        full_path = os.path.join(base_dir, project_dir)
        if not os.path.isdir(full_path):
            console.print(i18n.t("update.up_directory_not_exist", fullpath=full_path))
            continue

        console.print(
            f":sparkles: {i18n.t('update.up_checking_outdated', fullpath=f'[bold white]{project_dir}[/bold white]')}"
        )
        console.print(Rule(style="grey11"))

        try:
            outdated = npm_outdated(full_path)
            packages, skipped = select_packages(outdated, ignored)

            if not packages:
                console.print(
                    f":white_check_mark: [bold]{i18n.t('update.up_all_to_date', fullpath=f'[bold white]{project_dir}[/bold white]')}[/bold]"
                )
                console.print(Rule(style="grey11"))
                continue

            deps_logs(deps_up=packages, deps_off=skipped)
            update_and_commit(full_path, packages, commit_message, push=push)

        except subprocess.CalledProcessError as e:
            log_exception(e=e, full_path=full_path)
        except ValueError as e:
            console.print(i18n.t("update.up_error", fullpath=full_path))
            console.print(str(e), markup=False)


def projects_update_from_check(projects, commit_message, base_dir, push=True):
    """projects: {nome: [[pacotes a atualizar], [pacotes ignorados]]}"""
    for project, (to_update, skipped) in projects.items():
        full_path = os.path.join(base_dir, project)
        if not os.path.isdir(full_path):
            console.print(i18n.t("update.up_directory_not_exist", fullpath=full_path))
            continue

        console.print(
            f":sparkles: {i18n.t('update.up_checking_outdated', fullpath=f'[bold white]{project}[/bold white]')}"
        )
        console.print(Rule(style="grey11"))

        if not to_update:
            console.print(
                f":white_check_mark: [bold]{i18n.t('update.up_all_to_date', fullpath=f'[bold white]{project}[/bold white]')}[/bold]"
            )
            console.print(Rule(style="grey11"))
            continue

        try:
            deps_logs(deps_up=to_update, deps_off=skipped)
            update_and_commit(full_path, to_update, commit_message, push=push)
        except subprocess.CalledProcessError as e:
            log_exception(e=e, full_path=full_path)


def update_and_commit(full_path, packages_names, commit_message, push=True):
    console.print(f":fire: [bold yellow1]{i18n.t('update.up_outdated_found')}[/]")
    console.print(Rule(style="grey11"))

    # Atualiza todos os pacotes desatualizados de uma vez
    run(
        ["npm", "install", *packages_names, "--legacy-peer-deps"],
        cwd=full_path,
        check=True,
    )
    console.print(Rule(style="grey11"))

    run(["git", "status", "--short"], cwd=full_path, check=True)
    git_commit_and_push(full_path, commit_message, push=push)
