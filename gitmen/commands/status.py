import subprocess

from rich.markup import escape

from .. import gitutil, ui
from ..ui import t
from ..utils import error_output, list_project_dirs


def sync_label(info):
    """Texto da coluna de sincronia: ↑2 ↓1, ✔, sem upstream..."""
    if info["branch"] == "HEAD":
        return f"[warn]{t('detached')}[/]"
    if info["gone"]:
        return f"[warn]{t('upstream_gone')}[/]"
    if not info["upstream"]:
        return f"[muted]{t('no_upstream')}[/]"
    parts = []
    if info["ahead"]:
        parts.append(f"[accent]↑{info['ahead']}[/]")
    if info["behind"]:
        parts.append(f"[warn]↓{info['behind']}[/]")
    return " ".join(parts) if parts else "[ok]✔[/]"


def changes_label(changes):
    if not changes:
        return f"[ok]{t('clean')}[/]"
    untracked = sum(1 for c in changes if c.startswith("??"))
    modified = len(changes) - untracked
    parts = []
    if modified:
        parts.append(f"[warn]{t('modified', count=modified)}[/]")
    if untracked:
        parts.append(f"[muted]{t('untracked', count=untracked)}[/]")
    return ", ".join(parts)


def needs_attention(info):
    return bool(info["changes"] or info["ahead"] or info["behind"] or info["gone"])


def check_status(base_dir, fetch=False, only_dirty=False, files=False):
    repos = list_project_dirs(base_dir, ".git")
    ui.header("status", base_dir, t("repos_count", count=len(repos)))
    if not repos:
        ui.warn(t("no_repos", path=escape(ui.short_path(base_dir))))
        return []

    label = t("fetching") if fetch else t("checking")
    results = ui.parallel_map(
        lambda item: gitutil.status(item[1], fetch=fetch), repos, label, key=lambda r: r[0]
    )

    tbl = ui.table(
        t("col_project"),
        (t("col_branch"), {"style": "accent"}),
        (t("col_sync"), {"no_wrap": True}),
        t("col_changes"),
    )
    attention, errors, shown = 0, [], 0
    for (name, _), info in zip(repos, results):
        if isinstance(info, Exception):
            msg = error_output(info) if isinstance(info, subprocess.CalledProcessError) else str(info)
            errors.append((name, msg))
            tbl.add_row(f"[pkg]{escape(name)}[/]", "", f"[err]{t('error')}[/]", "")
            continue
        if needs_attention(info):
            attention += 1
        elif only_dirty:
            continue
        shown += 1
        tbl.add_row(
            f"[pkg]{escape(name)}[/]",
            escape(info["branch"]),
            sync_label(info),
            changes_label(info["changes"]),
        )

    if shown or errors:
        ui.console.print(tbl)

    for name, msg in errors:
        ui.error(f"[pkg]{escape(name)}[/] [muted]{escape(msg.splitlines()[-1] if msg else '')}[/]")

    if files:
        for (name, _), info in zip(repos, results):
            if isinstance(info, dict) and info["changes"]:
                ui.section(name)
                for line in info["changes"]:
                    style = "muted" if line.startswith("??") else "warn"
                    ui.console.print(f"  [{style}]{escape(line)}[/]")

    ui.console.print()
    if attention:
        ui.info(t("status_summary", total=len(repos), attention=attention))
    else:
        ui.ok(t("status_all_clean", total=len(repos)))
    if not fetch:
        ui.console.print(f"  [muted]{t('fetch_hint')}[/]")
    return results
