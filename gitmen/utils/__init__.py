"""Funções de baixo nível, sem saída na tela: execução de comandos e parsing."""
import json
import os
import platform
import shutil
import subprocess

windowsOS = platform.system() == "Windows"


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


def which(name):
    """Caminho do executável no PATH (no Windows, sem olhar a pasta atual)."""
    if windowsOS:
        return resolve_executable(name, os.environ.get("PATH", ""), os.environ.get("PATHEXT", ""))
    return shutil.which(name)


def _windows_command(command):
    """Devolve (comando, shell) seguros para o Windows."""
    if isinstance(command, str):
        # Comando livre do usuário (gitmen run): precisa do shell
        return command, True
    resolved = which(command[0])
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
        return []
    result = []
    for name in sorted(os.listdir(base_dir), key=str.lower):
        if name.startswith("."):
            continue
        full_path = os.path.join(base_dir, name)
        if os.path.isdir(full_path) and os.path.exists(os.path.join(full_path, marker)):
            result.append((name, full_path))
    return result


def split_list(value):
    """'a, b,,c' -> ['a', 'b', 'c']. Também aceita uma lista."""
    if isinstance(value, (list, tuple)):
        value = ",".join(value)
    return [item.strip() for item in (value or "").split(",") if item.strip()]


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


def to_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return str(value)


def error_output(e):
    """Texto mais útil de um CalledProcessError (stderr, senão stdout)."""
    return to_text(getattr(e, "stderr", None)).strip() or to_text(getattr(e, "output", None)).strip()
