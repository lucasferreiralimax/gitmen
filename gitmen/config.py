import json
import locale
import os
import platform
import subprocess

import i18n
import inquirer

CONFIG_FILE = os.path.expanduser("~/.gitmen_config.json")
SUPPORTED_LANGUAGES = ["en", "pt"]


def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f)


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
    return {}


def set_language(language):
    config = load_config()
    config["language"] = language
    save_config(config)


def get_language():
    return load_config().get("language")


def select_language():
    questions = [
        inquirer.List(
            "language",
            message=i18n.t("comman.select_language"),
            choices=SUPPORTED_LANGUAGES,
        ),
    ]
    answers = inquirer.prompt(questions)
    if not answers:
        return
    set_language(answers["language"])
    i18n.set("locale", answers["language"])  # Atualizar o idioma no i18n
    print(i18n.t("comman.language_set", language=answers["language"]))


def detect_system_language():
    """Detecta o idioma do sistema; nunca lança exceção (cai para 'en')."""
    try:
        # Variáveis de ambiente valem em qualquer SO e têm prioridade
        for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
            value = os.environ.get(var)
            if value and value not in ("C", "POSIX") and not value.startswith("C."):
                return value[:2].lower()

        system_info = platform.system()
        if system_info == "Windows":
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, "Control Panel\\International", 0, winreg.KEY_READ
            )
            value, _ = winreg.QueryValueEx(key, "LocaleName")
            winreg.CloseKey(key)
            return value[:2].lower()

        if system_info == "Darwin":
            out = subprocess.run(
                ["defaults", "read", "-g", "AppleLocale"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout.strip()
            if out:
                return out[:2].lower()

        lang = locale.getlocale()[0]
        if lang:
            return lang[:2].lower()
    except Exception:
        pass
    return "en"


def i18nConfig():
    system_lang = get_language() or detect_system_language()
    if system_lang not in SUPPORTED_LANGUAGES:
        system_lang = "en"

    # Determina o caminho absoluto para a pasta translations
    package_dir = os.path.dirname(os.path.abspath(__file__))
    translations_path = os.path.join(package_dir, "translations")

    if translations_path not in i18n.load_path:
        i18n.load_path.append(translations_path)
    i18n.set("fallback", "en")
    i18n.set("locale", system_lang)
