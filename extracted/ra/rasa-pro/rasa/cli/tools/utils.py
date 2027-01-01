"""Shared utilities for the ``rasa tools`` CLI command family."""

import logging
import os
import sys
from pathlib import Path
from typing import IO, List, Optional, Sequence, Union

from rich.console import Console
from rich.panel import Panel

from rasa.cli.project_env import load_project_dotenv, resolve_project_dir
from rasa.cli.tools.constants import (
    IDE_DISPLAY_NAMES,
    SUPPORTED_IDES,
    TOOLS_CONFIG_DIR,
    TOOLS_CONFIG_FILENAME,
    WIZARD_STYLE,
)
from rasa.cli.tools.models import RunConfig

# I/O helpers =======================================================================


def restore_blocking_io() -> None:
    """Restore stdout and stderr to blocking mode.

    `prompt_toolkit` (used by `questionary`) may leave file descriptors in
    non-blocking mode after an interactive prompt.  Subsequent writes in
    particular via `rich.Console.print()` — then raise `BlockingIOError`
    on macOS (errno 35 / EAGAIN).  Calling this after each `.ask()` prevents
    that.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            os.set_blocking(stream.fileno(), True)
        except (AttributeError, OSError):
            pass


# Interactive prompts ================================================================


def ask_ides(
    message: str,
    *,
    allow_empty: bool = False,
    ides: Sequence[str] = SUPPORTED_IDES,
    default: Sequence[str] = (),
) -> List[str]:
    """Prompt the user to pick IDEs in a checkbox list.

    Exits the process when the user cancels the prompt (Ctrl+C).

    Args:
        message: Question shown above the checkbox list.
        allow_empty: Accept an empty selection, which callers treat as "skip",
            instead of asking the user to pick at least one IDE.
        ides: IDE identifiers to offer, in display order. Defaults to every
            entry in `SUPPORTED_IDES`.
        default: IDE identifiers shown pre-selected. Nothing is pre-selected
            by default.

    Returns:
        The selected IDE identifiers (e.g. `["cursor", "vscode"]`).
    """
    import questionary

    choices = [
        questionary.Choice(IDE_DISPLAY_NAMES[ide], value=ide, checked=ide in default)
        for ide in ides
    ]
    answer = questionary.checkbox(
        message,
        choices=choices,
        style=WIZARD_STYLE,
        validate=(lambda _selected: True) if allow_empty else _require_ide_selection,
    ).ask()
    restore_blocking_io()
    if answer is None:
        Console().print("\n[yellow]Aborted.[/yellow]")
        sys.exit(1)
    return answer


def _require_ide_selection(selected: List[str]) -> Union[bool, str]:
    """Reject an empty IDE selection with a hint on how to select one."""
    if selected:
        return True
    return "Please select at least one IDE (use Space to select, then Enter)."


# Pre-check ========================================================================


def _precheck(file: Optional[IO[str]] = None) -> None:
    """Validate the Rasa license and display the beta banner.

    Called at the start of every `rasa tools` subcommand. Exits with a
    clear message if no valid license is present in the environment.

    Args:
        file: Output stream for the banner. Defaults to stdout.
            Pass `sys.stderr` when stdout is reserved (e.g. stdio mode).
    """
    from rasa.utils.licensing import validate_license_from_env

    validate_license_from_env()

    banner = (
        "[yellow bold]⚠ Rasa MCP Tools is currently in beta.[/yellow bold]\n"
        "Help us improve it by sending feedback or issues to "
        "[bold]swift@rasa.com[/bold]."
    )
    console = Console(file=file)
    console.print(Panel(banner, border_style="yellow", expand=False))
    console.print()


# Project directory resolution =======================================================
# Canonical implementations live in ``rasa.cli.project_env`` (lightweight, also
# used by the ``rasa`` entry point); re-exported here under the existing private
# names so callers in this package stay unchanged.
_resolve_project_dir = resolve_project_dir
_load_project_dotenv = load_project_dotenv


def _resolve_ides(
    cli_ides: Optional[str],
    project_dir: Path,
) -> List[str]:
    """Resolve the list of IDEs from CLI arg or saved config.

    Priority: CLI arg > saved config file

    Args:
        cli_ides: Comma-separated IDE string from the CLI (may be None).
        project_dir: Absolute path to the Rasa project root.

    Returns:
        List of IDE identifiers.
    """
    if cli_ides:
        return [tok.strip().lower() for tok in cli_ides.split(",") if tok.strip()]

    config_path = project_dir / TOOLS_CONFIG_DIR / TOOLS_CONFIG_FILENAME
    if config_path.is_file():
        config = RunConfig.load(config_path)
        return config.ide_integrations

    return []


# Logging helpers ======================================================================


def _redirect_logging_to_stderr() -> None:
    """Redirect all logging output from stdout to stderr.

    Must be called before any output is written in stdio mode so that
    log lines never corrupt the JSON-RPC stream on stdout.

    Covers two output paths:
    1. stdlib logging handlers (used after configure_structlog sets up
       LoggerFactory + basicConfig(stream=stdout))
    2. structlog's default PrintLoggerFactory (used before
       configure_structlog runs, e.g. during early startup or in tests)
    """
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        if hasattr(handler, "stream") and handler.stream == sys.stdout:
            handler.stream = sys.stderr

    import structlog

    cfg = structlog.get_config()
    cfg["logger_factory"] = structlog.PrintLoggerFactory(file=sys.stderr)
    # filter_by_level requires a stdlib logging.Logger (.disabled attribute);
    # PrintLogger doesn't have it, so drop that processor when using PrintLoggerFactory.
    cfg["processors"] = [
        p
        for p in cfg.get("processors", [])
        if p is not structlog.stdlib.filter_by_level
    ]
    structlog.configure(**cfg)
