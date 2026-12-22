import shlex
import subprocess

from rich.markup import escape

from .. import ui
from ..ui import t
from ..utils import list_project_dirs, run, windowsOS


def build_script_command(script_run):
    """
    Aceita uma string (`gitmen run "npm run build"`) ou a lista de argumentos
    (`gitmen run npm run build`). No Windows o comando vai como string para o shell.
    """
    if isinstance(script_run, str):
        return script_run if windowsOS else shlex.split(script_run)
    if len(script_run) == 1:
        return build_script_command(script_run[0])
    return subprocess.list2cmdline(script_run) if windowsOS else list(script_run)


def run_in_projects(base_dir, script_run):
    """Roda um comando em cada projeto com package.json, com a saída ao vivo."""
    command = build_script_command(script_run)
    projects = list_project_dirs(base_dir, "package.json")
    shown = command if isinstance(command, str) else " ".join(shlex.quote(c) for c in command)
    ui.header("run", base_dir, shown)
    if not command:
        ui.error(t("empty_command"))
        return []
    if not projects:
        ui.warn(t("no_node_projects", path=escape(ui.short_path(base_dir))))
        return []

    results = []
    for name, path in projects:
        ui.section(name)
        try:
            code = run(command, cwd=path).returncode
        except FileNotFoundError as e:
            ui.error(escape(str(e)))
            return results
        results.append((name, code))

    ui.section(t("summary"))
    tbl = ui.table(t("col_project"), t("col_result"))
    for name, code in results:
        label = "[ok]✔[/]" if code == 0 else f"[err]✖ {t('exit_code', code=code)}[/]"
        tbl.add_row(f"[pkg]{escape(name)}[/]", label)
    ui.console.print(tbl)
    failed = sum(1 for _, code in results if code)
    ui.console.print()
    if failed:
        ui.warn(t("run_failed_summary", failed=failed, total=len(results)))
    else:
        ui.ok(t("run_ok_summary", total=len(results)))
    return results
