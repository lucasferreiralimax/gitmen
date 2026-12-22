"""Definição dos subcomandos (Typer). Montado depois do i18n para a ajuda sair traduzida."""
import os
from typing import List, Optional

import typer

from . import commands, ui
from .config import get_setting
from .ui import t

try:  # Python 3.9+
    from typing import Annotated
except ImportError:  # pragma: no cover
    from typing_extensions import Annotated

COMMANDS = (
    "install", "update", "outdated", "status", "pull", "audit", "run", "ncu", "ng", "expo",
    "clone", "github", "doctor", "config", "language", "menu",
)


def _base(ctx):
    return ctx.obj["base_dir"]


def _ignore(value):
    """--ignore da linha de comando + lista `ignore` salva na config."""
    saved = get_setting("ignore") or []
    extra = [i.strip() for i in (value or "").split(",") if i.strip()]
    return list(dict.fromkeys(list(saved) + extra))


def build_app():
    app = typer.Typer(
        name="gitmen",
        help=t("help_app"),
        rich_markup_mode="rich",
        context_settings={"help_option_names": ["-h", "--help"]},
        invoke_without_command=True,
        no_args_is_help=False,
        add_completion=True,
        pretty_exceptions_enable=False,
    )

    def version_callback(value: bool):
        if value:
            ui.console.print(f"[brand]gitmen[/] {ui.version()}")
            raise typer.Exit()

    @app.callback()
    def main(
        ctx: typer.Context,
        base: Annotated[
            Optional[str],
            typer.Option("--base", "-b", help=t("help_base"), envvar="GITMEN_BASE", show_default=False),
        ] = None,
        version: Annotated[
            bool,
            typer.Option("--version", "-v", help=t("help_version"), callback=version_callback, is_eager=True),
        ] = False,
    ):
        ctx.ensure_object(dict)
        ctx.obj["base_dir"] = os.path.abspath(os.path.expanduser(base or get_setting("base_dir")))
        if ctx.invoked_subcommand is None:
            from .menu import interactive_menu

            interactive_menu(ctx.obj["base_dir"])

    msg_opt = typer.Option("--message", "-m", help=t("help_message"), show_default=False)
    push_opt = typer.Option("--push/--no-push", help=t("help_push"), show_default=False)
    ignore_opt = typer.Option("--ignore", "-i", help=t("help_ignore"), show_default=False)

    @app.command(help=t("help_update"), rich_help_panel=t("panel_deps"))
    def update(
        ctx: typer.Context,
        projects: Annotated[str, typer.Argument(help=t("help_projects"), show_default=False)],
        ignore: Annotated[Optional[str], ignore_opt] = None,
        message: Annotated[Optional[str], msg_opt] = None,
        push: Annotated[Optional[bool], push_opt] = None,
        dry_run: Annotated[bool, typer.Option("--dry-run", help=t("help_dry_run"))] = False,
        test: Annotated[bool, typer.Option("--test", "-t", help=t("help_test"))] = False,
        pr: Annotated[bool, typer.Option("--pr", help=t("help_pr"))] = False,
    ):
        results = commands.update_projects(
            projects,
            _base(ctx),
            ignore=_ignore(ignore),
            commit_message=message or get_setting("commit_message"),
            push=get_setting("push") if push is None else push,
            dry_run=dry_run,
            run_tests=test,
            pr=pr,
        )
        if any(state == "failed" for _, state, _ in results):
            raise typer.Exit(1)

    @app.command(help=t("help_install"), rich_help_panel=t("panel_deps"))
    def install(
        ctx: typer.Context,
        projects: Annotated[Optional[str], typer.Argument(help=t("help_install_projects"), show_default=False)] = None,
        missing: Annotated[bool, typer.Option("--missing", help=t("help_missing"))] = False,
        frozen: Annotated[bool, typer.Option("--frozen", help=t("help_frozen"))] = False,
        jobs: Annotated[int, typer.Option("--jobs", "-j", min=1, max=16, help=t("help_jobs"))] = 4,
    ):
        results = commands.install_all(_base(ctx), only=projects, missing=missing, frozen=frozen, jobs=jobs)
        if any(isinstance(r, Exception) or r["code"] != 0 for r in results):
            raise typer.Exit(1)

    @app.command(help=t("help_outdated"), rich_help_panel=t("panel_deps"))
    def outdated(
        ctx: typer.Context,
        details: Annotated[bool, typer.Option("--details", "-d", help=t("help_details"))] = False,
        no_input: Annotated[bool, typer.Option("--no-input", help=t("help_no_input"))] = False,
    ):
        commands.check_outdated(
            _base(ctx), details=details, interactive=False if no_input else None, push=get_setting("push")
        )

    @app.command(help=t("help_audit"), rich_help_panel=t("panel_deps"))
    def audit(ctx: typer.Context):
        commands.audit_all(_base(ctx))

    @app.command(help=t("help_ncu"), rich_help_panel=t("panel_deps"))
    def ncu(
        ctx: typer.Context,
        projects: Annotated[str, typer.Argument(help=t("help_projects"), show_default=False)],
        message: Annotated[Optional[str], msg_opt] = None,
        push: Annotated[Optional[bool], push_opt] = None,
    ):
        commands.ncu_update(
            projects,
            _base(ctx),
            commit_message=message or get_setting("commit_message"),
            push=get_setting("push") if push is None else push,
        )

    @app.command(help=t("help_ng"), rich_help_panel=t("panel_deps"))
    def ng(
        ctx: typer.Context,
        projects: Annotated[Optional[str], typer.Argument(help=t("help_projects"), show_default=False)] = None,
        project_opt: Annotated[Optional[str], typer.Option("-u", hidden=True)] = None,
        ignore: Annotated[Optional[str], ignore_opt] = None,
        message: Annotated[Optional[str], msg_opt] = None,
        push: Annotated[Optional[bool], push_opt] = None,
    ):
        target = projects or project_opt
        if not target:
            raise typer.BadParameter(t("missing_project"), param_hint="PROJECTS")
        commands.angular_update(
            target,
            _base(ctx),
            ignore=_ignore(ignore),
            commit_message=message or "update: deps of project",
            push=get_setting("push") if push is None else push,
        )

    @app.command(help=t("help_expo"), rich_help_panel=t("panel_deps"))
    def expo(
        ctx: typer.Context,
        projects: Annotated[Optional[str], typer.Argument(help=t("help_projects"), show_default=False)] = None,
        project_opt: Annotated[Optional[str], typer.Option("-u", hidden=True)] = None,
    ):
        target = projects or project_opt
        if not target:
            raise typer.BadParameter(t("missing_project"), param_hint="PROJECTS")
        commands.expo_fix(target, _base(ctx))

    @app.command(help=t("help_status"), rich_help_panel=t("panel_git"))
    def status(
        ctx: typer.Context,
        fetch: Annotated[bool, typer.Option("--fetch", "-f", help=t("help_fetch"))] = False,
        dirty: Annotated[bool, typer.Option("--dirty", help=t("help_dirty"))] = False,
        files: Annotated[bool, typer.Option("--files", help=t("help_files"))] = False,
    ):
        commands.check_status(_base(ctx), fetch=fetch, only_dirty=dirty, files=files)

    @app.command(help=t("help_pull"), rich_help_panel=t("panel_git"))
    def pull(ctx: typer.Context):
        commands.pull_all(_base(ctx))

    @app.command(
        help=t("help_run"),
        rich_help_panel=t("panel_git"),
        context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
    )
    def run(
        ctx: typer.Context,
        command: Annotated[List[str], typer.Argument(help=t("help_run_command"), show_default=False)],
    ):
        # O main passa os argumentos crus (com `--`) em ctx.obj["raw_run"]
        raw = ctx.obj.get("raw_run") or command
        results = commands.run_in_projects(_base(ctx), raw)
        if any(code for _, code in results):
            raise typer.Exit(1)

    @app.command(help=t("help_clone"), rich_help_panel=t("panel_github"))
    def clone(
        ctx: typer.Context,
        user: Annotated[str, typer.Argument(help=t("help_user"), show_default=False)],
        repos: Annotated[Optional[str], typer.Argument(help=t("help_repos"), show_default=False)] = None,
        ssh: Annotated[bool, typer.Option("--ssh", help=t("help_ssh"))] = False,
        forks: Annotated[bool, typer.Option("--forks/--no-forks", help=t("help_forks"))] = True,
        archived: Annotated[bool, typer.Option("--archived/--no-archived", help=t("help_archived"))] = True,
    ):
        selected = [r.strip() for r in (repos or "").split(",") if r.strip()] or None
        commands.clone_repos(user, _base(ctx), selected, ssh=ssh, include_forks=forks, include_archived=archived)

    @app.command(help=t("help_github"), rich_help_panel=t("panel_github"))
    def github(
        user: Annotated[Optional[str], typer.Argument(help=t("help_user"), show_default=False)] = None,
        not_following: Annotated[
            bool, typer.Option("--not-following-back", help=t("help_not_following"))
        ] = False,
        login: Annotated[bool, typer.Option("--login", help=t("help_login"))] = False,
    ):
        commands.check_github(user, only_not_following_back=not_following, login=login)

    @app.command(help=t("help_doctor"), rich_help_panel=t("panel_setup"))
    def doctor(ctx: typer.Context):
        if commands.doctor(_base(ctx)):
            raise typer.Exit(1)

    @app.command(help=t("help_config"), rich_help_panel=t("panel_setup"))
    def config(
        action: Annotated[Optional[str], typer.Argument(help="show | set | unset", show_default=False)] = None,
        key: Annotated[Optional[str], typer.Argument(show_default=False)] = None,
        value: Annotated[Optional[str], typer.Argument(show_default=False)] = None,
    ):
        if action in (None, "show"):
            commands.show_config()
        elif action == "set" and key and value is not None:
            if not commands.set_config(key, value):
                raise typer.Exit(2)
        elif action == "unset" and key:
            if not commands.unset_config(key):
                raise typer.Exit(2)
        else:
            raise typer.BadParameter(t("config_usage"))

    @app.command(help=t("help_language"), rich_help_panel=t("panel_setup"))
    def language(lang: Annotated[Optional[str], typer.Argument(help="en | pt", show_default=False)] = None):
        commands.language(lang)

    @app.command(help=t("help_menu"), rich_help_panel=t("panel_setup"))
    def menu(ctx: typer.Context):
        from .menu import interactive_menu

        interactive_menu(_base(ctx))

    return app
