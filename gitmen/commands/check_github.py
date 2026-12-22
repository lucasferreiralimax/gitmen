import i18n
import inquirer
from rich.console import Console
from rich.table import Table
from ..codeArt import gitmenArt
from ..github_api import (
    GitHubError,
    get_paginated,
    load_credentials,
    save_credentials,
)

console = Console()


def ask_credentials(default_username=None):
    questions = [
        inquirer.Text(
            "username", message=i18n.t("check_github.enter_username"), default=default_username
        ),
        inquirer.Password("token", message=i18n.t("check_github.enter_token")),
    ]
    answers = inquirer.prompt(questions)
    if answers is None:
        raise KeyboardInterrupt
    username = (answers.get("username") or "").strip()
    token = (answers.get("token") or "").strip() or None
    return username, token


def check_github():
    saved_username, saved_token = load_credentials()

    if saved_username:
        console.print(i18n.t("check_github.using_saved", user=saved_username))
        username, token = saved_username, saved_token
    else:
        console.print(i18n.t("check_github.no_saved"))
        username, token = ask_credentials(saved_username)
        if not username:
            return
        save_credentials(username, token)
        console.print(i18n.t("check_github.saved", user=username))

    try:
        followers = get_paginated(f"/users/{username}/followers", token)
        following = get_paginated(f"/users/{username}/following", token)
    except GitHubError as e:
        if e.status_code in (403, 429):
            console.print(f":x: {i18n.t('check_github.rate_limit')}")
        else:
            console.print(f":x: {i18n.t('check_github.fetch_error', user=username, error=str(e))}")
        return

    console.print(f":white_check_mark: {i18n.t('check_github.followers_count', count=len(followers))}")
    console.print(f":white_check_mark: {i18n.t('check_github.following_count', count=len(following))}")

    display_comparison_table(username, followers, following)

    console.print(f"[bold red]{gitmenArt}[/bold red]")
    console.print(f":white_check_mark: {i18n.t('check_github.complete')}")


def compare_follows(followers, following):
    """Devolve [(login, segue_de_volta)] para quem `username` segue."""
    followers_logins = {f["login"] for f in followers}
    return [(f["login"], f["login"] in followers_logins) for f in following]


def display_comparison_table(username, followers, following):
    rows = compare_follows(followers, following)
    if not rows:
        return

    table = Table(title=i18n.t("check_github.table_title", user=username))
    table.add_column(i18n.t("check_github.col_user"), style="cyan")
    table.add_column(i18n.t("check_github.col_follows_back"))

    # Quem não segue de volta aparece primeiro
    for login, follows_back in sorted(rows, key=lambda r: (r[1], r[0].lower())):
        label = i18n.t("check_github.yes") if follows_back else i18n.t("check_github.no")
        table.add_row(login, f"[green]{label}[/green]" if follows_back else f"[red]{label}[/red]")

    console.print(table)
    not_back = sum(1 for _, back in rows if not back)
    console.print(i18n.t("check_github.not_following_back", count=not_back))
