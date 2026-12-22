import os
import subprocess
from datetime import datetime

from rich.markup import escape

from .. import gitutil, pm, ui
from ..ui import t
from ..utils import error_output, run, split_list, which


def select_packages(outdated, ignored):
    """Devolve ({nome: info} a atualizar, [ignorados presentes])."""
    ignored_set = set(ignored)
    to_update = {name: info for name, info in sorted(outdated.items()) if name not in ignored_set}
    skipped = [name for name in sorted(outdated) if name in ignored_set]
    return to_update, skipped


def group_specs(to_update, dev_names, declared):
    """
    Agrupa os pacotes por (dev, exata) mantendo o estilo de versão do package.json:
    "^1.0.0" vira "pkg@^2.0.0", "~1.0.0" vira "pkg@~2.0.0", "1.0.0" vira "pkg@2.0.0" (exata).
    """
    groups = {}
    for name, info in to_update.items():
        prefix = pm.range_prefix(declared.get(name))
        key = (name in dev_names, prefix == "")
        groups.setdefault(key, []).append(f"{name}@{prefix}{info['latest']}")
    return groups


def pr_body(to_update):
    lines = ["Dependency updates made with [gitmen](https://pypi.org/project/gitmen/):", ""]
    for name, info in to_update.items():
        lines.append(f"- `{name}`: {info.get('current') or '?'} → {info.get('latest')}")
    return "\n".join(lines)


def print_plan(to_update, skipped, dev_names):
    tbl = ui.table(
        t("col_package"),
        (t("col_version"), {"no_wrap": True}),
        (t("col_type"), {"style": "muted"}),
        (t("col_bump"), {"style": "muted"}),
    )
    for name, info in to_update.items():
        kind = ui.bump_kind(info.get("current"), info.get("latest"))
        tbl.add_row(
            f"[pkg]{escape(name)}[/]",
            ui.styled_version(info.get("current"), info.get("latest")),
            "dev" if name in dev_names else "prod",
            f"[{kind}]{kind}[/]" if kind else "",
        )
    for name in skipped:
        tbl.add_row(f"[muted]{escape(name)}[/]", f"[muted]{t('ignored')}[/]", "", "")
    ui.console.print(tbl)


def _run_step(label, command, path):
    with ui.spinner(label):
        return run(command, cwd=path, capture_output=True, text=True)


def update_projects(
    projects,
    base_dir,
    ignore=(),
    commit_message="update: deps of project",
    push=True,
    dry_run=False,
    run_tests=False,
    pr=False,
):
    """Atualiza as dependências de cada projeto para a versão mais recente e faz commit."""
    projects = split_list(projects)
    ignore = split_list(ignore)
    ui.header("update", base_dir, t("projects_count", count=len(projects)))

    if pr and not dry_run and not which("gh"):
        ui.error(t("gh_missing"))
        return []

    results = []
    for name in projects:
        ui.section(name)
        result = _update_one(
            name, os.path.join(base_dir, name), ignore, commit_message, push, dry_run, run_tests, pr
        )
        results.append((name,) + result)

    print_summary(results)
    return results


def _update_one(name, path, ignore, commit_message, push, dry_run, run_tests, pr):
    """Devolve (estado, detalhe) para a tabela de resumo."""
    if not os.path.isdir(path):
        ui.error(t("dir_not_found", path=escape(ui.short_path(path))))
        return "failed", t("dir_not_found_short")
    if not os.path.exists(os.path.join(path, "package.json")):
        ui.skip(t("no_package_json"))
        return "skipped", t("no_package_json")

    manager = pm.detect(path)
    is_repo = os.path.isdir(os.path.join(path, ".git"))

    try:
        with ui.spinner(t("checking_outdated", manager=manager)):
            outdated = pm.outdated(path, manager)
    except (subprocess.CalledProcessError, ValueError, OSError) as e:
        ui.error(t("outdated_failed", manager=manager))
        ui.output_block(error_output(e) if isinstance(e, subprocess.CalledProcessError) else str(e))
        return "failed", t("outdated_failed_short")

    to_update, skipped = select_packages(outdated, ignore)
    if not to_update:
        ui.ok(t("all_up_to_date"))
        return "uptodate", ""

    dev_names = pm.dev_dependencies(path)
    print_plan(to_update, skipped, dev_names)

    if dry_run:
        ui.info(t("dry_run_note"))
        return "dry_run", t("packages_count", count=len(to_update))

    package_files = pm.existing_package_files(path)
    if is_repo:
        dirty = gitutil.dirty_files(path, package_files)
        if dirty:
            ui.warn(t("package_files_dirty", files=escape(", ".join(dirty))))
            return "skipped", t("package_files_dirty_short")

    original_branch = gitutil.current_branch(path) if is_repo else ""
    branch = ""
    if pr and is_repo:
        branch = "gitmen/deps-" + datetime.now().strftime("%Y%m%d-%H%M%S")
        gitutil.create_branch(path, branch)

    def rollback():
        gitutil.restore(path, package_files)
        _run_step(t("reinstalling"), pm.install_all_command(manager), path)
        if branch:
            gitutil.switch(path, original_branch)
            gitutil.delete_branch(path, branch)

    # Instala
    groups = group_specs(to_update, dev_names, pm.dependency_specs(path))
    for command in pm.install_commands(manager, groups):
        result = _run_step(t("installing", manager=manager), command, path)
        if result.returncode != 0:
            ui.error(t("install_failed"))
            ui.output_block(result.stderr or result.stdout)
            if is_repo:
                rollback()
            return "failed", t("install_failed_short")
    ui.ok(t("installed", count=len(to_update)))

    # Testa
    if run_tests:
        test_cmd = pm.test_command(manager, path)
        if not test_cmd:
            ui.skip(t("no_test_script"))
        else:
            result = _run_step(t("running_tests"), test_cmd, path)
            if result.returncode != 0:
                ui.error(t("tests_failed"))
                ui.output_block(result.stdout + "\n" + result.stderr)
                if is_repo:
                    rollback()
                    ui.info(t("rolled_back"))
                return "failed", t("tests_failed_short")
            ui.ok(t("tests_passed"))

    if not is_repo:
        ui.warn(t("not_a_repo"))
        return "updated", t("packages_count", count=len(to_update))

    # Commit
    gitutil.git(path, "add", *package_files, check=True)
    if gitutil.git(path, "diff", "--cached", "--quiet").returncode == 0:
        ui.info(t("nothing_to_commit"))
        if branch:
            gitutil.switch(path, original_branch)
            gitutil.delete_branch(path, branch)
        return "uptodate", t("nothing_to_commit")

    commit = gitutil.git(path, "commit", "-m", commit_message)
    if commit.returncode != 0:
        ui.error(t("commit_failed"))
        ui.output_block(commit.stderr or commit.stdout)
        return "failed", t("commit_failed_short")
    ui.ok(t("committed", message=f"[pkg]{escape(commit_message)}[/]"))
    detail = t("packages_count", count=len(to_update))

    if branch:
        return _open_pr(path, manager, branch, original_branch, commit_message, to_update, detail)

    if push:
        with ui.spinner(t("pushing")):
            pushed = gitutil.git(path, "push")
        if pushed.returncode != 0:
            ui.error(t("push_failed"))
            ui.output_block(pushed.stderr)
            return "committed", t("push_failed_short")
        ui.ok(t("pushed"))
        return "updated", detail

    ui.info(t("not_pushed"))
    return "committed", detail


def _open_pr(path, manager, branch, original_branch, title, to_update, detail):
    try:
        with ui.spinner(t("pushing")):
            pushed = gitutil.git(path, "push", "-u", "origin", branch)
        if pushed.returncode != 0:
            ui.error(t("push_failed"))
            ui.output_block(pushed.stderr)
            return "committed", t("push_failed_short")
        with ui.spinner(t("opening_pr")):
            created = run(
                ["gh", "pr", "create", "--title", title, "--body", pr_body(to_update), "--head", branch],
                cwd=path,
                capture_output=True,
                text=True,
            )
        if created.returncode != 0:
            ui.error(t("pr_failed"))
            ui.output_block(created.stderr or created.stdout)
            return "committed", t("pr_failed_short")
        url = (created.stdout or "").strip().splitlines()[-1] if created.stdout.strip() else ""
        ui.ok(t("pr_opened", url=f"[accent]{escape(url)}[/]"))
        return "pr", url or detail
    finally:
        # Volta para a branch original e deixa o node_modules igual ao package.json dela
        gitutil.switch(path, original_branch)
        _run_step(t("reinstalling"), pm.install_all_command(manager), path)


STATE_STYLE = {
    "updated": ("ok", "state_updated"),
    "committed": ("ok", "state_committed"),
    "pr": ("ok", "state_pr"),
    "uptodate": ("muted", "state_uptodate"),
    "dry_run": ("accent", "state_dry_run"),
    "skipped": ("warn", "state_skipped"),
    "failed": ("err", "state_failed"),
}


def print_summary(results):
    if len(results) < 2:
        ui.console.print()
        return
    ui.section(t("summary"))
    tbl = ui.table(t("col_project"), t("col_result"), (t("col_detail"), {"style": "muted"}))
    for name, state, detail in results:
        style, key = STATE_STYLE.get(state, ("muted", "state_skipped"))
        tbl.add_row(f"[pkg]{escape(name)}[/]", f"[{style}]{t(key)}[/]", escape(detail or ""))
    ui.console.print(tbl)
    ui.console.print()
