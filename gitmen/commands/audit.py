import subprocess

from rich.markup import escape

from .. import pm, ui
from ..ui import t
from ..utils import error_output, list_project_dirs

SEVERITY_STYLE = {"critical": "err", "high": "major", "moderate": "warn", "low": "muted"}


def _audit(item):
    name, path = item
    manager = pm.detect(path)
    try:
        return {"manager": manager, "counts": pm.audit(path, manager), "error": ""}
    except subprocess.CalledProcessError as e:
        lines = error_output(e).splitlines()
        return {"manager": manager, "counts": None, "error": lines[-1] if lines else str(e)}
    except OSError as e:
        return {"manager": manager, "counts": None, "error": str(e)}


def audit_all(base_dir):
    projects = list_project_dirs(base_dir, "package.json")
    ui.header("audit", base_dir, t("projects_count", count=len(projects)))
    if not projects:
        ui.warn(t("no_node_projects", path=escape(ui.short_path(base_dir))))
        return []

    results = ui.parallel_map(_audit, projects, t("auditing"), key=lambda p: p[0])

    tbl = ui.table(
        t("col_project"),
        (t("col_manager"), {"style": "muted"}),
        *[(s, {"justify": "right"}) for s in pm.SEVERITIES],
        ("total", {"justify": "right"}),
    )
    vulnerable, unsupported = 0, 0
    for (name, _), result in zip(projects, results):
        if isinstance(result, Exception):
            result = {"manager": "?", "counts": None, "error": str(result)}
        counts = result["counts"]
        if result["error"]:
            tbl.add_row(f"[pkg]{escape(name)}[/]", result["manager"], f"[err]{t('error')}[/]", "", "", "", "")
            continue
        if counts is None:
            unsupported += 1
            tbl.add_row(f"[pkg]{escape(name)}[/]", result["manager"], f"[muted]{t('unsupported')}[/]", "", "", "", "")
            continue
        if counts["total"]:
            vulnerable += 1
        tbl.add_row(
            f"[pkg]{escape(name)}[/]",
            result["manager"],
            *[ui.count(counts[s], SEVERITY_STYLE[s]) for s in pm.SEVERITIES],
            f"[pkg]{counts['total']}[/]" if counts["total"] else "[ok]✔[/]",
        )
    ui.console.print(tbl)
    ui.console.print()

    if vulnerable:
        ui.warn(t("audit_summary", count=vulnerable))
        ui.console.print(f"  [muted]{t('audit_hint')}[/]")
    else:
        ui.ok(t("audit_clean"))
    if unsupported:
        ui.console.print(f"  [muted]{t('audit_unsupported_note')}[/]")
    return results
