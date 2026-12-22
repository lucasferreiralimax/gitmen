import os
import subprocess
import i18n
from rich.console import Console
from ..codeArt import gitmenArt
from ..github_api import GitHubError, list_user_repos, load_credentials
from ..utils import run

console = Console()


def clone_repository(repo_url, dest_dir):
    try:
        run(["git", "clone", repo_url], cwd=dest_dir, check=True)
        return True
    except subprocess.CalledProcessError as e:
        console.print(
            f":exclamation: {i18n.t('clone_repos.repo_error', error=f'[bold red]{repo_url}: {e}[/bold red]')}"
        )
        return False


def filter_repos(repos, selected_repos=None):
    """Devolve (repos a clonar, nomes pedidos que não existem). Comparação sem diferenciar maiúsculas."""
    if not selected_repos:
        return list(repos), []
    wanted = {name.lower(): name for name in selected_repos}
    chosen = [r for r in repos if r["name"].lower() in wanted]
    found = {r["name"].lower() for r in chosen}
    not_found = sorted(name for key, name in wanted.items() if key not in found)
    return chosen, not_found


def clone_repos(username, base_directory, selected_repos=None):
    """
    Clona todos os repositórios do usuário ou apenas os nomes em selected_repos (lista de nomes).
    Repositórios que já existem no diretório base são pulados.
    """
    if not username:
        console.print(f":exclamation: {i18n.t('clone_repos.missing_username')}")
        return

    console.print(
        f":inbox_tray: {i18n.t('clone_repos.cloning', user=f'[bold cyan]{username}[/bold cyan]')}"
    )
    _, token = load_credentials()
    try:
        repos = list_user_repos(username, token)
    except GitHubError as e:
        console.print(
            f":exclamation: {i18n.t('clone_repos.github_error', error=f'[bold red]{e.status_code} {e}[/bold red]')}"
        )
        return

    if not repos:
        console.print(
            f":open_file_folder: {i18n.t('clone_repos.empty_user', user=f'[bold red]{username}[/bold red]')}"
        )
        return

    os.makedirs(base_directory, exist_ok=True)

    to_clone, not_found = filter_repos(repos, selected_repos)
    console.print(
        f":memo: {i18n.t('clone_repos.repo_find', repos_size=f'[bold cyan]{len(to_clone)}[/bold cyan]')}"
    )

    for repo in to_clone:
        repo_name = repo["name"]
        dest_dir = os.path.join(base_directory, repo_name)

        if os.path.exists(dest_dir):
            console.print(
                f":fast-forward_button: {i18n.t('clone_repos.repo_exists', repo_name=f'[bold yellow]{repo_name}[/bold yellow]')}"
            )
            continue

        console.print(
            f":white_check_mark: {i18n.t('clone_repos.repo_clone', repo_name=f'[bold cyan]{repo_name}[/bold cyan]', dest_dir=f'[bold cyan]{dest_dir}[/bold cyan]')}"
        )
        # Para repositórios privados, prefira SSH ou um credential helper do git
        clone_repository(repo["clone_url"], base_directory)

    if not_found:
        missing = ", ".join(not_found)
        console.print(
            f":exclamation: {i18n.t('clone_repos.not_found', repos=f'[bold red]{missing}[/bold red]')}"
        )

    console.print(f"[bold red]{gitmenArt}[/bold red]")
    console.print(f":white_check_mark: {i18n.t('clone_repos.complete_clone')}")
