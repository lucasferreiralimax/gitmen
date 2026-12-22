"""Suporte a gerenciadores de pacote: npm, yarn, pnpm e bun."""
import json
import os
import re
import subprocess

from .utils import parse_outdated_json, run

MANAGERS = ("npm", "yarn", "pnpm", "bun")

# Ordem importa: o primeiro lockfile encontrado decide
LOCKFILES = (
    ("pnpm-lock.yaml", "pnpm"),
    ("yarn.lock", "yarn"),
    ("bun.lock", "bun"),
    ("bun.lockb", "bun"),
    ("package-lock.json", "npm"),
    ("npm-shrinkwrap.json", "npm"),
)

PACKAGE_FILES = ("package.json",) + tuple(name for name, _ in LOCKFILES)


def read_package_json(path):
    try:
        with open(os.path.join(path, "package.json"), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def detect(path):
    """Descobre o gerenciador pelo campo packageManager ou pelo lockfile (padrão: npm)."""
    declared = str(read_package_json(path).get("packageManager") or "")
    name = declared.split("@", 1)[0]
    if name in MANAGERS:
        return name
    for lockfile, manager in LOCKFILES:
        if os.path.exists(os.path.join(path, lockfile)):
            return manager
    return "npm"


def existing_package_files(path):
    return [f for f in PACKAGE_FILES if os.path.exists(os.path.join(path, f))]


def outdated(path, manager):
    """
    {nome: {current, wanted, latest}} das dependências diretas desatualizadas.
    pnpm tem saída JSON própria; para npm, yarn e bun o `npm outdated` lê o node_modules.
    Os dois saem com código 1 quando há pacotes desatualizados, o que não é erro.
    """
    if manager == "pnpm":
        command = ["pnpm", "outdated", "--format", "json"]
    else:
        command = ["npm", "outdated", "--json", "--depth=0"]
    result = run(command, cwd=path, capture_output=True, text=True)
    if result.returncode not in (0, 1):
        raise subprocess.CalledProcessError(
            result.returncode, result.args, output=result.stdout, stderr=result.stderr
        )
    return parse_outdated_json(result.stdout)


def dev_dependencies(path):
    return set((read_package_json(path).get("devDependencies") or {}).keys())


_EXACT = re.compile(r"^\d+\.\d+\.\d+(?:[-+][\w.+-]*)?$")


def range_prefix(spec):
    """Estilo da versão no package.json: '^', '~' ou '' (exata). Outros formatos viram '^'."""
    spec = (spec or "").strip()
    if spec.startswith("~"):
        return "~"
    if _EXACT.match(spec):
        return ""
    return "^"


def dependency_specs(path):
    """{nome: versão declarada} de dependencies + devDependencies + optionalDependencies."""
    data = read_package_json(path)
    specs = {}
    for section in ("optionalDependencies", "dependencies", "devDependencies"):
        specs.update(data.get(section) or {})
    return specs


# (adicionar, adicionar como dev, flag de versão exata, flags extras)
_ADD = {
    "npm": (["npm", "install"], ["npm", "install", "--save-dev"], "--save-exact", ["--legacy-peer-deps"]),
    "yarn": (["yarn", "add"], ["yarn", "add", "--dev"], "--exact", []),
    "pnpm": (["pnpm", "add"], ["pnpm", "add", "--save-dev"], "--save-exact", []),
    "bun": (["bun", "add"], ["bun", "add", "--dev"], "--exact", []),
}


def install_commands(manager, groups):
    """
    groups: {(dev: bool, exact: bool): ['pkg@^1.2.3', ...]}
    Um comando por grupo, mantendo a seção (dependencies/devDependencies)
    e o estilo de versão (^, ~ ou exata) de cada pacote.
    """
    add, add_dev, exact_flag, extra = _ADD[manager]
    commands = []
    for dev in (False, True):
        for exact in (False, True):
            specs = groups.get((dev, exact)) or []
            if not specs:
                continue
            command = list(add_dev if dev else add)
            if exact:
                command.append(exact_flag)
            commands.append(command + list(specs) + extra)
    return commands


def install_all_command(manager, frozen=False):
    """Install de todo o projeto. frozen=True instala exatamente o lockfile (como `npm ci`)."""
    if not frozen:
        return [manager, "install"]
    return {
        "npm": ["npm", "ci"],
        "yarn": ["yarn", "install", "--frozen-lockfile"],
        "pnpm": ["pnpm", "install", "--frozen-lockfile"],
        "bun": ["bun", "install", "--frozen-lockfile"],
    }[manager]


def test_command(manager, path):
    """Comando de teste do projeto, ou None se não houver script `test`."""
    scripts = read_package_json(path).get("scripts") or {}
    test = str(scripts.get("test") or "")
    if not test or "no test specified" in test:
        return None
    # `bun test` é o test runner do bun, não o script do package.json
    return ["bun", "run", "test"] if manager == "bun" else [manager, "test"]


SEVERITIES = ("critical", "high", "moderate", "low")


def parse_audit_json(output):
    """Lê `npm audit --json` / `pnpm audit --json` e devolve contagem por severidade."""
    if not output or not output.strip():
        return None
    try:
        data = json.loads(output)
    except ValueError:
        return None
    vulns = (data.get("metadata") or {}).get("vulnerabilities")
    if not isinstance(vulns, dict):
        return None
    counts = {s: int(vulns.get(s) or 0) for s in SEVERITIES}
    counts["total"] = sum(counts.values())
    return counts


def audit(path, manager):
    """Contagem de vulnerabilidades, ou None quando o gerenciador não é suportado."""
    if manager == "pnpm":
        command = ["pnpm", "audit", "--json"]
    elif manager == "npm":
        command = ["npm", "audit", "--json"]
    else:
        return None  # yarn/bun: sem package-lock, o npm audit não funciona
    result = run(command, cwd=path, capture_output=True, text=True)
    counts = parse_audit_json(result.stdout)
    if counts is None and result.returncode not in (0, 1):
        raise subprocess.CalledProcessError(
            result.returncode, result.args, output=result.stdout, stderr=result.stderr
        )
    return counts
