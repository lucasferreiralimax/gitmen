import os

import pytest

from gitmen.main import UsageError, is_legacy, parse_args, raw_run_args


def test_defaults():
    opts = parse_args([])
    assert opts["base_directory"] == os.path.expanduser("~/Documents")
    assert opts["push"] is True
    assert opts["actions"] == []


def test_base_dir_applies_regardless_of_order():
    opts = parse_args(["-a", "-b", "/tmp/projects"])
    assert opts["actions"] == ["check_outdated"]
    assert opts["base_directory"] == "/tmp/projects"


def test_update_with_ignore_and_message():
    opts = parse_args(["-u", "a,b", "-i", "react", "-m", "chore: deps", "--no-push"])
    assert opts["project_directory"] == "a,b"
    assert opts["ignored_dependencies"] == "react"
    assert opts["commit_message"] == "chore: deps"
    assert opts["push"] is False
    assert opts["type_update"] == ""


def test_ncu_sets_type_and_project():
    opts = parse_args(["-n", "app"])
    assert (opts["type_update"], opts["project_directory"]) == ("ncu", "app")


@pytest.mark.parametrize("cmd,kind", [("ng", "angular"), ("expo", "expo")])
def test_ng_and_expo_accept_project(cmd, kind):
    assert parse_args([cmd, "app"])["project_directory"] == "app"
    opts = parse_args([cmd, "-u", "app"])
    assert (opts["type_update"], opts["project_directory"]) == (kind, "app")


def test_ng_without_project_is_error():
    with pytest.raises(UsageError):
        parse_args(["ng"])


def test_clone_with_repo_list():
    opts = parse_args(["clone", "someone", "a, b"])
    assert opts["clone"] == ("someone", ["a", "b"])


def test_clone_without_repo_list():
    assert parse_args(["clone", "someone"])["clone"] == ("someone", None)


def test_script_takes_rest_of_line():
    opts = parse_args(["-b", "/x", "-s", "npm", "run", "build"])
    assert opts["script"] == ["npm", "run", "build"]


@pytest.mark.parametrize("argv", [["-u"], ["-b"], ["-u", "-a"], ["clone"], ["-s"]])
def test_missing_value(argv):
    with pytest.raises(UsageError):
        parse_args(argv)


def test_unknown_option():
    with pytest.raises(UsageError):
        parse_args(["--wat"])


@pytest.mark.parametrize(
    "argv,legacy",
    [
        (["-u", "app"], True),
        (["-b", "~/x", "-g"], True),
        (["--no-push", "-u", "app"], True),
        (["update", "app"], False),
        (["-b", "~/x", "status"], False),
        (["ng", "app"], False),
        (["clone", "user"], False),
        (["--help"], False),
        (["-v"], False),
        ([], False),
    ],
)
def test_is_legacy(argv, legacy):
    assert is_legacy(argv) is legacy


def test_raw_run_args_keeps_double_dash():
    assert raw_run_args(["-b", "x", "run", "npm", "run", "lint", "--", "--fix"]) == [
        "npm", "run", "lint", "--", "--fix",
    ]
    assert raw_run_args(["run", "--help"]) is None
    assert raw_run_args(["status"]) is None
