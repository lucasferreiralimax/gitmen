import os
import time

from rich.markup import escape

from .. import pm, ui
from ..ui import t
from ..utils import list_project_dirs, run, split_list, which


def select_projects(projects, only=None, missing=False):
    """Filtra (nome, caminho): só os nomes pedidos e/ou só os sem node_modules."""
    wanted = {name.lower() for name in split_list(only)} if only else None
    selected = []
    for name, path in projects:
        if wanted is not None and name.lower() not in wanted:
            continue
        # Sem dependências declaradas o gerenciador nem cria node_modules: nada falta
        if missing and (
            os.path.isdir(os.path.join(path, "node_modules")) or not pm.dependency_specs(path)
        ):
            continue
        selected.append((name, path))
    not_found = []
    if wanted is not None:
        found = {name.lower() for name, _ in projects}
        not_found = sorted(n for n in split_list(only) if n.lower() not in found)
    return selected, not_found


def _install(item, frozen):
    name, path = item
    manager = pm.detect(path)
    if not which(manager):
        return {"manager": manager, "code": None, "seconds": 0, "output": t("manager_missing", manager=manager)}
    command = pm.install_all_command(manager, frozen=frozen)
    start = time.monotonic()
    result = run(command, cwd=path, capture_output=True, text=True)
    return {
        "manager": manager,
        "code": result.returncode,
        "seconds": time.monotonic() - start,
        "output": (result.stderr or result.stdout or "").strip(),
    }


def install_all(base_dir, only=None, missing=False, frozen=False, jobs=4):
    """Instala as dependências de todos os projetos (ou dos escolhidos)."""
    projects, not_found = select_projects(list_project_dirs(base_dir, "package.json"), only, missing)
    ui.header("install", base_dir, t("projects_count", count=len(projects)))

    for name in not_found:
        ui.warn(t("dir_not_found", path=escape(name)))
    if not projects:
        if missing:
            ui.ok(t("install_nothing_missing"))
        else:
            ui.warn(t("no_node_projects", path=escape(ui.short_path(base_dir))))
        return []

    results = ui.parallel_map(
        lambda item: _install(item, frozen), projects, t("installing_all"), key=lambda p: p[0], workers=jobs
    )

    tbl = ui.table(
        t("col_project"),
        (t("col_manager"), {"style": "muted"}),
        t("col_result"),
        (t("col_time"), {"justify": "right", "style": "muted"}),
    )
    failed = []
    for (name, _), result in zip(projects, results):
        if isinstance(result, Exception):
            result = {"manager": "?", "code": 1, "seconds": 0, "output": str(result)}
        if result["code"] == 0:
            label = "[ok]✔[/]"
        else:
            label = f"[err]✖ {t('state_failed')}[/]"
            failed.append((name, result["output"]))
        tbl.add_row(f"[pkg]{escape(name)}[/]", result["manager"], label, f"{result['seconds']:.1f}s")
    ui.console.print(tbl)

    for name, output in failed:
        ui.section(name)
        ui.output_block(output)

    ui.console.print()
    if failed:
        ui.warn(t("run_failed_summary", failed=len(failed), total=len(projects)))
    else:
        ui.ok(t("install_ok", count=len(projects)))
    return results
