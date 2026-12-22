import i18n
import inquirer
from rich.markup import escape

from .. import config, ui
from ..ui import t


def show_config():
    ui.header("config", detail=ui.short_path(config.CONFIG_FILE))
    saved = config.load_config()
    tbl = ui.table(t("col_key"), t("col_value"), (t("col_source"), {"style": "muted"}))
    for key, default in config.DEFAULTS.items():
        value = saved.get(key, default)
        if isinstance(value, list):
            value = ", ".join(value) or "—"
        elif value is None:
            value = "—"
        tbl.add_row(f"[accent]{key}[/]", escape(str(value)), t("source_saved") if key in saved else t("source_default"))
    ui.console.print(tbl)
    ui.console.print()
    ui.console.print(f"  [muted]{t('config_hint')}[/]")


def set_config(key, raw):
    try:
        value = config.parse_setting(key, raw)
    except ValueError:
        ui.error(t("config_invalid", setting=escape(key), keys=", ".join(config.DEFAULTS)))
        return False
    config.set_setting(key, value)
    if key == "language":
        i18n.set("locale", value)
    ui.ok(t("config_set", setting=f"[accent]{escape(key)}[/]", value=escape(str(value))))
    return True


def unset_config(key):
    if key not in config.DEFAULTS:
        ui.error(t("config_invalid", setting=escape(key), keys=", ".join(config.DEFAULTS)))
        return False
    config.unset_setting(key)
    ui.ok(t("config_unset", setting=f"[accent]{escape(key)}[/]"))
    return True


def language(lang=None):
    if lang is None:
        answers = inquirer.prompt(
            [inquirer.List("language", message=t("select_language"), choices=config.SUPPORTED_LANGUAGES)]
        )
        if not answers:
            return
        lang = answers["language"]
    if lang not in config.SUPPORTED_LANGUAGES:
        ui.error(t("language_invalid", langs=", ".join(config.SUPPORTED_LANGUAGES)))
        return
    config.set_language(lang)
    i18n.set("locale", lang)
    ui.ok(t("language_set", language=lang))
