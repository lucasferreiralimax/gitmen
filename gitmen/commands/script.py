import shlex
import subprocess
import i18n
from rich.console import Console
from rich.rule import Rule
from ..codeArt import gitmenArt
from ..utils import list_project_dirs, run, windowsOS

console = Console()


def build_script_command(script_run):
    """
    Aceita uma string (`gitmen -s "npm run build"`) ou a lista de argumentos
    (`gitmen -s npm run build`). No Windows o comando vai como string para o shell.
    """
    if isinstance(script_run, str):
        return script_run if windowsOS else shlex.split(script_run)
    if len(script_run) == 1:
        return build_script_command(script_run[0])
    return subprocess.list2cmdline(script_run) if windowsOS else list(script_run)


# Função para rodar um comando em todos os projetos com package.json
def script(base_dir, script_run):
    command = build_script_command(script_run)
    if not command:
        console.print(f":exclamation: {i18n.t('script.empty_command')}")
        return

    for name, full_path in list_project_dirs(base_dir, "package.json"):
        console.print(
            f":sparkles: {i18n.t('script.installing', fullpath=f'[bold white]{name}[/bold white]')}"
        )
        try:
            result = run(command, cwd=full_path)
            if result.returncode != 0:
                console.print(
                    f":exclamation: {i18n.t('script.install_error', fullpath=f'[bold red]{full_path}[/bold red]')}"
                )
        except FileNotFoundError as e:
            console.print(
                f":exclamation: {i18n.t('script.install_error', fullpath=f'[bold red]{full_path}[/bold red]')}"
            )
            console.print(str(e), markup=False)
            break

        console.print(Rule(style="grey11"))

    console.print(f"[bold red]{gitmenArt}[/bold red]")
    console.print(f":white_check_mark: {i18n.t('script.complete_status')}")
