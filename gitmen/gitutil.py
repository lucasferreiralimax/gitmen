"""Operações de git usadas pelos comandos: status, pull, branches."""
import re
import subprocess

from .utils import run  # noqa: F401  (reexportado para os comandos)

_AHEAD = re.compile(r"ahead (\d+)")
_BEHIND = re.compile(r"behind (\d+)")


def git(path, *args, check=False):
    return run(["git", *args], cwd=path, capture_output=True, text=True, check=check)


def parse_branch_header(line):
    """
    Lê a 1ª linha de `git status --porcelain=v1 -b` (sem o '## ').
    Devolve dict(branch, upstream, ahead, behind, gone).
    """
    info = {"branch": "", "upstream": "", "ahead": 0, "behind": 0, "gone": False}
    line = (line or "").strip()
    if line.startswith("No commits yet on "):
        info["branch"] = line[len("No commits yet on "):]
        return info
    if line.startswith("HEAD (no branch)"):
        info["branch"] = "HEAD"
        return info

    tracking = ""
    if " [" in line and line.endswith("]"):
        line, tracking = line.split(" [", 1)
        tracking = tracking[:-1]
    if "..." in line:
        info["branch"], info["upstream"] = line.split("...", 1)
    else:
        info["branch"] = line

    if tracking == "gone":
        info["gone"] = True
    m = _AHEAD.search(tracking)
    if m:
        info["ahead"] = int(m.group(1))
    m = _BEHIND.search(tracking)
    if m:
        info["behind"] = int(m.group(1))
    return info


def parse_porcelain_status(output):
    """Devolve (linha do branch, lista de arquivos alterados)."""
    lines = (output or "").splitlines()
    branch = ""
    if lines and lines[0].startswith("## "):
        branch = lines.pop(0)[3:]
    return branch, [line for line in lines if line.strip()]


def status(path, fetch=False):
    if fetch:
        git(path, "fetch", "--quiet")
    result = git(path, "status", "--porcelain=v1", "-b", check=True)
    header, changes = parse_porcelain_status(result.stdout)
    info = parse_branch_header(header)
    info["changes"] = changes
    return info


def dirty_files(path, files):
    """Quais destes arquivos têm alterações não commitadas."""
    if not files:
        return []
    result = git(path, "status", "--porcelain=v1", "--", *files)
    return [line[3:] for line in result.stdout.splitlines() if line.strip()]


def head(path):
    return git(path, "rev-parse", "HEAD").stdout.strip()


def current_branch(path):
    return git(path, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def pull(path):
    """
    `git pull --ff-only`. Devolve dict(state, commits, branch, message) com
    state em: updated, uptodate, no_upstream, detached, failed.
    """
    info = status(path)
    branch = info["branch"]
    if branch == "HEAD":
        return {"state": "detached", "commits": 0, "branch": branch, "message": ""}
    if not info["upstream"] or info["gone"]:
        return {"state": "no_upstream", "commits": 0, "branch": branch, "message": ""}

    before = head(path)
    result = git(path, "pull", "--ff-only", "--quiet")
    if result.returncode != 0:
        message = (result.stderr or result.stdout or "").strip().splitlines()
        return {
            "state": "failed",
            "commits": 0,
            "branch": branch,
            "message": message[-1] if message else "",
        }
    after = head(path)
    if before == after:
        return {"state": "uptodate", "commits": 0, "branch": branch, "message": ""}
    commits = git(path, "rev-list", "--count", f"{before}..{after}").stdout.strip()
    return {
        "state": "updated",
        "commits": int(commits or 0),
        "branch": branch,
        "message": "",
    }


def create_branch(path, name):
    git(path, "switch", "-c", name, check=True)


def switch(path, name):
    git(path, "switch", name, check=True)


def delete_branch(path, name):
    git(path, "branch", "-D", name)


def restore(path, files):
    if files:
        git(path, "checkout", "--", *files)


def config_value(key):
    try:
        result = run(["git", "config", "--global", key], capture_output=True, text=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
