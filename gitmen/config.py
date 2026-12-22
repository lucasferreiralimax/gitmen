import json
import locale
import os
import platform
import subprocess

import i18n

CONFIG_FILE = os.environ.get("GITMEN_CONFIG") or os.path.expanduser("~/.gitmen_config.json")
SUPPORTED_LANGUAGES = ["en", "pt"]


# Chaves aceitas por `gitmen config set` e seus valores padrão
DEFAULTS = {
    "base_dir": "~/Documents",
    "ignore": [],
    "commit_message": "update: deps of project",
    "push": True,
    "language": None,
}
BOOLEAN_TRUE = ("1", "true", "yes", "y", "on", "sim", "s")
BOOLEAN_FALSE = ("0", "false", "no", "n", "off", "nao", "não")


def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
    return {}


def get_setting(key):
    value = load_config().get(key, DEFAULTS.get(key))
    if key == "base_dir":
        return os.path.expanduser(value or DEFAULTS["base_dir"])
    return value


def parse_setting(key, raw):
    """Converte o texto de `gitmen config set` no tipo da chave. Lança ValueError."""
    if key not in DEFAULTS:
        raise ValueError(key)
    if key == "ignore":
        return [item.strip() for item in raw.split(",") if item.strip()]
    if key == "push":
        if raw.lower() in BOOLEAN_TRUE:
            return True
        if raw.lower() in BOOLEAN_FALSE:
            return False
        raise ValueError(raw)
    if key == "language" and raw not in SUPPORTED_LANGUAGES:
        raise ValueError(raw)
    return raw


def set_setting(key, value):
    config = load_config()
    config[key] = value
    save_config(config)


def unset_setting(key):
    config = load_config()
    config.pop(key, None)
    save_config(config)


def set_language(language):
    config = load_config()
    config["language"] = language
    save_config(config)


def get_language():
    return load_config().get("language")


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
