import os

from rich.markup import escape

from .. import gitutil, ui
from ..github_api import GitHubError, list_user_repos, load_credentials
from ..ui import t


def filter_repos(repos, selected_repos=None, include_forks=True, include_archived=True):
    """Devolve (repos a clonar, nomes pedidos que não existem). Nomes sem diferenciar maiúsculas."""
    if not include_forks:
        repos = [r for r in repos if not r.get("fork")]
    if not include_archived:
        repos = [r for r in repos if not r.get("archived")]
    if not selected_repos:
        return list(repos), []
    wanted = {name.lower(): name for name in selected_repos}
    chosen = [r for r in repos if r["name"].lower() in wanted]
    found = {r["name"].lower() for r in chosen}
    not_found = sorted(name for key, name in wanted.items() if key not in found)
    return chosen, not_found


def clone_repos(username, base_dir, selected_repos=None, ssh=False, include_forks=True, include_archived=True):
    """Clona os repositórios do usuário (todos ou só os pedidos). Pastas existentes são puladas."""
    ui.header("clone", base_dir, username)
    if not username:
        ui.error(t("missing_username"))
        return []

    _, token = load_credentials()
    try:
        with ui.spinner(t("fetching_repos", user=escape(username))):
            repos = list_user_repos(username, token)
    except GitHubError as e:
        ui.error(t("github_error", error=escape(f"{e.status_code} {e}")))
        return []

    to_clone, not_found = filter_repos(repos, selected_repos, include_forks, include_archived)
    if not to_clone:
        ui.warn(t("no_repos_to_clone", user=escape(username)))
        return []

    os.makedirs(base_dir, exist_ok=True)
    results = []
    with ui.console.status("", spinner="dots", spinner_style="accent") as status:
        for i, repo in enumerate(to_clone, 1):
            name = repo["name"]
            if os.path.exists(os.path.join(base_dir, name)):
                results.append((name, "exists"))
                continue
            status.update(f"[muted]{t('cloning_repo', name=escape(name), i=i, total=len(to_clone))}[/]")
            url = repo["ssh_url"] if ssh else repo["clone_url"]
            result = gitutil.run(["git", "clone", "--quiet", url], cwd=base_dir, capture_output=True, text=True)
            if result.returncode == 0:
                results.append((name, "cloned"))
            else:
                lines = (result.stderr or "").strip().splitlines()
                results.append((name, "failed:" + (lines[-1] if lines else "")))

    cloned = [n for n, s in results if s == "cloned"]
    existing = [n for n, s in results if s == "exists"]
    failed = [(n, s[7:]) for n, s in results if s.startswith("failed:")]

    for name in cloned:
        ui.ok(f"[pkg]{escape(name)}[/]")
    for name, msg in failed:
        ui.error(f"[pkg]{escape(name)}[/] [muted]{escape(msg)}[/]")
    if not_found:
        ui.warn(t("repos_not_found", repos=escape(", ".join(not_found))))

    ui.console.print()
    ui.info(t("clone_summary", cloned=len(cloned), existing=len(existing), failed=len(failed)))
    return results
