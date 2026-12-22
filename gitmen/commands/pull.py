from rich.markup import escape

from .. import gitutil, ui
from ..ui import t
from ..utils import list_project_dirs

STATES = {
    "updated": ("ok", "pull_updated"),
    "uptodate": ("muted", "pull_uptodate"),
    "no_upstream": ("muted", "no_upstream"),
    "detached": ("warn", "detached"),
    "failed": ("err", "pull_failed"),
}


def pull_all(base_dir):
    repos = list_project_dirs(base_dir, ".git")
    ui.header("pull", base_dir, t("repos_count", count=len(repos)))
    if not repos:
        ui.warn(t("no_repos", path=escape(ui.short_path(base_dir))))
        return []

    results = ui.parallel_map(lambda r: gitutil.pull(r[1]), repos, t("pulling"), key=lambda r: r[0])

    tbl = ui.table(
        t("col_project"),
        (t("col_branch"), {"style": "accent"}),
        t("col_result"),
        (t("col_detail"), {"style": "muted"}),
    )
    totals = {"updated": 0, "failed": 0, "commits": 0}
    for (name, _), result in zip(repos, results):
        if isinstance(result, Exception):
            result = {"state": "failed", "branch": "", "commits": 0, "message": str(result)}
        style, key = STATES[result["state"]]
        label = t(key, count=result["commits"]) if result["state"] == "updated" else t(key)
        tbl.add_row(
            f"[pkg]{escape(name)}[/]",
            escape(result["branch"]),
            f"[{style}]{label}[/]",
            escape(result["message"]),
        )
        if result["state"] == "updated":
            totals["updated"] += 1
            totals["commits"] += result["commits"]
        elif result["state"] == "failed":
            totals["failed"] += 1
    ui.console.print(tbl)
    ui.console.print()

    if totals["updated"]:
        ui.ok(t("pull_summary", count=totals["updated"], commits=totals["commits"]))
    else:
        ui.ok(t("pull_nothing"))
    if totals["failed"]:
        ui.warn(t("pull_failed_summary", count=totals["failed"]))
    return results
