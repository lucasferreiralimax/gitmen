import json
import os
import platform
import subprocess

import i18n
from rich.console import Console
from rich.rule import Rule

console = Console()
windowsOS = platform.system() == "Windows"

LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml")


def resolve_executable(name, path_env, pathext_env, isfile=os.path.isfile):
    """
    Procura `name` só nas pastas ABSOLUTAS do PATH, nunca na pasta atual.
    No Windows o cmd.exe e o shutil.which olham a pasta atual primeiro, o que
    permitiria a um repositório clonado plantar um git.cmd/npm.cmd.
    """
    if os.path.dirname(name):
        return name
    exts = [e.lower() for e in (pathext_env or ".COM;.EXE;.BAT;.CMD").split(";") if e]
    candidates = [name] if os.path.splitext(name)[1].lower() in exts else []
    candidates += [name + ext for ext in exts]
    for directory in (path_env or "").split(";"):
        directory = directory.strip().strip('"')
        if not directory or not os.path.isabs(directory):
            continue
        for candidate in candidates:
            full = os.path.join(directory, candidate)
            if isfile(full):
                return full
    return None


def _windows_command(command):
    """Devolve (comando, shell) seguros para o Windows."""
    if isinstance(command, str):
        # Comando livre do usuário (-s): precisa do shell
        return command, True
    resolved = resolve_executable(
        command[0], os.environ.get("PATH", ""), os.environ.get("PATHEXT", "")
    )
    if not resolved:
        raise FileNotFoundError(f"{command[0]} not found in PATH")
    command = [resolved, *command[1:]]
    # .cmd/.bat (npm, npx) só rodam via cmd.exe; .exe (git) roda direto, sem shell
    shell = os.path.splitext(resolved)[1].lower() in (".cmd", ".bat")
    return command, shell


def run(command, cwd=None, **kwargs):
    """subprocess.run que no Windows resolve o executável sem olhar a pasta atual."""
    if windowsOS:
        command, shell = _windows_command(command)
        kwargs.setdefault("shell", shell)
        env = dict(kwargs.pop("env", None) or os.environ)
        env["NoDefaultCurrentDirectoryInExePath"] = "1"
        kwargs["env"] = env
    return subprocess.run(command, cwd=cwd, **kwargs)


def list_project_dirs(base_dir, marker):
    """Lista (nome, caminho) dos subdiretórios de base_dir que contêm `marker`."""
    if not os.path.isdir(base_dir):
        console.print(i18n.t("update.up_directory_not_exist", fullpath=base_dir))
        return []
    result = []
    for name in sorted(os.listdir(base_dir)):
        full_path = os.path.join(base_dir, name)
        if os.path.isdir(full_path) and os.path.exists(os.path.join(full_path, marker)):
            result.append((name, full_path))
    return result


def split_list(value):
    """'a, b,,c' -> ['a', 'b', 'c']"""
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def npm_outdated(cwd):
    """
    Roda `npm outdated --json` e devolve {nome: {current, wanted, latest, ...}}.
    O npm sai com código 1 quando há pacotes desatualizados, o que não é erro.
    """
    result = run(
        ["npm", "outdated", "--json", "--depth=0"],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 1):
        raise subprocess.CalledProcessError(
            result.returncode, result.args, output=result.stdout, stderr=result.stderr
        )
    return parse_outdated_json(result.stdout)


def parse_outdated_json(output):
    if not output or not output.strip():
        return {}
    data = json.loads(output)
    if not isinstance(data, dict):
        return {}
    parsed = {}
    for name, info in data.items():
        # Em workspaces o npm pode devolver uma lista para o mesmo pacote
        if isinstance(info, list):
            info = info[0] if info else {}
        if isinstance(info, dict) and info.get("latest"):
            parsed[name] = info
    return parsed


def git_commit_and_push(cwd, commit_message, push=True):
    files = [f for f in ("package.json",) + LOCKFILES if os.path.exists(os.path.join(cwd, f))]
    run(["git", "add", *files], cwd=cwd, check=True)

    # Nada para commitar (ex.: npm não alterou nada) não deve virar erro
    staged = run(["git", "diff", "--cached", "--quiet"], cwd=cwd)
    if staged.returncode == 0:
        console.print(f":information: {i18n.t('update.up_nothing_to_commit')}")
        console.print(Rule(style="grey11"))
        return False

    run(["git", "commit", "-m", commit_message], cwd=cwd, check=True)
    console.print(
        f":fire: [bright_cyan]{i18n.t('update.up_git_commit_message')}[/] [bold white]{commit_message}[/]"
    )
    console.print(Rule(style="grey11"))

    if push:
        run(["git", "push"], cwd=cwd, check=True)
        console.print(f":fire: [bright_cyan]{i18n.t('update.up_git_push')}[/]")
        console.print(Rule(style="grey11"))
    return True


def deps_logs(deps_up, deps_off=None):
    if deps_off:
        for item_ignore in deps_off:
            console.print(
                f":stop_sign: [bright_red]{i18n.t('update.up_ignore_package')}[/] [bold orange4]{item_ignore}[/]"
            )
            console.print(Rule(style="grey11"))
    for item_install in deps_up:
        console.print(
            f":rocket: [cyan]{i18n.t('update.up_update_package')}[/] [bold white]{item_install}[/]"
        )
        console.print(Rule(style="grey11"))


def _to_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return str(value)


def log_exception(e, full_path):
    console.print(i18n.t("update.up_error", fullpath=full_path))
    console.print(i18n.t("update.up_command", command=e.cmd))
    console.print(i18n.t("update.up_return_code", returncode=e.returncode))
    output = _to_text(e.output)
    errors = _to_text(e.stderr)
    if output:
        console.print(i18n.t("update.up_output", output=output), markup=False)
    if errors:
        console.print(i18n.t("update.up_error_details", errors=errors), markup=False)
