import os
import subprocess
import i18n
from rich.console import Console
from rich.rule import Rule
from ..utils import log_exception, run, split_list, git_commit_and_push

console = Console()


# Função para rodar npx npm-check-updates e atualizar
def ncu_update(projects, commit_message, base_dir, push=True):
    for project_dir in split_list(projects):
        full_path = os.path.join(base_dir, project_dir)
        if not os.path.isdir(full_path):
            console.print(i18n.t("ncu_update.ncu_directory_not_exist", fullpath=full_path))
            continue

        console.print(i18n.t("ncu_update.ncu_entering_directory", fullpath=full_path))
        console.print(i18n.t("ncu_update.ncu_running", fullpath=full_path))

        try:
            # Saída direto no terminal: o usuário acompanha o progresso
            run(["npx", "npm-check-updates", "-u"], cwd=full_path, check=True)
            console.print(Rule(style="grey11"))
            run(["npm", "install"], cwd=full_path, check=True)
            console.print(Rule(style="grey11"))
            git_commit_and_push(full_path, commit_message, push=push)
        except subprocess.CalledProcessError as e:
            log_exception(e=e, full_path=full_path)

    console.print(i18n.t("ncu_update.ncu_complete"))
