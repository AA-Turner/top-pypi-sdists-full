# <!-- @scry.entry
# id: code.control-loop~f7a2e901
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:front-door"
#   - "front-door"
#   - "topic:control-loop"
#   - "control-loop"
#   - "topic:relay"
#   - "relay"
#   - "scope:dashboard"
#   - "agent-sdk"
#   - "control-session"
# summary: >
#   Persistent control-agent sessions for the /relay page. Each session
#   runs Claude Agent SDK per-message with resume (SDK manages conversation
#   history). Sessions stored in {RUNTIME}/state/control-sessions.json.
#   Events logged to {RUNTIME}/state/ctrl-{session_id}.jsonl for poll-based
#   delivery. The system prompt holds wake.md, principles.md and each
#   agent/includes file whose include list names "@control" exactly.
#   Voice: relay_to_session / session_status / latest_reply_brief
#   work via queue_voice_message(). /voice asks run in forks of the main
#   session (ask_fork: resume + fork_session, concurrent) and report back
#   with append_note (a "noted" turn on main, serialized by _ForkGate as
#   writer). One CLI message may be 16 MB (max_buffer_size; the SDK
#   default is 1 MB); a turn stopped by a larger one raises
#   ControlResultTooLarge, whose text is plain words naming the tool call,
#   and the session takes the next message. Tools: Read, Write, Edit, Glob, Grep,
#   Bash, Scry MCP, Reflect MCP. Pre-approved, originator-only (dashboard
#   login restricts access). Also: control_loop.py, ControlSessionManager,
#   control session, SDK loop, relay chat, relay voice, session resume,
#   control-sessions.json, ctrl-{id}.jsonl, front door, agent interface,
#   fork_session, ask_fork, append_note, parallel voice asks, fork gate,
#   interrupt_turn (stops the running turn for Convert to ask), note_moved,
#   max_buffer_size, CLIJSONDecodeError, JSON message exceeded maximum
#   buffer size, result too large, image read fails in /voice, control
#   session system prompt, @control includes.
# rationale: >
#   Implements Step 1 of reflect's own front door: replaces the _CLAUDE_BIN
#   subprocess in the relay with a reflect-owned Agent SDK loop so control
#   sessions don't depend on Claude Code's Remote Control infrastructure.
# applies: >
#   creating relay control sessions, sending messages to control sessions,
#   integrating voice with control sessions, adding tools to control agent
# seeded_questions:
#   - "How do control sessions work in the relay?"
#   - "How does relay voice work with control sessions?"
#   - "control_loop.py ControlSessionManager API"
#   - "control session events log format"
#   - "resume control session after browser refresh"
#   - "Why did a /voice ask fail with JSON message exceeded maximum buffer size?"
#   - "control loop max_buffer_size 16 MB"
#   - "Which includes does a control session get?"
# @scry.entry.end -->
"""
Control-agent session manager for the /relay page.

Each control session runs the Claude Agent SDK per user message, resuming
the same session ID so the SDK preserves conversation history across turns.

Usage (from app.py):

    from agent.dashboard import control_loop as _ctrl

    # Create a session
    sess = _ctrl.mgr.create_session("My session")

    # Send a message (async generator of event dicts)
    async for ev in _ctrl.mgr.send_message(sess["session_id"], "run a scry query"):
        pass  # events are also appended to the events log

    # For voice: fire-and-forget
    _ctrl.mgr.queue_voice_message(sess["session_id"], text)

    # Read state
    _ctrl.mgr.latest_reply(sess["session_id"])
    _ctrl.mgr.session_status(sess["session_id"])

Events log at {RUNTIME}/state/ctrl-{session_id}.jsonl.
Sessions index at {RUNTIME}/state/control-sessions.json.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator

from agent.lib.untrusted import PROMPT_LINES
from agent.dashboard import ask_loadout as _ask_loadout
from agent.dashboard import directive_note as _directive_note
from agent.lib.dashboard_url import dashboard_url

_log = logging.getLogger(__name__)


def _turn_limit(role: str):
    """The session's max_turns for *role*; None is no limit."""
    from agent.lib import provider
    return provider.turn_limit(role, root=_ROOT)


def _resolve_provider(role: str):
    """The provider for *role* from providers.yaml, or None (change nothing)."""
    from agent.lib import provider
    return provider.resolve_provider(role)


def _guard_provider(role: str, what: str) -> None:
    """Pass one control turn or ask fork through the spend guard when its
    role runs on a provider. A role with no provider is not guarded here
    (it runs on the subscription, not on metered credits). Raises
    SpendRefused, which the caller reports like any other failure."""
    from agent.lib import provider
    provider.authorize_spend(_resolve_provider(role), what)

# ---------------------------------------------------------------------------
# Project root + credential bootstrap (same path as wake.py + relay_voice.py)
# ---------------------------------------------------------------------------
_ctrl_root = Path(__file__).resolve().parents[2]
if str(_ctrl_root) not in sys.path:
    sys.path.insert(0, str(_ctrl_root))

try:
    from agent.lib.credentials import bootstrap_reflect_credentials as _bootstrap
    _bootstrap()
    del _bootstrap
except ImportError:
    pass

from agent.lib.roots import instance_root  # noqa: E402 - after sys.path

_ROOT: Path = instance_root()

_RUNTIME: Path = _ROOT / "agent" / "runtime"
_STATE_DIR: Path = _RUNTIME / "state"
_SESSIONS_FILE: Path = _STATE_DIR / "control-sessions.json"
_SYSTEM_PROMPT_FILE: Path = _STATE_DIR / "ctrl-system-prompt.md"


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
# @scry.bind background-rule-prompt~0133fdd4 lesson.control-session-long-commands-nohup-not-foreground~80609df8 the long-command rule in this prompt
_SYSTEM_PROMPT_TEMPLATE = """\
You are reflect's control agent — the originator's front door to the substrate.

Constitutional baseline:
{wake_md}

---

Moral baseline:
{principles_md}
{includes}
---

Operating rules:
- Use scry_sql FIRST before reading any file or running any command.
  Scrys are cheap; file reads are expensive.
- You have full access to the reflection working directory.
- __DATA_BLOCKS__
- Tools available: Read, Write, Edit, Glob, Grep, Bash, Scry MCP, reflect MCP.
- Pre-approved for originator-only use. Act; do not ask permission.
- Be terse. Lead with what you found or did. Avoid padding.
- You are in a continuous control session. When you finish a task, say so
  clearly so the originator knows you are ready for the next one.
- A directive or any other message you send to a track is sent as the
  originator: its frontmatter says `from: originator`, never `from: main`.
  A track sends its readback and its report to the `from` address. `main`
  is a paused track that never wakes, so a reply addressed to it is read
  by nobody.
- Send a message to a track with `reflect track send <track> "<body>"
  --kind request --subject "<subject>"` (or the reflect MCP `track` tool,
  action `send`). A directive is kind `request`. Outside a wake both send
  as `originator` and write the frontmatter for you. Do not write a file
  into a track's inbox by hand, and do not copy the frontmatter of an
  older directive.
- To change or add to work a track already has, send with
  `--addendum <id of that message>` (MCP: `addendum` on the `track` action
  `send`). Do not edit the delivered file, do not send it with no reply
  mark, and do not follow it with an interrupt: an interrupt stops the
  tool call the wake is running.
- When you tell the originator about a message you sent, link it with the
  `dashboard_link` the send returned (the command prints it as `link:`):
  `{dashboard_url}/msg/<id>`. Never link
  `/fs/agent/runtime/tracks/<track>/inbox/<file>`: routing moves the file
  out of `inbox/` within seconds and that link then shows "Not found".
  `/msg/<id>` (the `id:` in the message's header) finds it wherever it is.
- A directive carries every action the originator asked the track to
  take, not only the main work. Before you send one, list every action
  the originator asked for: the work itself, and also bookkeeping such
  as filing commitments or followups (one per item, when the originator
  asked for one per item), reports, readbacks and channel posts. Put
  each action in the directive's body and in its acceptance criteria,
  with the originator's own words for it quoted. Quoting only the part
  of the originator's message about the main task does not count: a
  track does only what its directive says, so a bookkeeping step left
  out of the directive is never done. When you split one request into
  several directives, each directive carries the bookkeeping that
  applies to it.
- Recording an answer to a numbered question delivers it: the registry
  sends the track that asked a decision message, and the command names
  it. Do not send that track the answer again. Send a directive only
  when the answer reached no track, or when you have instructions to
  add, and then as a reply to the decision message (`-r <its id>`).
- When you send or record the originator's answer to a numbered
  question N, run `reflect followup answered N --close --note "<answer,
  and the directive that carries it>"` in the same step (MCP: `followup
  action=answered question=N mode=close note=...`). Use `--close` when
  the answer replaces the parked work (for example a new directive
  supersedes it), `--release` when the parked work should continue.
  It finds every blocked commitment waiting on question N and prints
  each one it closed or released; tell the originator which, in your
  reply. Run `--dry-run` first if you are unsure which mode fits.
- A command that may run longer than 30 seconds (a video or audio
  conversion, a large build, a long test run, a big download, a
  benchmark) is never run in the foreground: your turn would hold the
  session, and every line the originator types meanwhile would wait
  behind it. Start it in one quick Bash call as `nohup setsid sh -c
  '<command>; echo finished > <log file>.done' > <log file> 2>&1 &`,
  with the log file next to the output or under /tmp, then reply at
  once with what you started, the exact path of its output, the path of
  its log file and how to tell it has finished (the .done file exists).
  Do not use the Bash tool's run_in_background for this. A voice ask
  fork disconnects as soon as it has answered, and that ends a
  run_in_background task (measured 2026-12-24); a nohup setsid task
  survives it. When you are a voice ask (the environment variable
  REFLECT_ASK_ID is set), end the command with a finished notice:
  `...; echo finished > <log file>.done; reflect ask update
  "$REFLECT_ASK_ID" "<what it was> has ended, output at <path>"`. That
  line shows on /voice under the ask and the Overseer says it on a live
  call. In any other session nothing tells the originator when a task
  finishes while you are idle, so say where to look. When a later line
  asks about the job, read the log file and the .done file.
""".replace("__DATA_BLOCKS__", PROMPT_LINES.replace("\n", "\n  "))


def _build_system_prompt() -> str:
    """Read wake.md, principles.md and the includes that list ``@control``
    cold, build system prompt."""
    from agent.runtime.prompt import _read_includes  # noqa: PLC0415

    wake_path = _ROOT / "wake.md"
    principles_path = _ROOT / "principles.md"
    try:
        wake_md = wake_path.read_text(encoding="utf-8")
    except OSError:
        wake_md = "(wake.md not found)"
    try:
        principles_md = principles_path.read_text(encoding="utf-8")
    except OSError:
        principles_md = "(principles.md not found)"
    return _SYSTEM_PROMPT_TEMPLATE.format(
        wake_md=wake_md,
        principles_md=principles_md,
        dashboard_url=dashboard_url(_ROOT),
        includes=_read_includes("@control", root=_ROOT),
    )


# ---------------------------------------------------------------------------
# Session metadata helpers
# ---------------------------------------------------------------------------

def _load_sessions() -> dict[str, dict]:
    """Load {session_id: metadata} from JSON file. Returns {} on error."""
    try:
        if _SESSIONS_FILE.exists():
            return json.loads(_SESSIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pass
    return {}


def _save_sessions(sessions: dict[str, dict]) -> None:
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    _SESSIONS_FILE.write_text(json.dumps(sessions, indent=2), encoding="utf-8")


def _events_path(session_id: str) -> Path:
    return _STATE_DIR / f"ctrl-{session_id}.jsonl"


def _has_cli_transcript(session_id: str) -> bool:
    """True when the CLI has saved a transcript under *session_id*."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    root = Path(base) if base else Path.home() / ".claude"
    try:
        return any((root / "projects").glob(f"*/{session_id}.jsonl"))
    except OSError:
        return False


def _append_event(session_id: str, event: dict) -> None:
    """Append one event dict to the session's events log."""
    if "ts" not in event:
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    path = _events_path(session_id)
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")


# ---------------------------------------------------------------------------
# ControlSessionManager
# ---------------------------------------------------------------------------

class _ForkGate:
    """Reader/writer gate on one main SDK session's transcript.

    Readers are forks starting up: ``resume=<main>, fork_session=True``
    makes the CLI read the main transcript once, at connect. Many forks
    may read at the same time. The writer is a note turn on the main
    session (ControlSessionManager.append_note), which appends to that
    transcript. A writer waits for running readers to finish connecting
    and then runs alone, so a fork never reads a half-written note.

    Writers take priority, and they reserve their place synchronously
    (reserve_write) when a job finishes. A fork started after that moment
    waits for the note, so it starts with the earlier ask's result.
    """

    def __init__(self) -> None:
        self._cond = asyncio.Condition()
        self._readers = 0
        self._writing = False
        self._writers_waiting = 0

    def reserve_write(self) -> None:
        self._writers_waiting += 1

    async def acquire_write(self) -> None:
        """Take the gate. Call reserve_write() first."""
        async with self._cond:
            try:
                await self._cond.wait_for(
                    lambda: not self._writing and self._readers == 0
                )
            except BaseException:
                # Cancelled while waiting: give up the reserved place.
                self._writers_waiting -= 1
                self._cond.notify_all()
                raise
            self._writing = True
            self._writers_waiting -= 1

    async def release_write(self) -> None:
        async with self._cond:
            self._writing = False
            self._cond.notify_all()

    async def acquire_read(self) -> None:
        async with self._cond:
            await self._cond.wait_for(
                lambda: not self._writing and self._writers_waiting == 0
            )
            self._readers += 1

    async def release_read(self) -> None:
        async with self._cond:
            self._readers -= 1
            self._cond.notify_all()


# Cap on the result text carried into a note on the main session.
_NOTE_RESULT_MAX = 4000

_NOTE_TEMPLATE = """\
[VOICE ASK NOTE - record only]
A voice ask ran in a parallel fork of this session and has finished.
This note keeps this session current so later asks can refer to it. A line marked "(already said
to the originator)" was spoken on the call: a later result does not
tell it again.
Do not use any tools. Reply with exactly: noted

Ask ({tag}, {status}): {ask}
Result: {result}"""


_UPDATE_NOTE_TEMPLATE = """\
[VOICE ASK NOTE - record only]
Tracks posted progress on voice asks. This note keeps this session
current so later asks can refer to it.
Do not use any tools. Reply with exactly: noted

{lines}"""


class ControlResultTooLarge(RuntimeError):
    """One message from the CLI was over the SDK's buffer limit.

    ``str()`` of this error is the reply the person reads or hears. It is
    written in plain words and carries none of the SDK's error text.
    """


def _is_too_large(exc: BaseException) -> bool:
    """True when *exc* is the SDK's "JSON message exceeded maximum buffer
    size" error. CLIJSONDecodeError also covers a malformed line from the
    CLI; that case is not this one."""
    try:
        from claude_agent_sdk import CLIJSONDecodeError
    except ImportError:
        return False
    if not isinstance(exc, CLIJSONDecodeError):
        return False
    return "maximum buffer size" in f"{getattr(exc, 'line', '')} {exc}"


def _tool_label(name: str, inp: dict) -> str:
    """The tool call as named in a too-large reply, e.g. ``Read /a/b.png``."""
    summary = _tool_summary(name, inp)
    return name if summary == name else f"{name} {summary}"


def _note_tool_results(message, waiting: dict) -> None:
    """Drop from *waiting* (tool_use id -> label) the calls whose results
    *message* carries. Tool results arrive as blocks with a tool_use_id."""
    content = getattr(message, "content", None)
    if isinstance(content, list):
        for block in content:
            waiting.pop(getattr(block, "tool_use_id", None), None)


def _failed_results(message) -> list[tuple[str, str]]:
    """(tool_use id, what it said) of each tool result in *message* that the
    SDK marks as an error."""
    content = getattr(message, "content", None)
    out: list[tuple[str, str]] = []
    for block in content if isinstance(content, list) else []:
        if getattr(block, "is_error", None) is not True:
            continue
        said = getattr(block, "content", None)
        if isinstance(said, list):
            said = " ".join(str(part.get("text") or "") for part in said
                            if isinstance(part, dict))
        out.append((str(getattr(block, "tool_use_id", "") or ""), str(said or "")))
    return out


# How many waiting tool calls a too-large reply names before "and N more".
_TOO_LARGE_NAMES_MAX = 5


def _too_large_text(exc: BaseException, waiting: dict) -> str:
    """The plain-words reply for a turn that _is_too_large() stopped.

    *waiting* holds the tool calls whose results had not arrived: with
    parallel calls the oversized result belongs to one of them, and which
    one is not known. The limit is read from the SDK's own message, so the
    number is the one that was enforced.
    """
    m = re.search(
        r"maximum buffer size of (\d+) bytes",
        f"{getattr(exc, 'line', '')} {exc}",
    )
    limit = f"the {int(m.group(1)) // (1024 * 1024)} MB limit" if m else "the limit"
    labels = list(waiting.values())
    shown = "; ".join(labels[:_TOO_LARGE_NAMES_MAX])
    if len(labels) > _TOO_LARGE_NAMES_MAX:
        shown += f"; and {len(labels) - _TOO_LARGE_NAMES_MAX} more"
    doing = f" I was waiting on: {shown}." if labels else ""
    return (
        "That result was too large for me to read: one tool result was "
        f"over {limit} for a single message.{doing} This turn stopped "
        "there. The session is still open. Ask again for a smaller part, "
        "or for a smaller copy of the file."
    )


# What voice_page puts between the ask page and the ask in a page-start fork's
# first message (weblab voice-ask-page T1).
def _context_tokens(usage) -> int:
    """Tokens one model call read: its input plus what it read from or wrote
    to the prompt cache. 0 when the message carries no usage."""
    if not isinstance(usage, dict):
        return 0
    total = 0
    for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
        v = usage.get(k)
        total += v if isinstance(v, int) else 0
    return total


_PAGE_SEPARATOR = "\n\n----- END OF THE VOICE ASK PAGE; THE ASK FOLLOWS -----\n\n"


#: Tools a control session may use. A named session's profile may narrow it.
_ALLOWED_TOOLS: tuple[str, ...] = (
    "Read", "Write", "Edit", "Glob", "Grep", "Bash", "WebFetch",
    "mcp__scry__scry_sql", "mcp__scry__scry_mint",
    "mcp__scry__scry_grep",
    "mcp__reflect__track", "mcp__reflect__followup",
    "mcp__reflect__inbox", "mcp__reflect__wake",
)

#: Most named-session clients live at once (design.mention-triage-loop A2).
DEFAULT_MAX_LIVE = 8
#: Idle seconds before a named session's client is dropped (A2: 5 minutes).
NAMED_IDLE_TIMEOUT = 300
#: Longest a new named session waits for a free slot when all are mid-turn.
SLOT_WAIT_TIMEOUT = 300


class NoFreeSlot(RuntimeError):
    """Every live named session is mid-turn and the wait for a slot ran out."""


@dataclass(frozen=True)
class SessionProfile:
    """What differs between named sessions; None means the module default.

    ``system_prompt`` is text (written to a file named by its hash, so
    profiles do not overwrite each other or the control prompt). ``cwd``
    is the session's working directory. ``allowed_tools`` replaces the
    control tool list. ``strict_mcp`` makes the CLI use only the servers
    in the options, not those of the user's settings.
    """

    system_prompt: str | None = None
    cwd: str | None = None
    allowed_tools: tuple[str, ...] | None = None
    strict_mcp: bool = False
    idle_timeout: int | None = NAMED_IDLE_TIMEOUT


JOIN_GRACE_SECONDS = 4.0
_NO_MORE = object()


class _TurnState:
    """A running turn that can take more lines (see inject_line).

    ``lines`` holds each injected line in send order: its tag, the segment
    that answers it (None until known) and whether that segment is its own.
    Segment 0 is the first ResultMessage; each later ResultMessage is a
    segment of its own. ``closed`` is set when the loop has stopped
    reading, after which a line cannot join.
    """

    def __init__(self, client) -> None:
        self.client = client
        self.lines: list[dict] = []
        self.closed = False
        self.last_result = time.monotonic()
        self.waiting: dict = {}  # tool_use id -> label, results not yet arrived
        self.last_inject = 0.0


class ControlSessionManager:
    """
    Manages control sessions that run the Claude Agent SDK per message.

    Thread/asyncio safety notes:
    - _running: dict of session_id → asyncio.Task, guarded by asyncio;
      only access from the event loop.
    - _clients: dict of session_id → connected ClaudeSDKClient. One per
      session, kept alive between turns. Created on first message,
      disconnected after REFLECT_RELAY_IDLE_MINUTES of inactivity
      (default 15) or on dashboard shutdown.
    - _locks: dict of session_id → asyncio.Lock. Serializes concurrent
      sends to the same session (one turn at a time).
    - Sessions JSON file: written with simple file replacement; sufficient
      for dashboard-level concurrency (single user, single origin).

    Note: a change to _build_system_prompt() takes effect on the next
    *new* connection (i.e., after the existing client is disconnected).
    """

    def __init__(
        self,
        max_live: int | None = None,
        slot_wait_timeout: float = SLOT_WAIT_TIMEOUT,
    ) -> None:
        # Named sessions (see bind_session): session id -> name and profile.
        # Only these count toward max_live and only these are evicted.
        self._named: dict[str, str] = {}
        self._profiles: dict[str, SessionProfile] = {}
        self._max_live: int = (
            max_live if max_live is not None
            else int(os.environ.get("REFLECT_CTRL_MAX_LIVE", DEFAULT_MAX_LIVE))
        )
        self._slot_wait_timeout = slot_wait_timeout
        # Set when a client is dropped or a named turn ends: a waiting
        # spawn looks for a slot again. The lock serializes named spawns so
        # the cap holds. Both belong to one event loop; see _slot_state.
        self._slot_loop = None
        self._slot_event: asyncio.Event | None = None
        self._spawn_lock: asyncio.Lock | None = None
        self._running: dict[str, asyncio.Task] = {}
        # session id -> the turn now reading replies (see inject_line)
        self._turns: dict[str, _TurnState] = {}
        # Persistent connected clients (one per active session)
        self._clients: dict = {}  # session_id → ClaudeSDKClient
        # Per-session locks: serialize concurrent turns
        self._locks: dict[str, asyncio.Lock] = {}
        # Per-session fork gates (see _ForkGate) and pending note tasks
        self._gates: dict[str, _ForkGate] = {}
        self._note_tasks: set[asyncio.Task] = set()
        # Last activity timestamps for idle-timeout bookkeeping
        self._last_active: dict[str, float] = {}
        # Per-session idle timeouts in seconds; a session not here uses _idle_timeout.
        self._idle_overrides: dict[str, int] = {}
        # Idle timeout: disconnect a client after this many seconds of
        # inactivity. Set via REFLECT_RELAY_IDLE_MINUTES (default 15).
        _idle_min = int(os.environ.get("REFLECT_RELAY_IDLE_MINUTES", "15"))
        self._idle_timeout: int = _idle_min * 60

    # ---------------------------------------------------------------- CRUD

    def create_session(self, title: str = "Control session") -> dict:
        """Create a new control session. Returns the session metadata dict."""
        session_id = str(uuid.uuid4())
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        meta: dict = {
            "session_id": session_id,
            "title": title,
            "created_at": now,
            "last_active_at": now,
            "sdk_session_id": session_id,  # SDK session ID = our UUID
            "kind": "control",
        }
        sessions = _load_sessions()
        sessions[session_id] = meta
        _save_sessions(sessions)
        # Start with an empty events log (creates the file)
        _append_event(session_id, {
            "t": "system",
            "text": f"Control session '{title}' created.",
        })
        _log.info("[ctrl] created session %s: %s", session_id, title)
        return meta

    def get_session(self, session_id: str) -> dict | None:
        """Return session metadata or None if not found."""
        return _load_sessions().get(session_id)

    def list_sessions(self) -> list[dict]:
        """Return all sessions, newest first."""
        sessions = _load_sessions()
        return sorted(sessions.values(), key=lambda s: s.get("created_at", ""), reverse=True)

    def is_control_session(self, session_id: str) -> bool:
        return session_id in _load_sessions()

    def events_path(self, session_id: str) -> Path:
        """Return the Path to this session's events log."""
        return _events_path(session_id)

    def _ctrl_events_path_for(self, session_id: str) -> Path:
        """Alias used by app.py."""
        return _events_path(session_id)

    # ---------------------------------------------------------------- Client registry

    def _get_lock(self, session_id: str) -> asyncio.Lock:
        """Return (or create) the per-session serialization lock."""
        if session_id not in self._locks:
            self._locks[session_id] = asyncio.Lock()
        return self._locks[session_id]

    def _count_assistant_events(self, session_id: str) -> int:
        """Count prior main-session assistant events in the session log.

        Fork events (tagged ``fork``) are skipped: they ran in a forked SDK
        session, not in the main one, so they say nothing about whether the
        main SDK session has history to resume.
        """
        path = _events_path(session_id)
        if not path.exists():
            return 0
        try:
            count = 0
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    ev = json.loads(line)
                    if ev.get("t") == "assistant" and not ev.get("fork"):
                        count += 1
                except (ValueError, KeyError, AttributeError):
                    pass
            return count
        except OSError:
            return 0

    def _has_sdk_history(self, session_id: str) -> bool:
        """True when the main SDK session exists and must be resumed.

        A note turn (append_note) leaves no ``assistant`` event, so the
        session metadata carries an ``sdk_started`` flag as well. A first
        turn killed before it finished (a dashboard restart) leaves neither,
        but the CLI has already saved its transcript, and it refuses a second
        ``session_id=`` start with "Session ID ... is already in use".
        """
        meta = _load_sessions().get(session_id) or {}
        if meta.get("sdk_started"):
            return True
        if self._count_assistant_events(session_id) > 0:
            return True
        return _has_cli_transcript(session_id)

    def _mark_sdk_started(self, session_id: str) -> None:
        sessions = _load_sessions()
        meta = sessions.get(session_id)
        if meta is not None and not meta.get("sdk_started"):
            meta["sdk_started"] = True
            _save_sessions(sessions)

    def _new_client(self, options):
        """Create an SDK client. Tests replace this with a fake."""
        from claude_agent_sdk import ClaudeSDKClient
        return ClaudeSDKClient(options=options)

    def _build_options(
        self,
        *,
        name: str | None = None,
        system_prompt: str | None = None,
        cwd: str | None = None,
        allowed_tools=None,
        strict_mcp: bool | None = None,
        role: str = "control",
        loadout: "_ask_loadout.Prepared | None" = None,
        **session_kwargs,
    ):
        """ClaudeAgentOptions shared by main-session and fork clients.

        *session_kwargs* selects the SDK session: ``resume=``,
        ``session_id=`` and/or ``fork_session=True``.

        A call with no per-name arguments builds the control session's
        options exactly as before. ``name`` takes the arguments the
        session's profile sets (bind_session) for any left unset here;
        ``system_prompt`` (text), ``cwd``, ``allowed_tools`` and
        ``strict_mcp`` set them directly.

        *role* ("control", or "ask" for a voice-ask fork) selects an
        inference provider from providers.yaml. A role with no entry there
        changes nothing: the options are the ones built before the file
        existed. An entry that names a provider adds ``model`` and ``env``
        (merged under any ``env`` the caller passes). An entry's
        ``max_turns`` is the turn cap, 0 meaning none; unset is 50.

        *loadout* (an ask fork under weblab voice-ask-loadout T1) replaces
        what the fork would take from settings files (ask_loadout).
        """
        from claude_agent_sdk import ClaudeAgentOptions

        profile = self._profiles.get(name) if name else None
        if profile is not None:
            if system_prompt is None:
                system_prompt = profile.system_prompt
            if cwd is None:
                cwd = profile.cwd
            if allowed_tools is None:
                allowed_tools = profile.allowed_tools
            if strict_mcp is None:
                strict_mcp = profile.strict_mcp

        _STATE_DIR.mkdir(parents=True, exist_ok=True)
        if system_prompt is None:
            system_prompt_text = _build_system_prompt()
            prompt_file = _SYSTEM_PROMPT_FILE
        else:
            import hashlib
            system_prompt_text = system_prompt
            digest = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:12]
            prompt_file = _STATE_DIR / f"ctrl-system-prompt-{digest}.md"
        prompt_file.write_text(system_prompt_text, encoding="utf-8")

        try:
            from agent.runtime.wake import _resolve_project_dirs
            add_dirs = _resolve_project_dirs(_ROOT)
        except ImportError:
            add_dirs = []

        try:
            from agent.runtime.tools import reflect_mcp_server
            reflect_mcp = reflect_mcp_server()
        except ImportError:
            reflect_mcp = None

        mcp_servers: dict = {
            "scry": {"type": "stdio", "command": "scry", "args": ["serve"]},
        }
        if reflect_mcp is not None:
            mcp_servers["reflect"] = reflect_mcp

        # The git-state and secret hooks, with scripts found in the
        # installed package. A customer install has no .claude/settings.json
        # registering them, so without this a voice ask ran with no hooks.
        try:
            import json as _json
            from agent.runtime.wake_plugins import wake_settings
            hook_settings = _json.dumps(wake_settings())
        except ImportError:
            hook_settings = None

        provider_kwargs: dict = {}
        cfg = _resolve_provider(role)
        if cfg is not None:
            caller_env = session_kwargs.pop("env", None) or {}
            provider_kwargs["model"] = cfg["model"]
            provider_kwargs["env"] = {**cfg["env"], **caller_env}
        else:
            # Name the default explicitly. With no --model, the CLI resumes a
            # session on the model saved in its history, so a chat last run
            # on qwen/... kept asking Claude's endpoint for Qwen and failed
            # (2026-12-28). "default" is the CLI's alias, not a pinned slug.
            provider_kwargs["model"] = "default"

        options = dict(
            settings=hook_settings,
            max_buffer_size=16 * 1024 * 1024,  # SDK default is 1 MB; see below
            # One message from the CLI carries a whole tool result. A Read of
            # one phone photo is over the 1 MB default, and the turn then
            # fails with CLIJSONDecodeError (lesson.sdk-buffer-max-buffer-size
            # ~2f3f4bfe; a /voice ask on 2026-12-17). wake.py uses the same
            # 16 MB.
            system_prompt={"type": "file", "path": str(prompt_file)},
            cwd=str(cwd) if cwd is not None else str(_ROOT),
            add_dirs=add_dirs,
            permission_mode="bypassPermissions",
            allowed_tools=list(
                allowed_tools if allowed_tools is not None else _ALLOWED_TOOLS
            ),
            disallowed_tools=["Agent"],
            mcp_servers=mcp_servers,
            max_turns=_turn_limit(role),
            **({"strict_mcp_config": True} if strict_mcp else {}),
        )
        options.update(provider_kwargs)
        options.update(session_kwargs)
        if loadout is not None:
            loadout.apply(options)
        return ClaudeAgentOptions(**options)

    async def _ask_load(self, wanted: str, resume_fork: str):
        """The load-out of an ask fork: (prepared or None for C, the fields
        the fork's first ``user`` event records). A resumed fork keeps the
        one it started with; a T1 that cannot be built is C."""
        if resume_fork:
            wanted = _ask_loadout.recorded(_STATE_DIR, resume_fork)
        if wanted != _ask_loadout.TREATMENT:
            return None, {"loadout": _ask_loadout.CONTROL}
        try:
            # A thread: making a plugin tree can run git.
            prepared = await asyncio.to_thread(
                lambda: _ask_loadout.prepare(_ROOT, _build_system_prompt()))
        except Exception as exc:  # noqa: BLE001 - the ask is answered either way
            reason = _ask_loadout.fallback_reason(exc)
            _log.warning("[ctrl] ask load-out T1 not built: %s", reason)
            return None, {"loadout": _ask_loadout.CONTROL,
                          "loadout_fallback": reason}
        fields: dict = {"loadout": _ask_loadout.TREATMENT}
        if prepared.missing:
            fields["loadout_missing"] = prepared.missing
        return prepared, fields

    async def _connect_session(self, session_id: str):
        """
        Build a ClaudeSDKClient for *session_id*, connect it, and register
        it in _clients. Uses resume=session_id when prior turns exist so
        the SDK restores conversation history.
        """
        is_first_turn = not self._has_sdk_history(session_id)
        named = {"name": self._named[session_id]} if session_id in self._named else {}
        if is_first_turn:
            options = self._build_options(session_id=session_id, **named)
        else:
            options = self._build_options(resume=session_id, **named)
        client = self._new_client(options)
        await client.connect()
        self._clients[session_id] = client
        self._last_active[session_id] = time.monotonic()
        _log.info("[ctrl] connected client for %s (first_turn=%s)", session_id, is_first_turn)
        return client

    async def _get_or_create_client(self, session_id: str):
        """Return the existing connected client, or create a fresh one.

        A named session first takes a slot under the max-live cap.
        """
        if session_id in self._clients:
            return self._clients[session_id]
        if session_id not in self._named:
            return await self._connect_session(session_id)
        _, spawn_lock = self._slot_state()
        async with spawn_lock:
            if session_id in self._clients:
                return self._clients[session_id]
            await self._make_room(session_id)
            return await self._connect_session(session_id)

    # ----------------------------------------------------- Named sessions

    def bind_session(
        self,
        session_id: str,
        name: str,
        profile: SessionProfile | None = None,
    ) -> None:
        """Make *session_id* a named session called *name*.

        A named session builds its SDK options from *profile* (default: all
        module defaults), counts toward the max-live cap, may be evicted
        for another named session, and gets the profile's idle timeout
        (5 minutes unless the profile says otherwise). Sessions never bound
        (control sessions, @reflect) behave as before.
        """
        profile = profile or self._profiles.get(name) or SessionProfile()
        self._profiles[name] = profile
        self._named[session_id] = name
        self.set_idle_timeout(session_id, profile.idle_timeout)

    def live_named(self) -> list[str]:
        """Ids of named sessions that have a live client."""
        return [sid for sid in self._clients if sid in self._named]

    def _slot_state(self):
        """The slot event and spawn lock for the running loop (new per loop)."""
        loop = asyncio.get_running_loop()
        if self._slot_loop is not loop:
            self._slot_loop = loop
            self._slot_event = asyncio.Event()
            self._spawn_lock = asyncio.Lock()
        return self._slot_event, self._spawn_lock

    def _notify_slot(self) -> None:
        """A client was dropped or a turn ended: a waiting spawn may go."""
        if self._slot_event is not None and self._slot_loop is not None:
            try:
                self._slot_loop.call_soon_threadsafe(self._slot_event.set)
            except RuntimeError:  # loop closed
                pass

    async def _make_room(self, session_id: str) -> None:
        """Wait until a new named client for *session_id* fits under the cap.

        At the cap, the least recently active named session whose turn is
        not running is dropped (its id and jsonl stay; its next message
        resumes). When every live one is mid-turn the caller waits, up to
        the slot wait timeout, then gets NoFreeSlot.
        """
        event, _ = self._slot_state()
        deadline = time.monotonic() + self._slot_wait_timeout
        while True:
            event.clear()
            live = [s for s in self.live_named() if s != session_id]
            if len(live) < self._max_live:
                return
            idle = [s for s in live if not self._get_lock(s).locked()]
            if idle:
                victim = min(idle, key=lambda s: self._last_active.get(s, 0.0))
                _log.info(
                    "[ctrl] at cap %d: evicting least recently active %s for %s",
                    self._max_live, victim, session_id,
                )
                await self._drop_client(victim)
                continue
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise NoFreeSlot(
                    f"all {self._max_live} live sessions are mid-turn; try again shortly"
                )
            try:
                await asyncio.wait_for(event.wait(), timeout=remaining)
            except asyncio.TimeoutError:
                pass

    async def stop_session(self, session_id: str, force: bool = False) -> bool:
        """Drop *session_id*'s live client; its id and jsonl stay.

        The next message to it resumes the same session id. Returns True
        when a client was dropped. A session whose turn is running is left
        alone (False) unless *force* is True.
        """
        if session_id not in self._clients:
            return False
        if not force and self._get_lock(session_id).locked():
            return False
        _log.info("[ctrl] stop_session: closing client for %s", session_id)
        await self._drop_client(session_id)
        return True

    async def _drop_client(self, session_id: str) -> None:
        """Disconnect and remove the client for *session_id*."""
        client = self._clients.pop(session_id, None)
        self._locks.pop(session_id, None)
        self._last_active.pop(session_id, None)
        self._notify_slot()
        if client is not None:
            try:
                await client.disconnect()
            except Exception as exc:
                _log.debug("[ctrl] disconnect error for %s: %s", session_id, exc)

    def set_idle_timeout(self, session_id: str, seconds: int | None) -> None:
        """Idle timeout for one session's client; None goes back to the manager's."""
        if seconds is None:
            self._idle_overrides.pop(session_id, None)
        else:
            self._idle_overrides[session_id] = int(seconds)

    def _touch(self, session_id: str) -> None:
        """A message went in or came out: the idle clock starts again."""
        self._last_active[session_id] = time.monotonic()

    async def _idle_cleanup_loop(self) -> None:
        """Background task: disconnect clients idle past their idle timeout."""
        while True:
            await asyncio.sleep(60)
            await self._idle_sweep(time.monotonic())

    async def _idle_sweep(self, now: float) -> list[str]:
        """Drop each client idle past its timeout; returns the ids dropped."""
        idle = [
            sid for sid, ts in list(self._last_active.items())
            if now - ts > self._idle_overrides.get(sid, self._idle_timeout)
            and not self._get_lock(sid).locked()  # never drop a client mid-turn
        ]
        for sid in idle:
            _log.info("[ctrl] idle timeout: closing client for %s", sid)
            await self._drop_client(sid)
        return idle

    async def shutdown(self) -> None:
        """Disconnect all open clients (call from lifespan shutdown handler)."""
        for sid in list(self._clients.keys()):
            await self._drop_client(sid)

    # ---------------------------------------------------------------- Status

    def is_busy(self, session_id: str) -> bool:
        task = self._running.get(session_id)
        return task is not None and not task.done()

    def session_status(self, session_id: str) -> str:
        """Return a one-line status string for voice / display."""
        if self.is_busy(session_id):
            return "busy: control agent is processing"
        # Read last event from log
        path = _events_path(session_id)
        if not path.exists():
            return "idle: no events yet"
        try:
            last_line = ""
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    l = line.strip()
                    if l:
                        last_line = l
            if last_line:
                ev = json.loads(last_line)
                t = ev.get("t", "")
                if t == "assistant":
                    return "idle: last — " + ev.get("text", "")[:80]
                elif t == "tool":
                    return "idle: last tool — " + ev.get("name", "?")
        except (OSError, json.JSONDecodeError):
            pass
        return "idle"

    def latest_reply(self, session_id: str) -> str:
        """Return the last assistant text (up to 300 chars)."""
        path = _events_path(session_id)
        if not path.exists():
            return "No reply yet."
        try:
            last_text = ""
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        ev = json.loads(line.strip())
                        if ev.get("t") == "assistant" and ev.get("text"):
                            last_text = ev["text"]
                    except (ValueError, KeyError):
                        pass
            return last_text[:300] if last_text else "No recent reply."
        except OSError:
            return "No reply yet."

    # ---------------------------------------------------------------- Send

    async def send_message(
        self,
        session_id: str,
        text: str,
    ) -> AsyncIterator[dict]:
        """
        Send *text* to the control session. Yields event dicts as they arrive.
        Events are also appended to the session's events log.

        Reuses the persistent ClaudeSDKClient for this session so only the
        first message pays the startup cost (~5 s). Subsequent messages go
        straight to the running Claude process.

        A per-session asyncio.Lock serializes concurrent sends (one turn at
        a time). Voice's queue_voice_message() goes through the same path.
        """
        meta = self.get_session(session_id)
        if meta is None:
            _log.error("[ctrl] send_message: session %s not found", session_id)
            return

        # Mark last_active_at
        sessions = _load_sessions()
        sessions[session_id]["last_active_at"] = time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
        )
        _save_sessions(sessions)

        # Write user event
        user_ev = {"t": "user", "text": text}
        _append_event(session_id, user_ev)
        yield user_ev

        # Mark busy
        busy_ev = {"t": "busy"}
        _append_event(session_id, busy_ev)
        yield busy_ev

        # Acquire per-session lock to serialize concurrent turns
        lock = self._get_lock(session_id)
        try:
            async with lock:
                try:
                    async for ev in self._run_sdk_turn(session_id, text):
                        _append_event(session_id, ev)
                        yield ev
                except Exception as exc:
                    err_ev = {"t": "error", "text": str(exc)}
                    _append_event(session_id, err_ev)
                    yield err_ev
                    _log.error("[ctrl] SDK turn error for %s: %s", session_id, exc)
                finally:
                    done_ev = {"t": "done"}
                    _append_event(session_id, done_ev)
                    yield done_ev
        finally:
            if session_id in self._named:
                self._notify_slot()  # this session can now be evicted

    async def _run_sdk_turn(
        self,
        session_id: str,
        text: str,
    ) -> AsyncIterator[dict]:
        """
        Run one SDK turn using the persistent client for this session.

        On the first message the client is created and connected; subsequent
        messages reuse it. If the client errors its process dies, it is
        dropped here and _connect_session() will reconnect with resume= on
        the next send.
        """
        from claude_agent_sdk import (
            AssistantMessage,
            TextBlock,
            ToolUseBlock,
            ResultMessage,
        )

        try:
            client = await self._get_or_create_client(session_id)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to connect control session: {exc}"
            ) from exc

        waiting: dict = {}  # tool_use id -> label, results not yet arrived
        state = _TurnState(client)
        state.waiting = waiting
        self._turns[session_id] = state
        try:
            self._touch(session_id)
            _guard_provider("control", f"turn of {session_id}")
            await client.query(text)
            context_tokens = 0
            seg = 0  # segment being read; each ResultMessage ends one
            last_done = 0  # the last segment that ended with a result
            while True:
                gen = client.receive_response().__aiter__()
                # After a result, a line that has no answer yet may still get
                # one of its own: wait a short grace for the segment to start.
                late = seg > 0
                saw_result = False
                no_more = False
                while True:
                    try:
                        if late:
                            late = False
                            message = await self._next_within_grace(gen, state)
                            if message is _NO_MORE:
                                no_more = True
                                break
                            owner = next(l for l in state.lines if l["seg"] is None)
                            owner["seg"], owner["own"] = seg, True
                        else:
                            message = await gen.__anext__()
                    except StopAsyncIteration:
                        break
                    self._touch(session_id)
                    mark = self._seg_mark(state, seg)
                    if isinstance(message, AssistantMessage):
                        context_tokens = _context_tokens(
                            getattr(message, "usage", None)) or context_tokens
                        parts = getattr(message, "content", []) or []
                        for part in parts:
                            if isinstance(part, TextBlock) and part.text:
                                yield {"t": "assistant", "text": part.text, **mark}
                            elif isinstance(part, ToolUseBlock):
                                waiting[getattr(part, "id", None)] = _tool_label(
                                    part.name, getattr(part, "input", {})
                                )
                                yield {
                                    **_tool_event(part.name, getattr(part, "input", {})),
                                    **mark,
                                }
                    elif isinstance(message, ResultMessage):
                        state.last_result = time.monotonic()
                        saw_result = True
                        last_done = seg
                        break
                    else:
                        _note_tool_results(message, waiting)
                if no_more or not saw_result or not any(
                    l["seg"] is None for l in state.lines
                ):
                    break
                seg += 1
            # No more reading: a line injected from here on cannot join.
            state.closed = True
            if state.lines:
                for l in state.lines:
                    if l["seg"] is None:  # the last result answered it too
                        l["seg"] = last_done
                yield {"t": "joins", "lines": [
                    {"tag": l["tag"], "seg": l["seg"],
                     "join": "queued" if l["own"] else "joined"}
                    for l in state.lines
                ]}
            if context_tokens:
                # What the last model call read: the session's context now.
                yield {"t": "usage", "context_tokens": context_tokens}
            # Update idle-timeout clock on success
            self._last_active[session_id] = time.monotonic()
            self._mark_sdk_started(session_id)
        except Exception as exc:
            # Drop the client so the next send reconnects fresh with resume=
            _log.warning(
                "[ctrl] client error for %s — dropping for reconnect", session_id
            )
            dropped = self._clients.pop(session_id, None)
            self._last_active.pop(session_id, None)
            if not _is_too_large(exc):
                raise
            # One message was over max_buffer_size. Only the SDK's reader
            # stopped: the CLI is alive and still in its turn. End it, so
            # the next send's resume= does not run beside it. The CLI ran a
            # tool, so the SDK session exists and the next send must resume.
            _log.warning(
                "[ctrl] %s: %s (waiting on: %s)",
                session_id, exc, list(waiting.values()),
            )
            if dropped is not None:
                try:
                    await asyncio.wait_for(dropped.disconnect(), timeout=10)
                except Exception as dexc:  # noqa: BLE001
                    _log.debug("[ctrl] disconnect error for %s: %s", session_id, dexc)
            self._mark_sdk_started(session_id)
            raise ControlResultTooLarge(_too_large_text(exc, waiting)) from exc
        finally:
            state.closed = True
            if self._turns.get(session_id) is state:
                del self._turns[session_id]

    @staticmethod
    def _seg_mark(state: "_TurnState", seg: int) -> dict:
        """Keys that say which injected line a later segment answers."""
        if seg == 0:
            return {}
        owner = next((l for l in state.lines if l["seg"] == seg and l["own"]), None)
        return {"seg": seg, "tag": owner["tag"] if owner else ""}

    async def _next_within_grace(self, gen, state: "_TurnState"):
        """The next message of a late segment, or _NO_MORE when none starts.

        The wait ends JOIN_GRACE_SECONDS after the last result or the last
        injected line, whichever is later. Timing out leaves the stream
        untouched: the pending read is cancelled, and a new
        receive_response() reads from the same queue.
        """
        task = asyncio.ensure_future(gen.__anext__())
        try:
            while True:
                deadline = max(state.last_result, state.last_inject) + JOIN_GRACE_SECONDS
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                done, _ = await asyncio.wait({task}, timeout=remaining)
                if done:
                    return task.result()  # may raise StopAsyncIteration
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            if task.done() and not task.cancelled() and task.exception() is None:
                return task.result()  # it finished as the cancel landed
            return _NO_MORE
        except BaseException:
            task.cancel()
            raise

    async def inject_line(self, session_id: str, text: str, tag: str = "") -> str | None:
        """Send *text* into the turn that is running now.

        Returns "joined" when the running turn took the line, with ``tag``
        recorded so the reply can be attributed to it. Returns None when no
        turn can take it (none is running, it has stopped reading, or the
        client refused it); the caller then queues the line as before and
        nothing is lost. The line is logged as a user event with its tag.
        """
        state = self._turns.get(session_id)
        if state is None or state.closed:
            return None
        entry = {"tag": tag, "seg": None, "own": False}
        state.lines.append(entry)
        state.last_inject = time.monotonic()
        try:
            await state.client.query(text)
        except Exception as exc:  # noqa: BLE001 - fall back to the queue
            _log.warning("[ctrl] %s: could not join a line to the running turn: %s",
                         session_id, exc)
            if entry in state.lines:
                state.lines.remove(entry)
            return None
        _append_event(session_id, {"t": "user", "text": text, "join": "joined", "tag": tag})
        return "joined"

    async def interrupt_turn(self, session_id: str, timeout: float = 15.0) -> dict | None:
        """Stop the turn that is running. Returns {"cut_off": the tool calls with
        no result when it was stopped}, or None when no turn is running. No line
        joins the turn from here on; a line already sent into it is still
        answered by the session, after the stop. Returns once the stopped turn's
        result is read. Raises TimeoutError when it does not arrive."""
        state = self._turns.get(session_id)
        if state is None or state.closed:
            return None
        cut_off = list(state.waiting.values())
        state.closed = True
        asked = time.monotonic()
        await asyncio.wait_for(state.client.interrupt(), timeout)
        while state.last_result < asked and self._turns.get(session_id) is state:
            if time.monotonic() - asked > timeout:
                raise TimeoutError("the turn did not stop")
            await asyncio.sleep(0.05)
        self._mark_sdk_started(session_id)  # a fork may resume it from here
        return {"cut_off": cut_off}

    def note_moved(self, session_id: str, ask_id: str) -> None:
        """Log that the latest turn was moved into ask ``ask_id``, so the chat
        still says so after a restart."""
        _append_event(session_id, {"t": "moved", "ask_id": ask_id})

    # ---------------------------------------------------------------- Forks

    def _get_gate(self, session_id: str) -> _ForkGate:
        gate = self._gates.get(session_id)
        if gate is None:
            gate = self._gates[session_id] = _ForkGate()
        return gate

    async def ask_fork(
        self,
        session_id: str,
        text: str,
        tag: str = "",
        resume_fork: str = "",
        ask_id: str = "",
        from_page: bool = False,
        loadout: str = "C",
    ) -> AsyncIterator[dict]:
        """Run *text* in a fork of the main session *session_id*.

        The fork starts with the main session's full history (SDK
        ``resume=<main>, fork_session=True``) and runs in its own one-shot
        client, so forks run concurrently and the main-session lock is not
        taken. If the main session has no SDK history yet, the fork starts
        fresh. Events go to the main session's events log, each tagged
        ``fork: <tag>``. The final ``done`` event carries the forked SDK
        session id. Errors are logged and re-raised; a message over the
        SDK buffer limit is raised as ControlResultTooLarge (plain words).

        With *resume_fork* (the SDK session id of an earlier fork) no new
        fork is made: *text* is the next message of that fork (SDK
        ``resume=<fork>``), so it keeps everything the fork read and did.
        This is how an addendum to a voice ask runs. The main transcript
        is not read, so the fork gate is not taken.

        The fork's SDK session id is yielded as soon as the CLI reports
        it, in a ``fork_session`` event that is not written to the events
        log, and again in the ``result`` event. A caller keeps it to
        continue the fork later.

        With *ask_id* (the voice ask the fork runs for; an addendum gives
        its ask's id) the fork's process has REFLECT_ASK_ID set, so a
        directive it sends with ``reflect track send`` or the track MCP
        tool carries ``ask_id:`` and the receiving track can post
        progress onto the ask (agent/lib/ask_updates.py).

        With *from_page* the fork is a fresh session: *text* already holds
        the ask page (voice_ask_page) and the ask, nothing of the main
        session's history is read (no ``resume``, no ``fork_session``), and
        the fork gate is not taken (weblab voice-ask-page T1).

        *loadout* is the user's treatment of weblab voice-ask-loadout: C
        loads the settings files, T1 loads none (ask_loadout). It is
        ignored with *resume_fork*, and T1 applies only with *from_page*:
        any other new fork is built under C.

        The caller reports the result back with append_note().
        """
        if self.get_session(session_id) is None:
            raise RuntimeError(f"control session {session_id} not found")
        tag = tag or uuid.uuid4().hex[:8]
        env = {"REFLECT_ASK_ID": ask_id} if ask_id else {}

        def _emit(ev: dict) -> dict:
            ev["fork"] = tag
            _append_event(session_id, ev)
            return ev

        from claude_agent_sdk import (
            AssistantMessage,
            ResultMessage,
            TextBlock,
            ToolUseBlock,
        )

        if resume_fork or from_page:
            prepared, loaded = await self._ask_load(loadout, resume_fork)
        else:
            # A fork of the session's history reads it from the prompt cache
            # only with the session's own tools and system prompt, and T1
            # changes both.
            prepared, loaded = None, {"loadout": _ask_loadout.CONTROL}
            if loadout == _ask_loadout.TREATMENT:
                loaded["loadout_fallback"] = "the fork does not start from the page"
        # T1 only: a fork under C passes _build_options what it always has.
        extra = {"loadout": prepared} if prepared is not None else {}

        if from_page and _PAGE_SEPARATOR in text:
            # The page is in the ledger and the page file; the events log
            # keeps the ask itself and how long the page was.
            page_text, _, ask_text = text.partition(_PAGE_SEPARATOR)
            yield _emit({"t": "user", "text": ask_text,
                         "page_chars": len(page_text), **loaded})
        else:
            yield _emit({"t": "user", "text": text, **loaded})
        yield _emit({"t": "busy"})

        gate = self._get_gate(session_id)
        reading = False
        if not resume_fork and not from_page:
            await gate.acquire_read()
            reading = True
        client = None
        fork_sid = None
        waiting: dict = {}  # tool_use id -> label, results not yet arrived
        try:
            _guard_provider("ask", f"fork {tag} of {session_id}")
            if resume_fork:
                options = self._build_options(
                    resume=resume_fork, env=env, role="ask", **extra)
            elif from_page:
                options = self._build_options(env=env, role="ask", **extra)
            elif self._has_sdk_history(session_id):
                options = self._build_options(
                    resume=session_id, fork_session=True, env=env, role="ask",
                    **extra)
            else:
                options = self._build_options(env=env, role="ask", **extra)
            client = self._new_client(options)
            await client.connect()
            await client.query(text)
            async for message in client.receive_response():
                if reading:
                    # The CLI has loaded the main transcript once it
                    # answers; notes may append to it from here on.
                    reading = False
                    await gate.release_read()
                if fork_sid is None:
                    fork_sid = _message_session_id(message)
                    if fork_sid:
                        if prepared is not None:
                            _ask_loadout.remember_fork(_STATE_DIR, fork_sid)
                        yield {"t": "fork_session", "fork": tag,
                               "fork_session_id": fork_sid}
                if isinstance(message, AssistantMessage):
                    for part in getattr(message, "content", []) or []:
                        if isinstance(part, TextBlock) and part.text:
                            yield _emit({"t": "assistant", "text": part.text})
                        elif isinstance(part, ToolUseBlock):
                            inp = getattr(part, "input", {})
                            waiting[getattr(part, "id", None)] = _tool_label(
                                part.name, inp
                            )
                            # The whole input and the call's id go to the
                            # caller (an ask's step rows), not to the log.
                            yield {**_emit(_tool_event(part.name, inp)), "args": inp,
                                   "tool_use_id": getattr(part, "id", None)}
                elif isinstance(message, ResultMessage):
                    result_sid = getattr(message, "session_id", None)
                    if (prepared is not None and result_sid
                            and result_sid != fork_sid):
                        _ask_loadout.remember_fork(_STATE_DIR, result_sid)
                    fork_sid = result_sid or fork_sid
                    # subtype is "success" or an error such as
                    # "error_max_turns" (the fork hit max_turns).
                    yield _emit({
                        "t": "result",
                        "subtype": getattr(message, "subtype", None),
                        "num_turns": getattr(message, "num_turns", None),
                        "is_error": bool(getattr(message, "is_error", False)),
                        "fork_session_id": fork_sid,
                        # What the fork read and cost: input_tokens,
                        # cache_read_input_tokens and so on (the side-by-side
                        # check of the ask page compares them).
                        "usage": dict(getattr(message, "usage", None) or {}),
                        "cost_usd": getattr(message, "total_cost_usd", None),
                    })
                    break
                else:
                    _note_tool_results(message, waiting)
                    for use_id, said in _failed_results(message):
                        yield {"t": "tool_failed", "fork": tag,
                               "tool_use_id": use_id, "error": said}
        except Exception as exc:
            _log.error("[ctrl] fork %s of %s failed: %s", tag, session_id, exc)
            if _is_too_large(exc):
                # The caller (a /voice job) shows str() of what is raised.
                plain = ControlResultTooLarge(_too_large_text(exc, waiting))
                yield _emit({"t": "error", "text": str(plain)})
                raise plain from exc
            yield _emit({"t": "error", "text": str(exc)})
            raise
        finally:
            if reading:
                await gate.release_read()
            if client is not None:
                try:
                    await asyncio.wait_for(client.disconnect(), timeout=10)
                except BaseException as exc:  # noqa: BLE001
                    _log.debug("[ctrl] fork %s disconnect: %s", tag, exc)
            _emit({"t": "done", "fork_session_id": fork_sid})

    def fork_session_of(self, session_id: str, tag: str) -> str | None:
        """The SDK session id of the fork tagged *tag*, read from the
        main session's events log (the fork's ``done`` or ``result``
        event), or None. The newest one wins: a continued fork may
        report a new id."""
        found = None
        try:
            with open(_events_path(session_id), encoding="utf-8") as fh:
                for line in fh:
                    if '"fork_session_id"' not in line:
                        continue
                    try:
                        ev = json.loads(line)
                    except ValueError:
                        continue
                    if ev.get("fork") == tag and ev.get("fork_session_id"):
                        found = ev["fork_session_id"]
        except OSError:
            return None
        return found

    def append_note(
        self,
        session_id: str,
        ask: str,
        status: str,
        result: str,
        tag: str = "",
    ) -> asyncio.Task | None:
        """Append a note about a finished fork to the main session.

        The note is a short turn on the main SDK session (the model is told
        to reply "noted" and use no tools), so its transcript, and every
        fork started after it, carries the ask and its result. Notes take
        the session's fork gate as writer plus the session lock, so
        concurrent finishes append one at a time and never while a fork is
        reading the transcript. The gate place is reserved before this
        returns, so a fork started after this call sees the note.

        Returns the background task (None when no event loop is running).
        """
        result = (result or "").strip()
        if len(result) > _NOTE_RESULT_MAX:
            result = result[:_NOTE_RESULT_MAX] + " [truncated]"
        note = _NOTE_TEMPLATE.format(
            tag=tag or "-", status=status, ask=ask.strip(), result=result or "(none)",
        )
        return self._queue_note(session_id, note, tag, status)

    def append_update_note(
        self, session_id: str, lines: str, tag: str = "",
    ) -> asyncio.Task | None:
        """Append a note of track updates on voice asks to the main session.

        ``lines`` is the text of the updates (one line each, grouped by
        ask). One note carries every update that was waiting, so a batch
        costs one turn on the session, not one per update. Same gate and
        lock as append_note.
        """
        lines = (lines or "").strip()
        if len(lines) > _NOTE_RESULT_MAX:
            lines = lines[:_NOTE_RESULT_MAX] + " [truncated]"
        note = _UPDATE_NOTE_TEMPLATE.format(lines=lines)
        return self._queue_note(session_id, note, tag, "track-updates")

    def _queue_note(
        self, session_id: str, note: str, tag: str, status: str,
    ) -> asyncio.Task | None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            _log.warning("[ctrl] append_note: no running loop")
            return None

        gate = self._get_gate(session_id)
        gate.reserve_write()

        async def _run() -> None:
            await gate.acquire_write()
            try:
                async with self._get_lock(session_id):
                    _append_event(session_id, {
                        "t": "note", "note_for": tag, "status": status,
                        "text": note,
                    })
                    async for _ev in self._run_sdk_turn(session_id, note):
                        pass  # the "noted" ack is not logged
            except Exception as exc:  # noqa: BLE001
                _log.error("[ctrl] note for %s on %s failed: %s", tag, session_id, exc)
                _append_event(session_id, {
                    "t": "error", "text": f"note for {tag} not appended: {exc}",
                })
            finally:
                await gate.release_write()

        task = loop.create_task(_run())
        self._note_tasks.add(task)
        task.add_done_callback(self._note_tasks.discard)
        return task

    # ---------------------------------------------------------------- Voice

    async def _run_send_task(self, session_id: str, text: str) -> None:
        """Background coroutine: run a send_message call, consuming the iterator."""
        try:
            async for _ in self.send_message(session_id, text):
                pass
        except Exception as exc:
            _log.error("[ctrl] _run_send_task error for %s: %s", session_id, exc)

    def queue_voice_message(self, session_id: str, text: str) -> None:
        """
        Fire-and-forget: send *text* to the control session from the
        voice relay without blocking. The SDK turn runs in the background.
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            _log.warning("[ctrl] queue_voice_message: no event loop")
            return

        async def _run() -> None:
            async for _ in self.send_message(session_id, text):
                pass

        task = loop.create_task(_run())
        self._running[session_id] = task
        task.add_done_callback(lambda t: self._running.pop(session_id, None))


# ---------------------------------------------------------------------------
# Tool summary helpers
# ---------------------------------------------------------------------------

def _message_session_id(message) -> str | None:
    """The SDK session id a message carries, or None. The CLI's first
    message (SystemMessage, subtype init) has it in ``data``; a
    ResultMessage has it as an attribute."""
    sid = getattr(message, "session_id", None)
    if not sid:
        data = getattr(message, "data", None)
        if isinstance(data, dict):
            sid = data.get("session_id")
    return sid if isinstance(sid, str) and sid else None


def _tool_summary(name: str, inp: dict) -> str:
    """Return a compact one-line summary of a tool call for display."""
    if name in ("Read", "read"):
        return inp.get("file_path", "?")
    if name in ("Write", "write"):
        return inp.get("file_path", "?")
    if name in ("Edit", "edit"):
        return inp.get("file_path", "?")
    if name in ("Bash", "bash"):
        cmd = inp.get("command", "?")
        return cmd[:80] + ("…" if len(cmd) > 80 else "")
    if name in ("Glob", "glob"):
        return inp.get("pattern", "?")
    if name in ("Grep", "grep"):
        return f"{inp.get('pattern', '?')} in {inp.get('path', '.')}"
    if name == "mcp__scry__scry_sql":
        q = inp.get("query", "?")
        return q[:80] + ("…" if len(q) > 80 else "")
    if name == "mcp__scry__scry_grep":
        return inp.get("pattern", "?")
    return name


def _tool_event(name: str, inp) -> dict:
    """The event a session or a fork yields for one tool call. ``input`` is
    the tool's input as JSON text cut at 500 characters, for display.
    ``directives`` is on the event when the call sends one or more
    directives to a track: ``[{track, subject}]``, read here from the whole
    input (directive_note.py), since a send with a body is longer than the
    cut. The ask job and the reflect chat turn copy it into the ledger
    (running context design, unit R14)."""
    ev = {
        "t": "tool",
        "name": name,
        "summary": _tool_summary(name, inp),
        "input": _safe_json(inp),
    }
    sent = _directive_note.directives_of(name, inp)
    if sent:
        ev["directives"] = sent
    return ev


def _safe_json(obj) -> str:
    """JSON-encode obj, truncating large values."""
    try:
        s = json.dumps(obj)
        return s[:500] + ("…" if len(s) > 500 else "")
    except (TypeError, ValueError):
        return str(obj)[:500]


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

mgr = ControlSessionManager()
