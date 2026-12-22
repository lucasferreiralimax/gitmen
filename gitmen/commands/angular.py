import os
import re

from rich.markup import escape

from .. import gitutil, ui
from ..ui import t
from ..utils import split_list
from .ncu import commit_and_push

DEFAULT_COMMIT_MESSAGE = "update: deps of project"


def parse_ng_update_output(output):
    """Extrai os pacotes sugeridos pelo `ng update` (ex.: @angular/core, @angular/cli)."""
    return list(dict.fromkeys(re.findall(r"ng update (@?\w[\w./-]*)", output or "")))


def angular_update(projects, base_dir, ignore=(), commit_message=DEFAULT_COMMIT_MESSAGE, push=True):
    projects = split_list(projects)
    ignored = set(split_list(ignore))
    ui.header("ng", base_dir, t("projects_count", count=len(projects)))

    for name in projects:
        ui.section(name)
        path = os.path.join(base_dir, name)
        if not os.path.isdir(path):
            ui.error(t("dir_not_found", path=escape(ui.short_path(path))))
            continue

        # --no-install: usa só o @angular/cli do projeto. Sem isso o npx
        # baixaria do registro o pacote "ng", que não é o CLI do Angular.
        with ui.spinner(t("checking_ng")):
            result = gitutil.run(
                ["npx", "--no-install", "ng", "update"], cwd=path, capture_output=True, text=True
            )
        if result.returncode != 0:
            ui.error(t("ng_failed"))
            ui.output_block(result.stderr or result.stdout)
            continue

        packages = [p for p in parse_ng_update_output(result.stdout) if p not in ignored]
        if not packages:
            ui.ok(t("all_up_to_date"))
            continue
        for package in packages:
            ui.info(f"[pkg]{escape(package)}[/]")

        message = commit_message
        if message == DEFAULT_COMMIT_MESSAGE:
            message = "update angular: " + ", ".join(p.split("/")[-1] for p in packages)

        with ui.spinner(t("running_ng")):
            updated = gitutil.run(
                ["npx", "--no-install", "ng", "update", *packages], cwd=path, capture_output=True, text=True
            )
        if updated.returncode != 0:
            ui.error(t("ng_failed"))
            ui.output_block(updated.stderr or updated.stdout)
            continue
        ui.ok(t("installed", count=len(packages)))
        commit_and_push(path, message, push)
