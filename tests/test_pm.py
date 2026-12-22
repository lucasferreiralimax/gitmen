import json

import pytest

from gitmen import pm


def write(tmp_path, name, content=""):
    (tmp_path / name).write_text(content)


@pytest.mark.parametrize(
    "lockfile,manager",
    [
        ("pnpm-lock.yaml", "pnpm"),
        ("yarn.lock", "yarn"),
        ("bun.lockb", "bun"),
        ("bun.lock", "bun"),
        ("package-lock.json", "npm"),
    ],
)
def test_detect_by_lockfile(tmp_path, lockfile, manager):
    write(tmp_path, "package.json", "{}")
    write(tmp_path, lockfile)
    assert pm.detect(str(tmp_path)) == manager


def test_detect_package_manager_field_wins(tmp_path):
    write(tmp_path, "package.json", json.dumps({"packageManager": "pnpm@9.1.0"}))
    write(tmp_path, "package-lock.json")
    assert pm.detect(str(tmp_path)) == "pnpm"


def test_detect_default_npm(tmp_path):
    write(tmp_path, "package.json", "{}")
    assert pm.detect(str(tmp_path)) == "npm"


GROUPS = {(False, False): ["a@^1"], (False, True): ["b@2"], (True, False): ["c@~3"], (True, True): ["d@4"]}


@pytest.mark.parametrize(
    "manager,expected",
    [
        (
            "npm",
            [
                ["npm", "install", "a@^1", "--legacy-peer-deps"],
                ["npm", "install", "--save-exact", "b@2", "--legacy-peer-deps"],
                ["npm", "install", "--save-dev", "c@~3", "--legacy-peer-deps"],
                ["npm", "install", "--save-dev", "--save-exact", "d@4", "--legacy-peer-deps"],
            ],
        ),
        (
            "yarn",
            [["yarn", "add", "a@^1"], ["yarn", "add", "--exact", "b@2"], ["yarn", "add", "--dev", "c@~3"], ["yarn", "add", "--dev", "--exact", "d@4"]],
        ),
        (
            "pnpm",
            [["pnpm", "add", "a@^1"], ["pnpm", "add", "--save-exact", "b@2"], ["pnpm", "add", "--save-dev", "c@~3"], ["pnpm", "add", "--save-dev", "--save-exact", "d@4"]],
        ),
        (
            "bun",
            [["bun", "add", "a@^1"], ["bun", "add", "--exact", "b@2"], ["bun", "add", "--dev", "c@~3"], ["bun", "add", "--dev", "--exact", "d@4"]],
        ),
    ],
)
def test_install_commands(manager, expected):
    assert pm.install_commands(manager, GROUPS) == expected


def test_install_commands_only_prod():
    assert pm.install_commands("yarn", {(False, False): ["a@^1"]}) == [["yarn", "add", "a@^1"]]


@pytest.mark.parametrize(
    "spec,prefix",
    [("^1.2.3", "^"), ("~1.2.3", "~"), ("1.2.3", ""), ("1.2.3-beta.1", ""), (">=1", "^"), ("*", "^"), (None, "^")],
)
def test_range_prefix(spec, prefix):
    assert pm.range_prefix(spec) == prefix


def test_test_command(tmp_path):
    write(tmp_path, "package.json", json.dumps({"scripts": {"test": "vitest"}}))
    assert pm.test_command("npm", str(tmp_path)) == ["npm", "test"]
    assert pm.test_command("bun", str(tmp_path)) == ["bun", "run", "test"]
    write(tmp_path, "package.json", json.dumps({"scripts": {"test": 'echo "Error: no test specified" && exit 1'}}))
    assert pm.test_command("npm", str(tmp_path)) is None


def test_parse_audit_json():
    output = json.dumps({"metadata": {"vulnerabilities": {"info": 0, "low": 1, "moderate": 2, "high": 0, "critical": 1}}})
    assert pm.parse_audit_json(output) == {"critical": 1, "high": 0, "moderate": 2, "low": 1, "total": 4}
    assert pm.parse_audit_json("") is None
    assert pm.parse_audit_json("not json") is None


@pytest.mark.parametrize(
    "manager,frozen,expected",
    [
        ("npm", False, ["npm", "install"]),
        ("npm", True, ["npm", "ci"]),
        ("yarn", True, ["yarn", "install", "--frozen-lockfile"]),
        ("pnpm", True, ["pnpm", "install", "--frozen-lockfile"]),
        ("bun", True, ["bun", "install", "--frozen-lockfile"]),
    ],
)
def test_install_all_command(manager, frozen, expected):
    assert pm.install_all_command(manager, frozen=frozen) == expected
