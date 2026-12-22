import i18n
import pytest

from gitmen.config import i18nConfig


@pytest.fixture(autouse=True)
def english(monkeypatch, tmp_path):
    # Isola o arquivo de config do usuário e fixa o idioma
    monkeypatch.setattr("gitmen.config.CONFIG_FILE", str(tmp_path / "config.json"))
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    i18nConfig()
    i18n.set("locale", "en")
