import os
import re
import subprocess
import i18n
from rich.console import Console
from rich.rule import Rule
from ..utils import deps_logs, log_exception, run, split_list, git_commit_and_push

console = Console()

DEFAULT_COMMIT_MESSAGE = "update: deps of project"


def parse_ng_update_output(output):
    """Extrai os pacotes sugeridos pelo `ng update` (ex.: @angular/core, @angular/cli)."""
    return list(dict.fromkeys(re.findall(r"ng update (@?\w[\w./-]*)", output or "")))


# Função para atualizar dependências de um projeto angular
def angular_update(projects, ignored_dependencies, commit_message, base_dir, push=True):
    ignored = set(split_list(ignored_dependencies))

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
            # --no-install: usa só o @angular/cli do projeto. Sem isso o npx
            # baixaria do registro o pacote "ng", que não é o CLI do Angular.
            text_result = run(
                ["npx", "--no-install", "ng", "update"], cwd=full_path, check=True, text=True, capture_output=True
            )
            packages = [p for p in parse_ng_update_output(text_result.stdout) if p not in ignored]

            if not packages:
                console.print(
                    f":white_check_mark: [bold]{i18n.t('update.up_all_to_date', fullpath=f'[bold white]{project}[/bold white]')}[/bold]"
                )
                console.print(Rule(style="grey11"))
                continue

            message = commit_message
            if message == DEFAULT_COMMIT_MESSAGE:
                message = "update angular: " + ", ".join(p.split("/")[-1] for p in packages)

            deps_logs(deps_up=packages, deps_off=sorted(ignored))
            console.print(f":fire: [bold yellow1]{i18n.t('update.up_outdated_found')}[/]")
            console.print(Rule(style="grey11"))

            # Atualiza todos os pacotes desatualizados de uma vez
            run(["npx", "--no-install", "ng", "update", *packages], cwd=full_path, check=True)
            git_commit_and_push(full_path, message, push=push)
        except subprocess.CalledProcessError as e:
            log_exception(e=e, full_path=full_path)
