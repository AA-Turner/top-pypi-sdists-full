"""Coding-agent setup for `rasa init`, shared by the CALM and Mantle engines.

Asks which coding agents (IDEs) to set up for the new project, then registers
the Rasa MCP server, installs the engine's agent skills and downloads the
engine's offline docs for them, by reusing the setup half of `rasa tools init`
(`rasa.cli.tools.init.apply_tools_setup`). Claude Code and Cursor are
pre-selected in the prompt; `--ides` picks the IDEs without it, and an empty
selection (or `--ides ''`) skips setup.

Skills and the MCP server are always set up together on purpose: the bundled
sim/eval skills drive simulation through the `rasa-tools` MCP server, so
installing them without registering that server leaves the coding agent with
instructions it cannot follow.

Best-effort and non-fatal: a project without coding-agent setup is still a
usable project, so a failure prints a warning naming `rasa tools init` as the
retry and lets `rasa init` finish.

Heavy `rasa.cli.tools` modules are imported lazily: `rasa.cli.scaffold` imports
this module, and server code imports `rasa.cli.scaffold`.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Text, Tuple

import structlog

from rasa.cli.tools.constants import (
    ENGINE_MANTLE,
    IDE_SKILLS_BASE,
    MCP_TOOLS_TRANSPORT_STDIO,
    SUPPORTED_IDES,
    TOOLS_CONFIG_DIR,
    TOOLS_CONFIG_FILENAME,
)
from rasa.shared.utils.cli import print_info, print_warning

structlogger = structlog.get_logger(__name__)

# IDEs `rasa init` offers: those whose whole setup (skills directory and MCP
# config file) lands on disk. The rest (JetBrains) only get a JSON snippet to
# paste by hand, which would scroll away under the remaining `rasa init` output;
# `rasa tools init` still sets them up.
RASA_INIT_IDES: Tuple[Text, ...] = tuple(
    ide for ide in SUPPORTED_IDES if ide in IDE_SKILLS_BASE
)
TOOLS_INIT_ONLY_IDES: Tuple[Text, ...] = tuple(
    ide for ide in SUPPORTED_IDES if ide not in RASA_INIT_IDES
)
# Pre-selected in the prompt for both engines. Under `--no-prompt` without
# `--ides`, a Mantle project sets them up; a CALM template skips setup so
# scripted CALM runs do not download skills from GitHub.
DEFAULT_IDES: Tuple[Text, ...] = ("claude", "cursor")

_IDE_PROMPT = (
    "Which coding agents should be set up for this project? (deselect all to skip)"
)
_RETRY_HINT = (
    "You can set up coding agents later by running 'rasa tools init' inside "
    "the project directory."
)


def parse_ides_argument(value: Text) -> List[Text]:
    """Parse and validate the comma-separated `rasa init --ides` value.

    Used as the argparse `type`, so an unknown IDE fails at argument parsing
    with a usage error instead of surfacing later as a setup warning.

    Args:
        value: Raw flag value, e.g. `"claude,cursor"`. An empty string selects
            no IDEs.

    Returns:
        The IDE identifiers, lower-cased and de-duplicated, in the given order.

    Raises:
        argparse.ArgumentTypeError: If any IDE is not in `RASA_INIT_IDES`. IDEs
            that only `rasa tools init` sets up get a pointer to that command.
    """
    ides = list(
        dict.fromkeys(
            token.strip().lower() for token in value.split(",") if token.strip()
        )
    )
    unsupported = [ide for ide in ides if ide not in RASA_INIT_IDES]
    if unsupported:
        tools_init_only = [ide for ide in unsupported if ide in TOOLS_INIT_ONLY_IDES]
        hint = (
            f" Set up {', '.join(tools_init_only)} with 'rasa tools init' "
            "inside the project directory instead."
            if tools_init_only
            else ""
        )
        raise argparse.ArgumentTypeError(
            f"unsupported IDE(s): {', '.join(unsupported)}. "
            f"Choose from: {', '.join(RASA_INIT_IDES)}.{hint}"
        )
    return ides


def run_coding_agents_setup(
    args: argparse.Namespace, project_dir: Path, engine: Text
) -> None:
    """Ask which coding agents to set up for the new project, then set them up.

    `--ides` wins (`--ides ''` skips setup). Without it, `--no-prompt` sets up
    `DEFAULT_IDES` for Mantle and nothing for CALM; otherwise the user picks
    from a checkbox list with `DEFAULT_IDES` pre-selected, where an empty
    selection skips setup. An existing `.rasa/tools.yaml` is only overwritten
    after confirmation (without asking under `--no-prompt`).

    Args:
        args: Parsed `rasa init` CLI arguments; reads `ides` and `no_prompt`.
        project_dir: Absolute path to the scaffolded project.
        engine: `"calm"` or `"mantle"`; selects the skills and docs bundle.
    """
    assume_yes = bool(getattr(args, "no_prompt", False))

    ides = _select_ides(args, engine, assume_yes)
    if not ides:
        print_info(f"Skipping coding-agent setup. {_RETRY_HINT}")
        return

    if not _may_write_tools_config(project_dir, assume_yes):
        print_info(
            "Keeping the existing coding-agent setup. Run 'rasa tools init' "
            "inside the project directory to change it."
        )
        return

    setup_coding_agents(project_dir, engine, ides, assume_yes=assume_yes)


def setup_coding_agents(
    project_dir: Path, engine: Text, ides: List[Text], *, assume_yes: bool
) -> None:
    """Set up the Rasa MCP server, agent skills and offline docs for *ides*.

    Uses the stdio transport, which coding agents spawn themselves; HTTP mode
    and a custom Rasa server URL remain available through `rasa tools init`.

    Args:
        project_dir: Absolute path to the scaffolded project.
        engine: `"calm"` or `"mantle"`; selects the skills and docs bundle.
        ides: IDE identifiers from `SUPPORTED_IDES` to set up.
        assume_yes: Non-interactive mode; overwrite existing docs and skills
            without asking.
    """
    print_info("\nSetting up your coding agents...")
    try:
        from rasa.cli.tools.init import apply_tools_setup
        from rasa.cli.tools.models import RunConfig

        apply_tools_setup(
            project_dir,
            RunConfig(
                mode=MCP_TOOLS_TRANSPORT_STDIO,
                project_path=str(project_dir),
                ide_integrations=ides,
            ),
            engine,
            install_skills=True,
            non_interactive=assume_yes,
        )
    except Exception as e:
        # Best-effort step (see module docstring): a failed setup must never
        # abort `rasa init`, so we catch broadly, log, and warn.
        structlogger.warning(
            "cli.coding_agents_init.setup.failed",
            event_info=f"Could not set up coding agents: {e}",
        )
        print_warning(f"Could not set up coding agents: {e}")
        print_info(_RETRY_HINT)


def _select_ides(
    args: argparse.Namespace, engine: Text, assume_yes: bool
) -> List[Text]:
    """Return the IDEs from `--ides`, the `--no-prompt` default, or the prompt.

    Args:
        args: Parsed `rasa init` CLI arguments; reads `ides`, which is absent
            on namespaces built by direct callers of `init_project`.
        engine: `"calm"` or `"mantle"`; only Mantle gets `DEFAULT_IDES` under
            `--no-prompt` (see `DEFAULT_IDES`).
        assume_yes: Whether prompts are disabled (`--no-prompt`).

    Returns:
        The IDE identifiers to set up; empty to skip setup.
    """
    ides = getattr(args, "ides", None)
    if ides is not None:
        return ides
    if assume_yes:
        return list(DEFAULT_IDES) if engine == ENGINE_MANTLE else []

    from rasa.cli.tools.utils import ask_ides

    return ask_ides(
        _IDE_PROMPT, allow_empty=True, ides=RASA_INIT_IDES, default=DEFAULT_IDES
    )


def _may_write_tools_config(project_dir: Path, assume_yes: bool) -> bool:
    """Return whether setup may (over)write the project's `.rasa/tools.yaml`.

    Hidden directories don't trigger `rasa init`'s "directory not empty"
    prompt, so a project re-initialized in place may already have one.

    Args:
        project_dir: Absolute path to the scaffolded project.
        assume_yes: Overwrite without asking (`--no-prompt`).

    Returns:
        `True` if there is no existing config or the user agreed to replace it.
    """
    if not (project_dir / TOOLS_CONFIG_DIR / TOOLS_CONFIG_FILENAME).exists():
        return True

    from rasa.cli.tools.init import confirm_overwrite_tools_config

    return confirm_overwrite_tools_config(assume_yes)
