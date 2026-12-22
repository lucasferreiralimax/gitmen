"""Menu interativo (gitmen sem argumentos)."""
import inquirer

from . import commands, ui
from .config import get_setting
from .ui import t

ACTIONS = (
    "install", "outdated", "status", "pull", "audit", "clone", "github", "doctor", "config", "language", "exit",
)


def _ask(questions):
    answers = inquirer.prompt(questions)
    if answers is None:
        raise KeyboardInterrupt
    return answers


def interactive_menu(base_dir):
    ui.banner()
    ui.header("menu", base_dir)

    while True:
        labels = {t(f"menu_{action}"): action for action in ACTIONS}
        choice = labels[_ask([inquirer.List("choice", message=t("menu_prompt"), choices=list(labels))])["choice"]]
        ui.console.print()

        if choice == "exit":
            ui.console.print(f"[brand]☠[/] [muted]{t('goodbye')}[/]")
            return
        if choice == "install":
            commands.install_all(base_dir)
        elif choice == "outdated":
            commands.check_outdated(base_dir, push=get_setting("push"))
        elif choice == "status":
            commands.check_status(base_dir)
        elif choice == "pull":
            commands.pull_all(base_dir)
        elif choice == "audit":
            commands.audit_all(base_dir)
        elif choice == "clone":
            answers = _ask(
                [
                    inquirer.Text("user", message=t("enter_username")),
                    inquirer.Text("repos", message=t("enter_repos"), default=""),
                ]
            )
            selected = [r.strip() for r in answers["repos"].split(",") if r.strip()] or None
            commands.clone_repos(answers["user"].strip(), base_dir, selected)
        elif choice == "github":
            commands.check_github()
        elif choice == "doctor":
            commands.doctor(base_dir)
        elif choice == "config":
            commands.show_config()
        elif choice == "language":
            commands.language()
        ui.console.print()
