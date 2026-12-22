import os

from rich.markup import escape

from .. import gitutil, ui
from ..ui import t
from ..utils import split_list


def expo_fix(projects, base_dir):
    """npx expo install --fix em cada projeto (sem commit: revise antes)."""
    projects = split_list(projects)
    ui.header("expo", base_dir, t("projects_count", count=len(projects)))
    for name in projects:
        ui.section(name)
        path = os.path.join(base_dir, name)
        if not os.path.isdir(path):
            ui.error(t("dir_not_found", path=escape(ui.short_path(path))))
            continue
        with ui.spinner(t("running_expo")):
            result = gitutil.run(
                ["npx", "--no-install", "expo", "install", "--fix", "--", "--legacy-peer-deps"],
                cwd=path,
                capture_output=True,
                text=True,
            )
        if result.returncode != 0:
            ui.error(t("expo_failed"))
            ui.output_block(result.stderr or result.stdout)
            continue
        ui.ok(t("expo_done"))
        if os.path.isdir(os.path.join(path, ".git")):
            changes = gitutil.status(path)["changes"]
            for line in changes:
                ui.console.print(f"  [warn]{escape(line)}[/]")
            if changes:
                ui.console.print(f"  [muted]{t('expo_review')}[/]")
