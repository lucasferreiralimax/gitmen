import json
import os

import pytest

from gitmen.commands.angular_update import parse_ng_update_output
from gitmen.commands.check_github import compare_follows
from gitmen.commands.check_status import parse_porcelain_status
from gitmen.commands.clone_repos import filter_repos
from gitmen.commands.projects_update import select_packages
from gitmen.commands.script import build_script_command
from gitmen.utils import parse_outdated_json, split_list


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


def test_select_packages_installs_latest_and_skips_ignored():
    outdated = {
        "react": {"latest": "19.0.0"},
        "@types/node": {"latest": "22.1.0"},
        "typescript": {"latest": "5.6.0"},
    }
    to_update, skipped = select_packages(outdated, ["typescript", "not-installed"])
    assert to_update == ["@types/node@22.1.0", "react@19.0.0"]
    assert skipped == ["typescript"]


def test_select_packages_nothing_outdated():
    assert select_packages({}, []) == ([], [])


def test_split_list():
    assert split_list(" a, b,,c ") == ["a", "b", "c"]
    assert split_list(None) == []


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


def test_filter_repos_case_insensitive():
    repos = [{"name": "GitMen"}, {"name": "other"}]
    chosen, not_found = filter_repos(repos, ["gitmen", "missing"])
    assert [r["name"] for r in chosen] == ["GitMen"]
    assert not_found == ["missing"]
    assert filter_repos(repos, None) == (repos, [])


def test_compare_follows():
    followers = [{"login": "a"}]
    following = [{"login": "a"}, {"login": "b"}]
    assert compare_follows(followers, following) == [("a", True), ("b", False)]


def test_build_script_command(monkeypatch):
    import sys

    # `gitmen.commands.script` é também o nome da função exportada; usa o módulo
    monkeypatch.setattr(sys.modules[build_script_command.__module__], "windowsOS", False)
    assert build_script_command(["npm run build"]) == ["npm", "run", "build"]
    assert build_script_command(["node", "-e", "console.log('a b')"]) == ["node", "-e", "console.log('a b')"]
    assert build_script_command('npm run "my script"') == ["npm", "run", "my script"]


def test_resolve_executable_ignores_relative_path_entries():
    from gitmen.utils import resolve_executable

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
