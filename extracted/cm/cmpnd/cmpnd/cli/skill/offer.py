"""The skill offer in `cmpnd login` and the stale-skill line in `cmpnd --version`.

The offer asks before the CLI checks the home folder for agents. It runs only
when a person is at a terminal, and it remembers a "no". A stale install gets
an update offer even after a "no", and that update serves the agents the
install already lists, so it checks no agent markers.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import TextIO

from .. import credentials
from . import bundle, install

DECLINE_MARKER = "skill_offer_declined"

INTRO = (
    "\n"
    "Install the Cmpnd skill for your coding agents?\n"
    "\n"
    "The Cmpnd skill helps coding agents build, deploy, and optimize DSPy programs, using this CLI.\n"
    "\n"
    "  cmpnd skill --help       Learn more, install, or remove the Cmpnd skill any time\n"
)

INSTALL_QUESTION = "Check your home folder for known agents and install the Cmpnd skill for each? [y/N] "


def _declined() -> bool:
    return (credentials.config_dir() / DECLINE_MARKER).exists()


def _remember_decline() -> None:
    folder = credentials.config_dir()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    (folder / DECLINE_MARKER).touch()


def _yes(answer: str) -> bool:
    return answer.strip().lower() in ("y", "yes")


def _answer(ask: Callable[[str], str], question: str, emit: Callable[[str], None]) -> bool:
    """Ask a yes-or-no question. End of input, such as Ctrl-D, counts as no."""
    try:
        return _yes(ask(question))
    except EOFError:
        emit("")
        return False


def offer_after_login(
    *,
    no_skill: bool,
    stdin: TextIO,
    stdout: TextIO,
    environ: Mapping[str, str] = os.environ,
    ask: Callable[[str], str] = input,
    emit: Callable[[str], None] = print,
) -> None:
    if no_skill:
        return
    existing = install.user_install_version()
    interactive = stdin.isatty() and stdout.isatty() and not environ.get("CI")
    if not interactive:
        if existing is None:
            emit("Run `cmpnd skill install` to install the Cmpnd skill for your coding agents.")
        return

    version = bundle.cli_version()
    if existing is not None:
        copy, installed = existing
        if bundle.version_key(installed) >= bundle.version_key(version):
            return
        question = f"Update the Cmpnd skill at {install.short(copy)} from {installed} to {version}? [y/N] "
        if not _answer(ask, question, emit):
            emit("Run `cmpnd skill install` any time to update it.")
            return
        # The update serves the agents the install lists, and no others, so it
        # checks no agent markers. An install that lists none stays a plain copy.
        record = install.read_record(copy) or {}
        _install([a for a in record.get("agents", []) if isinstance(a, str)], emit)
        return

    if _declined():
        return
    emit(INTRO)
    if not _answer(ask, INSTALL_QUESTION, emit):
        _remember_decline()
        return
    _install(None, emit)


def _install(agent_ids: list[str] | None, emit: Callable[[str], None]) -> None:
    # Imported here so the command module's argparse setup stays out of this path.
    from ..commands import skill as skill_cmd

    try:
        plan = skill_cmd.run_install(agent_ids=agent_ids, project=False, directory=None, force=False, dry_run=False)
    except (install.SkillError, OSError) as e:
        emit(f"The skill was not installed: {e}")
        emit("Your login is saved. Run `cmpnd skill install` to try again.")
        return
    for line in skill_cmd.describe_install(plan, dry_run=False):
        emit(line)


def stale_notice(version: str) -> str | None:
    """One line for `cmpnd --version` when the user-scope skill is older than this CLI."""
    existing = install.user_install_version()
    if existing is None:
        return None
    copy, installed = existing
    if bundle.version_key(installed) >= bundle.version_key(version):
        return None
    return f"The Cmpnd skill at {install.short(copy)} is {installed}. Run `cmpnd skill install` to update it."
