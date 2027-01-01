"""reflect CLI entry point."""
from __future__ import annotations

import os
from enum import Enum
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import typer
from typing_extensions import Annotated

from agent.lib.roots import NoInstanceRoot

# ── Shared install snippet ────────────────────────────────────────────────────
#
# Surfaced at the top level (`reflect -h` epilog), on the dispatch subcommand
# (`reflect dispatch -h`), and printed after `reflect init` completes. Keep
# in sync with REFLECT_SETUP.md if either changes substantively.

CRONTAB_INSTALL = """\
Install the wake schedule via `crontab -e`. Pick one of two auth paths.

Subscription path. Wakes bill against a Claude Max subscription via the local
OAuth proxy. Run `reflect proxy` as a long-lived daemon separately (reads
~/.claude/.credentials.json):

  * * * * * cd /absolute/path/to/this/project && reflect dispatch >> /tmp/reflect-dispatch.log 2>&1

⚠  Routing automated headless wake traffic through the Claude Max
   subscription uses technically valid auth (your own token), but the
   legitimacy of the use case depends entirely on what you're using it for:

   - Personal, hobbyist, exploratory, or local-dev use: plausibly
     defensible. You're using your own subscription for your own work,
     just through a different client surface.
   - Production deployment, commercial use, anything customer-facing, or
     anything resembling automated business logic at scale: the API path
     is absolutely required. Routing production completions through a
     Claude Max subscription is an unambiguous violation of Anthropic's
     Claude Max terms of service. Don't do it.

   When in doubt, use the API path.

API path. Wakes bill directly against the Anthropic API. Set the key at
agent/secrets/anthropic.api_key and set REFLECT_USE_API=1:

  * * * * * cd /absolute/path/to/this/project && export ANTHROPIC_API_KEY="$(cat agent/secrets/anthropic.api_key)" REFLECT_USE_API=1 && reflect dispatch >> /tmp/reflect-dispatch.log 2>&1

Replace the path with this project's actual root. See REFLECT_SETUP.md for
the full setup walkthrough.
"""

# ── App tree ──────────────────────────────────────────────────────────────────
app = typer.Typer(
    name="reflect",
    help="reflection operator CLI",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog="Install the wake schedule:\n" + CRONTAB_INSTALL,
)
track_app = typer.Typer(
    help="Track configuration and state",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
track_status_app = typer.Typer(
    help=(
        "Track status surface — agent-declared focus/plan/blocked_on. "
        "Subcommands: set, get, show (legacy detailed view)."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
project_app = typer.Typer(
    help="Manage linked projects",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
wake_app = typer.Typer(
    help="Wake process management",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
events_app = typer.Typer(
    help="Wake event stream",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
webhooks_app = typer.Typer(
    help="Webhook subscriptions for the event stream",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
inbox_app = typer.Typer(
    help="Inbox management — list unread messages or watch for new ones.",
    invoke_without_command=True,
    no_args_is_help=False,
    context_settings={"help_option_names": ["-h", "--help"]},
)
followup_app = typer.Typer(
    help=(
        "Followup state management — mark a followup blocked on an "
        "external actor (block), restore it for active work (unblock), "
        "or enumerate both states (list). Implements the writer side "
        "of design.blocked-followup-state~2efaa40e."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
action_item_app = typer.Typer(
    help=(
        "Action items: one record per thing the originator has to do. "
        "create files items (and blocks the track's followup on the "
        "originator), complete records the outcome and releases the "
        "followup, list and show read them. Verbs: create, complete, "
        "list, show."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
schedule_app = typer.Typer(
    help=(
        "Inspect scheduled-task definitions across tracks. Read-only: "
        "list, show, next, check. Schedule YAML files at "
        "agent/runtime/tracks/<track>/schedule/<id>.yaml are the source "
        "of truth; this surface enumerates and renders them."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)

launchd_app = typer.Typer(
    help=(
        "macOS LaunchAgent management for the reflect dispatch tick. "
        "On macOS, cron runs outside the user login session and cannot "
        "read the Claude Keychain credential. Use these commands instead "
        "of crontab for the CLI-path and subscription-path auth schemes. "
        "Verbs: install, uninstall."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
console_app = typer.Typer(
    help=(
        "Manage the web dashboard (reflect-dash). Works with or without "
        "systemd: on systems with the reflect-dash unit, delegates to "
        "systemctl; otherwise spawns reflect-dash directly on "
        "127.0.0.1:8790 with --no-login. "
        "Verbs: status, start, stop, restart, url, check-session, "
        "check-reset. "
        "Use --tunnel to include the Cloudflare tunnel (requires systemd). "
        "Note: 'reflect dashboard' (no subcommand) is the terminal TUI, "
        "not this web console."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
record_app = typer.Typer(
    help=(
        "The record commit step: one round commits reflection's record "
        "files (inbox mail, followups, wake reports, routing and sent "
        "logs, decisions files, channel posts) to git by an explicit "
        "path list. The dispatcher starts a round once an hour; these "
        "commands run or preview one by hand. "
        "Design: design.record-commit~c3d6a066."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
spend_app = typer.Typer(
    help=(
        "The spend guard for paid API calls: check a call against the "
        "provider's cap and balance before making it (check), log what "
        "it really cost (settle), and see the caps and this wake's "
        "spend (status). Caps: agent/runtime/spend-caps.yaml. Log: "
        "agent/runtime/state/paid-api-calls.jsonl."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
secret_app = typer.Typer(
    help=(
        "Use secrets in agent/secrets/ without printing them: list names "
        "(ls), check one exists (check), save stdin as one (put), and run "
        "a command with values in its environment and its output redacted "
        "(exec). Design: design.secret-read-guard~35cb14f5."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
question_app = typer.Typer(
    help=(
        "The question registry: one numbered record of every question put "
        "to the originator. mint allocates a number and option letters no "
        "other open question holds; show looks a question up by number "
        "(\"599\", \"six eleven\") or by letter (\"ak\"); answer records the "
        "originator's answer (\"ak;d;qw\"); withdraw closes a question; "
        "list lists them. JSON on a pipe, text on a terminal. Log: "
        "agent/questions.jsonl. Design: design.question-registry~9b310be9."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
ask_app = typer.Typer(
    help=(
        "Voice asks. `reflect ask search WORD ...` prints the asks and "
        "reflect chat exchanges of the ask ledger that hold the words; "
        "`reflect ask update <ask_id> \"<text>\"` posts one "
        "line of progress from a track onto the /voice ask that sent its "
        "directive (the directive's ask_id: frontmatter). One update per "
        "finished unit of work, at most one a minute and twelve per ask. "
        "Design: design.voice-ask-progress-updates~9bdd41bd."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
plan_app = typer.Typer(
    help=(
        "Plans of dependent deliverables. A plan is a fenced `plan` block in "
        "a design; `check` reads it, `accept` records the originator's "
        "go-ahead and sends every unit at once, `dispatch` sends what is "
        "unsent, `sweep` retries and raises the alarm. Design: "
        "design.plan-format-and-dispatch~ca6b5fd3."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
plugins_app = typer.Typer(
    help=(
        "The wake plugin files in agent/plugins/: point a file at a new "
        "commit (bump), make the cached plugin trees (sync), and show "
        "which plugins and skills a track gets and why (why). Cache: "
        "agent/runtime/plugin-cache/. Design: design.agent-plugins~9d22c61e."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
halt_app = typer.Typer(
    help=(
        "Two-tier emergency kill-switch: graceful halt blocks new "
        "wakes, panic SIGKILLs in-flight wakes. See "
        "spec.emergency-kill-switch~2c92b50f."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
telemetry_app = typer.Typer(
    help="Manage anonymous usage telemetry.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
panic_app = typer.Typer(
    help=(
        "Panic kill-switch — SIGKILL all in-flight wakes and block "
        "new ones until cleared."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)

app.add_typer(track_app, name="track")
app.add_typer(project_app, name="project")
app.add_typer(wake_app, name="wake")
app.add_typer(events_app, name="events")
app.add_typer(webhooks_app, name="webhooks")
app.add_typer(inbox_app, name="inbox")
app.add_typer(followup_app, name="followup")
app.add_typer(action_item_app, name="action-item")
app.add_typer(schedule_app, name="schedule")
app.add_typer(launchd_app, name="launchd")
app.add_typer(console_app, name="console")
# `reflect dash ...` reads the same as `reflect console ...`.
app.add_typer(console_app, name="dash", hidden=True)
app.add_typer(record_app, name="record")
from .install import install_app, on_command as _install_on_command  # noqa: E402
app.add_typer(install_app, name="install")
app.add_typer(spend_app, name="spend")
app.add_typer(secret_app, name="secret")
app.add_typer(question_app, name="question")

app.add_typer(ask_app, name="ask")
from .model import model_app  # noqa: E402
app.add_typer(model_app, name="model")
from .draft import draft_app  # noqa: E402
app.add_typer(draft_app, name="draft")
from .capture import capture_app  # noqa: E402
app.add_typer(capture_app, name="capture")
app.add_typer(plan_app, name="plan")
from .scry_vec import scry_vec_app  # noqa: E402
app.add_typer(scry_vec_app, name="scry-vec")
app.add_typer(plugins_app, name="plugins")
from .tour import tour_app  # noqa: E402
app.add_typer(tour_app, name="tour")
app.add_typer(halt_app, name="halt")
app.add_typer(panic_app, name="panic")
benchmark_app = typer.Typer(
    help="Benchmark records: deliverable and task lifecycle.",
    no_args_is_help=True,
)
app.add_typer(benchmark_app, name="benchmark")
bench_app = typer.Typer(
    help="Measured benchmarks of reflect itself (context-size, lean-ask).",
    no_args_is_help=True,
)
app.add_typer(bench_app, name="bench")

# Telemetry subcommands are defined in agent/cli/telemetry.py and
# re-registered here so the main app owns the top-level noun.
from .telemetry import (  # noqa: E402  (import after app wiring intentional)
    telemetry_app as _telemetry_app,
    telemetry_status,
    telemetry_off,
    telemetry_on,
    telemetry_reset,
)
app.add_typer(_telemetry_app, name="telemetry")


# ── halt / panic verbs (spec.emergency-kill-switch~2c92b50f FR6) ───────────


@halt_app.command("arm")
def halt_arm(
    reason: Annotated[
        Optional[str],
        typer.Option("--reason", "-r", help="Operator note recorded in flag body."),
    ] = None,
    wait: Annotated[
        bool,
        typer.Option("--wait/--no-wait", help="Block until in-flight wakes drain."),
    ] = False,
    timeout: Annotated[
        int,
        typer.Option("--timeout", help="Drain timeout in seconds (--wait only)."),
    ] = 600,
) -> None:
    """Arm graceful halt (touch halt.flag)."""
    from .ops.halt import cmd_halt_arm
    cmd_halt_arm(_args(reason=reason, wait=wait, timeout=timeout))


@halt_app.command("clear")
def halt_clear() -> None:
    """Clear graceful halt (rm halt.flag)."""
    from .ops.halt import cmd_halt_clear
    cmd_halt_clear(_args())


@halt_app.command("status")
def halt_status() -> None:
    """Print current halt state and recent panic-log entries."""
    from .ops.halt import cmd_halt_status
    cmd_halt_status(_args())


@panic_app.command("arm")
def panic_arm(
    reason: Annotated[
        Optional[str],
        typer.Option("--reason", "-r", help="Operator note recorded in flag body."),
    ] = None,
) -> None:
    """Arm panic — touch panic.flag and SIGKILL all in-flight wakes."""
    from .ops.halt import cmd_panic_arm
    cmd_panic_arm(_args(reason=reason))


@panic_app.command("clear")
def panic_clear() -> None:
    """Clear panic (rm panic.flag); next dispatcher tick emits state-summary."""
    from .ops.halt import cmd_panic_clear
    cmd_panic_clear(_args())


# ── Shared state ──────────────────────────────────────────────────────────────
class _OutputFormat(str, Enum):
    human = "human"
    json = "json"


class _State:
    output: str = "human"
    no_color: bool = False


_state = _State()


@app.callback()
def _root(
    ctx: typer.Context,
    output: Annotated[
        _OutputFormat,
        typer.Option("-o", "--output", help="Output format (default: human)"),
    ] = _OutputFormat.human,
    no_color: Annotated[
        bool,
        typer.Option("--no-color/--color", help="Disable/enable ANSI colors"),
    ] = False,
) -> None:
    _state.output = output.value
    _state.no_color = no_color
    if no_color:
        os.environ["NO_COLOR"] = "1"
        os.environ["TERM"] = "dumb"
    # Telemetry: show disclosure on first run, record command.
    # Import is deferred so telemetry issues never break CLI startup.
    try:
        from agent.lib.telemetry import (
            show_notice_if_needed,
            record_command,
            flush_pending_if_due,
        )
        show_notice_if_needed()
        record_command("reflect")
        flush_pending_if_due()
    except Exception:  # noqa: BLE001
        pass
    _install_on_command(ctx.invoked_subcommand)


def _args(**kwargs) -> SimpleNamespace:
    """Create a SimpleNamespace carrying shared state + command-specific fields."""
    return SimpleNamespace(output=_state.output, no_color=_state.no_color, **kwargs)


# ── link ──────────────────────────────────────────────────────────────────────
@app.command("link")
def link(
    scry_id: Annotated[str, typer.Argument(help="The document's scry ID, such as design.x~1a2b3c4d.")],
    section: Annotated[
        Optional[str],
        typer.Option("--section", "-s", help="A heading: its text or how it starts."),
    ] = None,
) -> None:
    """Print the dashboard link to a document, or to one section of it."""
    from agent.lib import heading_link  # noqa: PLC0415
    from agent.lib.dashboard_url import dashboard_url  # noqa: PLC0415
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    root = resolve_project_root()
    path = heading_link.doc_path(scry_id, root)
    if path is None:
        typer.echo(f"No file for {scry_id} in the scry index.", err=True)
        raise typer.Exit(1)
    if not section:
        typer.echo(f"{dashboard_url(root)}/scry/{scry_id}")
        return
    found = heading_link.headings(path.read_text(errors="replace"))
    hit = heading_link.find(found, section)
    if hit is None:
        typer.echo(f"No heading matches {section!r}. The headings are:", err=True)
        for h in found:
            typer.echo("  " + "#" * h.level + " " + h.text, err=True)
        raise typer.Exit(1)
    typer.echo(heading_link.url(scry_id, hit.anchor, root))


# ── init ──────────────────────────────────────────────────────────────────────
@app.command("init")
def init(
    name: Annotated[str, typer.Argument(help="Project name (creates a new directory)")],
    path: Annotated[
        Optional[str],
        typer.Option("--path", "-p", help="Parent directory to create the project in (default: cwd)"),
    ] = None,
    no_scry: Annotated[
        bool,
        typer.Option(
            "--no-scry",
            help="Create the project without scry (prints a warning and asks to confirm; default No)",
        ),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option(
            "--yes", "-y",
            help="Skip questions: with --no-scry, the confirmation; "
                 "and install all core includes without asking",
        ),
    ] = False,
    no_wizard: Annotated[
        bool,
        typer.Option(
            "--no-wizard",
            help="Do not ask which core includes to install; install all of them",
        ),
    ] = False,
    no_core_includes: Annotated[
        bool,
        typer.Option("--no-core-includes", help="Do not install any core includes"),
    ] = False,
) -> None:
    """Scaffold a new reflect project.

    Creates a directory named NAME containing the minimal structure to run an
    autonomous agent loop: wake.md, concept.md, AGENT.md, and the runtime track
    skeleton for the main track. It also copies the core includes into
    agent/includes/. In a terminal it asks once per include whether to install
    it; with --yes or --no-wizard, or without a terminal, it installs all of
    them, and with --no-core-includes it installs none.

    Quick start:

      reflect init my-project          # needs scry on your PATH
      cd my-project
      # Edit concept.md — the agent reads this first
      reflect wake start main
    """
    from .init import cmd_init
    cmd_init(_args(name=name, path=Path(path) if path else None, no_scry=no_scry, yes=yes,
                  no_wizard=no_wizard, no_core_includes=no_core_includes))


# ── dispatch ──────────────────────────────────────────────────────────────────
@app.command(
    "dispatch",
    help="Fire wakes for tracks that have signal (cron-driven dispatcher).",
    epilog=CRONTAB_INSTALL,
)
def dispatch(
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Print signal state without firing wakes"),
    ] = False,
) -> None:
    """Multi-track dispatcher. Designed for cron — one entry, every minute.

    Iterates `agent/runtime/tracks/*/` and fires per-track wakes for tracks
    that have signal. Tracks run concurrently via background processes.

    See the install snippet below for the canonical crontab line.
    """
    from ..runtime import dispatch as dispatch_module
    import sys
    sys.argv = ["reflect-dispatch"] + (["--dry-run"] if dry_run else [])
    dispatch_module.main()


# ── launchd (macOS) ──────────────────────────────────────────────────────────


@launchd_app.command("install")
def launchd_install(
    project_root: Annotated[
        Optional[str],
        typer.Option(
            "--project",
            help="Project root directory (default: auto-detected from CWD).",
        ),
    ] = None,
    log_path: Annotated[
        str,
        typer.Option("--log", help="Path for dispatcher stdout/stderr log."),
    ] = "/tmp/reflect-dispatch.log",
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run/--no-dry-run", help="Print plist; do not write or load."),
    ] = False,
) -> None:
    """Write and load a per-project LaunchAgent for the dispatch tick.

    On macOS, cron runs outside the user login session and cannot read the
    Claude Keychain credential. Use this command instead of crontab for the
    CLI-path and subscription-path auth schemes. The LaunchAgent fires
    reflect-dispatch every 10 minutes (minutes 0, 10, 20, … 50).

    One label per project (com.reflect.dispatch.<project-name>), so two
    projects can each have their own independent LaunchAgent.
    """
    from .ops.launchd import cmd_launchd_install

    root = Path(project_root) if project_root else None
    cmd_launchd_install(_args(project_root=root, log_path=log_path, dry_run=dry_run))


@launchd_app.command("uninstall")
def launchd_uninstall(
    project_root: Annotated[
        Optional[str],
        typer.Option(
            "--project",
            help="Project root directory (default: auto-detected from CWD).",
        ),
    ] = None,
) -> None:
    """Unload and remove the per-project LaunchAgent."""
    from .ops.launchd import cmd_launchd_uninstall

    root = Path(project_root) if project_root else None
    cmd_launchd_uninstall(_args(project_root=root))


# ── proxy ─────────────────────────────────────────────────────────────────────
@app.command("proxy")
def proxy(
    host: Annotated[
        str,
        typer.Option("--host", help="Listen host"),
    ] = "127.0.0.1",
    port: Annotated[
        int,
        typer.Option("--port", help="Listen port"),
    ] = 9000,
    credentials: Annotated[
        Optional[str],
        typer.Option("--credentials", help="Path to Claude credentials JSON (default: ~/.claude/.credentials.json)"),
    ] = None,
) -> None:
    """Run the Claude OAuth proxy for subscription-auth wakes.

    Translates Anthropic SDK calls to Claude Max subscription auth. Run as a
    long-lived daemon when wakes are configured for subscription billing
    (i.e. crontab does NOT set REFLECT_USE_API=1).

      reflect proxy                          # default: 127.0.0.1:9000
      reflect proxy --port 9001              # alternate port
      reflect proxy --credentials /path/...  # alternate credentials file
    """
    from ..lib.proxy import run as run_proxy
    creds_path = Path(credentials) if credentials else Path.home() / ".claude" / ".credentials.json"
    run_proxy(host=host, port=port, creds_path=creds_path)


# ── track ─────────────────────────────────────────────────────────────────────
@track_app.command("list")
def track_list() -> None:
    """List all tracks with state summary."""
    from .track import cmd_track_list
    cmd_track_list(_args())


# `reflect track status` — set / get / show
# Spec: spec.reflect-track-status-cli~f81cde3b (FR2 set, FR5 get).
# `show` preserves the legacy detailed-status view that older callers may
# still reach via `reflect track status show NAME`.
track_app.add_typer(track_status_app, name="status")


@track_status_app.command("set")
def track_status_set(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK)"),
    ] = None,
    focus: Annotated[
        Optional[str],
        typer.Option("--focus", help="Set the focus field (empty string clears)"),
    ] = None,
    plan: Annotated[
        Optional[str],
        typer.Option("--plan", help="Set the plan field (empty string clears)"),
    ] = None,
    blocked: Annotated[
        Optional[str],
        typer.Option("--blocked", help="Set the blocked_on field (empty string clears)"),
    ] = None,
) -> None:
    """Set focus / plan / blocked on a track's status.yaml (spec FR2).

    At least one of --focus, --plan, --blocked MUST be provided. Pass
    \"\" to clear a field; omit a flag to leave it unchanged.
    Exit codes: 0 success, 2 argument error, 3 track not found, 4 write error.
    """
    from .track import cmd_track_status_set
    # argparse-equivalent: typer can't distinguish "flag omitted" from
    # "flag passed with default value" once a default is set. Use _UNSET
    # at the boundary instead by inspecting sys.argv.
    import sys
    argv = sys.argv
    focus_present = "--focus" in argv
    plan_present = "--plan" in argv
    blocked_present = "--blocked" in argv
    cmd_track_status_set(_args(
        track=track,
        focus=focus,
        plan=plan,
        blocked=blocked,
        focus_present=focus_present,
        plan_present=plan_present,
        blocked_present=blocked_present,
    ))


@track_status_app.command("get")
def track_status_get(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK)"),
    ] = None,
) -> None:
    """Print focus / plan / blocked_on for a track (spec FR5).

    Output is a 6-line block: track, schema_version, state, focus, plan,
    blocked_on. Exit codes: 0 success, 3 track not found, 4 read error.
    """
    from .track import cmd_track_status_get
    cmd_track_status_get(_args(track=track))


@track_status_app.command("show")
def track_status_show(
    name: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Legacy detailed status view (state, last_wake, backlog, inbox, ...).

    Preserved for back-compat with callers of the pre-status-trio
    `reflect track status NAME` form.
    """
    from .track import cmd_track_status
    cmd_track_status(_args(name=name))


@track_app.command("tail")
def track_tail(
    name: Annotated[str, typer.Argument(help="Track name")],
    no_follow: Annotated[
        bool,
        typer.Option("--no-follow", help="Print last lines and exit (do not follow)"),
    ] = False,
) -> None:
    """Tail the track log (follow by default on a TTY)."""
    from .track import cmd_track_tail
    cmd_track_tail(_args(name=name, no_follow=no_follow))


@track_app.command("logs")
def track_logs(
    name: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Print full track log."""
    from .track import cmd_track_logs
    cmd_track_logs(_args(name=name))


@track_app.command("enable")
def track_enable(
    name: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Enable (auto) a track — clear manual.flag so cron fires on signal."""
    from .track import cmd_track_enable
    cmd_track_enable(_args(name=name))


@track_app.command("disable")
def track_disable(
    name: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Disable (manual) a track — write manual.flag; cron skips, explicit `wake start` still works."""
    from .track import cmd_track_disable
    cmd_track_disable(_args(name=name))


@track_app.command("rename")
def track_rename(
    old: Annotated[str, typer.Argument(help="Present name")],
    new: Annotated[str, typer.Argument(help="New name")],
) -> None:
    """Rename a track. The old name stays as an alias for old links and wake IDs."""
    from agent.lib import track_alias

    from .ops.track import _effective_tracks_dir

    result = track_alias.rename(old, new, _effective_tracks_dir())
    typer.echo(result["message"], err=not result["ok"])
    if not result["ok"]:
        raise typer.Exit(1)


@track_app.command("create")
def track_create(
    name: Annotated[str, typer.Argument(help="Track name (or name prefix for --from-template-family mode); it starts with a letter or digit and holds only letters, digits, '.', '_' and '-', with no '..'")],
    template: Annotated[
        str,
        typer.Option("--template", "-t", help="Template kind (blank, security-audit, or auditor template name)"),
    ] = "blank",
    project: Annotated[
        Optional[str],
        typer.Option("--project", "-p", help="Project name (feeds into auditor template variables)"),
    ] = None,
    cadence_seconds: Annotated[
        Optional[int],
        typer.Option("--cadence-seconds", "-c", help="Wake cadence in seconds (overrides template default)"),
    ] = None,
    filter: Annotated[
        Optional[str],
        typer.Option("--filter", help="Filter description embedded in template (overrides template default)"),
    ] = None,
    from_template_family: Annotated[
        Optional[str],
        typer.Option("--from-template-family", help="Bulk mode: apply all templates in a named family (e.g. auditors)"),
    ] = None,
    projects: Annotated[
        Optional[str],
        typer.Option("--projects", help="Comma-separated projects (required with --from-template-family)"),
    ] = None,
) -> None:
    """Create a new track.

    A track name is also its channel id: it starts with a letter or digit and holds only letters, digits, '.', '_' and '-', with no '..'.

    Single-track mode (--template):

      reflect track create my-track
      reflect track create my-track --template security-audit
      reflect track create tbd-smoke --template smoke-test-auditor --project tbd

    Bulk mode (--from-template-family):

      reflect track create unused --from-template-family auditors --projects tbd,toilet-finder
      Creates: tbd-smoke-test-auditor, tbd-security-auditor, ... toilet-finder-smoke-test-auditor, ...

    --template and --from-template-family are mutually exclusive.
    """
    from .track import cmd_track_create
    cmd_track_create(_args(
        name=name,
        template=template,
        project=project,
        cadence_seconds=cadence_seconds,
        filter=filter,
        from_template_family=from_template_family,
        projects=projects,
    ))


@track_app.command("send")
def track_send(
    name: Annotated[str, typer.Argument(help="Track name (recipient — 'to' field)")],
    message: Annotated[str, typer.Argument(help="Message text to drop in the track's inbox")],
    subject: Annotated[
        Optional[str],
        typer.Option(
            "--subject", "-s",
            help=(
                "v1 inbox-protocol subject (≤120 chars). If omitted, derived "
                "from the first heading or non-empty line of message."
            ),
        ),
    ] = None,
    sender: Annotated[
        Optional[str],
        typer.Option(
            "--from", "-f",
            help=(
                "'from' field in frontmatter. Default: the running track's "
                "name when the command runs inside a wake (REFLECT_TRACK set "
                "to a real track, not 'main'); 'originator' otherwise. "
                "'--from originator' inside a track wake sends as originator "
                "and logs a warning."
            ),
        ),
    ] = None,
    kind: Annotated[
        Optional[str],
        typer.Option(
            "--kind", "-k",
            help=(
                "v1 kind enum: report | request | deploy-request | "
                "broadcast | followup | decision | readback (default "
                "'report', or 'request' with --addendum)."
            ),
        ),
    ] = None,
    addendum: Annotated[
        Optional[str],
        typer.Option(
            "--addendum",
            help=(
                "Add to or change work the track already has: the frontmatter "
                "id: of that message. Sends this one in reply to it, marked as "
                "an addendum, kept with the original, and says which instance "
                "holds it. An id that names no message delivered to the track "
                "is refused. Use it to change work a track has: do not edit the "
                "delivered file or follow the send with an interrupt."
            ),
        ),
    ] = None,
    summary: Annotated[
        Optional[str],
        typer.Option(
            "--summary",
            help=(
                "1-3 plain sentences: what happened and what, if anything, "
                "the reader needs to do (max 500 codepoints). The send "
                "validator requires it for kind report, request or decision "
                "when the sender is a track, and refuses the send without "
                "it. It becomes the preview text of the email notification."
            ),
        ),
    ] = None,
    in_reply_to: Annotated[
        Optional[str],
        typer.Option(
            "--in-reply-to", "-r",
            help=(
                "Frontmatter id: (UUID v4) of the message being replied to; "
                "a file stem is refused. On a track with several instances "
                "the dispatcher routes this message to the instance that "
                "received the original, or, when the receiving track sent the "
                "original from inside a wake, to the instance that sent it. A "
                "readback is not routed to the sender of the directive it "
                "answers. In an auto-created followup the id: is in the "
                "second frontmatter block."
            ),
        ),
    ] = None,
    ask_id: Annotated[
        Optional[str],
        typer.Option(
            "--ask-id",
            help=(
                "The /voice ask this directive comes from (frontmatter "
                "ask_id:). Default: the REFLECT_ASK_ID environment variable, "
                "which a voice ask's fork has, so a directive sent from an "
                "ask carries it without the flag. The receiving track posts "
                "progress onto the ask with `reflect ask update`."
            ),
        ),
    ] = None,
    plan: Annotated[
        Optional[str],
        typer.Option(
            "--plan",
            help=(
                "A directive that belongs to a plan declares the design id "
                "of its plan block here and its unit id with --unit. It is "
                "refused when a blocker or waiter of the unit has no "
                "directive. Send a whole plan with `reflect plan dispatch`. "
                "A unit that was already sent takes no second send from "
                "here: send new text for it with `reflect plan addendum`."
            ),
        ),
    ] = None,
    unit: Annotated[
        Optional[str],
        typer.Option("--unit", help="The unit id (U4, R2) of --plan."),
    ] = None,
    question: Annotated[
        Optional[list[int]],
        typer.Option(
            "--question",
            help=(
                "The number of the answered question this directive carries "
                "the answer to; repeat for several. The send is recorded "
                "against that answer, which marks it delivered. A question "
                "with no answer refuses the send."
            ),
        ),
    ] = None,
    waiting_on: Annotated[
        Optional[list[str]],
        typer.Option(
            "--waiting-on",
            help=(
                "Who a \"Blocked:\" notice waits on; repeat for several. "
                "`originator` when the originator must do or decide "
                "something, a track's name, or `external` for a third "
                "party, a deployed resource or a clock time. A track's "
                "message to the originator whose subject starts with "
                "\"Blocked:\" is refused without it; the Inbox's "
                "\"Needs you\" filter reads it."
            ),
        ),
    ] = None,
    resend_answer: Annotated[
        bool,
        typer.Option(
            "--resend-answer",
            help=(
                "Send even though the question registry already sent this "
                "track the answer to a question the message names."
            ),
        ),
    ] = False,
) -> None:
    """Queue a message to a track's inbox (next-wake delivery).

    Send-time strict validation runs before write per
    spec.inbox-protocol~0171a19a §7.1; on any blocking violation the
    file is NOT written and the violations are surfaced.
    """
    from .track import cmd_track_send
    cmd_track_send(_args(
        name=name, message=message, subject=subject, sender=sender, kind=kind,
        summary=summary, in_reply_to=in_reply_to, ask_id=ask_id, addendum=addendum,
        plan=plan, unit=unit, question=question or None,
        waiting_on=waiting_on or None, resend_answer=resend_answer,
    ))


@track_app.command("interrupt")
def track_interrupt(
    name: Annotated[str, typer.Argument(help="Track name")],
    message: Annotated[str, typer.Argument(help="Message to inject into the running wake")],
    instance: Annotated[
        Optional[int],
        typer.Option(
            "--instance", "-n",
            help=(
                "Instance number the interrupt is for (0 is the track's "
                "first instance). Use it when you know which instance holds "
                "the work. Required on a track with several instances unless "
                "--in-reply-to is given or the message holds the file name "
                "of a followup that instance holds."
            ),
        ),
    ] = None,
    in_reply_to: Annotated[
        Optional[str],
        typer.Option(
            "--in-reply-to",
            help=(
                "The frontmatter id: (UUID v4) of a message the interrupt "
                "answers. The interrupt goes to the instance that received "
                "that message, or that sent it. Use it when you have the "
                "message and not the instance number."
            ),
        ),
    ] = None,
) -> None:
    """Inject a message into a running wake (live delivery via socket; falls back to inbox if that instance is not running).

    A delivered interrupt stops the tool call the wake is running. To add
    to or change work a track already has, use `reflect track send
    --addendum <id>` instead: it stops nothing.

    On a track with several instances the interrupt must name its
    instance: --instance, --in-reply-to, or a followup's file name in the
    message. With none of them it is refused and the answer lists the
    track's instances and the followups each holds.
    """
    from .track import cmd_track_interrupt
    cmd_track_interrupt(_args(
        name=name, message=message, instance=instance, in_reply_to=in_reply_to,
    ))


@track_app.command("session")
def track_session(
    name: Annotated[str, typer.Argument(help="Track name to watch")],
    replay: Annotated[
        int,
        typer.Option("--replay", "-n", help="Number of historical events to show on startup"),
    ] = 20,
) -> None:
    """Interactive TUI session — watch and direct a track in real time.

    Shows a live event stream in the top pane and a prompt at the bottom.
    Input routing:

      running track → interrupt (socket delivery, stops the running tool call)
      idle/sleeping → inbox drop (read on next wake)

    Slash-commands (local, never sent to track):

      /wake    Fire a new wake.
      /stop    Signal the running wake to stop.
      /inbox   List queued messages.
      /status  Print full track status.
      /diff    Show git diff for a commit sha.
      /cost    Show current wake cost.
      /clear   Clear the tail pane.
      /help    List all commands.
      /quit    Exit (wake continues running).

    Keys: Up/Down for send history. Ctrl+D or Escape to exit.
    """
    from .track import cmd_track_session
    cmd_track_session(_args(name=name, replay=replay))


# ── project ───────────────────────────────────────────────────────────────────
@project_app.command("link")
def project_link(
    path: Annotated[str, typer.Argument(help="Path to project directory")],
) -> None:
    """Link a project."""
    from .project import cmd_project_link
    cmd_project_link(_args(path=path))


@project_app.command("unlink")
def project_unlink(
    name: Annotated[str, typer.Argument(help="Project name or path")],
) -> None:
    """Unlink a project."""
    from .project import cmd_project_unlink
    cmd_project_unlink(_args(name=name))


@project_app.command("list")
def project_list() -> None:
    """List linked projects."""
    from .project import cmd_project_list
    cmd_project_list(_args())


# ── wake ──────────────────────────────────────────────────────────────────────
@wake_app.command("list")
def wake_list() -> None:
    """List currently running wakes."""
    from .wake import cmd_wake_list
    cmd_wake_list(_args())


@wake_app.command("start")
def wake_start(
    track: Annotated[str, typer.Argument(help="Track name")],
    force: Annotated[
        bool,
        typer.Option("--force/--no-force", "-f", help="Stop existing wake and restart"),
    ] = False,
    await_: Annotated[
        bool,
        typer.Option("--await/--no-await", help="Block until the wake completes; print final state"),
    ] = False,
    timeout: Annotated[
        Optional[int],
        typer.Option("--timeout", "-t", help="Max seconds to wait (--await only); on expiry returns state=wedged"),
    ] = None,
) -> None:
    """Manually fire a wake for a track.

    With --await, blocks until the wake finishes and prints the terminal state
    (idle / wedged / crashed) along with the report path. Use this form when you
    need to know the outcome before proceeding. For long waits, run in the
    background via Bash(run_in_background=True):

      reflect wake start main --await
      reflect wake start crimes-worker --await --timeout 300
    """
    from .wake import cmd_wake_start
    cmd_wake_start(_args(track=track, force=force, await_=await_, timeout=timeout))


@wake_app.command("await")
def wake_await(
    track: Annotated[str, typer.Argument(help="Track name")],
    next_: Annotated[
        bool,
        typer.Option("--next/--current", help="Wait for the NEXT wake to start and finish (not the current one)"),
    ] = False,
    timeout: Annotated[
        Optional[int],
        typer.Option("--timeout", "-t", help="Max seconds to wait; on expiry returns state=wedged"),
    ] = None,
) -> None:
    """Block until a running wake completes; print final state and report path.

    If no wake is currently running, returns immediately with state=no-wake-running.
    Use --next to wait for the NEXT wake (fires after this call) to start and finish.

    Designed for Bash(run_in_background=True) so the harness notification carries
    the outcome rather than just 'command finished':

      reflect wake await main
      reflect wake await crimes-worker --next --timeout 600
    """
    from .wake import cmd_wake_await
    cmd_wake_await(_args(track=track, next_=next_, timeout=timeout))


@wake_app.command("stop")
def wake_stop(
    track: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Gracefully stop a running wake."""
    from .wake import cmd_wake_stop
    cmd_wake_stop(_args(track=track))


@wake_app.command("pause")
def wake_pause(
    track: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Pause a running wake cooperatively (at the next safe checkpoint).

    The wake process stays alive — LLM context and tool state are preserved.
    Use `reflect wake resume <track>` to continue from where it left off.
    """
    from .wake import cmd_wake_pause
    cmd_wake_pause(_args(track=track))


@wake_app.command("resume")
def wake_resume(
    track: Annotated[str, typer.Argument(help="Track name")],
) -> None:
    """Resume a paused wake."""
    from .wake import cmd_wake_resume
    cmd_wake_resume(_args(track=track))


@wake_app.command("history")
def wake_history(
    track: Annotated[Optional[str], typer.Argument(help="Filter by track (optional)")] = None,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Max rows to show"),
    ] = 20,
) -> None:
    """Show wake history from wakes.tsv."""
    from .wake import cmd_wake_history
    cmd_wake_history(_args(track=track, limit=limit))


# ── events ───────────────────────────────────────────────────────────────────


@events_app.command("list")
def events_list(
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Max events to show (0 = all; default 50)"),
    ] = 50,
    track: Annotated[
        Optional[str],
        typer.Option("--track", "-t", help="Filter by track name"),
    ] = None,
    event_type: Annotated[
        Optional[str],
        typer.Option("--type", help="Filter by event type (e.g. wake.completed)"),
    ] = None,
    since: Annotated[
        Optional[str],
        typer.Option("--since", help="Show events at or after this ISO timestamp"),
    ] = None,
) -> None:
    """List recent events from the event stream."""
    from .events import cmd_events_list
    cmd_events_list(_args(limit=limit, track=track, event_type=event_type, since=since))


@events_app.command("since")
def events_since(
    timestamp: Annotated[str, typer.Argument(help="ISO-8601 timestamp (e.g. 2026-05-10T07:00:00Z)")],
    track: Annotated[
        Optional[str],
        typer.Option("--track", "-t", help="Filter by track name"),
    ] = None,
    event_type: Annotated[
        Optional[str],
        typer.Option("--type", help="Filter by event type"),
    ] = None,
) -> None:
    """Show all events since a given timestamp."""
    from .events import cmd_events_since
    cmd_events_since(_args(since=timestamp, track=track, event_type=event_type))


@events_app.command("tail")
def events_tail(
    track: Annotated[
        Optional[str],
        typer.Option("--track", "-t", help="Filter by track name"),
    ] = None,
    event_type: Annotated[
        Optional[str],
        typer.Option("--type", help="Filter by event type"),
    ] = None,
    no_follow: Annotated[
        bool,
        typer.Option("--no-follow", help="Print last events and exit (do not follow)"),
    ] = False,
    lines: Annotated[
        int,
        typer.Option("--lines", "-n", help="Number of recent events to print before following"),
    ] = 20,
) -> None:
    """Follow the live event stream (Ctrl-C to stop)."""
    from .events import cmd_events_tail
    cmd_events_tail(_args(track=track, event_type=event_type, no_follow=no_follow, lines=lines))


# ── webhooks ─────────────────────────────────────────────────────────────────


@webhooks_app.command("list")
def webhooks_list() -> None:
    """List all registered webhooks."""
    from .webhooks import cmd_webhooks_list
    cmd_webhooks_list(_args())


@webhooks_app.command("add")
def webhooks_add(
    url: Annotated[str, typer.Argument(help="Webhook endpoint URL (must accept HTTP POST)")],
    event_type: Annotated[
        Optional[list[str]],
        typer.Option("--event-type", "-e", help="Filter by event type (repeatable; default: all)"),
    ] = None,
    track: Annotated[
        Optional[list[str]],
        typer.Option("--track", "-t", help="Filter by track name (repeatable; default: all)"),
    ] = None,
) -> None:
    """Register a new webhook endpoint.

    Events are POSTed as JSON with headers X-Reflect-Event and X-Reflect-Track.
    Delivery is best-effort (no retry on failure).
    """
    from .webhooks import cmd_webhooks_add
    cmd_webhooks_add(_args(url=url, event_type=event_type, track=track))


@webhooks_app.command("remove")
def webhooks_remove(
    id: Annotated[str, typer.Argument(help="Webhook id (from `reflect webhooks list`)")],
) -> None:
    """Remove a webhook by id."""
    from .webhooks import cmd_webhooks_remove
    cmd_webhooks_remove(_args(id=id))


@webhooks_app.command("test")
def webhooks_test(
    id: Annotated[str, typer.Argument(help="Webhook id (from `reflect webhooks list`)")],
) -> None:
    """POST a test.ping event to a webhook and report the HTTP response."""
    from .webhooks import cmd_webhooks_test
    cmd_webhooks_test(_args(id=id))


# ── inbox ─────────────────────────────────────────────────────────────────────
@inbox_app.callback(invoke_without_command=True)
def inbox(
    ctx: typer.Context,
    track: Annotated[
        Optional[str],
        typer.Option("--track", "-t", help="Filter by track name"),
    ] = None,
    interleave: Annotated[
        bool,
        typer.Option("-i", "--interleave", help="Interleaved timeline view: pending + consumed + agent surfaces, sorted by time"),
    ] = False,
    pending_only: Annotated[
        bool,
        typer.Option("--pending-only/--all", help="With -i: show only pending (unconsumed) messages"),
    ] = False,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Max entries to show (applies to -i mode)"),
    ] = 50,
    since: Annotated[
        Optional[str],
        typer.Option("--since", help="With -i: only show messages at or after this ISO timestamp"),
    ] = None,
) -> None:
    """Show unread inbox messages.

    Examples:

      reflect inbox                 # all tracks
      reflect inbox --track main    # filter to main track
      reflect inbox -t main -i      # interleaved timeline for main
    """
    if ctx.invoked_subcommand is not None:
        return
    from .inbox import cmd_inbox
    cmd_inbox(_args(
        track=track,
        interleave=interleave,
        pending_only=pending_only,
        limit=limit,
        since=since,
    ))


@inbox_app.command("consume")
def inbox_consume(
    track: Annotated[
        str,
        typer.Argument(help="Target track whose inbox to consume from"),
    ],
    file: Annotated[
        Optional[str],
        typer.Option("--file", help="Consume one named .md file from TRACK/inbox/"),
    ] = None,
    all: Annotated[
        bool,
        typer.Option("--all", help="Consume every pending .md in TRACK/inbox/"),
    ] = False,
    before: Annotated[
        Optional[str],
        typer.Option(
            "--before",
            help="Consume every pending .md whose at: frontmatter (or filename ts) is < ISO timestamp",
        ),
    ] = None,
    from_: Annotated[
        Optional[str],
        typer.Option(
            "--from",
            help="Consume every pending .md whose from: frontmatter equals SENDER",
        ),
    ] = None,
    id: Annotated[
        Optional[str],
        typer.Option(
            "--id",
            help="Print the message with this id:, move it to .consumed/ and write its followup",
        ),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="List what would be consumed and exit; no moves, no events"),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip interactive confirmation for bulk modes"),
    ] = False,
) -> None:
    """Move inbox messages into .consumed/ and emit inbox.consumed events.

    Exactly one of --file, --all, --before, --from, --id must be given. --id is
    for a wake told of a message while it runs: it prints the message, marks
    it read and writes the followup a wake start would write; inside a wake it
    reads only that instance's inbox. The other selectors write no followup.
    Bulk modes
    (--all / --before / --from) require --yes or an interactive \\[y/N] prompt;
    non-tty without --yes fails closed.

    Examples:

      reflect inbox consume originator --file 2026-05-19T04-08-39Z-send.md
      reflect inbox consume originator --all --yes
      reflect inbox consume originator --before 2026-05-19T00-00-00Z --dry-run
      reflect inbox consume main --from originator --yes
      reflect inbox consume reflect-worker --id 69dd3db4-17b4-4641-89d5-5b8be42f5398
    """
    from .inbox import cmd_inbox_consume
    cmd_inbox_consume(_args(
        track=track,
        file=file,
        all=all,
        before=before,
        from_=from_,
        id=id,
        dry_run=dry_run,
        yes=yes,
    ))


@inbox_app.command("needs-reply")
def inbox_needs_reply(
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Max rows to return (default 50)"),
    ] = 50,
) -> None:
    """Show originator inbox messages that need a reply.

    Reads tracks/originator/inbox/, filters to kind=request or
    kind=decision, de-duplicates by subject, newest-first.

    Useful for surfacing requests waiting on originator action.
    With -o json, returns {ok, rows, total}.
    """
    from .output import OutputMode
    import json
    import sys
    from agent.cli.ops.inbox import list_inbox_needs_reply as _lnr
    result = _lnr(limit=limit)
    mode = OutputMode(_state.output)
    if mode == OutputMode.JSON:
        print(json.dumps(result, indent=2))
        return
    if not result.get("ok"):
        print(f"error: {result.get('message', result.get('error', 'unknown'))}", file=sys.stderr)
        sys.exit(1)
    rows = result["rows"]
    print(f"originator inbox — needs reply: {result['total']} items")
    if not rows:
        print("  (none)")
        return
    for r in rows:
        print(f"  [{r['kind'][:3]}] {r['from']:<20} {r['at'][:19]}  {r['subject'][:70]}")


@inbox_app.command("blocked-on")
def inbox_blocked_on(
    build_ties: Annotated[
        bool,
        typer.Option(
            "--build-ties",
            help=(
                "First rebuild the side file that ties old Blocked messages "
                "to the followups their wake blocked, from the event log "
                "(about a minute). No inbox file is written."
            ),
        ),
    ] = False,
    samples: Annotated[
        int,
        typer.Option("--samples", "-s", help="List this many messages from each bucket."),
    ] = 0,
) -> None:
    """Count the originator inbox's Blocked messages by who they wait on.

    Prints how many of the messages under the Inbox's "Blocked only"
    filter are on the originator ("Needs you") and how many are
    not, and what decided each: the message's own waiting_on (field), a
    subject or summary that names the originator, the tie to a followup
    the sending wake blocked (commitment), other wording, or nothing
    (unsure, which counts as on the originator).
    With -o json, returns the counts and the samples.
    """
    from .output import OutputMode
    import json
    from agent.cli.ops.inbox import blocked_on_survey
    result = blocked_on_survey(build_ties=build_ties, samples=samples)
    if OutputMode(_state.output) == OutputMode.JSON:
        print(json.dumps(result, indent=2))
        return
    if "ties_written" in result:
        print(f"ties written: {result['ties_written']['count']} -> {result['ties_written']['path']}")
    print(f"Blocked messages: {result['blocked']}  needs you: {result['on_you']}  "
          f"not on you: {result['not_on_you']}  (ties read: {result['ties']})")
    for key, n in result["by_basis"].items():
        print(f"  {key:<24} {n}")
    for key, title in (("samples_on_you", "needs you"), ("samples_not_on_you", "not on you")):
        if key in result:
            print(f"\nSamples, {title}:")
            for r in result[key]:
                waits = ", ".join(r["waiting_on"]) or "-"
                print(f"  {r['name'][:20]} {r['from'] or '?':<20} [{r['basis']}: {waits}] {r['subject'][:90]}")


@inbox_app.command("watch")
def inbox_watch(
    track: Annotated[
        Optional[str],
        typer.Argument(help="Filter to this track (optional; default: all tracks)"),
    ] = None,
    lines: Annotated[
        int,
        typer.Option("--lines", "-n", help="Recent inbox.delivered events to show before following"),
    ] = 10,
) -> None:
    """Follow new inbox deliveries in real time (Ctrl-C to stop).

    Wraps `reflect events tail --type inbox.delivered` in follow mode.
    Shows the last N delivered events, then streams new deliveries as they
    arrive. With no TRACK, watches all tracks. With TRACK, filters to that
    track only.

    Examples:

      reflect inbox watch              # all tracks
      reflect inbox watch main         # only the main track
      reflect inbox watch originator   # only the originator inbox
    """
    from .events import cmd_events_tail
    cmd_events_tail(_args(
        track=track,
        event_type="inbox.delivered",
        no_follow=False,
        lines=lines,
    ))


# ── report ───────────────────────────────────────────────────────────────────
@app.command("hypermock")
def hypermock(
    request: Annotated[str, typer.Argument(help="What to mock, in plain words.")],
    product: Annotated[Optional[str], typer.Option("--product", help=(
        "Theme of this product (a folder under agent/projects, or 'reflect'). "
        "Default: named in the request, the calling track, the open page."))] = None,
    size: Annotated[Optional[str], typer.Option("--size", help="widget or page; default from the request.")] = None,
    page: Annotated[Optional[str], typer.Option("--page", help="Dashboard path the originator has open.")] = None,
    caller: Annotated[Optional[str], typer.Option("--caller", help="track, control, chat or overseer.")] = None,
    detach: Annotated[bool, typer.Option("--detach", help="Answer at once; make the mock in the background.")] = False,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """A rough HTML mock from one Opus 5.6 call, in the product's theme (aims at 30 s)."""
    from agent.cli.hypermock import cmd_hypermock
    raise typer.Exit(cmd_hypermock(request=request, product=product, size=size, page=page,
                                   caller=caller, detach=detach, as_json=as_json))


@app.command("alarm")
def alarm(
    text: Annotated[str, typer.Argument(help="What failed, in one plain sentence.")],
    key: Annotated[str, typer.Option("--key", help=(
        "Names the failure; a key is raised at most once an hour. Default: the text."))] = "",
    url: Annotated[str, typer.Option("--url", help="Dashboard path a tap opens.")] = "/inbox",
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Raise an alarm: a time-sensitive push to the originator, read aloud on a live call."""
    import json
    from agent.lib import alarms
    from agent.lib.root import resolve_project_root
    out = alarms.raise_alarm(resolve_project_root(), text, key=key, url=url)
    if as_json:
        typer.echo(json.dumps(out))
    elif out["outcome"] == "raised":
        pushed = ", ".join(sorted(set(out["pushed"].values()))) or "no recipients"
        typer.echo(f"alarm raised ({out['id']}); push: {pushed}")
    else:
        typer.echo(f"alarm not raised: {out['outcome']}")
    raise typer.Exit(1 if out["outcome"] == "empty" else 0)


@app.command("report")
def report(
    tracks: Annotated[
        Optional[str],
        typer.Option("--tracks", "-t", help="Comma-separated track names or glob patterns (e.g. 'crimes-*,bark-worker'). Omitted = all tracks."),
    ] = None,
    kinds: Annotated[
        Optional[str],
        typer.Option("--kinds", "-k", help="Comma-separated artifact kinds with optional :N per-kind limits (e.g. 'inbox,reports:3,completed:1'). Omitted = all kinds."),
    ] = None,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Default per-kind limit (overridden by :N syntax in --kinds)."),
    ] = 3,
    offset: Annotated[
        int,
        typer.Option("--offset", help="Skip N most recent before applying limit."),
    ] = 0,
    since: Annotated[
        Optional[str],
        typer.Option("--since", help="Filter artifacts with timestamp >= this value (ISO8601 or keyword: today, yesterday, now)."),
    ] = None,
    until: Annotated[
        Optional[str],
        typer.Option("--until", help="Filter artifacts with timestamp <= this value (ISO8601 or keyword)."),
    ] = None,
    state: Annotated[
        str,
        typer.Option("--state", help="State file inclusion: core (default), all, none."),
    ] = "core",
) -> None:
    """Aggregate track artifacts and state into a single concatenated output.

    Context concatenator for agents. Replaces multi-step Bash loops with a
    one-shot call.

    Examples:

      reflect report --tracks bark-*
      reflect report --tracks crimes-* --kinds inbox:0,reports:3
      reflect report --tracks originator --kinds inbox:10
      reflect report --tracks bark-* --since today
      reflect report --tracks rtai-* --limit 5 --offset 5
    """
    from .report import cmd_report
    cmd_report(_args(
        tracks=tracks,
        kinds=kinds,
        limit=limit,
        offset=offset,
        since=since,
        until=until,
        state=state,
    ))


# ── doctor ────────────────────────────────────────────────────────────────────
@app.command("doctor")
def doctor(
    fix: Annotated[
        bool,
        typer.Option("--fix", help="Repair what has a repair: run "
                     "`reflect docs index` when the reflect-docs link "
                     "is stale or missing"),
    ] = False,
) -> None:
    """Run health checks on the reflection runtime."""
    from .doctor import cmd_doctor
    cmd_doctor(_args(fix=fix))


# ── cost ──────────────────────────────────────────────────────────────────────
@app.command("cost")
def cost(
    by_track: Annotated[
        bool,
        typer.Option("--by-track/--global", help="Group costs by track"),
    ] = False,
    since: Annotated[
        Optional[str],
        typer.Option("--since", help="Filter wakes started after TS (ISO or unix timestamp)"),
    ] = None,
) -> None:
    """Show spend summary across wakes."""
    from .cost import cmd_cost
    cmd_cost(_args(by_track=by_track, since=since))


# ── dashboard ─────────────────────────────────────────────────────────────────
@app.command("dashboard")
def dashboard() -> None:
    """Live multi-track TUI dashboard.

    Not pipeable. Use `reflect track list -o json` for machine-readable output.
    """
    from .dashboard import cmd_dashboard
    cmd_dashboard(_args())


# ── docs ─────────────────────────────────────────────────────────────────────
@app.command("docs")
def docs(
    topic: Annotated[Optional[str], typer.Argument(help="Doc topic (e.g. 'state', 'tracks', 'primitives/state')")] = None,
    where_path: Annotated[Optional[str], typer.Argument(help="With the topic 'where': a path to look up")] = None,
    list_all: Annotated[
        bool,
        typer.Option("--list", "-l", help="List all available docs"),
    ] = False,
    path_only: Annotated[
        bool,
        typer.Option("--path", "-p", help="Print file path instead of opening in pager"),
    ] = False,
) -> None:
    """View reflect documentation.

    Examples:

      reflect docs state           # opens docs/primitives/state.md in $PAGER
      reflect docs --list          # lists all docs
      reflect docs --path state    # prints path
      reflect docs index           # link the shipped docs into this
                                   # project (agent/reflect-docs/) and
                                   # index them with scry
      reflect docs where agent/design/x.md
                                   # where that file is now, when it has
                                   # moved to the code repo
    """
    from .docs import cmd_docs
    cmd_docs(_args(topic=topic, where_path=where_path, list_all=list_all, path_only=path_only))


# ── completion ────────────────────────────────────────────────────────────────
@app.command("completion")
def completion(
    install: Annotated[
        bool,
        typer.Option("--install", help="Install shell completion for the current shell (bash/zsh/fish auto-detected)"),
    ] = False,
    shell: Annotated[
        Optional[str],
        typer.Option("--shell", help="Override shell detection (bash, zsh, fish, powershell)"),
    ] = None,
) -> None:
    """Manage shell completion for reflect.

    Run `reflect completion --install` to add completion to your shell config.
    Detected shell is printed unless --shell overrides it.

    After installation, restart your shell or source your rc file:
      bash: source ~/.bashrc
      zsh:  source ~/.zshrc
      fish: (auto-loaded; open a new shell)
    """
    import subprocess
    import sys

    # Detect shell
    detected_shell = shell
    if detected_shell is None:
        try:
            import shellingham  # type: ignore[import-untyped]
            detected_shell, _ = shellingham.detect_shell()
        except Exception:
            typer.echo("Could not auto-detect shell. Use --shell bash|zsh|fish|powershell.", err=True)
            raise typer.Exit(1)

    if not install:
        typer.echo(f"Detected shell: {detected_shell}")
        typer.echo("Run `reflect completion --install` to install completion.")
        return

    _install_completion(detected_shell)


def _install_completion(shell: str) -> None:
    """Write the completion eval line to the appropriate shell rc file."""
    shell_configs = {
        "bash": Path.home() / ".bashrc",
        "zsh": Path.home() / ".zshrc",
        "fish": Path.home() / ".config" / "fish" / "completions" / "reflect.fish",
    }

    eval_lines = {
        "bash": 'eval "$(reflect --show-completion bash)"',
        "zsh": 'eval "$(reflect --show-completion zsh)"',
        "fish": "reflect --show-completion fish | source",
        "powershell": "reflect --show-completion powershell | Out-String | Invoke-Expression",
    }

    if shell not in eval_lines:
        typer.echo(f"Unsupported shell: {shell}. Supported: bash, zsh, fish, powershell.", err=True)
        raise typer.Exit(1)

    eval_line = eval_lines[shell]

    if shell == "fish":
        rc_file = shell_configs["fish"]
        rc_file.parent.mkdir(parents=True, exist_ok=True)
        rc_file.write_text(f"# reflect shell completion\n{eval_line}\n")
        typer.echo(f"Completion installed to {rc_file}")
        typer.echo("Open a new fish shell to activate.")
        return

    if shell == "powershell":
        typer.echo(f"Add this line to your PowerShell profile:")
        typer.echo(f"  {eval_line}")
        return

    rc_file = shell_configs.get(shell)
    if rc_file is None:
        typer.echo(f"No known rc file for shell: {shell}", err=True)
        raise typer.Exit(1)

    marker = "# reflect shell completion"
    if rc_file.exists():
        content = rc_file.read_text()
        if eval_line in content:
            typer.echo(f"Completion already installed in {rc_file}")
            return

    with open(rc_file, "a") as f:
        f.write(f"\n{marker}\n{eval_line}\n")

    typer.echo(f"Completion installed to {rc_file}")
    typer.echo(f"Run `source {rc_file}` or open a new terminal to activate.")


# ── setup-protection / verify-protection (SC) ────────────────────────────────


@app.command("setup-protection")
def setup_protection() -> None:
    """Apply chattr +i to the authority enforcement chain. Requires sudo.

    SC (authority-enforcement-v2): sets the OS-layer immutable bit on all
    files in PROTECTED_FILES (from authority_domains.py). Prevents wake-
    initiated edits even via Bash.

    Run `reflect verify-protection` afterward to confirm all bits are set.
    To edit a protected file legitimately:
        sudo chattr -i <file>  # make the edit  # sudo chattr +i <file>
    """
    import subprocess

    from agent.lib.root import resolve_project_root
    from agent.runtime.authority_domains import PROTECTED_FILES

    root = resolve_project_root()
    failed: list[str] = []
    for rel in PROTECTED_FILES:
        path = root / rel
        if not path.exists():
            typer.echo(f"  SKIP (not found): {rel}")
            continue
        r = subprocess.run(
            ["sudo", "chattr", "+i", str(path)],
            capture_output=True,
        )
        if r.returncode == 0:
            typer.echo(f"  OK [i] {rel}")
        else:
            typer.echo(f"  FAIL {rel}: {r.stderr.decode().strip()}")
            failed.append(rel)
    if failed:
        typer.echo(f"\n{len(failed)} file(s) failed.")
        raise typer.Exit(1)
    typer.echo("\nAll files protected.")


@app.command("verify-protection")
def verify_protection() -> None:
    """Verify chattr +i is set on the authority enforcement chain.

    SC (authority-enforcement-v2): checks the OS-layer immutable bit for
    every file in PROTECTED_FILES. Exits 1 if any file is unprotected.
    """
    import subprocess

    from agent.lib.root import resolve_project_root
    from agent.runtime.authority_domains import PROTECTED_FILES

    root = resolve_project_root()
    unprotected: list[str] = []
    for rel in PROTECTED_FILES:
        path = root / rel
        if not path.exists():
            typer.echo(f"  SKIP (not found): {rel}")
            continue
        r = subprocess.run(
            ["lsattr", str(path)],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            typer.echo(f"  SKIP (lsattr error): {rel}")
            continue
        flags = r.stdout.strip().split()[0] if r.stdout.strip() else ""
        if "i" in flags:
            typer.echo(f"  [i] {rel}")
        else:
            typer.echo(f"  [ ] {rel}  <- NOT IMMUTABLE")
            unprotected.append(rel)
    if unprotected:
        typer.echo(f"\n{len(unprotected)} file(s) not protected.")
        raise typer.Exit(1)
    typer.echo("\nAll files immutable.")


# ── record ────────────────────────────────────────────────────────────────────
# The record commit step (design.record-commit~c3d6a066).

@record_app.command("commit")
def record_commit(
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help=(
            "Print what the round would commit and leave out. Nothing "
            "is staged, committed or logged."
        )),
    ] = False,
    paths: Annotated[
        bool,
        typer.Option("--paths", help=(
            "With --dry-run: also list every file the round would commit."
        )),
    ] = False,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print JSON."),
    ] = False,
) -> None:
    """Run one round of the record commit step in this project.

    The round lists the uncommitted paths on the record list, leaves
    out files that are ignored, binary, over 1 MiB or refused by the
    privacy guard, stages the rest by name, commits those paths only
    (subject `record: ...`) and appends one line to
    agent/runtime/state/record-commit.jsonl. It does not push.

    Exit codes: 0 committed or nothing to commit, 1 the round failed,
    3 another round holds the step's lock.
    """
    from .record import cmd_record_commit
    raise typer.Exit(cmd_record_commit(
        dry_run=dry_run, paths=paths, as_json=as_json))


@record_app.command("status")
def record_status(
    paths: Annotated[
        bool,
        typer.Option("--paths", help=(
            "Also list every file the next round would commit."
        )),
    ] = False,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print JSON."),
    ] = False,
) -> None:
    """Print what the next round would commit, and every file it would
    leave out with the reason (ignored, binary, large, guard). Changes
    nothing."""
    from .record import cmd_record_status
    raise typer.Exit(cmd_record_status(paths=paths, as_json=as_json))


# ── secret ────────────────────────────────────────────────────────────────────
@ask_app.command("update")
def ask_update(
    ask_id: Annotated[str, typer.Argument(
        help="The ask_id: of the directive (8 characters).")],
    text: Annotated[str, typer.Argument(
        help="One short sentence (300 characters at most): the unit of "
             "work you just finished and what it produced.")],
) -> None:
    """Post a track update onto the voice ask that sent your directive.

    Exit 0 when posted, 3 when refused (unknown ask, over the cap, too
    soon after the last update). A refusal is not an error in your work:
    send your normal inbox message as usual.
    """
    from .ask import cmd_ask_update
    raise typer.Exit(cmd_ask_update(ask_id, text))


@ask_app.command("search")
def ask_search(
    terms: Annotated[Optional[list[str]], typer.Argument(
        help="Words or quoted phrases; an exchange must hold all of them.")] = None,
    ids: Annotated[Optional[list[str]], typer.Option(
        "--id", help="Print this exchange whole (repeat for more).")] = None,
    since: Annotated[Optional[str], typer.Option(
        "--since", help="A date 2026-12-23, a time 2026-12-23T14:00Z, or 36h, 3d.")] = None,
    until: Annotated[Optional[str], typer.Option(
        "--until", help="As --since; a date means its end.")] = None,
    kind: Annotated[Optional[str], typer.Option(
        "--kind", help="ask or chat.")] = None,
    limit: Annotated[int, typer.Option(
        "--limit", help="Most exchanges printed whole.")] = 10,
    max_chars: Annotated[int, typer.Option(
        "--max-chars", help="Most characters printed by a text search.")] = 24_000,
    as_json: Annotated[bool, typer.Option("--json", help="One JSON object.")] = False,
) -> None:
    """Search the ask ledger: every ask, addendum, track update and reflect
    chat line, word for word. Exit 0 found, 1 no match or unknown id, 2 a
    wrong argument or no ledger.
    """
    from .ask import cmd_ask_search
    raise typer.Exit(cmd_ask_search(terms, ids, since, until, kind, limit,
                                    max_chars, as_json))


@plan_app.command("check")
def plan_check(design_id: Annotated[str, typer.Argument(
        help="The scry id of the design that holds the plan block.")],
        ) -> None:
    """Check the plan block. Prints `ok` or each error with its line.
    Exit 0 when ok, 2 when not."""
    from .plan import cmd_plan_check
    raise typer.Exit(cmd_plan_check(design_id))


@plan_app.command("draw")
def plan_draw(
    design_id: Annotated[str, typer.Argument(
        help="The scry id of the design that holds the plan block.")],
    write: Annotated[bool, typer.Option(
        "--write", help="Also replace the diagram between the "
        "`<!-- plan-diagram -->` and `<!-- /plan-diagram -->` lines of "
        "the document.")] = False,
) -> None:
    """Print the layered diagram of the plan: the units with no blockers
    on the first row, then `ids <- blockers` row by row, with notes for
    land order, questions and blockers in other plans. Exit 2 when the
    plan fails `check`, or when --write does not find exactly one pair of
    marker lines."""
    from .plan import cmd_plan_draw
    raise typer.Exit(cmd_plan_draw(design_id, write=write))


@plan_app.command("accept")
def plan_accept(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    dry_run: Annotated[bool, typer.Option(
        "--dry-run", help="Print each directive; send and record nothing.",
    )] = False,
) -> None:
    """Record the originator's go-ahead and send every unit at once, in
    layer order, each with its blockers and waiters written by code."""
    from .plan import cmd_plan_send
    raise typer.Exit(cmd_plan_send(design_id, accept=True, dry_run=dry_run))


@plan_app.command("question")
def plan_question(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
) -> None:
    """Mint the originator's accept question for a plan: "send all N units
    now" or "revise". Choosing accept sends the plan."""
    from .plan import cmd_plan_question
    raise typer.Exit(cmd_plan_question(design_id))


@plan_app.command("dispatch")
def plan_dispatch(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    dry_run: Annotated[bool, typer.Option(
        "--dry-run", help="Print each directive; send nothing.")] = False,
    only: Annotated[Optional[str], typer.Option(
        "--only", help="Comma-separated units; allowed only when each "
        "unit's blockers and waiters are sent or listed.")] = None,
) -> None:
    """Send every unit of an accepted plan that has no sent record. The same
    command retries a send that was cut off and sends what a revised block
    added. Idempotent."""
    from .plan import cmd_plan_send
    raise typer.Exit(cmd_plan_send(design_id, accept=False, dry_run=dry_run,
                                   only=only))


@plan_app.command("land")
def plan_land(
    design_id: Annotated[str, typer.Argument(
        help="The scry id of the design that holds the plan block.")],
    unit: Annotated[str, typer.Argument(help="The unit or gate id.")],
    commit: Annotated[Optional[str], typer.Option(
        "--commit", help="The commit on main, recorded on the event.")] = None,
) -> None:
    """Record that a gate or a hand-landed unit has landed, and release the
    units that waited on it. A unit's track lands it with `reflect followup
    close <name> --landed`; this is for a gate, and for a unit whose
    followup is already closed. A unit that has landed gets nothing written.
    """
    from .plan import cmd_plan_land
    raise typer.Exit(cmd_plan_land(design_id, unit, commit))


@plan_app.command("drop")
def plan_drop(
    design_id: Annotated[str, typer.Argument(
        help="The scry id of the design that holds the plan block.")],
    unit: Annotated[str, typer.Argument(help="The unit id.")],
) -> None:
    """Record a unit that the plan block marks `dropped: <reason>`. Closes
    its held followup, tells its track if the unit had started, and
    releases waiters that have nothing else to wait on.
    """
    from .plan import cmd_plan_drop
    raise typer.Exit(cmd_plan_drop(design_id, unit))


@plan_app.command("addendum")
def plan_addendum(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R4.")],
    text: Annotated[str, typer.Option(
        "--text", help="The addendum: what changed in the unit's text.")],
    subject: Annotated[Optional[str], typer.Option(
        "--subject", help="A few words on what changed; they end the "
        "message's subject.")] = None,
) -> None:
    """Send a unit that was already sent an addendum to its text, in reply
    to its current message (its first, or its latest retry's), and record
    it with the unit's current hash. Commit the design and run `reflect
    plan dispatch` first, so the plan's pin is the commit that holds the
    new text."""
    from .plan import cmd_plan_addendum
    raise typer.Exit(cmd_plan_addendum(design_id, unit, text, subject))


@plan_app.command("dispute")
def plan_dispute(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R4.")],
    unit_says: Annotated[Optional[str], typer.Option(
        "--unit-says", help="The passage of the unit text, quoted. At most "
        "600 characters.")] = None,
    design_says: Annotated[Optional[str], typer.Option(
        "--design-says", help="The passage of the design or reference, "
        "quoted. At most 600 characters.")] = None,
    would_differ: Annotated[Optional[str], typer.Option(
        "--would-differ", help="One sentence: how the deliverable, interface "
        "or behavior differs under each reading. At most 300 characters.")] = None,
    source: Annotated[Optional[str], typer.Option(
        "--source", help="Where the design passage is: a ref or a "
        "heading.")] = None,
    partial: Annotated[bool, typer.Option(
        "--partial", help="The disagreement was found after work began. "
        "Needs --note.")] = False,
    note: Annotated[Optional[str], typer.Option(
        "--note", help="With --partial: the branch or worktree, what is done "
        "and what is not landed.")] = None,
    originator_owned: Annotated[Optional[str], typer.Option(
        "--originator-owned", help="A hint for the owner: which criterion "
        "makes this the originator's to decide.")] = None,
) -> None:
    """Stop your unit because its text and the design disagree: following
    one would give a different deliverable, interface or behavior from
    following the other. Holds the unit's followup, sends the plan's owner
    both passages, and records the dispute. Only the track working the
    unit can run it. A typo, or a detail only one of them has, is not a
    disagreement."""
    from .plan import cmd_plan_dispute
    raise typer.Exit(cmd_plan_dispute(
        design_id, unit, unit_says, design_says, would_differ, source,
        partial, note, originator_owned))


@plan_app.command("escalate")
def plan_escalate(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit with the dispute.")],
    question: Annotated[int, typer.Option(
        "--question", help="The number of the question put to the "
        "originator.")],
) -> None:
    """Record that a dispute waits on the originator's answer to a
    question. The plan's owner runs it after `reflect question mint`; it
    stops the 60-minute alarm for the dispute."""
    from .plan import cmd_plan_escalate
    raise typer.Exit(cmd_plan_escalate(design_id, unit, question))


@plan_app.command("resolve")
def plan_resolve(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit with the dispute.")],
    way: Annotated[str, typer.Option(
        "--as", help="unit-revised, design-revised, unit-stands or "
        "originator-answered.")],
    note: Annotated[Optional[str], typer.Option(
        "--note", help="What changed, or why the unit text stands. "
        "Required for unit-stands.")] = None,
    question: Annotated[Optional[int], typer.Option(
        "--question", help="With originator-answered: the answered "
        "question.")] = None,
    effect: Annotated[Optional[str], typer.Option(
        "--effect", help="With originator-answered: unit-revised, "
        "design-revised or unit-stands.")] = None,
    ref_changed: Annotated[bool, typer.Option(
        "--ref-changed", help="With design-revised: a reference changed, "
        "not the design file.")] = False,
    dry_run: Annotated[bool, typer.Option(
        "--dry-run", help="Check and print; write and send nothing.")] = False,
) -> None:
    """Close a unit's open dispute and release the unit. The track that
    raised the dispute cannot run it. For unit-revised and design-revised,
    commit the design and run `reflect plan dispatch` first: the new text
    goes to the track as an addendum before anything is recorded."""
    from .plan import cmd_plan_resolve
    raise typer.Exit(cmd_plan_resolve(
        design_id, unit, way, note, question, effect, ref_changed, dry_run))


@plan_app.command("retry")
def plan_retry(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R5.")],
    note: Annotated[Optional[str], typer.Option(
        "--note", help="What is different this time; printed after the "
        "paragraph on the failure and before the unit's text.")] = None,
) -> None:
    """Send a failed unit again: a fresh request to its track with the
    reason and time of the failure, the note, and the unit's current text.
    Refused, with exit 2 and the unit's state, unless the unit's last
    event of sent, landed and failed is failed. The units that wait on it
    are not sent again; they stay held until it lands."""
    from .plan import cmd_plan_retry
    raise typer.Exit(cmd_plan_retry(design_id, unit, note))


@plan_app.command("export")
def plan_export(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R4.")],
) -> None:
    """Export a unit: record its `delivers:` text, so units of other plans
    may wait on it. Works on a draft plan; the design must be committed and
    the unit `exported: true`. Run by the plan's owner, the control session
    or the originator. From then on the text changes only through `plan
    revise-export`."""
    from .plan import cmd_plan_export
    raise typer.Exit(cmd_plan_export(design_id, unit))


@plan_app.command("revise-export")
def plan_revise_export(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R4.")],
    reason: Annotated[str, typer.Option(
        "--reason", help="Why it changes; at most 300 characters.")] = "",
) -> None:
    """Change what an exported unit delivers. Edit `delivers:`, commit the
    design, then run this. Units of other plans that have not started are
    held until their owner runs `plan ack`; started ones get an addendum;
    each dependent plan's owner gets one message."""
    from .plan import cmd_plan_revise_export
    raise typer.Exit(cmd_plan_revise_export(design_id, unit, reason))


@plan_app.command("ack")
def plan_ack(
    design_id: Annotated[str, typer.Argument(
        help="The scry id of the waiting plan's design.")],
    unit: Annotated[str, typer.Argument(help="The held unit, for example U6.")],
) -> None:
    """Acknowledge a changed blocker: the unit is still needed against the
    new text, so it is released once nothing else holds it. One call
    answers one changed blocker, the earliest first."""
    from .plan import cmd_plan_ack
    raise typer.Exit(cmd_plan_ack(design_id, unit))


@plan_app.command("fail")
def plan_fail(
    design_id: Annotated[str, typer.Argument(help="The design's scry id.")],
    unit: Annotated[str, typer.Argument(help="The unit id, for example R5.")],
    reason: Annotated[str, typer.Option(
        "--reason", help="Why the unit is recorded as failed.")],
) -> None:
    """Record a sent unit as failed when it has no message and no followup
    left to close, so `plan retry` can send it again. Refused, with exit 2,
    while the unit is queued, ready, running or held: its track then closes
    its followup with `reflect followup close <name> --failed`. Sends
    nothing and releases nothing."""
    from .plan import cmd_plan_fail
    raise typer.Exit(cmd_plan_fail(design_id, unit, reason))


@plan_app.command("sweep")
def plan_sweep() -> None:
    """Retry accepted plans with unsent units, land auto gates and raise
    the alarms: an unsent unit after 15 minutes, a unit that has waited 24
    hours on a draft plan, a dispute open 60 minutes. It also finishes a
    `plan dispute` that was cut off. The dispatcher runs this each tick."""
    from .plan import cmd_plan_sweep
    raise typer.Exit(cmd_plan_sweep())


@plan_app.command("status")
def plan_status(
    design_id: Annotated[str, typer.Argument(
        help="The scry id of the design that holds the plan block.")],
    as_json: Annotated[bool, typer.Option(
        "--json", help="Print the same data as JSON.")] = False,
) -> None:
    """Print the plan's state and counts, the diagram with each unit's
    state in brackets, one row per unit (a held unit shows what it waits
    on, a failed unit its reason and who waits on it, an open dispute both
    passages) and the alarm if one is open. Exit 2 when the plan fails
    `check`."""
    from .plan import cmd_plan_status
    raise typer.Exit(cmd_plan_status(design_id, as_json))


@plan_app.command("list")
def plan_list(
    as_json: Annotated[bool, typer.Option(
        "--json", help="Print the same data as JSON.")] = False,
) -> None:
    """List every plan, accepted or draft, with its state and the count
    of its units in each state."""
    from .plan import cmd_plan_list
    raise typer.Exit(cmd_plan_list(as_json))


# agent/cli/secret.py: never prints a secret's value.
@secret_app.command("ls")
def secret_ls() -> None:
    """Names, sizes and times of the secrets. Never a value."""
    from .secret import cmd_ls
    raise typer.Exit(cmd_ls())


@secret_app.command("check")
def secret_check(
    name: Annotated[str, typer.Argument(help="The secret's file name.")],
) -> None:
    """Say whether a secret exists and is not empty: exit 0 ok, 1 missing
    or empty. Prints its size and time, never its value."""
    from .secret import cmd_check
    raise typer.Exit(cmd_check(name))


@secret_app.command("put")
def secret_put(
    name: Annotated[str, typer.Argument(help="The secret's file name.")],
    replace: Annotated[
        bool, typer.Option("--replace", help="Overwrite an existing secret."),
    ] = False,
) -> None:
    """Save stdin as a secret (mode 600), e.g.
    `openssl rand -hex 32 | reflect secret put my.token`."""
    from .secret import cmd_put
    raise typer.Exit(cmd_put(name, replace))


@secret_app.command(
    "exec",
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
)
def secret_exec(
    args: Annotated[
        Optional[list[str]],
        typer.Argument(help="VAR=name [VAR=name ...] -- cmd \\[args]"),
    ] = None,
) -> None:
    """Run a command with secrets in its environment and every secret value
    in its output replaced by \\[secret:<name>]. The command runs with no
    shell, so put a $VAR inside `sh -c '...'` in single quotes, where your
    own shell does not expand it: `reflect secret exec
    TOKEN=cloudflare.api_token -- sh -c 'curl -sS -H "Authorization:
    Bearer $TOKEN" URL'`. Exit code: the command's."""
    from .secret import cmd_exec
    raise typer.Exit(cmd_exec(args or []))


# ── question ──────────────────────────────────────────────────────────────────
# The command line of the question registry (agent/lib/questions.py).
_Q_JSON = Annotated[
    Optional[bool],
    typer.Option("--json/--text", help="Force JSON or text output "
                 "(default: JSON on a pipe, text on a terminal)."),
]


@question_app.command("mint")
def question_mint(
    text: Annotated[Optional[str], typer.Argument(
        help="The question, one sentence ending in ?. Omit with --from.")] = None,
    option: Annotated[Optional[list[str]], typer.Option(
        "--option", "-o", help="An option label; repeat for each option. "
        "Letters are allocated, not chosen.")] = None,
    rec: Annotated[Optional[str], typer.Option(
        "--rec", help="The recommended option: its 0-based index or its "
        "label.")] = None,
    context: Annotated[Optional[str], typer.Option(
        "--context", help="What the answer depends on (cut at 2,000 "
        "characters).")] = None,
    topic: Annotated[Optional[str], typer.Option(
        "--topic", help="A slug; an open question with the same topic is "
        "the same question.")] = None,
    pin: Annotated[bool, typer.Option(
        "--pin", help="Exempt from expiry.")] = False,
    cares: Annotated[Optional[list[str]], typer.Option(
        "--cares", help="A track the answer matters to; repeat for each. "
        "On the answer a reflect fork writes each of them a directive from "
        "the answer as given, and the answer is not delivered until each "
        "has one.")] = None,
    ask_id: Annotated[Optional[str], typer.Option(
        "--ask-id", help="The /voice ask this question is posed for: the ask "
        "then reads Needs you and shows the card. Pass it when your "
        "directive has an ask_id and no followup waits on the answer.")] = None,
    supersedes: Annotated[Optional[list[int]], typer.Option(
        "--supersedes", help="An open question this one replaces; repeat "
        "for each. It is withdrawn as superseded in the same write. With "
        "--from, put \"supersedes\" in the question object.")] = None,
    no_link_needed: Annotated[Optional[str], typer.Option(
        "--no-link-needed", help="Why a question that says page, preview, "
        "mock, draft, file and the like has no link: nothing to link. "
        "Recorded on the question. With --from, put \"no_link_needed\" in "
        "the question object.")] = None,
    no_context_needed: Annotated[Optional[str], typer.Option(
        "--no-context-needed", help="Why this question needs no context to "
        "be answered. Recorded on the question. With --from, put "
        "\"no_context_needed\" in the question object.")] = None,
    kind: Annotated[Optional[str], typer.Option(
        "--kind", help="decide (default: the person says something) or do "
        "(the person does something). A do request with no --option gets "
        "Done, Drop and Defer, or Verified and Didn't work on a test.")] = None,
    need_type: Annotated[Optional[str], typer.Option(
        "--need-type", help="pick, go-ahead, info, test, key, drop or "
        "reminder.")] = None,
    body: Annotated[Optional[str], typer.Option(
        "--body", help="The whole text for the card, any length. Without "
        "--context, its first 2,000 characters are the context.")] = None,
    done_by_evidence: Annotated[bool, typer.Option(
        "--done-by-evidence", help="A do request that a track or command "
        "that saw the act done may close with `reflect question done`.")] = False,
    act: Annotated[Optional[str], typer.Option(
        "--act", help="The key of a shared act; the open request for it is "
        "returned instead of a new one.")] = None,
    due: Annotated[Optional[str], typer.Option(
        "--due", help="A date (YYYY-MM-DD), on a reminder.")] = None,
    followup: Annotated[Optional[str], typer.Option(
        "--followup", help="The followup file that waits on the answer: it "
        "is blocked on the number and the originator gets one message. This "
        "is how a track says it waits on the originator.")] = None,
    work: Annotated[Optional[str], typer.Option(
        "--work", help="With --followup. finished: only their OK, test or "
        "act is left; stopped: the work cannot go on until they answer.")] = None,
    criteria: Annotated[Optional[str], typer.Option(
        "--criteria", help="With --followup: one line, what you will check "
        "when released.")] = None,
    link: Annotated[Optional[list[str]], typer.Option(
        "--link", help="With --followup: a link the originator opens; repeat "
        "for each.")] = None,
    track: Annotated[Optional[str], typer.Option(
        "--track", help="With --followup: the track that files it (default "
        "$REFLECT_TRACK).")] = None,
    instance: Annotated[Optional[int], typer.Option(
        "--instance", help="With --followup: the instance that holds the "
        "file.")] = None,
    request_id: Annotated[Optional[str], typer.Option(
        "--request-id", help="Retrying with the same id returns the first "
        "result and allocates nothing new.")] = None,
    from_file: Annotated[Optional[str], typer.Option(
        "--from", help="A JSON file ('-' for stdin): one question object or "
        "a list of {q, context, options, rec, topic, refs, pin, cares, "
        "supersedes}; the whole batch gets consecutive numbers in one lock "
        "hold.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Allocate a number and option letters for one question, or a batch.

    A question with the topic or text of an open one returns that one
    (existing: true) and writes nothing. --context must be readable on
    its own (at least 8 words besides links). A question that names a
    mock, page, preview, document, design, report, file, image, video,
    scry id or URL needs a link in --context. Exit 0 when minted, 1 when
    refused.
    """
    import json as _json
    import sys as _sys
    from .question import cmd_question_mint
    if from_file and (supersedes or no_link_needed or no_context_needed):
        key = ("supersedes" if supersedes else
               "no_link_needed" if no_link_needed else "no_context_needed")
        typer.echo(f"reflect question mint: with --from, put \"{key}\" "
                   "in the question object", err=True)
        raise typer.Exit(2)
    if not followup and (work or criteria or link or track or instance is not None):
        typer.echo("reflect question mint: --work, --criteria, --link, --track "
                   "and --instance go with --followup", err=True)
        raise typer.Exit(2)
    data = None
    if from_file:
        raw = _sys.stdin.read() if from_file == "-" else Path(from_file).read_text()
        data = _json.loads(raw)
    if followup:
        from .question import cmd_question_mint_for_followup
        args = {"followup": followup, "work": work, "criteria": criteria,
                "link": link, "track": track, "instance": instance}
        if data is not None:
            args["questions"] = data if isinstance(data, list) else [data]
        else:
            args.update(question=text, options=option or [], rec=rec, context=context,
                        kind=kind, need_type=need_type, body=body, act=act, due=due,
                        no_link_needed=no_link_needed,
                        no_context_needed=no_context_needed)
        raise typer.Exit(cmd_question_mint_for_followup(args, as_json=as_json))
    if from_file:
        items = data if isinstance(data, list) else [data]
    elif text:
        items = [{"q": text, "options": option or [], "rec": rec,
                  "context": context, "topic": topic, "pin": pin,
                  "cares": cares or [], "supersedes": supersedes or [],
                  "no_link_needed": no_link_needed,
                  "no_context_needed": no_context_needed,
                  "kind": kind, "need_type": need_type, "body": body,
                  "done_by_evidence": done_by_evidence, "act": act,
                  "due": due}]
    else:
        typer.echo("reflect question mint: give the question text or --from",
                   err=True)
        raise typer.Exit(2)
    raise typer.Exit(cmd_question_mint(items=items, request_id=request_id,
                                       as_json=as_json, ask_id=ask_id))


@question_app.command("show")
def question_show(
    ref: Annotated[Optional[str], typer.Argument(
        help="A number (599, 'six eleven', 'question 599') or an option "
        "letter ('ak', 'alpha kilo'). Omit to list the open questions.")] = None,
    open_list: Annotated[bool, typer.Option(
        "--open", help="List the open questions.")] = False,
    find: Annotated[Optional[str], typer.Option(
        "--find", help="Questions whose text contains this.")] = None,
    fmt: Annotated[str, typer.Option(
        "--format", help="json, block (the Entry 0024 shape, to re-post) "
        "or spoken.")] = "json",
    reopen: Annotated[bool, typer.Option(
        "--reopen", help="Bring a withdrawn or pruned question back.")] = False,
    limit: Annotated[Optional[int], typer.Option("--limit")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Look a question up by number or by option letter, instantly.

    A letter shows the open question holding it, or else the last one that
    did. Exit 0 found, 1 not found.
    """
    from .question import cmd_question_show
    raise typer.Exit(cmd_question_show(
        ref=ref, open_list=open_list, find=find, fmt=fmt, reopen=reopen,
        limit=limit, as_json=as_json))


# `answer` has its own --text (the free-text answer), so its output switch
# is --json/--plain; --json/--text would make click read "--text" as a flag.
_Q_JSON_ANSWER = Annotated[
    Optional[bool],
    typer.Option("--json/--plain", help="Force JSON or plain output "
                 "(default: JSON on a pipe, text on a terminal)."),
]


@question_app.command("answer")
def question_answer(
    tokens: Annotated[Optional[str], typer.Argument(
        help="Answer tokens as the originator typed them: 'ak;d;qw' "
        "(delimited, always valid) or 'adk' (a run of single letters).")] = None,
    n: Annotated[Optional[str], typer.Option(
        "--n", help="Answer this question number (or item:<n>) instead of "
        "using tokens.")] = None,
    key: Annotated[Optional[list[str]], typer.Option(
        "--key", "-k", help="With --n: the option letter chosen.")] = None,
    text: Annotated[Optional[str], typer.Option(
        "--text", help="With --n: a free-text answer.")] = None,
    via: Annotated[Optional[str], typer.Option(
        "--via", help="voice, chat, email, dashboard, cli.")] = None,
    note: Annotated[Optional[str], typer.Option("--note")] = None,
    change: Annotated[bool, typer.Option(
        "--change", help="Record a second answer to an answered question.")] = False,
    reopen: Annotated[bool, typer.Option(
        "--reopen", help="Answer a withdrawn or pruned question, "
        "reopening it first.")] = False,
    followups: Annotated[str, typer.Option(
        "--followups", help="What to do with followups blocked on the "
        "question: release (default), close, or none.")] = "release",
    redeliver: Annotated[Optional[int], typer.Option(
        "--redeliver", help="Question number: repeat the delivery steps "
        "that failed. Steps that succeeded are not repeated.")] = None,
    outcome: Annotated[Optional[str], typer.Option(
        "--outcome", help="With --n, on a request to do something: verified "
        "or failed (a test), or done (a done-by-evidence request).")] = None,
    evidence: Annotated[Optional[str], typer.Option(
        "--evidence", help="What was seen.")] = None,
    as_json: _Q_JSON_ANSWER = None,
) -> None:
    """Record an answer, then deliver it.

    The answer is recorded first. Then every followup blocked on the
    question is released (or closed with --followups close), and a track
    that posed the question gets a decision message. A step that fails is
    shown and can be repeated with --redeliver N.

    A token no open question holds is returned as unresolved and nothing
    is recorded for it; the command never guesses. Exit 0 when every
    token was recorded and delivered, 1 otherwise.
    """
    from .question import cmd_question_answer
    if redeliver is not None:
        if tokens is not None or n is not None:
            typer.echo("reflect question answer: --redeliver takes only "
                       "the question number", err=True)
            raise typer.Exit(2)
    elif (tokens is None) == (n is None):
        typer.echo("reflect question answer: give tokens, or --n with "
                   "--key/--text/--outcome", err=True)
        raise typer.Exit(2)
    raise typer.Exit(cmd_question_answer(
        tokens=tokens, n=n, keys=key or [], text=text, via=via, note=note,
        change=change, reopen=reopen, followups=followups,
        redeliver=redeliver, outcome=outcome, evidence=evidence,
        as_json=as_json))


@question_app.command("lint")
def question_lint_cmd(
    file: Annotated[str, typer.Argument(
        help="A Markdown file, or '-' for stdin.")],
    root: Annotated[Optional[str], typer.Option(
        "--root", help="Read the registry of this checkout.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Check the question blocks in a file against the registry.

    A block is a line ending in ? with lettered options after it. Prints
    each block with no number, an unknown or closed number, or keys that
    differ from the registry's, and exits 1 when there is one.
    """
    from .question import cmd_question_lint
    raise typer.Exit(cmd_question_lint(file=file, root=root, as_json=as_json))


@question_app.command("withdraw")
def question_withdraw(
    n: Annotated[str, typer.Argument(help="The question number or item:<n>.")],
    reason: Annotated[str, typer.Option(
        "--reason", help="withdrawn, pruned, superseded, moot, or dropped "
        "(the person will not have it done: waiting followups are "
        "released).")] = "withdrawn",
    why: Annotated[Optional[str], typer.Option("--why")] = None,
    superseded_by: Annotated[Optional[int], typer.Option(
        "--superseded-by", help="The question that replaces it.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Close an open question with no answer and free its letters."""
    from .question import cmd_question_withdraw
    raise typer.Exit(cmd_question_withdraw(
        n=n, reason=reason, why=why, superseded_by=superseded_by,
        as_json=as_json))


@question_app.command("list")
def question_list(
    state: Annotated[str, typer.Option(
        "--state", help="open, answered, withdrawn or all.")] = "open",
    limit: Annotated[Optional[int], typer.Option("--limit")] = None,
    poser: Annotated[Optional[str], typer.Option(
        "--poser", help="A track name, ask id or session id.")] = None,
    undelivered: Annotated[bool, typer.Option(
        "--undelivered", help="Only answered questions whose answer has "
        "no directive and no note recorded (tracked answers only).")] = False,
    kind: Annotated[Optional[str], typer.Option(
        "--kind", help="decide or do.")] = None,
    need_type: Annotated[Optional[str], typer.Option("--need-type")] = None,
    waiting: Annotated[Optional[bool], typer.Option(
        "--waiting/--not-waiting", help="With, or without, a followup that "
        "waits.")] = None,
    deferred: Annotated[Optional[bool], typer.Option(
        "--deferred/--not-deferred", help="Deferred until later, or not.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """List questions, newest first."""
    from .question import cmd_question_list
    raise typer.Exit(cmd_question_list(state=state, limit=limit,
                                       poser=poser, undelivered=undelivered,
                                       kind=kind, need_type=need_type,
                                       waiting=waiting, deferred=deferred,
                                       as_json=as_json))


@question_app.command("done")
def question_done(
    n: Annotated[str, typer.Argument(help="The question number or item:<n>.")],
    evidence: Annotated[Optional[str], typer.Option(
        "--evidence", help="What was seen. Required unless --via says the "
        "person said it.")] = None,
    via: Annotated[Optional[str], typer.Option(
        "--via", help="voice, chat, email or dashboard: the person said "
        "it.")] = None,
    as_json: _Q_JSON_ANSWER = None,
) -> None:
    """Close a request to do something that was seen done.

    Only a request minted with --done-by-evidence; a decision and a test
    are closed by the person's answer.
    """
    from .question import cmd_question_answer
    raise typer.Exit(cmd_question_answer(
        tokens=None, n=n, keys=[], text=None, via=via, note=None,
        change=False, reopen=False, outcome="done", evidence=evidence,
        as_json=as_json))


@question_app.command("defer")
def question_defer(
    n: Annotated[str, typer.Argument(help="The question number or item:<n>.")],
    until: Annotated[str, typer.Argument(
        help="A date and time with a timezone, within 366 days.")],
    as_json: _Q_JSON = None,
) -> None:
    """Hide an open request until later. It stays open."""
    from .question import cmd_question_defer
    raise typer.Exit(cmd_question_defer(n=n, until=until, as_json=as_json))


@question_app.command("undefer")
def question_undefer(
    n: Annotated[str, typer.Argument(help="The question number or item:<n>.")],
    as_json: _Q_JSON = None,
) -> None:
    """Show a deferred request again now."""
    from .question import cmd_question_defer
    raise typer.Exit(cmd_question_defer(n=n, until=None, as_json=as_json))


@question_app.command("watch")
def question_watch(
    n: Annotated[int, typer.Argument(help="The open question's number.")],
    track: Annotated[Optional[str], typer.Option(
        "--track", help="The track to tell. Default: the track of the "
        "wake that runs this.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Ask to be told the answer to question N.

    When the originator answers, code sends the track a decision message
    with the question, the answer and its label, as it does to a track
    that posed the question. No model is involved.
    """
    from .question import cmd_question_watch
    raise typer.Exit(cmd_question_watch(n=n, track=track, as_json=as_json))


@question_app.command("delivered")
def question_delivered(
    n: Annotated[int, typer.Argument(help="The answered question's number.")],
    no_action: Annotated[Optional[str], typer.Option(
        "--no-action", help="Nobody has to act on this answer: say why in "
        "a sentence.")] = None,
    clarification: Annotated[Optional[str], typer.Option(
        "--clarification", help="The answer was not an answer (a question "
        "back, or unclear): say what you put to the originator, with the "
        "new question's number.")] = None,
    as_json: _Q_JSON = None,
) -> None:
    """Record that an answer needs no directive, or show its delivery.

    An answer counts as delivered when a directive is recorded against it
    (`reflect track send ... --question N`) or one of these notes is.
    With neither flag, prints the delivery state of question N.
    """
    from .question import cmd_question_delivered
    raise typer.Exit(cmd_question_delivered(
        n=n, no_action=no_action, clarification=clarification,
        as_json=as_json))


@question_app.command("import")
def question_import(
    dry_run: Annotated[bool, typer.Option(
        "--dry-run", help="Run the whole import on a copy of the registry "
        "and write nothing.")] = False,
    ledger: Annotated[Optional[str], typer.Option(
        "--ledger", help="The ask ledger to read (default: "
        "agent/runtime/state/ask-ledger.jsonl).")] = None,
    max_age_hours: Annotated[Optional[float], typer.Option(
        "--max-age-hours", help="Import only questions posed within this "
        "many hours: the voice Pinned list's window. 0 means no limit.")] = 24.0,
    as_json: _Q_JSON = None,
) -> None:
    """Import the open legacy questions once (registry unit B4).

    Reads the voice ask Pinned list (PENDING blocks in the ask ledger) and
    blocked followups' waiting_on_questions. One question posted many times
    becomes one; a number that held two questions becomes two numbered
    questions; letters that collided are re-keyed; the counter is seeded
    above the highest number seen. Safe to run again: nothing already in
    the registry is imported twice.
    """
    from .question import cmd_question_import
    raise typer.Exit(cmd_question_import(
        dry_run=dry_run, ledger=ledger,
        max_age_hours=(max_age_hours or None), as_json=as_json))


# ── spend ─────────────────────────────────────────────────────────────────────
# The command line of the spend guard (agent/lib/spend_guard.py).
@spend_app.command("check")
def spend_check(
    provider: Annotated[
        str,
        typer.Option("--provider", "-p", help=(
            "A provider from agent/runtime/spend-caps.yaml "
            "(elevenlabs, replicate, openrouter)."
        )),
    ],
    estimate: Annotated[
        float,
        typer.Option("--estimate", "-e", help=(
            "The most this call or batch can cost, in the provider's "
            "unit (ElevenLabs: credits; Replicate, OpenRouter: US dollars)."
        )),
    ],
    what: Annotated[
        str,
        typer.Option("--what", "-w", help="A few words for the log."),
    ],
    directive: Annotated[
        Optional[str],
        typer.Option("--directive", help=(
            "A consumed message or followup file whose 'Spend cap: "
            "<provider> <amount>' line sets the cap. Default: the "
            "message this wake was started for."
        )),
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print JSON."),
    ] = False,
) -> None:
    """Allow or refuse one paid call before it is made. Allowed: exit 0
    and the call id on stdout. Refused: exit 3 and the reason on stderr.
    Both are logged. Reading the balance costs nothing."""
    from .spend import cmd_spend_check
    raise typer.Exit(cmd_spend_check(
        provider=provider, estimate=estimate, what=what,
        directive=directive, as_json=as_json))


@spend_app.command("settle")
def spend_settle(
    call_id: Annotated[
        str, typer.Argument(help="The call id `reflect spend check` printed."),
    ],
    actual: Annotated[
        float,
        typer.Option("--actual", "-a", help=(
            "What the call really cost, in the provider's unit."
        )),
    ],
    note: Annotated[
        Optional[str],
        typer.Option("--note", help="How the figure was measured."),
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print JSON."),
    ] = False,
) -> None:
    """Log what an allowed call really cost. The guard then counts the
    call at this figure instead of its estimate."""
    from .spend import cmd_spend_settle
    raise typer.Exit(cmd_spend_settle(
        call_id=call_id, actual=actual, note=note, as_json=as_json))


@spend_app.command("status")
def spend_status(
    provider: Annotated[
        Optional[str],
        typer.Option("--provider", "-p", help="Show one provider only."),
    ] = None,
    directive: Annotated[
        Optional[str],
        typer.Option("--directive", help=(
            "Show the cap a consumed message or followup file names."
        )),
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print JSON."),
    ] = False,
) -> None:
    """Print each provider's cap, what this wake has spent and what is
    left with the provider. Reads balances; writes nothing."""
    from .spend import cmd_spend_status
    raise typer.Exit(cmd_spend_status(
        provider=provider, directive=directive, as_json=as_json))


# ── plugins ───────────────────────────────────────────────────────────────────
# The command line of the plugin loader (agent/lib/agent_plugins.py).
@plugins_app.command("bump")
def plugins_bump(
    name: Annotated[str, typer.Argument(help="Plugin file name, without .yaml.")],
    ref: Annotated[
        Optional[str],
        typer.Argument(help="Commit SHA, branch or tag. Default: the remote's default branch."),
    ] = None,
) -> None:
    """Point agent/plugins/<name>.yaml at a new commit and print the log
    and the skill folders added or removed. Rewrites ref: (and version:);
    does not commit."""
    from .plugins import cmd_plugins_bump
    raise typer.Exit(cmd_plugins_bump(name=name, ref=ref))


@plugins_app.command("sync")
def plugins_sync() -> None:
    """Make every plugin tree the current files need. Exit 1 when a
    plugin has a problem."""
    from .plugins import cmd_plugins_sync
    raise typer.Exit(cmd_plugins_sync())


@plugins_app.command("why")
def plugins_why(
    track: Annotated[str, typer.Argument(help="Track name.")],
    no_fetch: Annotated[
        bool, typer.Option("--no-fetch", help="Do not make missing trees; report them."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print the Selection as JSON.")] = False,
) -> None:
    """Show what a track gets from agent/plugins/: each plugin, its
    skills, the pattern that matched, or the problem. Exit 1 when a
    plugin is skipped."""
    from .plugins import cmd_plugins_why
    raise typer.Exit(cmd_plugins_why(track=track, fetch=not no_fetch, as_json=as_json))


# ── followup ──────────────────────────────────────────────────────────────────
# Implements M1 of the blocked-followup escape hatch
# (design.blocked-followup-state~2efaa40e). The reader side requires no
# new code: wake.py's followup/ glob is non-recursive, so files under
# blocked-on-trigger/ are already excluded from pending_followup.
@followup_app.command("block")
def followup_block(
    name: Annotated[
        str,
        typer.Argument(help="Filename of the followup to mark blocked"),
    ],
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK)"),
    ] = None,
    waiting_on: Annotated[
        Optional[list[str]],
        typer.Option(
            "--waiting-on",
            help=(
                "Who this followup is blocked on. Give it once per entry "
                "(--waiting-on crimes-drafter --waiting-on crimes-worker). "
                "Written to frontmatter as a one-line list, replacing the "
                "stored value: ``waiting_on: \\[originator]``. Common values: "
                "originator, external, a track name."
            ),
        ),
    ] = None,
    question: Annotated[
        Optional[list[int]],
        typer.Option(
            "--question",
            help=(
                "Originator question number this waits on; repeat for "
                "several. Written as ``waiting_on_questions: \\[319]`` so "
                "`reflect followup answered 319` can close or release it."
            ),
        ),
    ] = None,
    needs: Annotated[
        Optional[list[str]],
        typer.Option(
            "--needs",
            help=(
                "Exactly what the originator must do or decide to unblock "
                "it: the question number, the question and its options, or "
                "the action. Required with --waiting-on originator. Each "
                "becomes a '- \\[ ] originator: ...' item of the "
                "'## Human acceptance' head at the top of the body."
            ),
        ),
    ] = None,
    instance: Annotated[
        Optional[int],
        typer.Option(
            "--instance",
            help=(
                "Instance number n>=1 (.instances/<n>/followup/). Default: "
                "$REFLECT_INSTANCE for your own track, else the holder "
                "(track level or an instance) that has the file."
            ),
        ),
    ] = None,
    work: Annotated[
        Optional[str],
        typer.Option(
            "--work",
            help=(
                "With --question. finished: only the answer is left; stopped: "
                "the work cannot go on until it comes."
            ),
        ),
    ] = None,
    criteria: Annotated[
        Optional[str],
        typer.Option(
            "--criteria",
            help="With --question: one line, what you will check when released.",
        ),
    ] = None,
) -> None:
    """Move a followup file from followup/ root into blocked-on-trigger/.

    Blocking on the originator needs --needs (exit 2 without it, unless the
    file already has an unchecked '## Human acceptance' item). Pass
    --question N when the wait is for an answer to a numbered question.

    Stamps blocked_at (UTC) and blocked_by (wake id, or "control session")
    in the frontmatter and emits a followup.blocked event to
    agent/runtime/events/<date>.jsonl.

    Idempotent: re-blocking an already-blocked followup is a no-op success.
    If --waiting-on is given (once or more), the entries replace the
    followup's ``waiting_on`` list so ``reflect followup list --all
    --waiting-on VALUE`` can surface it accurately; without it the field
    is left as it is. Instance followups are found by name.
    Exit codes: 0 success, 2 argument error, 3 track not found, 4 followup
    not found, 5 ambiguous (exists in both locations), 6 io error.
    """
    from .followup import cmd_followup_block
    cmd_followup_block(_args(name=name, track=track, waiting_on=waiting_on,
                             question=question, needs=needs,
                             instance=instance, work=work, criteria=criteria))


@followup_app.command("answered")
def followup_answered(
    question: Annotated[
        int,
        typer.Argument(help="The originator question number that was answered"),
    ],
    close: Annotated[
        bool,
        typer.Option("--close", help="Close the matching commitments: the answer replaces the work."),
    ] = False,
    release: Annotated[
        bool,
        typer.Option("--release", help="Release the matching commitments: the parked work continues."),
    ] = False,
    note: Annotated[
        str,
        typer.Option("--note", help="Required. The answer, and the directive that carries it."),
    ] = "",
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="List what would be touched; change nothing."),
    ] = False,
) -> None:
    """Close or release every blocked commitment waiting on question N.

    Run it in the same step as sending the originator's answer to question
    N. It searches every track and instance (paused tracks too) for
    blocked commitments whose waiting_on_questions holds N. Each one has
    N moved to answered_questions and its human items ticked; one that
    still waits on other questions stays blocked with a note. The rest are
    released (--release) or closed (--close) with a section that names
    the answer. Prints each commitment touched and emits a
    followup.answered event for each. Commitments with no question field
    are never touched.
    Exit codes: 0 success (also when nothing matched), 2 argument error,
    9 one or more commitments failed.
    """
    from .followup import cmd_followup_answered
    cmd_followup_answered(_args(question=question, close=close, release=release,
                                note=note, dry_run=dry_run))


@followup_app.command("unblock")
def followup_unblock(
    name: Annotated[
        str,
        typer.Argument(help="Filename of the followup to restore to active"),
    ],
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK)"),
    ] = None,
    reason: Annotated[
        Optional[str],
        typer.Option(
            "--reason",
            help=(
                "Why it is released (what became true). Written as the "
                "'condition:' line of the ## Released section."
            ),
        ),
    ] = None,
    evidence: Annotated[
        Optional[str],
        typer.Option(
            "--evidence",
            help="What was checked. Written as the 'evidence:' line.",
        ),
    ] = None,
    instance: Annotated[
        Optional[int],
        typer.Option(
            "--instance",
            help=(
                "Instance number n>=1 (.instances/<n>/followup/). Default: "
                "$REFLECT_INSTANCE for your own track, else the holder "
                "(track level or an instance) that has the file."
            ),
        ),
    ] = None,
) -> None:
    """Release a followup: blocked-on-trigger/ back into followup/ root.

    Appends a release record to the file, which travels with it into
    .completed/:

        ## Released <UTC time>
        by: wake <wake id> | control session
        condition: <--reason>
        evidence: <--evidence>

    and emits a followup.released event. Idempotent: unblocking an
    already-active followup is a no-op success (no section, no event).
    Instance followups are found by name.
    Exit codes match `followup block`.
    """
    from .followup import cmd_followup_unblock
    cmd_followup_unblock(_args(name=name, track=track, reason=reason,
                               evidence=evidence, instance=instance))


@followup_app.command("list")
def followup_list(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK). Ignored when --all is set."),
    ] = None,
    all_tracks: Annotated[
        bool,
        typer.Option("--all", help="List followups across every track and instance."),
    ] = False,
    waiting_on: Annotated[
        Optional[str],
        typer.Option(
            "--waiting-on",
            help=(
                "--all only: keep followups whose waiting_on list holds this "
                "entry (originator, external, none, or a track name)."
            ),
        ),
    ] = None,
    state: Annotated[
        Optional[str],
        typer.Option(
            "--state",
            help="--all only: filter by state (open|blocked).",
        ),
    ] = None,
    include_paused: Annotated[
        bool,
        typer.Option(
            "--include-paused",
            help="--all only: include tracks with manual.flag (paused). Default: excluded.",
        ),
    ] = False,
    question: Annotated[
        Optional[int],
        typer.Option(
            "--question",
            help="--all only: keep followups whose waiting_on_questions holds this number.",
        ),
    ] = None,
) -> None:
    """List active and blocked followups for a track (or --all tracks).

    Without --all: default track resolution is --track flag, then
    $REFLECT_TRACK env.  Returns {ok, track, active: [...], blocked: [...]}.

    With --all: lists across every track and .instances/<n>/ subdir.
    Optional filters: --waiting-on, --state, --include-paused.
    Returns {ok, rows, total, paused_excluded, filters}.
    """
    from .followup import cmd_followup_list
    cmd_followup_list(
        _args(
            track=track,
            all=all_tracks,
            waiting_on=waiting_on,
            state=state,
            include_paused=include_paused,
            question=question,
        )
    )


@followup_app.command("close")
def followup_close(
    name: Annotated[
        str,
        typer.Argument(help="Followup filename (e.g. 2026-12-07T15-39-07Z-some-task.md)"),
    ],
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Target track (default: $REFLECT_TRACK)"),
    ] = None,
    waive: Annotated[
        bool,
        typer.Option(
            "--waive",
            help=(
                "Waive unchecked ## Acceptance items. Only use when the sender "
                "has explicitly waived a pending item in writing."
            ),
        ),
    ] = False,
    instance: Annotated[
        Optional[int],
        typer.Option(
            "--instance",
            help=(
                "Instance number n>=1 (.instances/<n>/followup/). Default: "
                "$REFLECT_INSTANCE for your own track, else the holder "
                "(track level or an instance) that has the file."
            ),
        ),
    ] = None,
    landed: Annotated[
        bool,
        typer.Option(
            "--landed",
            help=(
                "Plan unit only: the unit is on main. Appends `landed` to "
                "the plan's ledger and releases the units that waited on it."
            ),
        ),
    ] = False,
    failed: Annotated[
        Optional[str],
        typer.Option(
            "--failed",
            help=(
                "Plan unit only: the unit cannot be delivered; give the "
                "reason. Appends `failed` and leaves the units that wait "
                "on it held; the plan sweep tells the originator."
            ),
        ),
    ] = None,
    commit: Annotated[
        Optional[str],
        typer.Option("--commit", help="With --landed: the commit on main."),
    ] = None,
) -> None:
    """Mark a followup complete — moves it to followup/.completed/.

    Checks the followup file for unchecked items in a ``## Acceptance``
    section (lines ``- [ ]``). Refuses if any are unchecked, unless
    --waive is passed. Instance followups are found by name.

    A followup whose frontmatter has `plan:` and `unit:` is a plan unit's
    and closes only with --landed or --failed "<reason>".

    Exit codes match `followup block`.
    """
    from .followup import cmd_followup_close
    cmd_followup_close(_args(name=name, track=track, waive=waive,
                             instance=instance, landed=landed, failed=failed,
                             commit=commit))


# ── bench ─────────────────────────────────────────────────────────────────────


@bench_app.command("lean-ask")
def bench_lean_ask(
    coverage_only: Annotated[bool, typer.Option(
        "--coverage-only",
        help="Part one: no model, no cost. The only part there is.")] = False,
    out: Annotated[Optional[str], typer.Option(
        "--out", help="Results folder (default: "
                      "agent/runtime/benchmarks/lean-ask).")] = None,
) -> None:
    """Measure what a lean ask start would lose against the whole ask page.

    For every past ask that finished and started from the page, rebuilds
    the page and the lean start as of its moment and says where each
    specific of the recorded answer could have come from. Writes
    asks.jsonl, coverage.json and summary.md into a new folder
    <results folder>/<run-id>/. It calls no model and changes nothing.
    The replay half of the benchmark was run for question 158.
    """
    import sys as _sys

    from ..dashboard import context_benchmark as cb
    from ..dashboard import lean_benchmark as lb

    if not coverage_only:
        print("reflect bench lean-ask: give --coverage-only (part two, the "
              "replay, is not a command)", file=_sys.stderr)
        raise typer.Exit(2)

    def _progress(i: int, n: int) -> None:
        if i % 50 == 0 or i == n:
            print(f"  {i} of {n} asks", flush=True)

    try:
        res = lb.run(out_root=Path(out) if out else None, progress=_progress)
    except cb.BenchmarkError as exc:
        print(f"reflect bench lean-ask: {exc}", file=_sys.stderr)
        raise typer.Exit(2)
    cov = res["coverage"]
    print(f"run {res['run_id']}: {cov['asks']} asks, {cov['specifics']} specifics, "
          f"{cov['asks_with_a_page_only_specific']} asks with a page-only one, "
          "no model call")
    print(f"wrote {res['run_dir']}/summary.md")


@bench_app.command("context-size")
def bench_context_size(
    coverage_only: Annotated[bool, typer.Option(
        "--coverage-only",
        help="Run part one only: probes and coverage, no model, no cost.")] = False,
    treatments: Annotated[Optional[str], typer.Option(
        "--treatments", help="Treatments to run, e.g. C,T1 (default: all four).")] = None,
    repeats: Annotated[int, typer.Option(
        "--repeats", help="Part two: how many times each probe is asked.")] = 3,
    cuts_from: Annotated[Optional[str], typer.Option(
        "--cuts-from",
        help="Run id whose cut offsets to reuse, to repeat that run.")] = None,
    seed: Annotated[Optional[int], typer.Option(
        "--seed", help="Seed of the probe draw (default: the fixed seed).")] = None,
    out: Annotated[Optional[str], typer.Option(
        "--out", help="Results folder (default: "
                      "agent/runtime/benchmarks/context-size).")] = None,
    input_price: Annotated[Optional[float], typer.Option(
        "--input-price", help="Part two: the model's input price, in US dollars "
                              "per million tokens.")] = None,
    output_price: Annotated[Optional[float], typer.Option(
        "--output-price", help="Part two: the model's output price, in US "
                               "dollars per million tokens.")] = None,
    price_source: Annotated[Optional[str], typer.Option(
        "--price-source", help="Part two: where the prices were read.")] = None,
    cache_read_price: Annotated[Optional[float], typer.Option(
        "--cache-read-price", help="Part two: the price of cached input "
                                   "read, in US dollars per million tokens "
                                   "(default: 0.1 of the input price).")] = None,
    cache_write_price: Annotated[Optional[float], typer.Option(
        "--cache-write-price", help="Part two: the price of input written "
                                    "to the cache, in US dollars per million "
                                    "tokens (default: 1.25 of the input "
                                    "price).")] = None,
    model: Annotated[Optional[str], typer.Option(
        "--model", help="Part two: a model id to pin (default: the model the "
                        "reflect chat's session runs on).")] = None,
    resume: Annotated[Optional[str], typer.Option(
        "--resume", help="Run id of a part-two run that stopped: ask the "
                         "probes it has no answer for, in its own folder.")] = None,
) -> None:
    """Benchmark the page-size treatments of reflect-chat-page-size.

    Part one (--coverage-only) draws probes about the earlier conversation
    from the ask ledger and the question registry at five cut points,
    builds the page each treatment would have built at each cut, and
    reports whether each probe's evidence is on the page. It writes
    probes.jsonl, coverage.json and summary.md into a new folder
    <results folder>/<run-id>/ and never changes an earlier run. It calls
    no model.

    Without --coverage-only, part two follows in the same folder: a fresh
    model session per cut and treatment, tools off, is asked each probe;
    answers are scored by exact match and appended to probes.jsonl with
    tokens, seconds and cost, and summary.md gains recall. Part two costs
    money. Every call passes the spend guard first (provider
    anthropic-context-benchmark in agent/runtime/spend-caps.yaml, counted
    per run); when the next call would pass the cap the run stops before
    it, says so and exits with code 3. --resume <run-id> goes on with a
    run that stopped. Part two needs --input-price, --output-price and
    --price-source.
    """
    import json as _json
    import sys as _sys

    from ..dashboard import context_benchmark as cb

    def _progress(where: dict, reply) -> None:
        print(f"  cut {where['cut']} {where['treatment']:<3} {where['probe_id']} "
              f"r{where['repeat']}: {reply.tokens_read:,} tokens read, "
              f"{reply.seconds:.1f} s", flush=True)

    try:
        offsets = None
        out_root = Path(out) if out else cb.default_paths()["out"]
        if resume:
            res = cb.resume(out_root / resume, progress=_progress)
        else:
            if cuts_from:
                try:
                    offsets = _json.loads(
                        (out_root / cuts_from / "inputs" / "run.json").read_text()
                    )["cut_offsets"]
                except (OSError, ValueError, KeyError) as exc:
                    raise cb.BenchmarkError(
                        f"cut offsets of run {cuts_from} not read: {exc}")
            prices = None
            if input_price is not None and output_price is not None:
                prices = {"input": input_price, "output": output_price,
                          "source": price_source or ""}
                if cache_read_price is not None:
                    prices["cache_read"] = cache_read_price
                if cache_write_price is not None:
                    prices["cache_write"] = cache_write_price
            res = cb.run(
                coverage_only=coverage_only,
                treatments=[t.strip() for t in treatments.split(",") if t.strip()]
                if treatments else None,
                out_root=out_root, offsets=offsets, repeats=repeats,
                prices=prices, model=model, progress=_progress,
                **({"seed": seed} if seed is not None else {}))
    except cb.BenchmarkError as exc:
        print(f"reflect bench context-size: {exc}", file=_sys.stderr)
        raise typer.Exit(2)
    cov = res["coverage"]
    print(f"run {res['run_id']}: {cov['probes']} probes at {len(cov['cuts'])} "
          "cut points" + ("" if "recall" in res else ", no model call"))
    for t in cov["treatments"]:
        b = cov["by_treatment"][t["treatment"]]
        print(f"  {t['treatment']:<3} page {t['page_tokens']:>7,} tokens: "
              f"{b['covered']} of {b['total']} probes covered")
    for kind, why in cov["dropped_types"].items():
        print(f"  dropped probe type {kind}: {why}")
    rec = res.get("recall")
    if rec:
        print(f"recall: {rec['calls']:,} of {rec['expected_calls']:,} calls, "
              f"{rec['cost_usd']:.2f} US dollars at the prices given")
        for t in rec["treatments"]:
            b = rec["by_treatment"][t]
            print(f"  {t:<3} recall {b['all']['correct']} of {b['all']['total']} "
                  f"over all probes, {b['on_page']['correct']} of "
                  f"{b['on_page']['total']} over the probes on the page")
        for e in rec["errors"]:
            print(f"  failed: cut {e['cut']} {e['treatment']} {e['probe_id']}: {e['error']}")
    print(f"wrote {res['run_dir']}/summary.md")
    if rec and rec["stopped"]:
        print(f"stopped before a call: {rec['stopped']['message']}", file=_sys.stderr)
        raise typer.Exit(3)


# ── benchmark ─────────────────────────────────────────────────────────────────


@benchmark_app.command("reconcile")
def benchmark_reconcile(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Reconcile one track's deliverables"),
    ] = None,
    all_tracks: Annotated[
        bool,
        typer.Option("--all", help="Reconcile every track that owns deliverables"),
    ] = False,
    backfill: Annotated[
        bool,
        typer.Option("--backfill", help="Mark changed records backfilled: true"),
    ] = False,
) -> None:
    """Derive deliverable lifecycle state from inbox and followup files.

    Rules L1 to L9 of design.benchmark-lifecycle-loop~4ff27575. Writes
    only deliverable and task rows; never moves a message or followup.
    """
    import sys as _sys

    if bool(track) == bool(all_tracks):
        print("pass exactly one of --track T or --all", file=_sys.stderr)
        raise typer.Exit(2)
    from ..runtime.benchmark.bmk2_reconcile import reconcile_many
    from ..lib.root import resolve_project_root

    results = reconcile_many(resolve_project_root(), track=track, backfill=backfill)
    for r in results:
        states = " ".join(f"{k}={v}" for k, v in sorted(r.by_status.items()))
        print(
            f"{r.track}: deliverables={r.deliverables} changed={r.changed} "
            f"{states} verified_done={r.verified_done} "
            f"no_followup={r.no_followup} tasks_closed={r.tasks_closed} "
            f"foreign_links={r.foreign_links} undone={r.undone} "
            f"missing_links={r.missing_links} "
            f"({r.elapsed_s:.3f}s)"
        )
        for fid in r.foreign_ids:
            print(f"  foreign: {fid}")


def _benchmark_paths():
    from ..lib.root import resolve_project_root
    from ..lib.scry_path import resolve_project_db

    root = resolve_project_root()
    return root, root / "agent" / "runtime" / "tracks", resolve_project_db(root)


@benchmark_app.command("import-run")
def benchmark_import_run(
    run_dir: Annotated[str, typer.Argument(help="Run folder, e.g. agent/runtime/benchmark-runs/<run id>")],
    item: Annotated[str, typer.Option("--item", help="Benchmark item slug, e.g. hello-world")],
    item_spec: Annotated[Optional[str], typer.Option("--item-spec", help="The item's spec id")] = None,
    passed: Annotated[
        Optional[bool],
        typer.Option("--pass/--fail", help="Result; default: PASS_CHECK_OK in pass-check-output.txt"),
    ] = None,
    version: Annotated[Optional[str], typer.Option("--version", help="Reflect version; default: wakes.tsv")] = None,
    commit: Annotated[Optional[str], typer.Option("--commit", help="Reflect commit under test")] = None,
    model: Annotated[Optional[str], typer.Option("--model", help="Model; default: wakes.tsv or transcripts")] = None,
    notes: Annotated[Optional[str], typer.Option("--notes", help="A caveat to keep with the record")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Print the record; write nothing")] = False,
) -> None:
    """Record a benchmark run done outside the run controller.

    Reads cost, turns, minutes, model, version and pass or fail from the
    run folder and appends one line to
    agent/runtime/benchmark-runs/run-records.jsonl, which the Benchmarks
    page reads. Running it again for the same run and item replaces the
    earlier record (the last line wins).
    """
    import json as _json
    from pathlib import Path as _Path

    from ..runtime.benchmark import run_records

    root, _tracks, _db = _benchmark_paths()
    d = _Path(run_dir)
    if not d.is_absolute():
        d = root / d
    try:
        rec = run_records.record_from_run_dir(
            d, item=item, item_spec_id=item_spec or "", passed=passed,
            reflect_version=version or "", reflect_commit=commit or "",
            model=model or "", notes=notes or "")
    except run_records.RecordError as exc:
        import sys as _sys
        print(f"reflect benchmark import-run: {exc}", file=_sys.stderr)
        raise typer.Exit(2)
    if not dry_run:
        rec = run_records.append_record(root, rec)
    print(_json.dumps(rec, sort_keys=True))


@benchmark_app.command("runs")
def benchmark_runs() -> None:
    """List the recorded benchmark runs, newest first."""
    from ..runtime.benchmark import run_records

    root, _tracks, _db = _benchmark_paths()
    print(run_records.summarize(run_records.read_records(root)) or "no benchmark runs recorded")


@benchmark_app.command("ledger-check")
def benchmark_ledger_check(
    track: Annotated[
        Optional[str], typer.Option("--track", help="Check one track's ledger only"),
    ] = None,
) -> None:
    """Check that the ledgers reproduce the hashes they recorded.

    Each patch line holds a hash of the record after the change. Writes
    nothing. Exit code 1 when replaying a ledger gives another state, or
    a line cannot be read.
    """
    import json as _json

    from ..runtime.benchmark.record_ledger import verify_ledgers

    _root, tracks, _db = _benchmark_paths()
    res = verify_ledgers(tracks, track)
    print(_json.dumps({**res, "gaps": len(res["gaps"])}))
    for item in res["gaps"]:
        print(f"  hash differs: {item['id']} in {item['ledger']} ({item['gaps']} patch(es))")
    if res["gaps"] or res["unreadable_lines"]:
        raise typer.Exit(1)


@benchmark_app.command("render-records")
def benchmark_render_records(
    out: Annotated[
        Path,
        typer.Option("--out", help="Directory to render into."),
    ],
) -> None:
    """Render one Markdown file per deliverable from the benchmark ledgers.

    Writes only the files whose text changed. Exit code 1 when a record
    could not be rendered.
    """
    from ..runtime.benchmark.render_records import describe, render

    root, _tracks, _db = _benchmark_paths()
    result = render(root, out)
    print(describe(result))
    if result["errors"]:
        raise typer.Exit(1)


@benchmark_app.command("repair-msg-at")
def benchmark_repair_msg_at(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would change; write nothing"),
    ] = False,
) -> None:
    """Set each linked message's received time (msg_at) by the current rule.

    The time is the message's frontmatter at:, else its file name stamp,
    else the time its file was written, never later than the write time
    or the link time, in ISO form with colons. Each changed row gets one
    ledger line, then the row is written. A second run changes nothing.
    """
    import json as _json

    from ..runtime.benchmark.msg_at_repair import repair

    _root, tracks, db = _benchmark_paths()
    res = repair(tracks, db, dry_run=dry_run, by="cli")
    print(_json.dumps({"dry_run": res["dry_run"], "rows": len(res["rows"]),
                       "entries": res["entries"]}))
    verb = "would repair" if dry_run else "repaired"
    for item in res["rows"]:
        print(f"  {verb}: {item['id']} ({item['changed']} entries)")
    if not res["rows"]:
        print("nothing to do")


@benchmark_app.command("repair-unanswered")
def benchmark_repair_unanswered(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would change; write nothing"),
    ] = False,
) -> None:
    """Take the entries of unanswered wakes off deliverable rows.

    A wake is unanswered when its transcript holds no assistant message
    from a model (benchmark rule A9). Each row that holds such entries
    gets one ledger line, then the row is written with the entries gone
    and the actual_ fields computed again. An entry whose wake has no
    transcript stays and is listed. A second run changes nothing.
    """
    import json as _json

    from ..runtime.benchmark.unanswered_repair import repair

    root, tracks, db = _benchmark_paths()
    res = repair(tracks, db, root / "agent" / "runtime" / "wakes",
                 dry_run=dry_run, by="cli")
    print(_json.dumps({
        "dry_run": res["dry_run"], "rows": len(res["rows"]),
        "entries_removed": res["entries_removed"],
        "entries_left_no_transcript": len(res["no_transcript"]),
    }))
    verb = "would repair" if dry_run else "repaired"
    for item in res["rows"]:
        left = ("no entry left, actuals unset" if item["unset"]
                else f"{item['entries_left']} left")
        print(f"  {verb}: {item['id']} ({len(item['removed'])} taken out, {left})")
    for item in res["no_transcript"]:
        print(f"  left, no transcript: {item['id']} {item['wake_id']}")
    if not res["rows"]:
        print("nothing to do")


@benchmark_app.command("relabel-links")
def benchmark_relabel_links(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would change; write nothing"),
    ] = False,
) -> None:
    """Label the notice and run links on record, and take their counters back.

    A later link from a track's report, broadcast or readback (or of a kind since retired)
    becomes a continuation, a recurring-task or audit-request from the
    scheduler a run. Neither is a correction, so the reopen or rework it was counted as is taken
    back. Each changed row gets one ledger line, then the row is
    written. Prints the counts as JSON. A second run changes nothing.
    """
    import json as _json

    from ..runtime.benchmark.link_relabel import relabel

    _root, tracks, db = _benchmark_paths()
    print(_json.dumps(relabel(tracks, db, dry_run=dry_run, by="cli"), indent=2))


@benchmark_app.command("relink-reports")
def benchmark_relink_reports(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would change; write nothing"),
    ] = False,
    since: Annotated[
        Optional[str],
        typer.Option(
            "--since",
            help=(
                "Read only the entries of wakes that started at or after this "
                "time, written as a wake id starts (2026-12-17T13-05-00Z)"
            ),
        ),
    ] = None,
) -> None:
    """Add report links the reader finds now to wake entries already written.

    Each wake entry on a deliverable row names the reports the wake
    wrote (benchmark rule A8). This reads each entry's transcript again
    with the reader as it is now and adds the report paths the entry
    lacks. It takes no path out and does not read derived entries. Each
    changed row gets one ledger line, then the row is written. A second
    run changes nothing.
    """
    import json as _json

    from ..runtime.benchmark.report_relink import RELINKED_KEY, relink

    root, tracks, db = _benchmark_paths()
    res = relink(tracks, db, root / "agent" / "runtime" / "wakes", root,
                 since=since, dry_run=dry_run, by="cli")
    print(_json.dumps({
        "dry_run": res["dry_run"], "since": res["since"],
        "rows": len(res["rows"]), "paths_added": res["paths_added"],
    }))
    verb = "would add" if dry_run else "added"
    for item in res["rows"]:
        for wake_id, paths in item[RELINKED_KEY].items():
            for path in paths:
                print(f"  {verb}: {item['id']} {wake_id} {path}")
    if not res["rows"]:
        print("nothing to do")


@benchmark_app.command("ledger-commit")
def benchmark_ledger_commit(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="List what a round would commit"),
    ] = False,
) -> None:
    """Commit the benchmark ledger files, in a commit of ledger files only."""
    from ..runtime.benchmark import ledger_commit

    root, _tracks, _db = _benchmark_paths()
    if dry_run:
        plan = ledger_commit.scan(root)
        for path, state in plan["commit"]:
            print(f"  {state}: {path}")
        for path, reason in plan["left_out"]:
            print(f"  left out ({reason}): {path}")
        return
    rec = ledger_commit.run_round(root, trigger="cli")
    print(ledger_commit.describe(rec))
    if rec.get("outcome") == "failed":
        raise typer.Exit(1)


# ── console ───────────────────────────────────────────────────────────────────


@console_app.command("status")
def console_status_cmd(
    tunnel: Annotated[
        bool,
        typer.Option("--tunnel/--no-tunnel", help="Include reflect-dash-tunnel"),
    ] = False,
    timeout: Annotated[
        int,
        typer.Option("--timeout", help="Systemctl timeout in seconds"),
    ] = 30,
) -> None:
    """Show systemctl status for reflect-dash."""
    from .ops.console import cmd_console_status
    cmd_console_status(_args(with_tunnel=tunnel, timeout=timeout))


@console_app.command("start")
def console_start_cmd(
    tunnel: Annotated[
        bool,
        typer.Option("--tunnel/--no-tunnel", help="Also start reflect-dash-tunnel"),
    ] = False,
    timeout: Annotated[
        int,
        typer.Option("--timeout", help="Systemctl timeout in seconds"),
    ] = 30,
) -> None:
    """Start reflect-dash (and optionally the tunnel)."""
    from .ops.console import cmd_console_start
    cmd_console_start(_args(with_tunnel=tunnel, timeout=timeout))


@console_app.command("stop")
def console_stop_cmd(
    tunnel: Annotated[
        bool,
        typer.Option("--tunnel/--no-tunnel", help="Also stop reflect-dash-tunnel"),
    ] = False,
    timeout: Annotated[
        int,
        typer.Option("--timeout", help="Systemctl timeout in seconds"),
    ] = 30,
) -> None:
    """Stop reflect-dash (and optionally the tunnel)."""
    from .ops.console import cmd_console_stop
    cmd_console_stop(_args(with_tunnel=tunnel, timeout=timeout))


@console_app.command("restart")
def console_restart_cmd(
    tunnel: Annotated[
        bool,
        typer.Option("--tunnel/--no-tunnel", help="Also restart reflect-dash-tunnel"),
    ] = False,
    timeout: Annotated[
        int,
        typer.Option("--timeout", help="Systemctl timeout in seconds"),
    ] = 30,
) -> None:
    """Restart reflect-dash (and optionally the tunnel)."""
    from .ops.console import cmd_console_restart
    cmd_console_restart(_args(with_tunnel=tunnel, timeout=timeout))


@console_app.command("url")
def console_url_cmd() -> None:
    """Print live dashboard URLs (public, local, SSH tunnel)."""
    from .ops.console import cmd_console_url
    cmd_console_url(_args())


@console_app.command("check-session")
def console_check_session_cmd(
    ttl: Annotated[
        Optional[int],
        typer.Option("--ttl", help="Lifetime in seconds, 3600 at most (default 3600)"),
    ] = None,
    user: Annotated[
        Optional[str],
        typer.Option(
            "--user",
            help="Must be the check user; any other address is refused",
        ),
    ] = None,
) -> None:
    """Print a session cookie for the check user, for a live check.

    The check user (check@reflect.invalid) is the one user a wake may
    hold a dashboard session as. It must be in agent/secrets/users.yaml
    with the `login` role. The cookie lasts an hour at most and the
    dashboard honours it on loopback requests only, not through the
    tunnel. Issuing puts the check user on dash-react T1.

      curl -b "$(reflect console check-session)" 127.0.0.1:8790/api/v1/session
      reflect --output json console check-session   # name, value, url, expires_at

    Exit code 2 when the session is refused.
    """
    from .ops.console import cmd_console_check_session
    cmd_console_check_session(_args(ttl=ttl, user=user))


@console_app.command("check-reset")
def console_check_reset_cmd() -> None:
    """Remove what the dashboard stores under the check user.

    Weblab overrides, settings and the inbox read set of
    check@reflect.invalid. The next check-session puts the user back
    on dash-react T1.
    """
    from .ops.console import cmd_console_check_reset
    cmd_console_check_reset(_args())


# ── action-item ───────────────────────────────────────────────────────────────
# Blocked-work unit 2a (design.blocked-work-build-plan~cfc36705 section 8).
# Logic: agent/cli/ops/action_item.py; the MCP tool `action_item` calls the
# same dispatch().
@action_item_app.command("create")
def action_item_create(
    need: Annotated[Optional[str], typer.Option("--need", help="One line: what the originator has to do")] = None,
    need_type: Annotated[Optional[str], typer.Option(
        "--need-type", help="pick | test | key | drop | go-ahead | info | reminder")] = None,
    option: Annotated[Optional[list[str]], typer.Option(
        "--option", help="A lettered choice, 'a=text'; repeat per option")] = None,
    recommend: Annotated[Optional[str], typer.Option("--recommend", help="Letter of the recommended option")] = None,
    link: Annotated[Optional[list[str]], typer.Option("--link", help="A URL the originator opens to act; repeatable")] = None,
    no_link_needed: Annotated[Optional[str], typer.Option(
        "--no-link-needed", help="A pick that says page, preview, mock, file and the like needs a --link; "
                                 "say why none exists")] = None,
    no_context_needed: Annotated[Optional[str], typer.Option(
        "--no-context-needed", help="A pick needs --body as the question's context; say why it needs none")] = None,
    due: Annotated[Optional[str], typer.Option("--due", help="YYYY-MM-DD (reminders only)")] = None,
    track: Annotated[Optional[str], typer.Option("--track", help="Who files it (default: $REFLECT_TRACK)")] = None,
    followup: Annotated[Optional[str], typer.Option(
        "--followup", help="Filename of the followup this blocks; it is blocked on the originator")] = None,
    followup_track: Annotated[Optional[str], typer.Option(
        "--followup-track", help="Track that owns the followup, when not --track")] = None,
    instance: Annotated[Optional[int], typer.Option("--instance", help="Instance holding the followup")] = None,
    work: Annotated[Optional[str], typer.Option(
        "--work", help="Required with --followup. finished: only the originator's OK, test or act is "
                       "left; stopped: the work cannot go on until they answer")] = None,
    body: Annotated[Optional[str], typer.Option(
        "--body", help="The need in full; a pick's question context (what is decided, what each answer "
                       "does, why it is asked)")] = None,
    body_file: Annotated[Optional[str], typer.Option("--body-file", help="Read the need in full from a file")] = None,
    criteria: Annotated[Optional[str], typer.Option(
        "--criteria", help="One line: what this followup needs from the answer or the act, and will "
                           "check when it is released (question registry)")] = None,
    from_file: Annotated[Optional[str], typer.Option("--from", help="needs.yaml: a list of items, one call")] = None,
    act: Annotated[Optional[str], typer.Option(
        "--act", help="A shared act (dashboard-restart): join the one open request for it. Takes "
                      "--followup, --work and --criteria; no --need, --need-type or --option")] = None,
    json_out: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """DEPRECATED, use `reflect question mint --followup`. Create action
    items; with --followup, block that followup on the
    originator. One message goes to the originator per call. Once the items
    live in the question registry, each is a numbered request with the
    registry's option letters; before that only a pick is."""
    from .action_item import run
    run("create", _args(need=need, need_type=need_type, option=option, recommend=recommend,
                        link=link, no_link_needed=no_link_needed, no_context_needed=no_context_needed, due=due, track=track, followup=followup,
                        followup_track=followup_track, instance=instance, work=work, body=body,
                        body_file=body_file, criteria=criteria, from_file=from_file, act=act), json_out)


@action_item_app.command("complete")
def action_item_complete(
    item: Annotated[str, typer.Argument(help="item:<n>")],
    outcome: Annotated[Optional[str], typer.Option(
        "--outcome", help="An option letter; for an item with no options, free text")] = None,
    text: Annotated[Optional[str], typer.Option(
        "--text", help="Free text for an item that has options (cannot be a mistyped letter)")] = None,
    withdrawn: Annotated[bool, typer.Option("--withdrawn", help="Withdraw the item; --outcome is an optional reason")] = False,
    via: Annotated[str, typer.Option("--via", help="email | voice | chat | dash")] = "chat",
    json_out: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Record the outcome and release the track's followup when nothing else
    it waits on is open. Safe to run twice."""
    from .action_item import run
    run("complete", _args(item=item, outcome=outcome, text=text,
                          withdrawn=withdrawn or None, via=via), json_out)


@action_item_app.command("list")
def action_item_list(
    all_items: Annotated[bool, typer.Option("--all", help="Include completed items")] = False,
    track: Annotated[Optional[str], typer.Option("--track")] = None,
    need_type: Annotated[Optional[str], typer.Option("--need-type")] = None,
    json_out: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Open items, oldest first; reminders after the items a track waits on."""
    from .action_item import run
    run("list", _args(all=all_items or None, track=track, need_type=need_type), json_out)


@action_item_app.command("show")
def action_item_show(
    item: Annotated[str, typer.Argument(help="item:<n>")],
    json_out: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Print the item and where its followup is now."""
    from .action_item import run
    run("show", _args(item=item), json_out)


@action_item_app.command("migrate")
def action_item_migrate(
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Print what would move; write nothing")] = False,
    json_out: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Move the open action item files left from an earlier version into the
    question registry, where action items are kept. Safe to run twice."""
    from .action_item import run
    run("migrate", _args(dry_run=dry_run or None), json_out)


# ── schedule (read-only Phase 1) ──────────────────────────────────────────────
@schedule_app.command("list")
def schedule_list(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Filter to a single track"),
    ] = None,
) -> None:
    """List schedules across all tracks (or one track).

    Shows track, schedule id, cron/interval spec, last-fired, next-fire.
    Disabled schedules are tagged ``\\[disabled]``. A file the scheduler
    refuses, and so never fires, shows ``INVALID`` in place of the next
    fire time; the reason for each is printed below the table. The tail
    line reports how many tracks have no schedule — useful for substrate
    overview.
    """
    from .schedule import cmd_schedule_list
    cmd_schedule_list(_args(track=track))


@schedule_app.command("show")
def schedule_show(
    track: Annotated[str, typer.Argument(help="Track name")],
    schedule_id: Annotated[
        Optional[str],
        typer.Argument(help="Schedule id (omit if track has exactly one)"),
    ] = None,
    yaml_mode: Annotated[
        bool,
        typer.Option("--yaml", help="Dump the raw YAML instead of the summary"),
    ] = False,
) -> None:
    """Show a single schedule's detail record.

    Default view is the computed-fields summary (cron/interval, last-fire,
    next-fire, deltas, recipient, description). For a file the scheduler
    refuses it prints ``INVALID`` and the reason. Pass ``--yaml`` to dump
    the source YAML file verbatim (the reason then goes to stderr).
    """
    from .schedule import cmd_schedule_show
    cmd_schedule_show(_args(track=track, schedule_id=schedule_id, yaml=yaml_mode))


@schedule_app.command("next")
def schedule_next(
    track: Annotated[
        Optional[str],
        typer.Option("--track", help="Filter to a single track"),
    ] = None,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Number of upcoming fires to show"),
    ] = 5,
) -> None:
    """Show what fires next across the substrate (or one track).

    Sorted by next-fire-time ascending. Schedules with no computable
    next-fire (a file the scheduler refuses, or a cron schedule when
    croniter is missing) are excluded and counted in the tail line.
    """
    from .schedule import cmd_schedule_next
    cmd_schedule_next(_args(track=track, limit=limit))


@schedule_app.command("check")
def schedule_check(
    track: Annotated[str, typer.Argument(help="Track name")],
    schedule_id: Annotated[
        Optional[str],
        typer.Argument(help="Schedule id (omit if track has exactly one)"),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print the result as JSON"),
    ] = False,
) -> None:
    """Run a schedule's check now and print what it finds.

    Sends nothing, moves no cursor and writes no state. Exits 0 for pass,
    99 for skip and 1 for an error (3 when there is no such schedule or
    it has no check).
    """
    from .schedule import cmd_schedule_check
    args = _args(track=track, schedule_id=schedule_id)
    if as_json:
        args.output = "json"
    cmd_schedule_check(args)


# ── Entry point ───────────────────────────────────────────────────────────────
def main() -> None:
    try:
        app()
    except NoInstanceRoot as exc:
        # Many modules resolve the instance when imported, so the command
        # fails before it can say anything itself.
        typer.echo(f"reflect: {exc}", err=True)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()

