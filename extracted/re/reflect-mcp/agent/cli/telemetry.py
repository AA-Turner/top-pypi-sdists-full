"""reflect telemetry CLI command group.

Commands:
  reflect telemetry status   — show current telemetry state
  reflect telemetry off      — disable telemetry
  reflect telemetry on       — re-enable telemetry
  reflect telemetry reset    — new install_id, clear pending counts
"""
from __future__ import annotations

import sys
import typer

from agent.lib.telemetry import (
    get_status,
    opt_in,
    opt_out,
    reset_install_id,
    NOTICE_TEXT,
)

telemetry_app = typer.Typer(
    help="Manage anonymous usage telemetry.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


@telemetry_app.command("status")
def telemetry_status() -> None:
    """Show current telemetry state (enabled/disabled, install ID, pending).

    Displays whether telemetry is active, the install ID, when the notice
    was shown, the number of pending events not yet sent, and the last
    send time. Use this to verify opt-out took effect.
    """
    s = get_status()
    if s["env_disabled"]:
        status_line = "disabled (env: DO_NOT_TRACK or REFLECT_TELEMETRY=0)"
    elif not s["file_enabled"]:
        status_line = "disabled (reflect telemetry on to re-enable)"
    elif not s["notice_shown"]:
        status_line = "pending disclosure — will show on next terminal run"
    else:
        status_line = "enabled"

    print(f"Telemetry   {status_line}")
    if s["install_id"]:
        print(f"Install ID  {s['install_id']}")
    if s["notice_shown_at"]:
        print(f"Notice      shown at {s['notice_shown_at']}")
    print(f"Pending     {s['pending_count']} event(s) not yet sent")
    if s["last_sent_at"]:
        print(f"Last sent   {s['last_sent_at']}")
    print(f"State file  {s['state_file']}")


@telemetry_app.command("off")
def telemetry_off() -> None:
    """Disable usage telemetry permanently (until `reflect telemetry on`).

    Sets enabled=false in ~/.config/reflect/telemetry.json. Existing
    pending counts are preserved but will never be sent while disabled.
    """
    opt_out()
    print("Telemetry disabled.")
    print("Run `reflect telemetry on` to re-enable.")


@telemetry_app.command("on")
def telemetry_on() -> None:
    """Re-enable usage telemetry.

    Sets enabled=true in ~/.config/reflect/telemetry.json. If the
    disclosure notice has not been shown yet, it will appear on the
    next terminal run.
    """
    opt_in()
    # Show notice if not already shown (re-enabling implies re-disclosure)
    from agent.lib.telemetry import notice_shown, show_notice_if_needed
    if not notice_shown():
        show_notice_if_needed()
    else:
        print("Telemetry re-enabled.")
        print("Run `reflect telemetry status` to review.")


@telemetry_app.command("reset")
def telemetry_reset(
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip confirmation prompt",
    ),
) -> None:
    """Generate a new anonymous install ID and clear pending counts.

    Equivalent to a fresh install from telemetry's perspective. Use
    this if you want to disassociate future usage from past usage
    (e.g. after transferring the machine to another user).

    Does NOT disable telemetry.
    """
    if not yes:
        answer = typer.confirm(
            "Generate a new install ID and clear pending counts?",
            default=False,
        )
        if not answer:
            print("Aborted.")
            raise typer.Exit(0)
    reset_install_id()
    s = get_status()
    print(f"New install ID: {s['install_id']}")
    print("Pending counts cleared.")
