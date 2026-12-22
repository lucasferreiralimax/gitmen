"""Camada visual do gitmen: tema, símbolos, tabelas, spinners e progresso."""
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager

from rich import box
from rich.console import Console
from rich.markup import escape
from rich.progress import BarColumn, MofNCompleteColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.theme import Theme

import i18n

from .codeArt import gitmenArt

THEME = Theme(
    {
        "brand": "bold red3",
        "accent": "bold cyan",
        "ok": "green",
        "warn": "yellow",
        "err": "bold red",
        "muted": "grey50",
        "pkg": "bold",
        "major": "bold magenta",
        "minor": "yellow",
        "patch": "green",
    }
)

console = Console(theme=THEME, highlight=False)

SYMBOL = {
    "ok": "[ok]✔[/]",
    "warn": "[warn]▲[/]",
    "err": "[err]✖[/]",
    "info": "[accent]•[/]",
    "skip": "[muted]↷[/]",
    "arrow": "[muted]→[/]",
}


def t(_key, **kwargs):
    """Tradução do namespace `cli` (o parâmetro não se chama `key` para aceitar key=...)."""
    return i18n.t(f"cli.{_key}", **kwargs)


def version():
    try:
        from importlib.metadata import version as _v

        return _v("gitmen")
    except Exception:
        return "dev"


def short_path(path):
    home = os.path.expanduser("~")
    path = os.path.abspath(path)
    return "~" + path[len(home):] if path.startswith(home) else path


def banner():
    console.print(f"[brand]{gitmenArt}[/]")


def header(command, base_dir=None, detail=None):
    """Cabeçalho de uma linha: gitmen 0.6.0 · status · ~/Documents (12)"""
    parts = [f"[brand]gitmen[/] [muted]{version()}[/]", f"[accent]{escape(command)}[/]"]
    if base_dir:
        parts.append(f"[muted]{escape(short_path(base_dir))}[/]")
    if detail:
        parts.append(f"[muted]{escape(str(detail))}[/]")
    console.print("  [muted]·[/]  ".join(parts))
    console.print()
    _state["after_header"] = True


_state = {}


def ok(message):
    console.print(f"{SYMBOL['ok']} {message}")


def warn(message):
    console.print(f"{SYMBOL['warn']} {message}")


def error(message):
    console.print(f"{SYMBOL['err']} {message}")


def info(message):
    console.print(f"{SYMBOL['info']} {message}")


def skip(message):
    console.print(f"{SYMBOL['skip']} [muted]{message}[/]")


def section(title):
    if not _state.pop("after_header", False):
        console.print()
    console.rule(f"[accent]{escape(title)}[/]", style="grey23", align="left")


def output_block(text, style="muted"):
    """Mostra saída capturada de um comando (ex.: em caso de erro), recuada."""
    text = (text or "").strip()
    if not text:
        return
    lines = text.splitlines()
    if len(lines) > 40:
        lines = ["…"] + lines[-40:]
    for line in lines:
        console.print(f"  [grey23]│[/] {escape(line)}", style=style)


def table(*columns, title=None):
    t = Table(
        box=box.SIMPLE_HEAD,
        header_style="bold",
        title=title,
        title_justify="left",
        title_style="bold",
        pad_edge=False,
        show_edge=False,
    )
    for col in columns:
        if isinstance(col, tuple):
            name, kwargs = col
            t.add_column(name, **kwargs)
        else:
            t.add_column(col)
    return t


@contextmanager
def spinner(message):
    with console.status(f"[muted]{message}[/]", spinner="dots", spinner_style="accent"):
        yield


def parallel_map(fn, items, label, key=str, workers=8):
    """
    Roda fn(item) em paralelo com barra de progresso.
    Devolve os resultados na mesma ordem de `items`.
    """
    items = list(items)
    if not items:
        return []
    results = [None] * len(items)
    workers = max(1, min(workers, len(items)))

    if not console.is_terminal:
        # Sem terminal (pipe, CI): sem barra de progresso, que deixaria linhas vazias
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(fn, item): i for i, item in enumerate(items)}
            for future in as_completed(futures):
                try:
                    results[futures[future]] = future.result()
                except Exception as e:
                    results[futures[future]] = e
        return results

    progress = Progress(
        SpinnerColumn(style="accent"),
        TextColumn("[muted]{task.description}"),
        BarColumn(bar_width=24, complete_style="accent", finished_style="ok"),
        MofNCompleteColumn(),
        TextColumn("[muted]{task.fields[current]}"),
        console=console,
        transient=True,
    )
    with progress:
        task = progress.add_task(label, total=len(items), current="")
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(fn, item): i for i, item in enumerate(items)}
            for future in as_completed(futures):
                i = futures[future]
                try:
                    results[i] = future.result()
                except Exception as e:  # um projeto com erro não derruba os outros
                    results[i] = e
                progress.update(task, advance=1, current=key(items[i]))
    return results


_SEMVER = re.compile(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def bump_kind(current, latest):
    """'major' | 'minor' | 'patch' | '' comparando duas versões semver."""
    a, b = _SEMVER.search(current or ""), _SEMVER.search(latest or "")
    if not a or not b:
        return ""
    va = [int(x or 0) for x in a.groups()]
    vb = [int(x or 0) for x in b.groups()]
    if vb[0] != va[0]:
        return "major"
    if vb[1] != va[1]:
        return "minor"
    if vb[2] != va[2]:
        return "patch"
    return ""


def styled_version(current, latest):
    kind = bump_kind(current, latest)
    style = kind or "pkg"
    return f"[muted]{escape(current or '—')}[/] {SYMBOL['arrow']} [{style}]{escape(latest or '—')}[/]"


def count(n, style="pkg"):
    return f"[{style}]{n}[/]" if n else "[muted]—[/]"
