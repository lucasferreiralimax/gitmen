import glob
import os
import re

import i18n
import pytest
import yaml

ROOT = os.path.join(os.path.dirname(__file__), "..", "gitmen")

# t("chave") / t('chave') no código, e chaves montadas em dicionários (STATE_STYLE, STATES)
KEY_RE = re.compile(r"""\bt\(\s*["']([a-z_]+)["']""")
MAPPED_RE = re.compile(r"""["']((?:state|pull|menu)_[a-z_]+)["']""")


def used_keys():
    keys = set()
    for path in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        source = open(path, encoding="utf-8").read()
        keys |= set(KEY_RE.findall(source))
        keys |= set(MAPPED_RE.findall(source))
    from gitmen import commands
    from gitmen.menu import ACTIONS

    keys -= set(commands.__all__)  # nomes de funções, não chaves

    keys |= {f"menu_{a}" for a in ACTIONS}
    keys |= {"no_upstream", "detached"}
    return keys


def load(lang):
    path = os.path.join(ROOT, "translations", f"cli.{lang}.yml")
    return yaml.safe_load(open(path, encoding="utf-8"))[lang]


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_every_used_key_is_translated(lang):
    missing = sorted(k for k in used_keys() if k not in load(lang))
    assert missing == []


def test_languages_have_the_same_keys():
    en, pt = load("en"), load("pt")
    assert sorted(set(en) ^ set(pt)) == []
    for key in en:
        assert isinstance(en[key], dict) == isinstance(pt[key], dict), key


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_plural_keys_render(lang):
    i18n.set("locale", lang)
    for key, value in load(lang).items():
        if isinstance(value, dict):
            for n in (0, 1, 2, 7):
                text = i18n.t(f"cli.{key}", count=n, repos=n, commits=n, packages=n)
                assert "%{" not in text, (key, text)


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_no_reserved_placeholder(lang):
    # i18n.t(key, **kwargs): um placeholder %{key} colidiria com o próprio parâmetro
    text = open(os.path.join(ROOT, "translations", f"cli.{lang}.yml"), encoding="utf-8").read()
    assert "%{key}" not in text
