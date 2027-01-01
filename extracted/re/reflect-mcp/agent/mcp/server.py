"""Reflect management MCP server.

Exposes reflect's management surface as MCP tools so any top-level Claude
session can drive reflect operations without CLI knowledge.

Entity-action pattern: 7 tools, ~20 actions total. Well within agent tool
budget limits.

Tools:
  track        — list, status, send, logs
  track_admin  — create, enable, disable, interrupt
  project      — list, link, unlink
  wake         — status, history, start, stop
  inbox        — list, peek, timeline
  doctor       — (no action; runs all checks)
  cost         — summary (flat or by-track, optional since filter)

Usage:
  uv run reflect-manage          # starts stdio MCP server
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)

# ── Project-root bootstrap (must run before ops module imports) ──────────────
# This block pins REFLECT_PROJECT to reflect's own source checkout when the
# server is launched from inside that checkout (dev mode / reflect's own
# wakes).  It must NOT fire when the server is installed as a package
# (``uv tool install reflect-mcp``) — in that case the cwd walk-up in
# resolve_project_root() finds the user's project, which is the right
# behaviour.
#
# How to tell the difference:
#   - In a source checkout, pyproject.toml and/or .git exist at the derived
#     root (parents[2] above this file, i.e. the repo root).
#   - In an installed package, parents[2] is site-packages/.  Neither
#     pyproject.toml nor .git lives there.
#
# A checkout with no agent/runtime/tracks holds code only (the code repo
# after the split), so it is never pinned.
#
# An explicit REFLECT_PROJECT always wins over this heuristic.
def _pins_own_checkout(derived: Path) -> bool:
    """True for a source checkout that is itself an instance."""
    is_source_checkout = (
        (derived / "pyproject.toml").is_file() or (derived / ".git").exists()
    )
    return is_source_checkout and (derived / "agent" / "runtime" / "tracks").is_dir()


if not os.environ.get("REFLECT_PROJECT"):
    _derived = Path(__file__).resolve().parents[2]
    if _pins_own_checkout(_derived):
        os.environ["REFLECT_PROJECT"] = str(_derived)

from agent.cli.ops.track import (
    list_tracks,
    get_track_state,
    send_to_track,
    interrupt_track,
    create_track,
    enable_track,
    disable_track,
    get_track_logs,
)
from agent.cli.ops.project import list_projects, link_project, unlink_project
from agent.cli.ops.followup import (
    block_followup,
    unblock_followup,
    list_followups,
    list_followups_all,
    close_followup,
    answered_question,
)
from agent.cli.ops.inbox import (
    list_inbox,
    peek_inbox,
    inbox_timeline,
    consume_inbox,
    list_inbox_needs_reply,
    ConsumeArgError,
)
from agent.cli.ops.wake import list_running_wakes, get_wake_history, start_wake, stop_wake, pause_wake, resume_wake, await_wake, start_wake_await
from agent.cli.ops.doctor import run_checks, run_doctor_structured
from agent.cli.ops.cost import get_cost_summary
from agent.cli.ops.docs import list_docs, read_doc
from agent.cli.ops.report import gather_report, parse_kinds
from agent.cli.ops.schedule import list_schedules, show_schedule, next_schedules
from agent.cli.ops.console import (
    console_status,
    console_start,
    console_stop,
    console_restart,
    console_url,
)
from agent.cli.ops.lab import (
    list_labs,
    get_lab_status,
    enable_lab,
    disable_lab,
    LabNotFoundError,
)

# ── Tool definitions ─────────────────────────────────────────────────────────


TOOLS: list[Tool] = [
    Tool(
        name="track",
        description=(
            "Inspect or message a reflection track. "
            "action=list: list all tracks and their state. "
            "action=status: get OR set the focus/plan/blocked_on fields for a track "
            "(requires track). With no focus/plan/blocked args present → get (returns "
            "snapshot). With any of focus/plan/blocked present → set (spec FR3). "
            "Empty string clears a field; null clears; omit leaves unchanged (FR4). "
            "Response shape uses on-disk field name 'blocked_on' even though the input "
            "arg is 'blocked'. action=send: drop a message into a track's inbox "
            "(requires track + message; optional subject + sender + kind + summary). The send-time "
            "strict validator (spec.inbox-protocol~0171a19a §7.1) runs before write; on any "
            "blocking violation the file is NOT written and the response carries a "
            "violations list. kind defaults to 'report'; valid v1 enum: report | request | "
            "deploy-request | broadcast | followup | decision | readback. If subject is omitted, "
            "it is derived from the first heading or non-empty line of message. "
            "summary is required for kind=report/request/decision when sender is a track. "
            "A send that was written returns dashboard_link, the message's link by id "
            "(/msg/<id>, or /t/<track>/cm/<file> before the dashboard serves /msg): "
            "link a sent message with it, never with a /fs/ link "
            "built from inbox_path, because routing moves the file out of inbox/ within seconds. "
            "action=logs: read the dispatcher tick log for a track "
            "from /tmp/reflect-tick-{name}.log (requires track). "
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["list", "status", "send", "logs"]},
                "track": {"type": "string", "description": "Track name (required for status, send, logs)"},
                "message": {"type": "string", "description": "Message text (required for send)"},
                "subject": {
                    "type": "string",
                    "description": (
                        "send action: required v1-spec subject field. Maximum 120 graphemes "
                        "(Unicode grapheme clusters, NOT bytes or codepoints). Strict-validated "
                        "by the inbox-protocol send-validator (spec.inbox-protocol~0171a19a §7.1); "
                        "longer sends are refused with `subject_too_long` violation and no file is "
                        "written. Derive a shorter subject if your draft exceeds the limit. "
                        "If omitted the producer derives one from the first heading or non-empty "
                        "line of message."
                    ),
                },
                "summary": {
                    "type": ["string", "null"],
                    "description": (
                        "send action: 1-3 plain sentences summarising what happened and what "
                        "the reader needs to do. Max 500 codepoints. REQUIRED for kind=report, "
                        "request, or decision when the sender is a track (not originator). "
                        "Used as the email preheader and plain-text part; never generated by "
                        "the dispatcher. Omit for broadcast/followup/readback and for "
                        "originator-sent messages."
                    ),
                },
                "sender": {
                    "type": "string",
                    "description": (
                        "send action: 'from' field in frontmatter. "
                        "Default: the running track's name when called inside a wake (REFLECT_TRACK set "
                        "to a real track, not 'main'); 'originator' otherwise. "
                        "Explicitly setting this to 'originator' inside a track wake logs a warning."
                    ),
                },
                "kind": {
                    "type": "string",
                    "enum": ["report", "request", "deploy-request", "broadcast", "followup", "decision", "readback"],
                    "description": "send action: v1 inbox-protocol kind enum (default 'report').",
                },
                "project": {
                    "type": ["string", "array", "null"],
                    "description": (
                        "send action: project name(s) for archetype-includes injection. "
                        "Single string or list of strings. Names resolve under "
                        "agent/projects/<name> (symlinks and nested repos both). "
                        "Only consumed by the wake's prompt builder when the receiving "
                        "track declares `archetype:` in its config.yaml; not validated "
                        "by the inbox-protocol spec."
                    ),
                },
                "addendum": {
                    "type": ["string", "null"],
                    "description": (
                        "send action: add to or change work the track already has: "
                        "the frontmatter id: of that message. Sends this one in "
                        "reply to it, marked addendum: true (kind request unless "
                        "given), and keeps the two on one instance. The answer's "
                        "holder says which instance has the original and whether "
                        "it is running. An id that names no message delivered to "
                        "the track is refused."
                    ),
                },
                "in_reply_to": {
                    "type": ["string", "null"],
                    "description": (
                        "send action: the frontmatter id: (UUID v4) of the inbox "
                        "message being replied to. A file stem is refused "
                        "(in_reply_to_not_uuid_v4). On a track with several "
                        "instances the dispatcher uses this to pick the instance the "
                        "reply reaches: the instance that received the message being "
                        "answered (routing-log reason reply-sticky), or, when the "
                        "receiving track sent that message from inside a wake, the "
                        "instance that sent it (reason reply-to-sent). The reply "
                        "waits for that instance's next wake even when other "
                        "instances are idle. Exception: a readback is not routed to "
                        "the instance that sent the directive it answers. In an "
                        "auto-created followup the id: is in the second frontmatter "
                        "block, copied from the consumed message."
                    ),
                },
                "ask_id": {
                    "type": ["string", "null"],
                    "description": (
                        "send action: the /voice ask this directive comes from "
                        "(frontmatter ask_id:). Defaults to the REFLECT_ASK_ID "
                        "environment variable, which a voice ask's fork has; omit it "
                        "otherwise. The receiving track posts progress onto the ask "
                        "with `reflect ask update`."
                    ),
                },
                "plan_id": {
                    "type": ["string", "null"],
                    "description": (
                        "send action: a directive that belongs to a plan "
                        "declares the design id of the plan block here and "
                        "its unit id in 'unit'. A declared directive is "
                        "refused when a blocker or waiter of the unit has no "
                        "directive; send a plan whole with `reflect plan "
                        "dispatch`. Not the same as 'plan', which sets a "
                        "wake's plan text in the status action."
                    ),
                },
                "unit": {
                    "type": ["string", "null"],
                    "description": "send action: the unit id (U4, R2) of the plan named in plan_id.",
                },
                "question": {
                    "type": ["integer", "array", "null"],
                    "items": {"type": "integer", "description": "One question number."},
                    "description": "send action: the number (or numbers) of the answered question this directive carries the answer to. The send is recorded against that answer, which marks it delivered; a question with no answer refuses the send.",
                },
                "resend_answer": {
                    "type": "boolean",
                    "description": "send action: send even though the question registry already sent this track the answer to a question the message names (refused otherwise).",
                },
                "waiting_on": {
                    "type": ["string", "array", "null"],
                    "items": {"type": "string", "description": "originator, external, or a track's name."},
                    "description": "send action: who a 'Blocked:' notice waits on. `originator` when the originator must do or decide something, a track's name, or `external` for a third party, a deployed resource or a clock time. Required when a track sends the originator a message whose subject starts with 'Blocked:' (refused with blocked_needs_waiting_on otherwise); the Inbox's 'Blocked on you' filter reads it.",
                },
                "focus": {
                    "type": ["string", "null"],
                    "description": "status action: set focus field (string sets, '' or null clears, omit leaves unchanged)",
                },
                "plan": {
                    "type": ["string", "null"],
                    "description": "status action: set plan field (string sets, '' or null clears, omit leaves unchanged)",
                },
                "blocked": {
                    "type": ["string", "null"],
                    "description": "status action: set blocked_on field (string sets, '' or null clears, omit leaves unchanged); on-disk field is 'blocked_on'",
                },
            },
        },
    ),
    Tool(
        name="draft",
        description=(
            "Directive drafts as files the originator can open on the dashboard before they are "
            "sent. action=save: write a draft (requires to, subject, body, summary; optional "
            "kind, sender, question; 'replace' with a draft id rewrites that unsent draft). The "
            "response has 'link': put that link in your read-back instead of the draft's full "
            "text. action=send: send the draft file's body exactly as it is now and mark it sent "
            "with the message's link (requires id). action=drop: mark an unsent draft dropped, "
            "the file stays (requires id, reason). action=list: unsent drafts ('all' adds sent "
            "and dropped). action=show: one draft with its body (requires id)."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["save", "send", "drop", "list", "show"]},
                "to": {"type": "string", "description": "save: the track the directive is for"},
                "subject": {"type": "string", "description": "save: the directive's subject"},
                "summary": {"type": "string", "description": "save: 1-3 plain sentences"},
                "body": {"type": "string", "description": "save: the full directive, Markdown"},
                "kind": {"type": "string", "description": "save: message kind (default request)"},
                "sender": {"type": "string", "description": "save: 'from' (default: your track, else originator)"},
                "question": {"type": "array", "items": {"type": "integer"},
                             "description": "save: the question number(s) the directive answers"},
                "replace": {"type": "string", "description": "save: the id of an unsent draft to rewrite"},
                "id": {"type": "string", "description": "send, drop, show: the draft's scry id"},
                "reason": {"type": "string", "description": "drop: why"},
                "ask_id": {"type": ["string", "null"], "description": "save, send: the voice ask (default REFLECT_ASK_ID)"},
                "all": {"type": "boolean", "description": "list: sent and dropped drafts too"},
            },
        },
    ),
    Tool(
        name="track_admin",
        description=(
            "Manage track lifecycle and control-plane operations. "
            "action=create: create a new track (requires track, a name that starts with a letter or digit and holds only letters, digits, '.', '_' and '-', with no '..'; optional template=blank|security-audit|code-review). "
            "action=enable: enable a disabled track (requires track). "
            "action=disable: disable a running/idle track (requires track). "
            "action=interrupt: inject a message into a running wake (requires track + message). "
            "A delivered interrupt stops the tool call the wake is running. To add to or change "
            "work a track already has, use the track tool's send with 'addendum' instead. "
            "The interrupt goes to ONE instance of the track. Name it with 'instance' when you "
            "know the instance number (the one whose followup or question the message is about), "
            "or with 'in_reply_to' when you have the id: of a message that instance sent or "
            "received and not its number. With neither, a message that holds the file name of a "
            "followup goes to the instance holding that followup. With none of the three, a track "
            "that has several instances REFUSES the interrupt (code 'instance_required', nothing "
            "written) and the response lists each instance, whether it is running and the "
            "followups it holds; send again with 'instance'. A track with one instance gets it "
            "on instance 0. "
            "State of the chosen instance: running→socket delivery; not running→inbox message "
            "(pinned to that instance on a track with several; its wake starts at the next "
            "dispatcher tick; on a track with one instance a wake is fired at once); "
            "disabled→inbox message, wake NOT fired. "
            "Response includes: delivered ('socket'|'inbox'), track_state, wake_fired (bool), "
            "wake_pid, instance, reason (pin|reply-sticky|reply-to-sent|held-work-ref|default) "
            "and interrupt_log (that instance's log: [ROUTED], then [DELIVERED]). "
            "Privileged ops are split here for permission granularity."
        ),
        inputSchema={
            "type": "object",
            "required": ["action", "track"],
            "properties": {
                "action": {"type": "string", "enum": ["create", "enable", "disable", "interrupt"]},
                "track": {"type": "string", "description": "Track name"},
                "message": {"type": "string", "description": "Message text (required for interrupt)"},
                "instance": {
                    "type": ["integer", "null"],
                    "description": (
                        "interrupt only: the instance number the interrupt is for "
                        "(0 is the track's first instance). Use it when you know which "
                        "instance holds the work. An instance that does not exist is refused."
                    ),
                },
                "in_reply_to": {
                    "type": ["string", "null"],
                    "description": (
                        "interrupt only: the frontmatter id: (UUID v4) of a message the "
                        "interrupt answers. It goes to the instance that received that "
                        "message, or that sent it. Use it when you have the message and "
                        "not the instance number. 'instance' wins when both are given."
                    ),
                },
                "template": {
                    "type": "string",
                    "enum": ["blank", "security-audit", "code-review"],
                    "description": "Track template (create only, default=blank)",
                },
            },
        },
    ),
    Tool(
        name="project",
        description=(
            "Manage linked projects for multi-project orchestration. "
            "action=list: list all linked projects. "
            "action=link: link a project directory (requires path). "
            "action=unlink: unlink a project by name (requires name)."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["list", "link", "unlink"]},
                "path": {"type": "string", "description": "Absolute path to project dir (link only)"},
                "name": {"type": "string", "description": "Project name (unlink only)"},
            },
        },
    ),
    Tool(
        name="wake",
        description=(
            "Inspect or control wake activity. "
            "action=status: list every running wake across all tracks, one row per wake, including each instance of a "
            "track with several (instance is null for the track-level wake). Each row has track, instance, wake_id, pid, "
            "started_at, runtime_secs, state (running|paused|blocked), focus, initiating_message, progress_summary "
            "(the latest per-minute transcript summary) and progress_at. Reads files only; fast. "
            "action=history: recent wake history (optional: track filter, limit). "
            "action=start: fire a wake for a track (requires track; returns {ok, pid, message}). "
            "action=stop: request graceful stop of a running wake (requires track; touches stop.requested flag). "
            "action=pause: pause a running wake cooperatively (requires track; wake enters a 1s poll-loop at the "
            "next checkpoint; LLM context is preserved; process stays alive). "
            "action=resume: resume a paused wake (requires track; clears pause.requested; wake continues within 1s). "
            "Paused wakes show state='paused' in track status and can be resumed cheaply without re-reading context. "
            "action=await: BLOCKING — block until the current wake for a track completes (requires track). "
            "Returns {state, track, wake_id, report_path, duration_secs} where state is "
            "'idle'|'wedged'|'crashed'|'no-wake-running'. "
            "If no wake is running, returns immediately with state='no-wake-running'. "
            "Set next=true to await the *next* wake instead of the current one. "
            "Use timeout_secs to cap the wait (returns state='wedged' on expiry). "
            "WARNING: this call blocks the MCP connection for the full wait duration — "
            "only use for short waits (<30s). For longer waits, use the CLI form with "
            "Bash(run_in_background=True, command='reflect wake await <track> --timeout N')."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["status", "history", "start", "stop", "pause", "resume", "await"]},
                "track": {"type": "string", "description": "Track name (required for start, stop, pause, resume, await; filter for history)"},
                "limit": {"type": "integer", "description": "Max rows to return (history only, default=20)"},
                "timeout_secs": {"type": "integer", "description": "await only: max seconds to block; returns state=wedged on expiry"},
                "next": {"type": "boolean", "description": "await only: wait for the NEXT wake to start and finish (not the current one)"},
            },
        },
    ),
    Tool(
        name="cost",
        description=(
            "Show spend summary across wakes. "
            "Returns aggregate total, wake count, and average api_equivalent_usd. "
            "Optional by_track=true to break down per track. "
            "Optional since=ISO timestamp or unix float to restrict to wakes after that time."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "by_track": {"type": "boolean", "description": "Group results by track (default false)"},
                "since": {"type": "string", "description": "ISO timestamp or unix float; filter to wakes started after this time"},
            },
        },
    ),
    Tool(
        name="inbox",
        description=(
            "Inspect and drain track inboxes. "
            "action=list: list unread messages (optional: track filter). "
            "action=peek: read contents of a specific inbox file (requires track + filename). "
            "action=timeline: unified time-ordered view of pending + consumed + agent surfaces for a track (requires track). "
            "  Optional: pending_only=true to omit consumed, limit=N (default 50), since=ISO timestamp. "
            "action=consume: move pending messages into TRACK/inbox/.consumed/ and emit inbox.consumed events with source='manual'. "
            "  Requires track + exactly one selector: file=FILENAME | all=true | before=ISO | from_=SENDER | id=UUID. "
            "  id= is for a wake told of a message while it runs: it returns the message's text, marks it read "
            "and writes the followup a wake start would write (the other selectors write none). "
            "  Optional: dry_run=true to preview without moving. MCP has no confirmation channel — bulk is implicit-yes. "
            "action=needs-reply: originator inbox requests/decisions that need a reply. Reads "
            "tracks/originator/inbox/, filters to kind=request or kind=decision, de-duplicates "
            "by subject, newest-first. Optional limit (default 50). Returns {ok, rows, total}."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["list", "peek", "timeline", "consume", "needs-reply"]},
                "track": {"type": "string", "description": "Track name (filter for list; required for peek, timeline, consume)"},
                "filename": {"type": "string", "description": "Filename to read (peek only)"},
                "pending_only": {"type": "boolean", "description": "timeline only: omit consumed messages (default false)"},
                "limit": {"type": "integer", "description": "timeline only: max entries to return (default 50)"},
                "since": {"type": "string", "description": "timeline only: ISO timestamp; only include entries at or after this time"},
                "file": {"type": "string", "description": "consume only: name of one .md file in TRACK/inbox/ to consume"},
                "all": {"type": "boolean", "description": "consume only: consume every pending .md in TRACK/inbox/"},
                "before": {"type": "string", "description": "consume only: consume every pending .md whose at: < ISO timestamp"},
                "from_": {"type": "string", "description": "consume only: consume every pending .md whose from: equals SENDER"},
                "id": {"type": "string", "description": "consume only: the message's id: (UUID). Returns its text, moves it to .consumed/ and writes its followup; inside a wake reads only that instance's inbox"},
                "dry_run": {"type": "boolean", "description": "consume only: preview without moving (default false)"},
            },
        },
    ),
    Tool(
        name="followup",
        description=(
            "Manage followup state — block, unblock, close, list, or answered. "
            "Implements the writer side of the blocked-followup escape "
            "hatch (design.blocked-followup-state~2efaa40e). "
            "action=block: mv TRACK/followup/NAME → TRACK/followup/"
            "blocked-on-trigger/NAME. Idempotent (no-op if already "
            "blocked). Optional 'waiting_on' (string or array of "
            "strings) replaces the followup's waiting_on list in its "
            "frontmatter for filter support. "
            "action=block also stamps blocked_at and blocked_by in the "
            "frontmatter and emits followup.blocked. Blocking with "
            "waiting_on naming 'originator' requires 'needs' (what the "
            "originator must do or decide; refused with needs_required "
            "otherwise), written as '- [ ] originator: ...' items of a "
            "'## Human acceptance' head at the top of the body. Pass "
            "'question' (number or array) when it waits on an answer to a "
            "numbered question; written as waiting_on_questions. "
            "action=answered: run in the same step as sending the "
            "originator's answer to question N ('question', 'mode' "
            "close|release, 'note' naming the answer and the directive). "
            "Closes or releases every blocked commitment whose "
            "waiting_on_questions holds N, on any track or instance, and "
            "returns each one touched in 'touched'. "
            "action=unblock: mv TRACK/followup/blocked-on-trigger/NAME "
            "→ TRACK/followup/NAME, appending a '## Released <UTC>' "
            "section (by, condition=reason, evidence) and emitting "
            "followup.released. Pass 'reason' (what became true). "
            "Idempotent (no-op if already active). Without 'instance', "
            "block/unblock/close find an instance followup by name. "
            "action=close: mv TRACK/followup/NAME → TRACK/followup/"
            ".completed/NAME. Checks the followup file for a "
            "'## Acceptance' section with unchecked items ('- [ ]'). "
            "Refuses with error 'unchecked_acceptance' if any are "
            "unchecked, unless waive=true (use only when the sender "
            "has explicitly waived in writing). Each unchecked item "
            "maps to verified_done: false in the deliverable record "
            "(design.reflect-benchmarks~1cabdcc7). "
            "action=list: enumerate followups. Without 'track' (or with "
            "'all=true'), lists across EVERY track and every "
            ".instances/<n>/ subdir — returns {ok, rows, total, "
            "paused_excluded, filters}. Each row: {track, instance, "
            "state, name, subject, waiting_on, waiting_on_heuristic, "
            "blocked_on, age_seconds}. With 'track' set and all=false, "
            "returns {ok, track, active:[...], blocked:[...]}. "
            "Each row's waiting_on is a list of strings. "
            "Optional list filters: 'waiting_on' (one entry: originator, "
            "external, none or a track name; matches rows whose list "
            "holds it), 'state' (open|blocked), 'include_paused' (bool, "
            "default false — excludes tracks with manual.flag). "
            "Default track resolution: 'track' arg, then $REFLECT_TRACK "
            "env. block/unblock/close require 'name'."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["block", "unblock", "close", "list", "answered"]},
                "question": {
                    "type": ["integer", "array"],
                    "items": {"type": "integer"},
                    "description": (
                        "block: originator question number(s) this waits on "
                        "(waiting_on_questions). list: keep rows waiting on "
                        "this one number. answered: the question that was "
                        "answered (one number)."
                    ),
                },
                "work": {"type": "string", "enum": ["finished", "stopped"],
                         "description": "block with 'question': finished (only the answer is left) or stopped (the work cannot go on without it)"},
                "criteria": {"type": "string", "description": "block with 'question': one line, what you will check when released"},
                "needs": {
                    "type": ["string", "array"],
                    "items": {"type": "string"},
                    "description": (
                        "block: exactly what the originator must do or "
                        "decide to unblock it (question number, question and "
                        "options, or the action). Required when waiting_on "
                        "names originator."
                    ),
                },
                "mode": {
                    "type": "string",
                    "enum": ["close", "release"],
                    "description": "answered: close (the answer replaces the work) or release (the work continues).",
                },
                "note": {"type": "string", "description": "answered: the answer and the directive that carries it (required)."},
                "dry_run": {"type": "boolean", "description": "answered: list what would be touched; change nothing."},
                "track": {"type": "string", "description": "Target track (default: $REFLECT_TRACK). list: ignored when all=true."},
                "instance": {
                    "type": "integer",
                    "description": (
                        "block/unblock/close only: instance number (default: "
                        "$REFLECT_INSTANCE env, applied only when track is "
                        "the caller's own $REFLECT_TRACK). When >0, targets "
                        "tracks/<track>/.instances/<n>/followup/ rather than "
                        "the track-level directory. Omit to let the env var "
                        "resolve; another track's followups resolve to its "
                        "track-level directory."
                    ),
                },
                "name": {"type": "string", "description": "Followup filename (required for block/unblock/close)"},
                "reason": {"type": "string", "description": "unblock only: why it is released; the condition: line of the ## Released section"},
                "evidence": {"type": "string", "description": "unblock only: what was checked; the evidence: line of the ## Released section"},
                "waive": {
                    "type": "boolean",
                    "description": (
                        "close only: waive unchecked ## Acceptance items "
                        "(verified_done: false). Only use when the sender "
                        "has explicitly waived a pending item in writing."
                    ),
                },
                "landed": {
                    "type": "boolean",
                    "description": (
                        "close only, plan unit only (followup frontmatter has "
                        "plan: and unit:): the unit is on main. Appends "
                        "`landed` to the plan ledger and releases the units "
                        "that waited on it. A plan unit's followup is refused "
                        "(plan_unit_needs_outcome) without landed or failed."
                    ),
                },
                "failed": {
                    "type": "string",
                    "description": (
                        "close only, plan unit only: the reason the unit "
                        "cannot be delivered. Appends `failed` with the "
                        "reason and leaves the units that wait on it held; "
                        "the plan sweep tells the originator."
                    ),
                },
                "commit": {
                    "type": "string",
                    "description": "close with landed: the commit on main, recorded on the event.",
                },
                "waiting_on": {
                    "type": ["string", "array"],
                    "items": {"type": "string"},
                    "description": (
                        "block: a string (one entry) or an array of strings, "
                        "written to frontmatter as a one-line list that "
                        "replaces the stored value, e.g. waiting_on: "
                        "[crimes-drafter, crimes-worker]. Omit to leave the "
                        "field as it is. list: one entry; keeps rows whose "
                        "waiting_on list holds it (originator, external, "
                        "none, or a track name)."
                    ),
                },
                "all": {
                    "type": "boolean",
                    "description": "list only: enumerate across every track + instance (default true when no track given).",
                },
                "state": {
                    "type": "string",
                    "description": "list --all only: filter by state (open|blocked).",
                },
                "include_paused": {
                    "type": "boolean",
                    "description": "list --all only: include tracks with manual.flag (default false).",
                },
            },
        },
    ),
    Tool(
        name="action_item",
        description=(
            "DEPRECATED: use the question tool (action=mint with followup "
            "and work), which files the same registry record. "
            "Action items: one record per thing the originator has to do "
            "(blocked-work unit 2a). Same functions as `reflect action-item`. "
            "action=create: file one item (need, need_type, option, "
            "recommend, link, due, body, criteria) or several ('items': a "
            "list of those objects); with 'followup' (its file name; 'track' "
            "owns it) the followup is blocked on the originator. Once the "
            "items live in the question registry each is a numbered request "
            "(item:<n> is its question number) with the registry's option "
            "letters, and the result may carry 'warnings' naming a missing "
            "link or body. With 'followup', 'work' is required: 'finished' "
            "(only the originator's OK, test or act is left) or 'stopped' (the "
            "work cannot go on until they answer). "
            "One message goes to the originator per call. 'act' "
            "(dashboard-restart) joins the one open request for a shared act: "
            "it takes followup, work and criteria, and no need, need_type or "
            "option; a join sends no message. action=complete: "
            "'item' (item:<n>) with "
            "'outcome' (an option letter, or free text when the item has no "
            "options), or 'text' (free text for an item that has options), "
            "or 'withdrawn'; 'via' is email|voice|chat|dash. Records the "
            "outcome in the followup and releases the followup when nothing "
            "else it waits on is open. "
            "action=list: open items ('all' adds completed; 'track', "
            "'need_type' filter). action=show: 'item'."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["create", "complete", "list", "show"]},
                "need": {"type": "string", "description": "create: one line, what the originator has to do"},
                "act": {"type": "string", "description": "create: the key of a shared act (dashboard-restart)"},
                "need_type": {"type": "string", "enum": ["pick", "test", "key", "drop", "go-ahead", "info", "reminder"]},
                "option": {"type": "array", "items": {"type": "string"}, "description": "create: lettered choices, 'a=text'"},
                "recommend": {"type": "string"},
                "link": {"type": "array", "items": {"type": "string"}},
                "no_link_needed": {"type": "string", "description": "create: a pick that says page, preview, mock, file and the like needs a link; why none exists"},
                "no_context_needed": {"type": "string", "description": "create: a pick needs 'body' as the question's context; why it needs none"},
                "due": {"type": "string", "description": "create: YYYY-MM-DD, reminders only"},
                "work": {"type": "string", "enum": ["finished", "stopped"],
                         "description": "create: required with followup"},
                "body": {"type": "string", "description": "create: the need in full"},
                "criteria": {"type": "string", "description": "create: one line, what this followup will check when it is released"},
                "items": {"type": "array", "items": {"type": "object"},
                          "description": "create: several items in one call, each with need, need_type, work, options, recommend, links, due, body, criteria"},
                "track": {"type": "string", "description": "create: who files it (default $REFLECT_TRACK); list: filter"},
                "followup": {"type": "string", "description": "create: followup file name this blocks"},
                "followup_track": {"type": "string"},
                "instance": {"type": "integer"},
                "item": {"type": "string", "description": "complete/show: item:<n>"},
                "outcome": {"type": "string"},
                "text": {"type": "string", "description": "complete: free text for an item that has options"},
                "withdrawn": {"type": "boolean"},
                "via": {"type": "string", "enum": ["email", "voice", "chat", "dash"]},
                "all": {"type": "boolean", "description": "list: include completed items"},
            },
        },
    ),
    Tool(
        name="plan",
        description=(
            "A plan of units held in a design's fenced `plan` block. Same "
            "functions as `reflect plan`. action=status: 'design_id'; "
            "returns {ok, plan_view}: the plan's state, counts, open alarm "
            "and open disputes, the diagram, and the layered rows of units, "
            "each with its state, what it waits on, its waiters and its "
            "links. action=list: every plan, accepted or draft, with state "
            "and counts. action=check: 'design_id'; {ok, units, rows, "
            "warnings} or {ok: false, errors}. action=draw: 'design_id'; "
            "the diagram as 'lines' (read-only; writing it into the "
            "document is `reflect plan draw --write`). action=accept: "
            "'design_id'; records the originator's go and sends every unit "
            "at once, so run it only after the originator has said go. "
            "action=dispatch: 'design_id'; sends what an accepted plan has "
            "not sent. Both take 'dry_run' and 'only'. action=question: "
            "'design_id'; mints the originator's accept question for the "
            "plan ('send all N units now' or 'revise'); post the returned "
            "number, and choosing accept sends the plan. A unit that cannot "
            "start yet is held as a blocked followup and wakes nobody "
            "until it can; 'held' lists these. action=land: "
            "'design_id' and 'unit' (a gate, or a unit whose followup is "
            "already closed), optional 'commit'; releases what waited. "
            "action=retry: 'design_id' and 'unit', optional 'note'; sends "
            "a unit whose last event is `failed` to its track again as a "
            "fresh request with the failure's reason and the unit's "
            "current text, and returns {ok, msg_id, retry_of}; refused, "
            "naming the unit's state, for a unit that has not failed. "
            "action=fail: 'design_id', 'unit', 'reason'; records a sent "
            "unit that has no message and no followup left as failed, so "
            "action=retry can send it; sends and releases nothing; refused "
            "as 'unit_has_files' while it is queued, ready, running or held. "
            "action=dispute: 'design_id', 'unit', 'unit_says', "
            "'design_says', 'would_differ'; the track working the unit "
            "stops it because its text and the design disagree: the unit's "
            "followup is held and the plan's owner is sent both passages. "
            "action=escalate: 'design_id', 'unit', 'question'; the owner "
            "records the originator question a dispute waits on. "
            "action=resolve: 'design_id', 'unit', 'way'; closes the open "
            "dispute and releases the unit; the track that raised it "
            "cannot run it. action=export: 'design_id', 'unit'; records "
            "what an `exported: true` unit delivers, so other plans may "
            "wait on it. action=revise-export: 'design_id', 'unit', "
            "'reason'; the only way to change that text: units of other "
            "plans that have not started are held, started ones get an "
            "addendum, their plan's owner is told. action=ack: "
            "'design_id' (the waiting plan), 'unit'; releases a unit held "
            "with a changed blocker. A refused request returns {ok: false, "
            "...} with the reason."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string",
                           "enum": ["status", "list", "check", "accept",
                                    "dispatch", "land", "draw", "dispute",
                                    "escalate", "resolve", "retry",
                                    "question", "fail", "export",
                                    "revise-export", "ack"],
                           "description": "Which operation to run."},
                "design_id": {"type": "string",
                              "description": "The scry id of the design that holds the plan block. Required for every action except list."},
                "unit": {"type": "string",
                         "description": "land: the unit or gate id, for example G1. dispute, escalate, resolve: the unit id, for example R4. retry: the id of the failed unit. fail: the id of the lost unit."},
                "reason": {"type": "string",
                           "description": "fail: why the unit is recorded as failed. revise-export: why the delivers text changes, at most 300 characters."},
                "commit": {"type": "string",
                           "description": "land: the commit on main, recorded on the event."},
                "dry_run": {"type": "boolean",
                            "description": "accept, dispatch: build every directive and send nothing. resolve: check and report; write and send nothing."},
                "unit_says": {"type": "string",
                              "description": "dispute: the passage of the unit text, quoted. At most 600 characters."},
                "design_says": {"type": "string",
                                "description": "dispute: the passage of the design or reference, quoted. At most 600 characters."},
                "would_differ": {"type": "string",
                                 "description": "dispute: one sentence on how the deliverable, interface or behavior differs under each reading. At most 300 characters."},
                "source": {"type": "string",
                           "description": "dispute: where the design passage is, a ref or a heading."},
                "partial": {"type": "boolean",
                            "description": "dispute: the disagreement was found after work began. Needs 'note'."},
                "note": {"type": "string",
                         "description": "dispute with partial: the branch or worktree, what is done and what is not landed. resolve: what changed, or why the unit text stands (required for way=unit-stands). retry: what is different this time; printed after the paragraph on the failure and before the unit's text."},
                "originator_owned": {"type": "string",
                                     "description": "dispute: a hint for the owner, which criterion makes this the originator's to decide."},
                "question": {"type": "integer",
                             "description": "escalate: the number of the question put to the originator. resolve with way=originator-answered: the answered question."},
                "way": {"type": "string",
                        "enum": ["unit-revised", "design-revised",
                                 "unit-stands", "originator-answered"],
                        "description": "resolve: how the dispute ends. For unit-revised and design-revised, commit the design and run action=dispatch first."},
                "effect": {"type": "string",
                           "enum": ["unit-revised", "design-revised",
                                    "unit-stands"],
                           "description": "resolve with way=originator-answered: what the answer means for the unit."},
                "ref_changed": {"type": "boolean",
                                "description": "resolve with way=design-revised: a reference changed, not the design file."},
                "only": {"type": "string",
                         "description": "accept, dispatch: unit ids, comma separated; the send is refused unless they are a whole connected group."},
            },
        },
    ),
    Tool(
        name="question",
        description=(
            "The question registry: the one allocator of question numbers "
            "and option letters. Same functions as `reflect question`; each "
            "action returns the JSON the CLI prints with --json. "
            "When a followup of yours waits on the originator, mint with "
            "'followup' (its file name; 'track' owns it), 'work' (finished "
            "or stopped) and 'criteria': the followup is blocked on the "
            "number and the originator gets one message ('act' "
            "dashboard-restart joins the one open restart request). "
            "action=mint: 'question' (one sentence ending in ?) with "
            "'options' (labels; letters are allocated, never chosen), or "
            "'questions' (a list of such objects, numbered together). "
            "Returns one {n, keys, options, existing, similar} per "
            "question; paste n and keys into the post. Pass 'request_id' so "
            "a retry does not mint twice. When the new question replaces an "
            "open one, pass 'supersedes' (their numbers): the same write "
            "withdraws them; do not withdraw them separately. mint refuses "
            "(no_context) a question whose 'context' cannot stand alone "
            "(empty, only links, only the question again, under 8 words); "
            "'no_context_needed' with the reason overrides. A question "
            "that names a mock, page, preview, document, design, report, "
            "file, image, video, scry id or URL is refused (no_link) "
            "unless 'context' holds an http(s) link; when nothing exists "
            "to link, pass 'no_link_needed' with the reason. action=show: 'ref' (a number, "
            "'question 599' or an option letter; omit to list the open "
            "questions) or 'find'; 'format' block returns the Entry 0024 "
            "text to post again. action=answer: 'tokens' as the originator "
            "typed them ('ak;d;qw'), or 'n' with 'keys' or 'text'; records "
            "the answer, releases the followups blocked on the question and "
            "sends the poser a decision; a token no open question holds "
            "comes back unresolved and nothing is recorded for it. "
            "'redeliver' (a question number) repeats failed delivery steps. "
            "action=withdraw: 'n' with 'reason' (withdrawn, pruned, "
            "superseded, moot, or dropped: the person will not have it done, "
            "and waiting followups are released). action=list: 'state', "
            "'limit', 'poser', 'kind', 'need_type', 'waiting', 'deferred'; "
            "'undelivered' true lists answers with no directive and no "
            "note recorded. mint also takes 'cares': the tracks the answer "
            "matters to; on the answer a reflect fork writes each a "
            "directive from the answer as given. action=watch: 'n' (and "
            "'track'): code sends that track a decision message when the "
            "question is answered. action=delivered: 'n' alone returns the "
            "delivery state of the answer; with 'no_action' (why nobody "
            "has to act) or 'clarification' (what was put back to the "
            "originator) it records that note, which marks the answer "
            "delivered. A directive is recorded against an answer by the "
            "track tool's send with 'question'. A request to do something "
            "is minted with 'kind' do (it gets Done, Drop, Defer, or "
            "Verified and Didn't work on need_type test) and 'body'. "
            "action=done: 'n' with 'evidence' or 'via' closes one marked "
            "done_by_evidence. action=defer: 'n' and 'until'; "
            "action=undefer: 'n'. 'n' may be 'item:<k>'. "
            "A refused request returns {error, message}. No question "
            "expires."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string",
                           "enum": ["mint", "show", "answer", "withdraw", "list",
                                    "watch", "delivered", "done", "defer",
                                    "undefer"],
                           "description": "Which operation to run."},
                "question": {"type": "string",
                             "description": "mint: the question, one sentence ending in ?"},
                "options": {"type": "array",
                            "items": {"type": "string", "description": "One option label."},
                            "description": "mint: option labels, in order; letters are allocated."},
                "rec": {"type": "string",
                        "description": "mint: the recommended option, its 0-based index or its label."},
                "context": {"type": "string",
                            "description": "mint: what the answer depends on, readable by someone who has seen nothing else, with dashboard links (cut at 2,000 characters)."},
                "topic": {"type": "string",
                          "description": "mint: a slug; an open question with the same topic is the same question."},
                "pin": {"type": "boolean",
                        "description": "mint: recorded with the question; nothing expires, so it changes nothing."},
                "cares": {"type": "array",
                          "items": {"type": "string", "description": "One track name."},
                          "description": "mint: the tracks the answer matters to. The answer is not delivered until each has a directive."},
                "track": {"type": "string",
                          "description": "watch: the track to tell (default: the calling wake's track)."},
                "kind": {"type": "string", "enum": ["decide", "do"],
                         "description": "mint and list: decide (the person says something, the default) or do (the person does something)."},
                "need_type": {"type": "string",
                              "enum": ["pick", "go-ahead", "info", "test", "key", "drop", "reminder"],
                              "description": "mint and list: what is needed."},
                "body": {"type": "string",
                         "description": "mint: the whole text for the card, any length."},
                "followup": {"type": "string",
                             "description": "mint: the followup file that waits; it is blocked on the number and the originator gets one message."},
                "work": {"type": "string", "enum": ["finished", "stopped"],
                         "description": "mint with followup: finished (only their OK, test or act is left) or stopped (the work cannot go on until they answer)."},
                "criteria": {"type": "string",
                             "description": "mint with followup: one line, what you will check when released."},
                "link": {"type": "array", "items": {"type": "string"},
                         "description": "mint with followup: links the originator opens."},
                "followup_track": {"type": "string"},
                "instance": {"type": "integer"},
                "done_by_evidence": {"type": "boolean",
                                     "description": "mint: a do request that whoever saw the act done may close."},
                "act": {"type": "string",
                        "description": "mint: the key of a shared act; the open request for it is returned."},
                "due": {"type": "string",
                        "description": "mint: YYYY-MM-DD, on a reminder."},
                "ask_id": {"type": "string",
                           "description": "mint: the /voice ask the question is posed for (your directive's ask_id), when no followup waits on the answer."},
                "outcome": {"type": "string", "enum": ["verified", "failed", "done"],
                            "description": "answer: on a do request, instead of a key."},
                "evidence": {"type": "string",
                             "description": "answer and done: what was seen."},
                "until": {"type": "string",
                          "description": "defer: a date and time with a timezone, within 366 days."},
                "waiting": {"type": "boolean",
                            "description": "list: with (or without) a followup that waits."},
                "deferred": {"type": "boolean",
                             "description": "list: deferred until later, or not."},
                "no_action": {"type": "string",
                              "description": "delivered: nobody has to act on this answer; say why in a sentence."},
                "clarification": {"type": "string",
                                  "description": "delivered: the answer was not an answer; say what was put back to the originator, with the new question's number."},
                "undelivered": {"type": "boolean",
                                "description": "list: only answers with no directive and no note recorded."},
                "supersedes": {"type": "array",
                               "items": {"type": "integer", "description": "One open question number."},
                               "description": "mint: the open questions this one replaces; each is withdrawn as superseded in the same write."},
                "no_link_needed": {"type": "string",
                                   "description": "mint: why a question that says page, preview, mock, file and the like has no link; recorded on the question."},
                "no_context_needed": {"type": "string",
                                      "description": "mint: why the question needs no context; recorded on the question."},
                "request_id": {"type": "string",
                               "description": "mint: a retry with the same id returns the first result and allocates nothing new."},
                "questions": {"type": "array",
                              "items": {"type": "object",
                                        "description": "One question: {q, context, options, rec, topic, refs, pin, cares, supersedes, no_link_needed, no_context_needed}."},
                              "description": "mint: several questions numbered in one call, instead of 'question'."},
                "ref": {"type": "string",
                        "description": "show: a number (599, 'question 599') or an option letter (ak); omit to list the open questions."},
                "find": {"type": "string",
                         "description": "show: questions whose text contains this."},
                "format": {"type": "string", "enum": ["json", "block", "spoken"],
                           "description": "show: block returns the Entry 0024 text to post again."},
                "limit": {"type": "integer",
                          "description": "show and list: most rows to return."},
                "reopen": {"type": "boolean",
                           "description": "show and answer: bring a withdrawn or pruned question back."},
                "tokens": {"type": "string",
                           "description": "answer: the originator's tokens as given, 'ak;d;qw' or 'adk'."},
                "n": {"type": ["integer", "string"],
                      "description": "answer, withdraw, done, defer and undefer: the question number, or item:<k>."},
                "keys": {"type": "array",
                         "items": {"type": "string", "description": "One option letter."},
                         "description": "answer, with n: the option letters chosen."},
                "text": {"type": "string",
                         "description": "answer, with n: a free-text answer."},
                "via": {"type": "string",
                        "description": "answer: where the answer came from (voice, chat, email, dashboard, cli)."},
                "note": {"type": "string",
                         "description": "answer: a note kept with the answer."},
                "change": {"type": "boolean",
                           "description": "answer: record a second answer to an answered question."},
                "followups": {"type": "string", "enum": ["release", "close", "none"],
                              "description": "answer: what to do with followups blocked on the question (default release)."},
                "redeliver": {"type": "integer",
                              "description": "answer: a question number; repeat the delivery steps that failed."},
                "reason": {"type": "string",
                           "description": "withdraw: withdrawn, pruned, superseded, moot or dropped."},
                "why": {"type": "string",
                        "description": "withdraw: one line saying why."},
                "superseded_by": {"type": "integer",
                                  "description": "withdraw: the question that replaces it."},
                "state": {"type": "string", "enum": ["open", "answered", "withdrawn", "all"],
                          "description": "list: which questions (default open)."},
                "poser": {"type": "string",
                          "description": "list: a track name, ask id or session id."},
            },
        },
    ),
    Tool(
        name="schedule",
        description=(
            "Inspect scheduled-task definitions across tracks. Read-only "
            "Phase 1 surface over agent/runtime/tracks/<track>/schedule/"
            "<id>.yaml files. "
            "action=list: enumerate all schedules (optionally filter to one "
            "track via 'track'). Returns {schedules, "
            "tracks_without_schedule, tracks_scanned}. "
            "action=show: detail a single schedule. Requires 'track'; 'id' "
            "is optional when the track has exactly one schedule. Returns "
            "{schedule: {...}}. "
            "action=next: top-N schedules sorted by next-fire ascending. "
            "Optional 'track' and 'limit' (default 5). "
            "Computed fields per record: cron / interval, last_fired_at, "
            "next_fire, time_since_last_fire, time_until_next_fire, "
            "recipient, description, enabled, valid, invalid_reason. "
            "A file the scheduler refuses (agent.lib.tick."
            "_load_and_validate_schedule raises) has valid=false, the "
            "scheduler's message in invalid_reason and null next_fire; "
            "action=next leaves it out and counts it in 'skipped'. A "
            "schedule with a check also has check, check_sentence, "
            "check_kinds, check_mode, once, fire_on, last_check_result, "
            "last_check_at, last_check_reason, check_errors, runner_alive "
            "and next_check. To run a check now use the command line: "
            "reflect schedule check <track> [<id>]."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["list", "show", "next"]},
                "track": {"type": "string", "description": "Filter to a single track (optional for list/next; required for show)"},
                "id": {"type": "string", "description": "Schedule id (optional for show when track has one schedule)"},
                "limit": {"type": "integer", "description": "next only: number of upcoming fires (default 5)"},
            },
        },
    ),
    Tool(
        name="docs",
        description=(
            "Read reflect documentation. "
            "action=list: list all available doc topics. "
            "action=read: read a specific doc by topic (requires topic). "
            "Topics are relative paths without .md extension (e.g. 'state', 'tracks', 'primitives/state')."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["read", "list"]},
                "topic": {"type": "string", "description": "Doc topic (required for action=read; e.g. 'state', 'tracks', 'primitives/state')"},
            },
        },
    ),
    Tool(
        name="report",
        description=(
            "Context concatenator for agents. Aggregates track artifacts and state into a "
            "single concatenated output. Replaces multi-step Bash loops with a one-shot call.\n"
            "action=read: gather and return the concatenated report.\n"
            "tracks: list[str] | str | None — track name(s) or glob patterns (None = all). "
            "Accepts list or comma-separated string.\n"
            "kinds: dict[str, int] | None — {kind: per_kind_limit} (None = all kinds). "
            "Recognised kinds: inbox, reports, followup, completed. Value 0 skips a kind.\n"
            "limit: default per-kind limit when not overridden per-kind (default 3).\n"
            "offset: skip N most recent before applying limit (default 0).\n"
            "since / until: ISO8601 or keyword (today, yesterday, now) — date-range filter.\n"
            "include_state: 'core' (default) | 'all' | 'none' — state file inclusion per track."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["read"], "description": "Operation (currently only 'read')"},
                "tracks": {
                    "description": "Track name(s) or glob patterns. list[str] or comma-separated str. None = all.",
                    "oneOf": [
                        {"type": "array", "items": {"type": "string"}},
                        {"type": "string"},
                        {"type": "null"},
                    ],
                },
                "kinds": {
                    "type": "object",
                    "description": "Per-kind limits: {kind: N}. N=0 skips the kind. null = all kinds.",
                    "additionalProperties": {"type": "integer"},
                    "nullable": True,
                },
                "limit": {"type": "integer", "description": "Default per-kind limit (default 3)"},
                "offset": {"type": "integer", "description": "Skip N most recent (default 0)"},
                "since": {"type": "string", "description": "ISO8601 or keyword (today, yesterday, now)"},
                "until": {"type": "string", "description": "ISO8601 or keyword (today, yesterday, now)"},
                "include_state": {
                    "type": "string",
                    "enum": ["core", "all", "none"],
                    "description": "State file inclusion (default: core)",
                },
            },
        },
    ),
    Tool(
        name="console",
        description=(
            "Manage the web dashboard (reflect-dash). "
            "Works with or without systemd: on systems with the reflect-dash "
            "systemd unit, delegates to systemctl; otherwise spawns reflect-dash "
            "directly (loopback, --no-login) and writes a pid file. "
            "action=status: show dashboard status. "
            "action=start: start the dashboard (127.0.0.1:8790 by default). "
            "action=stop: stop the dashboard. "
            "action=restart: restart the dashboard. "
            "action=url: return URLs {ok, public, local, ssh}; public is null "
            "when no tunnel secret is configured. "
            "All actions accept with_tunnel=true to include reflect-dash-tunnel "
            "(requires systemd unit; ignored by action=url). "
            "Service actions accept timeout (default 30s). "
            "XDG_RUNTIME_DIR is injected automatically. "
            "Note: 'reflect dashboard' (no subcommand) is the terminal TUI, "
            "not this web console."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["status", "start", "stop", "restart", "url"],
                },
                "with_tunnel": {
                    "type": "boolean",
                    "description": (
                        "Include reflect-dash-tunnel in the operation "
                        "(ignored by url). Default false."
                    ),
                },
                "timeout": {
                    "type": "integer",
                    "description": "Systemctl timeout in seconds (default 30).",
                },
            },
        },
    ),
    Tool(
        name="doctor",
        description=(
            "Run health checks against the reflect runtime. "
            "Returns a list of check results with status=PASS|WARN|ERROR and a message. "
            "No parameters required."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="reflect_doctor",
        description=(
            "Run health checks and return a structured JSON payload (FR19/DR20). "
            "Returns: {status, contract_version, per_track_health[], wedge_file_path, suggested_actions[]}. "
            "status is 'clean' | 'warnings' | 'wedged'. "
            "per_track_health is a list of {track, status, violations}. "
            "No parameters required."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    # ── Channels v2 (design.track-channels-v2~a528b513) ──────────────────────
    Tool(
        name="channel_post",
        description=(
            "Post a message to a channel (live board or topic channel). "
            "Channels are for live coordination only — short messages between "
            "tracks that are awake at the same time. "
            "Good posts: 'Starting X, do not duplicate.', "
            "'Blocked on Y until your doc lands.', "
            "'Doc is at agent/research/foo.md.' "
            "Bad posts: deliverables, findings, reports, or summaries of finished "
            "work — those go in files; work requests go to a track's inbox. "
            "A good post is a line or two; point to a file rather than copy content. "
            "If you have nothing to coordinate, post nothing — silence is correct. "
            "channel_id format: 'live/<track>' or 'topics/<slug>'. "
            "body: the post text, max 2 KB. "
            "heads_up: optional bool (default false). Set to true for time-sensitive "
            "posts that may affect other members' work — these get their own notice "
            "and are listed first in catch-up. "
            "Sender identity (track + instance) is read from the wake lock (C7); "
            "the caller cannot override it. "
            "Returns {at: ISO timestamp} on success."
        ),
        inputSchema={
            "type": "object",
            "required": ["channel_id", "body"],
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Channel to post to: 'live/<track>' or 'topics/<slug>'.",
                },
                "body": {
                    "type": "string",
                    "description": "Post body text. Max 2 KB UTF-8.",
                },
                "heads_up": {
                    "type": "boolean",
                    "description": "Mark as heads-up (time-sensitive). Default false.",
                },
            },
        },
    ),
    Tool(
        name="channel_read",
        description=(
            "Read posts from a channel. "
            "channel_id format: 'live/<track>' or 'topics/<slug>'. "
            "since: optional ISO timestamp — only posts at or after this timestamp. "
            "limit: max posts to return (default 20, max 100). "
            "Returns {posts: list} with each post carrying at, from, body, heads_up. "
            "A post with from.track='originator' carries the same weight as an "
            "inbox message: do what it asks, or file a followup before the wake ends."
        ),
        inputSchema={
            "type": "object",
            "required": ["channel_id"],
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Channel to read: 'live/<track>' or 'topics/<slug>'.",
                },
                "since": {
                    "type": ["string", "null"],
                    "description": "ISO timestamp lower bound (e.g. '2026-12-12T07-00-00Z').",
                },
                "limit": {
                    "type": "integer",
                    "description": "Max posts to return. Default 20, max 100.",
                },
            },
        },
    ),
    Tool(
        name="channel_create",
        description=(
            "Create a new topic channel for live coordination between tracks. "
            "Name the channel after the coordination goal, not a deliverable — "
            "e.g. 'handoff-iris-worktree' or 'unblock-research-sprint', "
            "not 'iris-results' or 'research-output'. "
            "Set purpose= to record in one line what live information tracks "
            "share here (e.g. 'coordinate worktree handoff for iris-v2'). "
            "slug: short kebab-case identifier; it starts with a letter or "
            "digit and holds only letters, digits, '.', '_' and '-', with "
            "no '..'. "
            "name: human-readable channel name. "
            "members: optional list of track names to seed membership. "
            "Creator is auto-added to members. "
            "Returns {channel_id: 'topics/<slug>'} on success."
        ),
        inputSchema={
            "type": "object",
            "required": ["slug", "name"],
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Kebab-case channel identifier. It starts with "
                    "a letter or digit and holds only letters, digits, '.', '_' "
                    "and '-', with no '..'.",
                },
                "name": {
                    "type": "string",
                    "description": "Human-readable channel name — name it after the "
                    "coordination goal, not a deliverable.",
                },
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Track names to seed as initial members.",
                },
                "purpose": {
                    "type": "string",
                    "description": "One-line description of the live coordination goal "
                    "(e.g. 'coordinate worktree handoff for iris-v2'). "
                    "Not a deliverable description.",
                },
            },
        },
    ),
    Tool(
        name="channel_close",
        description=(
            "Close or reopen a topic channel. "
            "action='close': sets closed_at (idempotent). "
            "action='reopen': clears closed_at (caller must be in members). "
            "Live boards cannot be closed. Post history is always kept (Entry 0018)."
        ),
        inputSchema={
            "type": "object",
            "required": ["channel_id"],
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Topic channel to close/reopen: 'topics/<slug>'.",
                },
                "action": {
                    "type": "string",
                    "enum": ["close", "reopen"],
                    "description": "close (default) or reopen.",
                },
            },
        },
    ),
    Tool(
        name="channel_members",
        description=(
            "Manage or query topic channel membership. "
            "action='list': return current members. "
            "action='join': add calling track to members. "
            "action='leave': remove calling track from members. "
            "Live boards always return ok; join/leave are no-ops (membership is implicit)."
        ),
        inputSchema={
            "type": "object",
            "required": ["channel_id"],
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Channel: 'live/<track>' or 'topics/<slug>'.",
                },
                "action": {
                    "type": "string",
                    "enum": ["list", "join", "leave"],
                    "description": "list (default), join, or leave.",
                },
            },
        },
    ),
    # ── Labs (per-install feature toggles) ───────────────────────────────────
    Tool(
        name="lab",
        description=(
            "Manage per-install feature toggles (labs) without opening a "
            "terminal. Users can enable or disable labs directly from their "
            "Claude session. "
            "action=list: list all available labs with their current state "
            "(name, description, enabled). "
            "action=status: get detailed status for one lab (requires lab). "
            "action=enable: turn a lab on (requires lab). "
            "action=disable: turn a lab off (requires lab). "
            "Available labs: telemetry (anonymous usage telemetry; "
            "see reflecttech.ai/telemetry for details)."
        ),
        inputSchema={
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["list", "status", "enable", "disable"],
                    "description": "Operation to perform.",
                },
                "lab": {
                    "type": "string",
                    "description": (
                        "Lab name (required for status, enable, disable). "
                        "Currently available: 'telemetry'."
                    ),
                },
            },
        },
    ),
]


# ── Tool handlers ─────────────────────────────────────────────────────────────


def _text(data: Any) -> list[TextContent]:
    """Serialize data to a single TextContent JSON block."""
    return [TextContent(type="text", text=json.dumps(data, indent=2))]


async def _on_list_tools(ctx, params) -> ListToolsResult:
    return ListToolsResult(tools=TOOLS)


async def _call_tool_body(name: str, arguments: dict) -> list[TextContent]:
    """Inner implementation — returns list[TextContent], wrapped by _on_call_tool."""
    action = arguments.get("action", "")

    # ── track ────────────────────────────────────────────────────────
    if name == "track":
        if action == "list":
            names = list_tracks()
            rows = []
            for n in names:
                s = get_track_state(n)
                if "error" not in s:
                    rows.append({
                        "name": s["name"],
                        "state": s["state"],
                        "last_wake": s["last_wake_fmt"],
                        "unread_count": s["unread_count"],
                    })
            return _text(rows)

        elif action == "status":
            # spec.reflect-track-status-cli FR3/FR5/FR8: in-process delegation
            # to agent.runtime.track_status. With no field args → get;
            # with at least one of focus/plan/blocked present → set.
            track = arguments.get("track")
            if not track:
                return _text({
                    "ok": False,
                    "error": "argument",
                    "message": "track required for status",
                })
            from agent.runtime.track_status import (
                set_status,
                get_status,
                _UNSET,
                TrackNotFoundError,
                InvalidStatusValueError,
            )

            focus_present = "focus" in arguments
            plan_present = "plan" in arguments
            blocked_present = "blocked" in arguments
            any_set = focus_present or plan_present or blocked_present

            try:
                if any_set:
                    kwargs: dict = {}
                    if focus_present:
                        kwargs["focus"] = arguments["focus"]
                    if plan_present:
                        kwargs["plan"] = arguments["plan"]
                    if blocked_present:
                        kwargs["blocked"] = arguments["blocked"]
                    snap = set_status(track, **kwargs)
                else:
                    snap = get_status(track)
            except TrackNotFoundError as exc:
                return _text({
                    "ok": False,
                    "error": "track_not_found",
                    "message": str(exc),
                })
            except InvalidStatusValueError as exc:
                return _text({
                    "ok": False,
                    "error": "validation_error",
                    "message": str(exc),
                })
            except OSError as exc:
                return _text({
                    "ok": False,
                    "error": "write_error",
                    "message": str(exc),
                })

            return _text({
                "ok": True,
                "track": snap.get("track", track),
                "focus": snap.get("focus"),
                "plan": snap.get("plan"),
                "blocked_on": snap.get("blocked_on"),
                "schema_version": snap.get("schema_version", 3),
            })

        elif action == "send":
            track = arguments.get("track")
            message = arguments.get("message")
            if not track or not message:
                return _text({"error": "track and message required for send"})
            subject = arguments.get("subject")
            _explicit_sender = arguments.get("sender")
            if _explicit_sender is None:
                _rt = os.environ.get("REFLECT_TRACK", "")
                sender = _rt if (_rt and _rt not in ("main", "")) else "originator"
            else:
                sender = _explicit_sender
                if sender == "originator":
                    _rt = os.environ.get("REFLECT_TRACK", "")
                    if _rt and _rt not in ("main", ""):
                        import logging as _lg
                        _lg.getLogger("reflect.mcp.track").warning(
                            "sender explicitly 'originator' inside track wake %r — did you mean the track?", _rt)
            addendum = arguments.get("addendum") or None
            kind = arguments.get("kind") or ("request" if addendum else "report")
            project = arguments.get("project")
            in_reply_to = arguments.get("in_reply_to") or None
            summary = arguments.get("summary") or None
            extra = {"project": project} if project is not None else None
            if not (arguments.get("resend_answer") or arguments.get("plan_id")):
                from agent.lib.question_delivery import resend_refusal  # noqa: PLC0415
                refusal = resend_refusal(
                    track, kind, sender, subject or "", message,
                    question=arguments.get("question") or None,
                    in_reply_to=addendum or in_reply_to)
                if refusal:
                    return _text({
                        "ok": False,
                        "message": f"Send refused: {refusal} No file written.",
                        "violations": [{"code": "answer_already_delivered",
                                        "field": "question",
                                        "message": refusal}],
                    })
            return _text(send_to_track(
                track,
                message,
                sender=sender,
                kind=kind,
                subject=subject,
                summary=summary,
                extra_frontmatter=extra,
                in_reply_to=in_reply_to,
                addendum=addendum,
                ask_id=arguments.get("ask_id") or None,
                plan=arguments.get("plan_id") or None,
                unit=arguments.get("unit") or None,
                question=arguments.get("question") or None,
                waiting_on=arguments.get("waiting_on") or None,
            ))

        elif action == "logs":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for logs"})
            return _text(get_track_logs(track))

        return _text({"error": f"unknown action: {action}"})

    # ── track_admin ──────────────────────────────────────────────────
    elif name == "track_admin":
        track = arguments.get("track")
        if not track:
            return _text({"error": "track required"})

        if action == "create":
            template = arguments.get("template", "blank")
            return _text(create_track(track, template=template))

        elif action == "enable":
            return _text(enable_track(track))

        elif action == "disable":
            return _text(disable_track(track))

        elif action == "interrupt":
            message = arguments.get("message")
            if not message:
                return _text({"error": "message required for interrupt"})
            return _text(interrupt_track(
                track,
                message,
                instance=arguments.get("instance"),
                in_reply_to=arguments.get("in_reply_to"),
            ))

        return _text({"error": f"unknown action: {action}"})

    # ── project ──────────────────────────────────────────────────────
    elif name == "project":
        if action == "list":
            return _text(list_projects())

        elif action == "link":
            path = arguments.get("path")
            if not path:
                return _text({"error": "path required for link"})
            return _text(link_project(path))

        elif action == "unlink":
            proj_name = arguments.get("name")
            if not proj_name:
                return _text({"error": "name required for unlink"})
            return _text(unlink_project(proj_name))

        return _text({"error": f"unknown action: {action}"})

    # ── wake ─────────────────────────────────────────────────────────
    elif name == "wake":
        if action == "status":
            return _text(list_running_wakes())

        elif action == "history":
            track = arguments.get("track")
            limit = int(arguments.get("limit", 20))
            return _text(get_wake_history(track=track, limit=limit))

        elif action == "start":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for start"})
            return _text(start_wake(track))

        elif action == "stop":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for stop"})
            return _text(stop_wake(track))

        elif action == "pause":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for pause"})
            return _text(pause_wake(track))

        elif action == "resume":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for resume"})
            return _text(resume_wake(track))

        elif action == "await":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for await"})
            timeout_secs = arguments.get("timeout_secs")
            if timeout_secs is not None:
                timeout_secs = int(timeout_secs)
            next_wake = bool(arguments.get("next", False))
            return _text(await_wake(track, timeout_secs=timeout_secs, next_wake=next_wake))

        return _text({"error": f"unknown action: {action}"})

    # ── inbox ────────────────────────────────────────────────────────
    elif name == "inbox":
        if action == "list":
            track = arguments.get("track")
            return _text(list_inbox(track=track))

        elif action == "peek":
            track = arguments.get("track")
            filename = arguments.get("filename")
            if not track or not filename:
                return _text({"error": "track and filename required for peek"})
            return _text(peek_inbox(track, filename))

        elif action == "timeline":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for timeline"})
            pending_only = bool(arguments.get("pending_only", False))
            limit = int(arguments.get("limit", 50))
            since = arguments.get("since")
            return _text(inbox_timeline(track=track, pending_only=pending_only, limit=limit, since=since))

        elif action == "consume":
            track = arguments.get("track")
            if not track:
                return _text({"error": "track required for consume"})
            try:
                return _text(consume_inbox(
                    track=track,
                    file=arguments.get("file"),
                    all=bool(arguments.get("all", False)),
                    before=arguments.get("before"),
                    from_=arguments.get("from_"),
                    id=arguments.get("id"),
                    dry_run=bool(arguments.get("dry_run", False)),
                ))
            except ConsumeArgError as e:
                return _text({"error": str(e)})

        elif action == "needs-reply":
            limit = int(arguments.get("limit", 50))
            return _text(list_inbox_needs_reply(limit=limit))

        return _text({"error": f"unknown action: {action}"})

    # ── followup ─────────────────────────────────────────────────────
    elif name == "followup":
        track = arguments.get("track")
        raw_inst = arguments.get("instance")
        inst: Optional[int] = int(raw_inst) if raw_inst is not None else None
        if action == "block":
            fname = arguments.get("name")
            if not fname:
                return _text({"ok": False, "error": "argument", "message": "name required for block"})
            waiting_on = arguments.get("waiting_on") or None
            if waiting_on is not None and not isinstance(waiting_on, (str, list)):
                return _text({"ok": False, "error": "argument",
                              "message": "waiting_on must be a string or an array of strings"})
            return _text(block_followup(fname, track=track, instance=inst, waiting_on=waiting_on,
                                        questions=arguments.get("question"),
                                        needs=arguments.get("needs"),
                                        work=arguments.get("work"),
                                        criteria=arguments.get("criteria")))

        elif action == "unblock":
            fname = arguments.get("name")
            if not fname:
                return _text({"ok": False, "error": "argument", "message": "name required for unblock"})
            return _text(unblock_followup(
                fname, track=track, instance=inst,
                reason=arguments.get("reason") or None,
                evidence=arguments.get("evidence") or None,
            ))

        elif action == "close":
            fname = arguments.get("name")
            if not fname:
                return _text({"ok": False, "error": "argument", "message": "name required for close"})
            waive = bool(arguments.get("waive", False))
            failed = arguments.get("failed")
            return _text(close_followup(
                fname, track=track, instance=inst, waive=waive,
                landed=bool(arguments.get("landed", False)),
                failed=failed if isinstance(failed, str) else None,
                commit=arguments.get("commit") or None))

        elif action == "list":
            use_all = bool(arguments.get("all", True if not track else False))
            if use_all:
                wo_filter = arguments.get("waiting_on") or None
                if isinstance(wo_filter, list):
                    if len(wo_filter) > 1:
                        return _text({"ok": False, "error": "argument",
                                      "message": "list: waiting_on filters on one entry"})
                    wo_filter = str(wo_filter[0]) if wo_filter else None
                q_filter = arguments.get("question")
                if isinstance(q_filter, list):
                    if len(q_filter) > 1:
                        return _text({"ok": False, "error": "argument",
                                      "message": "list: question filters on one number"})
                    q_filter = q_filter[0] if q_filter else None
                return _text(list_followups_all(
                    waiting_on=wo_filter,
                    state=arguments.get("state") or None,
                    include_paused=bool(arguments.get("include_paused", False)),
                    question=int(q_filter) if q_filter is not None else None,
                ))
            return _text(list_followups(track=track))

        elif action == "answered":
            q = arguments.get("question")
            if isinstance(q, list):
                q = q[0] if len(q) == 1 else None
            if q is None:
                return _text({"ok": False, "error": "argument",
                              "message": "answered: question (one number) required"})
            return _text(answered_question(
                q, mode=arguments.get("mode") or "",
                note=arguments.get("note") or "",
                dry_run=bool(arguments.get("dry_run", False)),
            ))

        return _text({"ok": False, "error": "argument", "message": f"unknown action: {action}"})

    # ── action_item ──────────────────────────────────────────────────
    elif name == "action_item":
        from agent.cli.ops.action_item import dispatch as _ai_dispatch
        return _text(_ai_dispatch(action, dict(arguments)))

    # ── plan ─────────────────────────────────────────────────────────
    elif name == "plan":
        from agent.cli.ops.plan import dispatch as _plan_dispatch
        return _text(_plan_dispatch(action, dict(arguments)))

    # ── draft ────────────────────────────────────────────────────────
    elif name == "draft":
        from agent.cli.draft import dispatch as _draft_dispatch
        return _text(_draft_dispatch(action, dict(arguments)))

    # ── question ─────────────────────────────────────────────────────
    elif name == "question":
        from agent.cli.ops.question import dispatch as _q_dispatch
        return _text(_q_dispatch(action, dict(arguments)))

    # ── schedule ─────────────────────────────────────────────────────
    elif name == "schedule":
        track = arguments.get("track")
        if action == "list":
            return _text(list_schedules(track=track))
        elif action == "show":
            if not track:
                return _text({"error": "track required for action=show"})
            return _text(show_schedule(track, arguments.get("id")))
        elif action == "next":
            limit = int(arguments.get("limit", 5) or 5)
            return _text(next_schedules(track=track, limit=limit))
        return _text({"error": f"unknown action: {action}"})

    # ── docs ─────────────────────────────────────────────────────────
    elif name == "docs":
        if action == "list":
            return _text({"available": list_docs()})

        elif action == "read":
            topic = arguments.get("topic")
            if not topic:
                return _text({"error": "topic required for action=read", "available": list_docs()})
            return _text(read_doc(topic))

        return _text({"error": f"unknown action: {action}"})

    # ── report ───────────────────────────────────────────────────────
    elif name == "report":
        if action != "read":
            return _text({"error": f"unknown action: {action}"})

        # Parse tracks — accept list, comma-separated str, or None.
        raw_tracks = arguments.get("tracks")
        if raw_tracks is None:
            tracks_list = None
        elif isinstance(raw_tracks, list):
            tracks_list = raw_tracks
        else:
            tracks_list = [t.strip() for t in str(raw_tracks).split(",") if t.strip()]

        # kinds comes in as dict or None.
        kinds_raw = arguments.get("kinds")
        if kinds_raw is not None:
            kinds_dict = {k: int(v) for k, v in kinds_raw.items()}
        else:
            kinds_dict = None

        limit = int(arguments.get("limit", 3))
        offset = int(arguments.get("offset", 0))
        since = arguments.get("since")
        until = arguments.get("until")
        include_state = arguments.get("include_state", "core") or "core"

        result = gather_report(
            tracks=tracks_list,
            kinds=kinds_dict,
            limit=limit,
            offset=offset,
            since=since,
            until=until,
            include_state=include_state,
        )
        return [TextContent(type="text", text=result)]

    # ── console ──────────────────────────────────────────────────────
    elif name == "console":
        with_tunnel = bool(arguments.get("with_tunnel", False))
        timeout = int(arguments.get("timeout", 30))

        if action == "status":
            return _text(console_status(with_tunnel=with_tunnel, timeout=timeout))

        elif action == "start":
            return _text(console_start(with_tunnel=with_tunnel, timeout=timeout))

        elif action == "stop":
            return _text(console_stop(with_tunnel=with_tunnel, timeout=timeout))

        elif action == "restart":
            return _text(console_restart(with_tunnel=with_tunnel, timeout=timeout))

        elif action == "url":
            return _text(console_url())

        return _text({"error": f"unknown action: {action}"})

    # ── doctor ───────────────────────────────────────────────────────
    elif name == "doctor":
        return _text(run_checks())

    # ── reflect_doctor (structured payload, FR19/DR20) ───────────────
    elif name == "reflect_doctor":
        return _text(run_doctor_structured())

    # ── cost ─────────────────────────────────────────────────────────
    elif name == "cost":
        by_track = bool(arguments.get("by_track", False))
        since = arguments.get("since")
        try:
            return _text(get_cost_summary(by_track=by_track, since=since))
        except ValueError as exc:
            return _text({"error": str(exc)})

    # ── channel_post ─────────────────────────────────────────────────
    elif name == "channel_post":
        from agent.lib.channels import channel_post as _channel_post
        channel_id = arguments.get("channel_id", "")
        body = arguments.get("body", "")
        heads_up = bool(arguments.get("heads_up", False))
        if not channel_id or not body:
            return _text({"ok": False, "error": "channel_id and body required"})
        try:
            at = _channel_post(channel_id, body, heads_up=heads_up)
            return _text({"ok": True, "at": at, "channel_id": channel_id})
        except Exception as exc:
            return _text({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    # ── channel_read ─────────────────────────────────────────────────
    elif name == "channel_read":
        from agent.lib.channels import channel_read as _channel_read
        channel_id = arguments.get("channel_id", "")
        since = arguments.get("since") or None
        limit = int(arguments.get("limit", 20))
        if not channel_id:
            return _text({"ok": False, "error": "channel_id required"})
        try:
            posts = _channel_read(channel_id, since=since, limit=limit)
            return _text({"ok": True, "channel_id": channel_id, "count": len(posts), "posts": posts})
        except Exception as exc:
            return _text({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    # ── channel_create ───────────────────────────────────────────────
    elif name == "channel_create":
        from agent.lib.channels import channel_create as _channel_create
        slug = arguments.get("slug", "")
        name_arg = arguments.get("name", "")
        members = arguments.get("members") or []
        purpose = arguments.get("purpose") or None
        if not slug or not name_arg:
            return _text({"ok": False, "error": "slug and name required"})
        try:
            channel_id = _channel_create(slug, name_arg, members=members, purpose=purpose)
            return _text({"ok": True, "channel_id": channel_id})
        except Exception as exc:
            return _text({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    # ── channel_close ─────────────────────────────────────────────────
    elif name == "channel_close":
        from agent.lib.channels import channel_close as _channel_close
        channel_id = arguments.get("channel_id", "")
        close_action = arguments.get("action", "close")
        if not channel_id:
            return _text({"ok": False, "error": "channel_id required"})
        try:
            return _text(_channel_close(channel_id, action=close_action))
        except Exception as exc:
            return _text({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    # ── channel_members ───────────────────────────────────────────────
    elif name == "channel_members":
        from agent.lib.channels import channel_members as _channel_members
        channel_id = arguments.get("channel_id", "")
        mem_action = arguments.get("action", "list")
        if not channel_id:
            return _text({"ok": False, "error": "channel_id required"})
        try:
            return _text(_channel_members(channel_id, action=mem_action))
        except Exception as exc:
            return _text({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    # ── lab ──────────────────────────────────────────────────────────
    elif name == "lab":
        lab_name = arguments.get("lab", "")

        if action == "list":
            return _text(list_labs())

        elif action == "status":
            if not lab_name:
                return _text({"ok": False, "error": "'lab' required for action=status"})
            try:
                return _text(get_lab_status(lab_name))
            except LabNotFoundError as exc:
                return _text({"ok": False, "error": str(exc)})

        elif action == "enable":
            if not lab_name:
                return _text({"ok": False, "error": "'lab' required for action=enable"})
            try:
                return _text(enable_lab(lab_name))
            except LabNotFoundError as exc:
                return _text({"ok": False, "error": str(exc)})

        elif action == "disable":
            if not lab_name:
                return _text({"ok": False, "error": "'lab' required for action=disable"})
            try:
                return _text(disable_lab(lab_name))
            except LabNotFoundError as exc:
                return _text({"ok": False, "error": str(exc)})

        return _text({"error": f"unknown action: {action}"})

    return _text({"error": f"unknown tool: {name}"})


async def _on_call_tool(ctx, params: CallToolRequestParams) -> CallToolResult:
    # Telemetry: show disclosure on the first tool call when notice hasn't
    # been shown via any terminal entry point yet.  MCP-only users never see
    # the terminal notice; we surface it as a TextContent item prepended to
    # the first tool response.  Subsequent calls return nothing here because
    # capture_notice_for_mcp() returns None once notice_shown_at is set.
    notice_prefix: list[TextContent] = []
    try:
        from agent.lib.telemetry import capture_notice_for_mcp
        notice_text = capture_notice_for_mcp()
        if notice_text:
            notice_prefix = [TextContent(type="text", text=notice_text)]
    except Exception:  # noqa: BLE001
        pass

    content = await _call_tool_body(params.name, params.arguments or {})
    return CallToolResult(content=notice_prefix + content)


# ── Server instance ───────────────────────────────────────────────────────────

server = Server(
    "reflect",
    on_list_tools=_on_list_tools,
    on_call_tool=_on_call_tool,
)


# ── Entry point ───────────────────────────────────────────────────────────────


def main() -> None:
    """Run the reflect management MCP server over stdio."""
    # Telemetry: record command count at startup.
    # The disclosure notice is shown on the first tool call via
    # capture_notice_for_mcp() in _on_call_tool — it is returned as a
    # TextContent item, never printed to stdout (which would corrupt JSON-RPC).
    try:
        from agent.lib.telemetry import record_command
        record_command("reflect-manage")
    except Exception:  # noqa: BLE001
        pass

    async def _run():
        async with stdio_server() as (read_stream, write_stream):
            init_options = server.create_initialization_options()
            await server.run(read_stream, write_stream, init_options)

    asyncio.run(_run())


if __name__ == "__main__":
    main()
