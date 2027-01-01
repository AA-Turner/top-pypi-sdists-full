# @scry.entry
# id: code.cli-capture~18af547c
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:cli", "cli", "topic:auto-capture", "auto-capture",
#        "topic:loose-ends", "loose-ends", "reflect-capture"]
# summary: >
#   `reflect capture dry-run [--since T] [--until T]`: writes the list of
#   loose ends and facts from the originator's calls and typed chat for a
#   time range (default the last seven days). Exit 0 done, 1 when a time
#   range was not read, 2 bad time, 3 spend refused. Also: reflect capture,
#   capture dry run command, since until.
# rationale: >
#   The one command that runs the capture dry run.
# applies: >
#   running the capture dry run, adding a `reflect capture` command
# seeded_questions:
#   - "How do I run reflect capture dry-run?"
#   - "reflect capture command"
# implements:
#   - "design.capture-pass-facts-loose-ends~2fb608d2"
# @scry.entry.end
"""`reflect capture`: facts and loose ends from calls and typed chat."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

capture_app = typer.Typer(
    no_args_is_help=True,
    help=(
        "Facts and loose ends from your voice calls and typed chat. dry-run "
        "writes one list of what would be noted and changes nothing else. "
        "Design: design.capture-pass-facts-loose-ends~2fb608d2."
    ),
    context_settings={"help_option_names": ["-h", "--help"]},
)

DAYS = 7


def parse_time(text: str) -> int:
    """``2026-12-23`` or ``2026-12-23T18:30Z`` as epoch milliseconds (UTC)."""
    dt = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


@capture_app.callback()
def _capture() -> None:
    """Facts and loose ends from your voice calls and typed chat."""


@capture_app.command("dry-run")
def dry_run(
    since: Optional[str] = typer.Option(None, "--since", help="UTC date or time (default: seven days before --until)."),
    until: Optional[str] = typer.Option(None, "--until", help="UTC date or time, not included (default: now)."),
    root: Optional[str] = typer.Option(None, "--root", help="Project root (default: resolved)."),
) -> None:
    """Write the list of loose ends and facts for a time range."""
    from agent.lib.capture import dryrun
    from agent.lib.root import resolve_project_root
    try:
        end = parse_time(until) if until else int(time.time() * 1000)
        start = parse_time(since) if since else end - DAYS * 86_400_000
    except ValueError as exc:
        typer.echo(f"not a date or time: {exc}", err=True)
        raise typer.Exit(2)
    if start >= end:
        typer.echo("--since must be before --until", err=True)
        raise typer.Exit(2)
    got = dryrun.run(Path(root) if root else resolve_project_root(), start, end)
    info = got["run"]
    typer.echo(f"list: {got['list']}")
    typer.echo(f"json: {got['json']}")
    typer.echo(f"{got['loose_ends']} loose ends, {got['facts']} facts, "
               f"{got['not_listed']} held or settled; {info['calls']} calls to "
               f"{info['model'] or 'no model'}, {info['cost_usd']:.4f} usd")
    if info["skipped"]:
        typer.echo("not read: " + "; ".join(info["skipped"]), err=True)
        raise typer.Exit(3 if info["stopped"] else 1)
