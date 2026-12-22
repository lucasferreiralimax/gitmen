import inquirer
from rich.markup import escape

from .. import ui
from ..github_api import GitHubError, get_paginated, load_credentials, save_credentials
from ..ui import t


def ask_credentials(default_username=None):
    answers = inquirer.prompt(
        [
            inquirer.Text("username", message=t("enter_username"), default=default_username),
            inquirer.Password("token", message=t("enter_token")),
        ]
    )
    if answers is None:
        raise KeyboardInterrupt
    username = (answers.get("username") or "").strip()
    token = (answers.get("token") or "").strip() or None
    return username, token


def compare_follows(followers, following):
    """Devolve [(login, segue_de_volta)] para quem o usuário segue."""
    followers_logins = {f["login"] for f in followers}
    return [(f["login"], f["login"] in followers_logins) for f in following]


def followers_not_followed(followers, following):
    """Quem segue o usuário, mas não é seguido de volta."""
    following_logins = {f["login"] for f in following}
    return sorted((f["login"] for f in followers if f["login"] not in following_logins), key=str.lower)


def check_github(username=None, only_not_following_back=False, login=False):
    saved_username, token = load_credentials()
    if login or not (username or saved_username):
        username, token = ask_credentials(username or saved_username)
        if not username:
            return
        save_credentials(username, token)
        ui.ok(t("credentials_saved", user=escape(username)))
    username = username or saved_username

    ui.header("github", detail=username)
    try:
        with ui.spinner(t("fetching_followers")):
            followers = get_paginated(f"/users/{username}/followers", token)
            following = get_paginated(f"/users/{username}/following", token)
    except GitHubError as e:
        if e.status_code in (403, 429):
            ui.error(t("rate_limit"))
        else:
            ui.error(t("github_error", error=escape(f"{e.status_code} {e}")))
        return

    rows = compare_follows(followers, following)
    not_back = [login for login, back in rows if not back]
    fans = followers_not_followed(followers, following)

    tbl = ui.table(t("col_user"), t("col_follows_back"))
    for login, back in sorted(rows, key=lambda r: (r[1], r[0].lower())):
        if only_not_following_back and back:
            continue
        tbl.add_row(
            f"[pkg]{escape(login)}[/]",
            f"[ok]{t('yes')}[/]" if back else f"[err]{t('no')}[/]",
        )
    if tbl.row_count:
        ui.console.print(tbl)

    ui.console.print()
    ui.info(t("followers_summary", followers=len(followers), following=len(following)))
    ui.info(t("not_following_back", count=len(not_back)))
    ui.info(t("fans", count=len(fans)))
    if not token:
        ui.console.print(f"  [muted]{t('token_hint')}[/]")
