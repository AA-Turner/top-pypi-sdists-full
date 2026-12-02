"""Console output for the Volume commands, so ``mount`` and ``explore`` look alike.

Thin wrappers over ``flyte.cli._common``, imported inside each function rather
than at module top: ``mount`` and ``explore`` are top-level group entry points,
and importing ``_common`` while they load re-enters the plugin loader.
"""

from __future__ import annotations

from typing import Any

# The Volume commands render rich output only; they take no --output-format.
_OUTPUT_FORMAT = "table"


def console() -> Any:
    from flyte.cli import _common as common

    return common.get_console()


def status(message: str) -> Any:
    """A spinner on a TTY, a single static line otherwise (CI, pipes)."""
    from flyte.cli import _common as common

    return common.cli_status(_OUTPUT_FORMAT, message)


def panel(title: str, body: str) -> None:
    from flyte.cli import _common as common

    console().print(common.get_panel(title, body, _OUTPUT_FORMAT))


def mount_command(locator: str, mountpoint: str) -> str:
    """The command that mounts a published version.

    ``mount volume`` takes the mountpoint as its only argument and the locator
    as ``--locator``, so this is not two positionals. It was printed as two,
    and the suggestion a `create` or `commit` ends on could never be run:

        Got unexpected extra argument (/Users/you/test-local-vol)

    A string nobody parses is a string that drifts, which is why the test for
    this feeds the result to the real command's parser rather than comparing
    it to another string.
    """
    return f"flyte mount volume --locator {locator} {mountpoint}"


def locator_panel(title: str, locator: str, mountpoint: str) -> None:
    """Where a published version lives, and the command that mounts it.

    The command goes BELOW the panel, not inside it. A locator is ~120
    characters, so inside the box it wrapped across three lines mid-path and
    stopped being something anyone could copy -- which is all it is for. The
    same reason ``/sessions`` prints its links under its table rather than in
    a cell. ``soft_wrap`` keeps the line intact even when it is wider than the
    terminal: the terminal can wrap it for display, but a copy gets one line.
    """
    from rich.markup import escape

    panel(title, f"[bold]Locator[/]  {escape(locator)}")
    c = console()
    c.print("[dim]Mount it with:[/]")
    c.print(f"  {escape(mount_command(locator, mountpoint))}", soft_wrap=True)
