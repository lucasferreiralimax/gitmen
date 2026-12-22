import os
import subprocess
import i18n
from rich.console import Console
from rich.rule import Rule
from ..utils import log_exception, run, split_list

console = Console()


# Função para corrigir dependências de um projeto Expo (sem commit: revise antes)
def expo_fix(projects, base_dir):
    for project in split_list(projects):
        full_path = os.path.join(base_dir, project)

        if not os.path.isdir(full_path):
            console.print(i18n.t("update.up_directory_not_exist", fullpath=full_path))
            continue

        console.print(
            f":sparkles: {i18n.t('update.up_checking_outdated', fullpath=f'[bold white]{project}[/bold white]')}"
        )
        console.print(Rule(style="grey11"))

        try:
            run(
                ["npx", "expo", "install", "--fix", "--", "--legacy-peer-deps"],
                cwd=full_path,
                check=True,
            )
            console.print(Rule(style="grey11"))
            run(["git", "status", "--short"], cwd=full_path)
            console.print(Rule(style="grey11"))
        except subprocess.CalledProcessError as e:
            log_exception(e=e, full_path=full_path)
