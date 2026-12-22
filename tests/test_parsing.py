import json
import os
import sys

import pytest

from gitmen import ui
from gitmen.commands.angular import parse_ng_update_output
from gitmen.commands.clone import filter_repos
from gitmen.commands.github import compare_follows, followers_not_followed
from gitmen.commands.outdated import bump_counts, build_command
from gitmen.commands.run import build_script_command
from gitmen.commands.status import needs_attention
from gitmen.commands.update import group_specs, pr_body, select_packages
from gitmen.gitutil import parse_branch_header, parse_porcelain_status
from gitmen.utils import parse_outdated_json, resolve_executable, split_list


def test_parse_outdated_json_uses_latest():
    output = json.dumps(
        {
            "react": {"current": "18.2.0", "wanted": "18.3.1", "latest": "19.0.0"},
            "lodash": [{"current": "4.17.20", "wanted": "4.17.21", "latest": "4.17.21"}],
            "broken": {"current": "1.0.0"},
        }
    )
    parsed = parse_outdated_json(output)
    assert set(parsed) == {"react", "lodash"}
    assert parsed["lodash"]["latest"] == "4.17.21"


@pytest.mark.parametrize("output", ["", "  \n", "{}"])
def test_parse_outdated_json_empty(output):
    assert parse_outdated_json(output) == {}


def test_select_packages_skips_ignored():
    outdated = {
        "react": {"latest": "19.0.0"},
        "@types/node": {"latest": "22.1.0"},
        "typescript": {"latest": "5.6.0"},
    }
    to_update, skipped = select_packages(outdated, ["typescript", "not-installed"])
    assert list(to_update) == ["@types/node", "react"]
    assert skipped == ["typescript"]
    assert select_packages({}, []) == ({}, [])


def test_group_specs_keeps_section_and_range_style():
    to_update = {
        "react": {"latest": "19.0.0"},
        "lodash": {"latest": "4.17.21"},
        "vitest": {"latest": "3.0.0"},
        "eslint": {"latest": "9.1.0"},
    }
    declared = {"react": "^18.2.0", "lodash": "4.17.20", "vitest": "~2.1.0", "eslint": "8.57.0"}
    assert group_specs(to_update, {"vitest", "eslint"}, declared) == {
        (False, False): ["react@^19.0.0"],
        (False, True): ["lodash@4.17.21"],
        (True, False): ["vitest@~3.0.0"],
        (True, True): ["eslint@9.1.0"],
    }


def test_pr_body_lists_versions():
    body = pr_body({"react": {"current": "18.2.0", "latest": "19.0.0"}})
    assert "`react`: 18.2.0 → 19.0.0" in body


def test_split_list():
    assert split_list(" a, b,,c ") == ["a", "b", "c"]
    assert split_list(None) == []
    assert split_list(["a", "b,c"]) == ["a", "b", "c"]


@pytest.mark.parametrize(
    "current,latest,kind",
    [
        ("1.2.3", "2.0.0", "major"),
        ("1.2.3", "1.3.0", "minor"),
        ("1.2.3", "1.2.4", "patch"),
        ("1.2.3", "1.2.3", ""),
        ("^1.0.0", "1.0.1", "patch"),
        (None, "1.0.0", ""),
        ("1.0.0-beta.1", "1.0.0", ""),
    ],
)
def test_bump_kind(current, latest, kind):
    assert ui.bump_kind(current, latest) == kind


def test_bump_counts():
    outdated = {
        "a": {"current": "1.0.0", "latest": "2.0.0"},
        "b": {"current": "1.0.0", "latest": "1.1.0"},
        "c": {"current": "1.0.0", "latest": "1.0.1"},
        "d": {"current": "1.0.0", "latest": "1.0.2"},
    }
    assert bump_counts(outdated) == {"major": 1, "minor": 1, "patch": 2}


def test_build_command_quotes_posix(monkeypatch):
    monkeypatch.setattr(ui, "short_path", lambda path: path)
    cmd = build_command("/tmp/x y", ["a", "b"], ["react"], "chore: deps", windows=False)
    assert cmd == "gitmen -b '/tmp/x y' update a,b --ignore react -m 'chore: deps'"
    assert build_command("~/code", ["a"], [], "", windows=False) == "gitmen -b ~/code update a"


def test_build_command_quotes_windows(monkeypatch):
    monkeypatch.setattr(ui, "short_path", lambda path: path)
    cmd = build_command("C:\\Users\\x y", ["a"], [], "chore: deps", windows=True)
    assert cmd == "gitmen -b 'C:\\Users\\x y' update a -m 'chore: deps'"


@pytest.mark.parametrize(
    "arg,quoted",
    [
        ("my-app,web", "my-app,web"),
        ("C:\\code", "C:\\code"),
        ("chore: deps", "'chore: deps'"),
        ("x; rm -r ~", "'x; rm -r ~'"),
        ("$(Remove-Item x)", "'$(Remove-Item x)'"),
        ("it's", "'it''s'"),
        ("a`b", "'a`b'"),
        ("x\u2018y", "'x\u2018\u2018y'"),
        ("x\u2019; rm y", "'x\u2019\u2019; rm y'"),
        ("x\u201ay", "'x\u201a\u201ay'"),
        ("x\u201by", "'x\u201b\u201by'"),
        ("app\n", "'app\n'"),
        ("app\nRemove-Item x", "'app\nRemove-Item x'"),
    ],
)
def test_powershell_quote(arg, quoted):
    from gitmen.commands.outdated import powershell_quote

    assert powershell_quote(arg) == quoted


def test_parse_ng_update_output():
    output = """
      Name                               Version                  Command to update
     --------------------------------------------------------------------------------
      @angular/cli                       17.3.0 -> 18.0.0         ng update @angular/cli
      @angular/core                      17.3.0 -> 18.0.0         ng update @angular/core
      @angular/core                      17.3.0 -> 18.0.0         ng update @angular/core
    Run "ng update --all" to update everything.
    """
    assert parse_ng_update_output(output) == ["@angular/cli", "@angular/core"]


def test_parse_porcelain_status():
    branch, changes = parse_porcelain_status("## main...origin/main [ahead 1]\n M src/a.js\n?? b.txt\n")
    assert branch == "main...origin/main [ahead 1]"
    assert changes == [" M src/a.js", "?? b.txt"]
    assert parse_porcelain_status("## main\n") == ("main", [])


@pytest.mark.parametrize(
    "line,expected",
    [
        ("main", {"branch": "main", "upstream": "", "ahead": 0, "behind": 0, "gone": False}),
        ("main...origin/main", {"branch": "main", "upstream": "origin/main", "ahead": 0, "behind": 0, "gone": False}),
        (
            "dev...origin/dev [ahead 2, behind 3]",
            {"branch": "dev", "upstream": "origin/dev", "ahead": 2, "behind": 3, "gone": False},
        ),
        ("feat...origin/feat [gone]", {"branch": "feat", "upstream": "origin/feat", "ahead": 0, "behind": 0, "gone": True}),
        ("No commits yet on main", {"branch": "main", "upstream": "", "ahead": 0, "behind": 0, "gone": False}),
        ("HEAD (no branch)", {"branch": "HEAD", "upstream": "", "ahead": 0, "behind": 0, "gone": False}),
    ],
)
def test_parse_branch_header(line, expected):
    assert parse_branch_header(line) == expected


def test_needs_attention():
    base = {"changes": [], "ahead": 0, "behind": 0, "gone": False}
    assert not needs_attention(base)
    assert needs_attention({**base, "behind": 1})
    assert needs_attention({**base, "changes": ["?? x"]})


def test_filter_repos():
    repos = [
        {"name": "GitMen", "fork": False, "archived": False},
        {"name": "other", "fork": True, "archived": False},
        {"name": "old", "fork": False, "archived": True},
    ]
    chosen, not_found = filter_repos(repos, ["gitmen", "missing"])
    assert [r["name"] for r in chosen] == ["GitMen"]
    assert not_found == ["missing"]
    assert filter_repos(repos, None) == (repos, [])
    chosen, _ = filter_repos(repos, None, include_forks=False, include_archived=False)
    assert [r["name"] for r in chosen] == ["GitMen"]


def test_compare_follows():
    followers = [{"login": "a"}, {"login": "c"}]
    following = [{"login": "a"}, {"login": "b"}]
    assert compare_follows(followers, following) == [("a", True), ("b", False)]
    assert followers_not_followed(followers, following) == ["c"]


def test_build_script_command(monkeypatch):
    # `gitmen.commands.run` é também o nome de uma função; usa o módulo direto
    monkeypatch.setattr(sys.modules[build_script_command.__module__], "windowsOS", False)
    assert build_script_command(["npm run build"]) == ["npm", "run", "build"]
    assert build_script_command(["node", "-e", "console.log('a b')"]) == ["node", "-e", "console.log('a b')"]
    assert build_script_command('npm run "my script"') == ["npm", "run", "my script"]


def test_resolve_executable_ignores_relative_path_entries():
    files = {
        os.path.join("C:\\Program Files\\Git\\cmd", "git.exe"),
        os.path.join("C:\\nodejs", "npm.cmd"),
        os.path.join(".", "git.cmd"),  # plantado na pasta atual
    }
    isfile = files.__contains__
    path_env = ".;relative\\bin;C:\\Program Files\\Git\\cmd;\"C:\\nodejs\""
    pathext = ".COM;.EXE;.BAT;.CMD"

    if os.name == "nt":
        assert resolve_executable("git", path_env, pathext, isfile).lower().endswith("git.exe")
        assert resolve_executable("npm", path_env, pathext, isfile).lower().endswith("npm.cmd")
    else:
        # Fora do Windows, "C:\\..." não é caminho absoluto: nada pode ser achado,
        # e em especial nunca o git.cmd da pasta atual
        assert resolve_executable("git", path_env, pathext, isfile) is None

    assert resolve_executable("missing", path_env, pathext, isfile) is None


def test_install_select_projects(tmp_path):
    from gitmen.commands.install import select_projects

    for name in ("api", "Web", "docs", "empty"):
        (tmp_path / name).mkdir()
        deps = "{}" if name == "empty" else '{"dependencies": {"a": "1.0.0"}}'
        (tmp_path / name / "package.json").write_text(deps)
    (tmp_path / "docs" / "node_modules").mkdir()
    projects = [(n, str(tmp_path / n)) for n in ("api", "Web", "docs", "empty")]

    assert select_projects(projects) == (projects, [])
    assert select_projects(projects, only="web, nope") == ([projects[1]], ["nope"])
    assert [n for n, _ in select_projects(projects, missing=True)[0]] == ["api", "Web"]
