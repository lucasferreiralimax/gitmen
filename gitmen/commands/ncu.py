import os

from rich.markup import escape

from .. import gitutil, pm, ui
from ..ui import t
from ..utils import split_list


def ncu_update(projects, base_dir, commit_message="update: deps of project", push=True):
    """npm-check-updates -u + install + commit, em cada projeto."""
    projects = split_list(projects)
    ui.header("ncu", base_dir, t("projects_count", count=len(projects)))
    for name in projects:
        ui.section(name)
        path = os.path.join(base_dir, name)
        if not os.path.isdir(path):
            ui.error(t("dir_not_found", path=escape(ui.short_path(path))))
            continue
        manager = pm.detect(path)
        steps = [
            (t("running_ncu"), ["npx", "--yes", "npm-check-updates", "-u"]),
            (t("installing", manager=manager), pm.install_all_command(manager)),
        ]
        failed = False
        for label, command in steps:
            with ui.spinner(label):
                result = gitutil.run(command, cwd=path, capture_output=True, text=True)
            if result.returncode != 0:
                ui.error(label)
                ui.output_block(result.stderr or result.stdout)
                failed = True
                break
            if command[0] == "npx":
                ui.output_block(result.stdout)
        if failed:
            continue
        commit_and_push(path, commit_message, push)


def commit_and_push(path, message, push):
    if not os.path.isdir(os.path.join(path, ".git")):
        ui.warn(t("not_a_repo"))
        return
    files = pm.existing_package_files(path)
    gitutil.git(path, "add", *files, check=True)
    if gitutil.git(path, "diff", "--cached", "--quiet").returncode == 0:
        ui.info(t("nothing_to_commit"))
        return
    result = gitutil.git(path, "commit", "-m", message)
    if result.returncode != 0:
        ui.error(t("commit_failed"))
        ui.output_block(result.stderr or result.stdout)
        return
    ui.ok(t("committed", message=f"[pkg]{escape(message)}[/]"))
    if not push:
        ui.info(t("not_pushed"))
        return
    with ui.spinner(t("pushing")):
        pushed = gitutil.git(path, "push")
    if pushed.returncode != 0:
        ui.error(t("push_failed"))
        ui.output_block(pushed.stderr)
    else:
        ui.ok(t("pushed"))
