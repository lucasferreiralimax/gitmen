import subprocess
import i18n
from rich.console import Console
from rich.markup import escape
from rich.rule import Rule
from ..codeArt import gitmenArt
from ..utils import list_project_dirs, run

console = Console()


def parse_porcelain_status(output):
    """
    Lê `git status --porcelain=v1 -b`.
    Devolve (linha do branch, lista de arquivos alterados).
    """
    lines = (output or "").splitlines()
    branch = ""
    if lines and lines[0].startswith("## "):
        branch = lines.pop(0)[3:]
    return branch, [line for line in lines if line.strip()]


# Função para verificar o status do Git em todos os projetos
def check_status(base_dir):
    for name, full_path in list_project_dirs(base_dir, ".git"):
        console.print(
            f":sparkles: {i18n.t('check_status.checking_git_status', fullpath=f'[bold white]{name}[/bold white]')}"
        )
        try:
            # --porcelain não depende do idioma do git
            result = run(
                ["git", "status", "--porcelain=v1", "-b"],
                cwd=full_path,
                capture_output=True,
                text=True,
                check=True,
            )
            branch, changes = parse_porcelain_status(result.stdout)
            if branch:
                console.print(f":gem: [bold cyan]{escape(branch)}[/bold cyan]", highlight=False)
            if changes:
                for line in changes:
                    console.print(f"  {line}", style="yellow", markup=False)
            else:
                console.print(
                    f":white_check_mark: [bold green]{i18n.t('check_status.clean_working_tree')}[/bold green]"
                )
        except subprocess.CalledProcessError as e:
            console.print(
                f":exclamation: {i18n.t('check_status.git_error', fullpath=f'[bold red]{full_path}[/bold red]')}"
            )
            console.print(e.stderr or "", markup=False)

        console.print(Rule(style="grey11"))

    console.print(f"[bold red]{gitmenArt}[/bold red]")
    console.print(f":white_check_mark: {i18n.t('check_status.complete_status')}")
