"""Coding-agent session attribution for outbound Probe requests.

Every request carries the id of the coding-agent session driving it, when
there is one, so the backend can record which conversation produced a run and
search can walk from a session to the work that came out of it.

Same contract shape as :mod:`probe.foundation.request_identity.request_identity`: validated, bounded, and
fail-open. Malformed input produces NO header rather than a bad one, and the
backend treats what does arrive as untrusted — it is recorded against the run
and never consulted for authorization. A spoofed id yields a dead link, never
access to someone else's transcript.

ONLY agents whose transcripts are actually captured are reported. Claude Code
ships with capture support. Codex is reported only when its tap has a local
credential, which is the durable evidence that this device completed pairing;
merely running under Codex must not create a transcript link that can never
resolve. pi ships with capture support like Claude Code.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..foundation.durable import homedir

#: Request headers naming the coding agent and its session.
AGENT_HEADER = "X-Probe-Agent"
AGENT_SESSION_HEADER = "X-Probe-Agent-Session"
#: When a write's work happened (swarm friction R2), sent beside the session
#: headers: the server dates the session's effort by it instead of by the
#: write's arrival, inside a window it clamps to. The outbox drain sends an
#: op's `enqueued_at` (`transport.event_at_scope`); a process run with
#: `EVENT_AT_ENV` -- the Probe daemon's `probe` commands, dated at the oldest
#: event of the work they file -- sends that. A scope wins over the environment.
EVENT_AT_HEADER = "X-Probe-Event-At"
EVENT_AT_ENV = "PROBE_EVENT_AT"
#: Who made a write (swarm friction R41), sent beside the session headers as
#: `RUN_WRITE_ORIGIN` when a run process made it: a process that opened a run
#: for itself (`probe.init()`, `Client.run()` in a script, a job joining
#: `PROBE_RUN_ID`), `probe exec`'s launcher, and what those start. Never the
#: agent's own `probe` commands or the Probe daemon's. The server still marks
#: the experiment with the session (the run is its work) but counts no
#: activity: a background job filing runs while its agent sits idle at its
#: prompt is not the agent working. A queued op records it
#: (`get_write_origin`) and is sent with it whoever drains it. A command a person
#: ran (`cli.output.is_typed_by_person`), in no agent's session, sends `PERSON_WRITE_ORIGIN`.
WRITE_ORIGIN_HEADER = "X-Probe-Write-Origin"
RUN_WRITE_ORIGIN = "run"
PERSON_WRITE_ORIGIN = "person"
#: Marks a run process and what it starts (`mark_run_process`), naming the
#: session it runs as (`<agent>:<id>`, `queued_session`'s spelling). A request
#: is the run's only while it is sent as THAT session, so a coding agent started
#: beneath a run (an eval harness, `probe exec -- claude`) is its own writer.
RUN_PROCESS_ENV = "PROBE_RUN_PROCESS"
#: The hosted MCP's opt-in, sent beside the two above: with it set to "1" and
#: the caller's session known, `search` and `browse` leave out every
#: project, experiment and run THAT session created (the backend's
#: `exclude_origin_session`). The Probe daemon's reader sends it, because the
#: session it reads beside is being recorded as it goes, and its own fresh
#: records are never the team's prior work. Absent -> nothing changes.
HIDE_SESSION_WORK_HEADER = "X-Probe-Hide-Session-Work"

# Session ids are uuids today. The bound and charset are the real guard: this
# value is interpolated into an HTTP header, so anything with whitespace,
# control characters or header delimiters is rejected outright rather than
# escaped. Deliberately looser than a strict uuid match so a future agent that
# uses a different id shape still works without a client release.
_MAX_SESSION_LENGTH = 200
# \A/\Z, not ^/$: `$` also matches just before a trailing newline, and this
# exact string composes the cross-repo graph canonical_id, where a stray
# newline yields a node that silently never merges with the transcript side.
_SESSION_RE = re.compile(r"\A[A-Za-z0-9._:-]{8,200}\Z")

# Leading semver out of a version string that may carry a suffix. Claude Code
# reports "2.1.219 (Claude Code)", NOT a bare semver, so a strict parse finds
# nothing and every client looks too old.
_LEADING_SEMVER_RE = re.compile(r"^\s*(\d+)\.(\d+)\.(\d+)")


@dataclass(frozen=True)
class AgentSpec:
    """One coding agent and how to read its session out of the environment."""

    label: str
    """Matches the engine connector's agent label, so both sides compose the
    same graph canonical_id (``agent_session:{label}:{session_id}``)."""

    detect_env: tuple[str, ...]
    """Any one of these being set means we are running under this agent."""

    session_env: str | None
    """Where the session id lives, or None if the agent does not expose one."""

    captured: bool
    """Whether transcripts for this agent actually reach Probe."""

    version_env: str | None = None
    min_version: tuple[int, int, int] | None = None
    """Below this version the agent does not export its session id at all."""

    display: str = ""


# The table is the harness registry's (probe/foundation/harness_registry/harnesses.json): one row
# per coding agent, in DETECTION ORDER (the first whose marker is set wins).
# What the rows encode, and why:
#
# - Claude Code only exports CLAUDE_CODE_SESSION_ID to Bash subprocesses from
#   2.1.132 onward. Below that the variable is simply absent, which is
#   indistinguishable from "not Claude Code" unless we also read the version --
#   hence version_env, so an old client gets a "you need to upgrade" answer
#   instead of silence. There is deliberately no child-session handling:
#   CLAUDE_CODE_CHILD_SESSION is a BOOLEAN FLAG ("1"), not an id, and
#   CLAUDE_CODE_SESSION_ID still holds the real session id when it is set.
# - pi's CLI and RPC entry points always set PI_CODING_AGENT ("true") on every
#   child process and stamp PI_SESSION_ID too. pi ALSO sets the generic
#   AI_AGENT=pi, deliberately NOT used: a variable named for "any AI agent" is
#   exactly the one some other harness will export next, and misdetecting that
#   harness as pi is this table's worst failure.
def _agents() -> tuple[AgentSpec, ...]:
    from probe.foundation.harness_registry import get_registry

    return tuple(
        AgentSpec(
            label=h.id,
            detect_env=h.detect_env,
            session_env=h.session_env,
            captured=h.captured,
            version_env=h.version_env,
            min_version=h.min_version,
            display=h.display,
        )
        for h in get_registry().all()
    )


AGENTS: tuple[AgentSpec, ...] = _agents()


def _capture_paired(label: str, env: Mapping[str, str]) -> bool:
    """Whether this harness has a local capture credential.

    For a harness whose session variable is set in every shell, Probe or not
    (Codex), a session is only worth attributing once capture is paired:
    otherwise the link could never resolve. The tap accepts its environment
    token, a paired token file or a usable machine key. The plugin
    dir override is also the tap's test/development hook, so this stays
    deterministic without touching a user's real state.
    """
    from probe.foundation.harness_registry import get_registry

    capture = get_registry().get(label).capture
    if capture is None:
        return False
    if (env.get(capture.token_env) or "").strip():
        return True
    configured = env.get(capture.plugin_dir_env)
    if configured:
        root = Path(configured)
    else:
        current = homedir.home() / capture.plugin_dir
        legacy = homedir.home() / capture.legacy_plugin_dir if capture.legacy_plugin_dir else None
        root = legacy if legacy is not None and legacy.exists() and not current.exists() else current
    try:
        if (root / ".token").read_text(encoding="utf-8").strip():
            return True
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError):
        return False
    # A tap paired by the machine key has no legacy file. Never lend this
    # machine's pairing to a caller describing another environment.
    if env is not os.environ:
        return False
    try:
        from probe.sdk.settings.machine_key import can_capture_with_machine_key
        from probe.sdk.settings.settings import load_context

        return can_capture_with_machine_key(root, load_context())
    except Exception:  # noqa: BLE001 -- attribution is optional
        return False


def _attribution_needs_pairing(label: str) -> bool:
    from probe.foundation.harness_registry import get_registry

    return get_registry().get(label).attribution_requires_pairing


def _env(env: Mapping[str, str] | None) -> Mapping[str, str]:
    if env is None:
        adopt_harness_process_session()
        return os.environ
    return env


_ADOPTED = False


def forgo_harness_process_session() -> None:
    """This process adopts no harness session (`adopt_harness_process_session`
    becomes a no-op): for a command that reads no session and must start no
    process (`probe status`), since the ancestor walk is `ps` without /proc."""
    global _ADOPTED
    _ADOPTED = True


def adopt_harness_process_session() -> dict[str, str]:
    """Name this process's coding-agent session in the environment when the
    agent itself did not (Kimi Code puts no session id in its shells).

    The agent's hook recorded "harness process P runs session S"
    (`session_marker.record_harness_process`); a `probe` command or a script the
    agent started walks up to P and finds it, stopping at any nearer coding agent
    (a Claude Code started inside Kimi is Claude Code's). The id then goes into
    ``os.environ`` under the registry's ``session_env`` for that harness, so this
    process AND everything it starts (a training script, a launcher forwarding
    the session to a remote job) resolve it the ordinary way. The markers of
    other agents that P inherited (Kimi run from a Claude Code or pi shell) are
    dropped: P is the agent driving this process. With two agents' variables
    set and no record (a Codex started from a Claude Code shell), the nearest
    agent above this process keeps its own and the others' are dropped, when the
    walk is sure (`_find_nearest_agent_env`). Runs once per process. Never raises. Returns what it set ({} when nothing)."""
    global _ADOPTED
    if _ADOPTED:
        return {}
    _ADOPTED = True
    change = harness_process_env(os.environ)
    if change is None:
        return {}
    values, drop = change
    for key in drop:
        os.environ.pop(key, None)
    os.environ.update(values)
    return dict(values)


def harness_process_env(
    environ: Mapping[str, str], pid: int | None = None
) -> tuple[dict[str, str], tuple[str, ...]] | None:
    """What `adopt_harness_process_session` changes in `environ`, the
    environment of the process whose ancestry is walked from `pid` (default:
    this process's parent): `({session variable: id}, variables to drop)`, or
    None when nothing changes. Never raises. The one rule, also for another
    process than this one (the Probe service's caller, `session_env_of_process`):
    a session a harness process recorded (Kimi Code), else, when two or more
    agents' variables are set, the nearest of those agents above the process,
    when the walk is sure."""
    try:
        from probe.foundation.harness_registry import get_registry

        registry = get_registry()
        recorded = _find_recorded_session_env(environ, registry, pid)
        if recorded is not None:
            return recorded
        return _find_nearest_agent_env(environ, registry, pid)
    except Exception:  # noqa: BLE001 -- attribution must never break a command
        return None


def _get_agent_keys(harness) -> tuple[str, ...]:
    """The variables that say a process runs under `harness` (registry row)."""
    return (*harness.detect_env, *((harness.session_env,) if harness.session_env else ()))


def _find_recorded_session_env(environ, registry, pid):
    """`harness_process_env` for a harness that records its process (Kimi Code)."""
    from probe.sdk import session_marker

    if not any(h.process_title for h in registry.all()):
        return None
    stop_titles = tuple(h.binary for h in registry.all() if h.binary and not h.process_title)
    found = session_marker.harness_process(pid=pid, stop_titles=stop_titles)
    if found is None:
        return None
    harness = registry.find(found[0])
    if harness is None or not harness.session_env:
        return None
    inherited = session_marker.process_environ(found[2])
    carried = environ.get(harness.session_env)
    # A session this process already carries, set below the harness process
    # (a job adopted it earlier), stays: a TUI's /new must not reassign the
    # job's later children. One the harness process itself inherited (a new
    # Kimi started from inside such a job) is stale.
    if carried and (inherited is None or inherited.get(harness.session_env) != carried):
        return None
    others = tuple(key for other in registry.all() if other.id != harness.id for key in _get_agent_keys(other))
    # Another agent's marker that the harness process itself did not have
    # was set below it: a nearer agent (pi run inside Kimi) owns this process.
    if inherited is not None and any(
        environ.get(key) and inherited.get(key) != environ.get(key) for key in others
    ):
        return None
    return {harness.session_env: found[1]}, others


def _find_nearest_agent_env(environ, registry, pid):
    """`harness_process_env` when two or more agents' variables are set: one agent
    started inside another (Codex from a Claude Code shell) or markers inherited
    from an outer shell (a tmux server started there). The variables alone cannot
    say which is inner, so the nearest of them above the process wins and the
    others' variables go. A winner with no id of its own names no session: never
    the outer agent's.

    An agent that exports its own pid (the registry's `pid_env`, `CLAUDE_PID`) is
    that process whatever its title (Claude Code run as `node .../cli.js`). When
    every process up to the machine's pid 1 was read, another agent is among them
    and that pid is not, its variables came from elsewhere (a tmux server started
    from its shell) and go too. Seeing no agent at all proves nothing: a detached
    job (`nohup`) hangs off pid 1 whoever started it.

    Otherwise only a sure answer changes anything, and `session_agent_from_env`'s
    order stands:
    - the winner's own environment (Linux) must hold the others' values: one set
      below it means a nearer agent the walk could not name (pi can show as
      `node .../cli.js`);
    - unreadable (macOS), each other agent must be found above it, unless the
      winner is a sandbox's namespace init (nothing above it is visible)."""
    from probe.sdk import session_marker

    present = [h for h in registry.all() if any(environ.get(key) for key in _get_agent_keys(h))]
    if len(present) < 2:
        return None
    names = {h.id: tuple(name for name in (h.binary, h.process_title) if name) for h in present}
    own_pid = {}
    for harness in present:
        raw = environ.get(harness.pid_env) if harness.pid_env else None
        if raw and raw.isascii() and raw.isdigit() and int(raw) > 1:
            own_pid[harness.id] = int(raw)
    found, complete = session_marker.find_agent_ancestors(
        names, pid=pid, pids={number: agent for agent, number in own_pid.items()})
    above = {at for _agent, at, _sandbox in found}
    stale = {agent for agent, number in own_pid.items()
             if complete and number not in above and agent not in {a for a, *_ in found}
             and any(other != agent for other, *_ in found)}
    fallback = ({}, tuple(key for h in present if h.id in stale for key in _get_agent_keys(h))) if stale else None
    live = [h for h in present if h.id not in stale]
    found = [entry for entry in found if entry[0] not in stale]
    if len(live) < 2 or not found:
        return fallback
    nearest, at, sandbox = found[0]
    others = [h for h in live if h.id != nearest]
    launched = session_marker.process_environ(at)
    if launched is not None:
        keys = [key for h in others for key in _get_agent_keys(h)]
        if any(environ.get(key) and environ.get(key) != launched.get(key) for key in keys):
            return fallback
    elif not sandbox and not all(any(agent == h.id for agent, *_ in found[1:]) for h in others):
        return fallback
    return {}, tuple(key for other in registry.all() if other.id != nearest for key in _get_agent_keys(other))


def session_env_of_process(pid: int) -> dict[str, str]:
    """`{session variable: id}` naming the coding-agent session another process
    `pid` runs in, as that process's own `probe` would resolve it: its
    environment (Linux /proc; none elsewhere), the harness-process marker found
    from it upward (Kimi Code) or the nearest of two agents whose variables it
    carries, then `session_agent_from_env`'s precedence. {}
    when none. Never raises. For the Probe service's caller: the service hands
    its pid to the action's child (`probe.core.run`)."""
    try:
        from probe.foundation.harness_registry import get_registry
        from probe.sdk import session_marker

        environ = dict(session_marker.process_environ(pid) or {})
        change = harness_process_env(environ, pid=pid)
        if change is not None:
            values, drop = change
            for key in drop:
                environ.pop(key, None)
            environ.update(values)
        resolved = session_agent_from_env(environ)
        if resolved is None:
            return {}
        harness = get_registry().find(resolved[0])
        if harness is None or not harness.session_env:
            return {}
        return {harness.session_env: resolved[1]}
    except Exception:  # noqa: BLE001 -- the caller then reads as naming no session
        return {}


def detect_agent(env: Mapping[str, str] | None = None) -> AgentSpec | None:
    """The coding agent driving this process, or None."""
    e = _env(env)
    for spec in AGENTS:
        if any(e.get(key) for key in spec.detect_env):
            return spec
    return None


def is_agent_command(env: Mapping[str, str] | None = None) -> bool:
    """Does a coding agent run this command: its marker in the environment, or a chat's id?"""
    return session_id_from_env(env) is not None or detect_agent(env) is not None


def is_terminal(stream: object) -> bool:
    try:
        return stream is not None and stream.isatty()
    except (AttributeError, OSError, ValueError):  # a closed stream, or a stand-in that cannot say
        return False


def is_person(stream: object) -> bool:
    """Is `stream` a terminal a person reads? Anyone nobody can place (a coding agent's shell, a job, a Probe service
    child) gets the plain text. The terminal is asked first: a pipe costs one call and imports nothing."""
    return is_terminal(stream) and not is_known_program()


def is_known_program() -> bool:
    """Does a coding agent, a run's job or the Probe daemon run this command?"""
    from .settings.settings import RUN_ID_ENV

    # Inside a run: `probe exec` gives the job a terminal of its own (`sdk/capture/logs/tee.py`), so a `probe` call in it
    # looks typed by a person and is not.
    if os.environ.get(RUN_ID_ENV) or os.environ.get(DAEMON_SESSION_ENV):
        return True
    return is_agent_command()


def parse_version(raw: object) -> tuple[int, int, int] | None:
    """Leading ``major.minor.patch`` from a version string, tolerating a suffix."""
    if not isinstance(raw, str):
        return None
    match = _LEADING_SEMVER_RE.match(raw)
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def valid_session_id(raw: object) -> bool:
    """Whether a value is safe and plausible enough to send as a header."""
    return isinstance(raw, str) and len(raw) <= _MAX_SESSION_LENGTH and bool(_SESSION_RE.match(raw))


def resolve_agent_session(
    env: Mapping[str, str] | None = None,
) -> tuple[str, str] | None:
    """``(agent_label, session_id)`` for the current session, or None.

    None whenever we are not under a supported agent, the agent's transcripts
    are not captured, the client is too old to export its session, or the value
    present is not header-safe. Never raises: attribution is telemetry, and a
    run must never fail to be created because of it.
    """
    spec = detect_agent(env)
    if spec is None:
        # No agent on THIS machine: a job a launcher shipped somewhere else
        # (Modal, Ray, Slurm) may still carry the session that launched it.
        return forwarded_agent_session(env)
    if not spec.captured or spec.session_env is None:
        return None
    values = _env(env)
    if _attribution_needs_pairing(spec.label) and not _capture_paired(spec.label, values):
        return None
    session_id = values.get(spec.session_env)
    if not valid_session_id(session_id):
        return None
    assert isinstance(session_id, str)  # narrowed by valid_session_id
    return (spec.label, session_id)


#: The agent session a LAUNCHER hands to the job it starts, as
#: ``<agent_label>:<session_id>``, next to ``PROBE_RUN_ID`` (audit E2). A remote
#: job (Modal, Ray, Slurm) has none of the agent's own variables, and forwarding
#: those would not be enough: detection keys on a MARKER (``CLAUDECODE``,
#: ``PI_CODING_AGENT``) that would make the job believe it IS the agent, and
#: Codex also needs a paired tap on the machine. So the session travels under
#: Probe's own name and is read ONLY when no agent is detected here, which keeps
#: every local process byte-identical to before. Same bounds as the header: a
#: malformed value is ignored, never sent.
FORWARDED_SESSION_ENV = "PROBE_AGENT_SESSION"


def forwarded_agent_session(env: Mapping[str, str] | None = None) -> tuple[str, str] | None:
    """``(agent_label, session_id)`` from :data:`FORWARDED_SESSION_ENV`, or None."""
    raw = (_env(env).get(FORWARDED_SESSION_ENV) or "").strip()
    label, sep, session_id = raw.partition(":")
    if not sep:
        return None
    captured = {spec.label for spec in AGENTS if spec.captured and spec.session_env}
    if label not in captured or not valid_session_id(session_id):
        return None
    return (label, session_id)


def forwarding_env(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """What a launcher adds to a job's environment so the job's runs carry this
    session: ``{PROBE_AGENT_SESSION: "<agent>:<id>"}``, or ``{}`` outside one."""
    resolved = resolve_agent_session(env)
    if resolved is None:
        return {}
    return {FORWARDED_SESSION_ENV: f"{resolved[0]}:{resolved[1]}"}


def queued_session(env: Mapping[str, str] | None = None) -> str | None:
    """This process's agent session as an outbox op records it (`<agent>:<id>`,
    the forwarded spelling), or None. A queued op is sent as the session that
    QUEUED it (`transport.queued_session_scope`): one outbox worker drains every
    session's backlog on a machine, and its own session is not theirs."""
    return forwarding_env(env).get(FORWARDED_SESSION_ENV)


def recorded_session_headers(recorded: str | None) -> dict[str, str]:
    """The session headers for a session `queued_session` recorded; ``{}``
    for none, or for one this version would not send."""
    resolved = forwarded_agent_session({FORWARDED_SESSION_ENV: recorded}) if recorded else None
    return {} if resolved is None else {AGENT_HEADER: resolved[0], AGENT_SESSION_HEADER: resolved[1]}


def mark_run_process() -> None:
    """From now on this process, and what it starts, is a run process for the
    agent session it runs as (`RUN_PROCESS_ENV`). Nothing to mark without a
    session: its writes carry none. Never raises: attribution is telemetry.
    Writes the environment only when it changes: a `run()` after the first, in
    a process whose native threads may be reading it, leaves it alone."""
    try:
        session = queued_session()
        if session and os.environ.get(RUN_PROCESS_ENV) != session:
            os.environ[RUN_PROCESS_ENV] = session
    except Exception:  # noqa: BLE001 -- a run must never fail to open over this
        pass


def is_run_process(session: str | None, env: Mapping[str, str] | None = None) -> bool:
    """Was this process (``env``, else `os.environ`) marked as `session`'s run
    (`mark_run_process`)? `session` is `<agent>:<id>`. A coding agent started
    beneath a run runs as another session, so it is not its run process."""
    marked = (os.environ if env is None else env).get(RUN_PROCESS_ENV, "")
    return bool(session) and marked == session


#: Did a person type this process's command? The CLI says so per command; never in the environment, where a job
#: started here would inherit it.
_is_typed_by_person = False


def set_typed_by_person(is_typed: bool) -> None:
    global _is_typed_by_person
    _is_typed_by_person = is_typed


def get_write_origin(session: str | None) -> str | None:
    """`RUN_WRITE_ORIGIN` when a write sent as `session` (`<agent>:<id>`) is a
    run process's: this process was marked as that session's run. With no
    session, `PERSON_WRITE_ORIGIN` for a person's own command. Else None.
    An outbox op records it beside its session, so a queued write keeps its
    writer whichever process drains it."""
    if not session:
        return PERSON_WRITE_ORIGIN if _is_typed_by_person else None
    return RUN_WRITE_ORIGIN if is_run_process(session) else None


def queued_event_at(env: Mapping[str, str] | None = None) -> str | None:
    """`EVENT_AT_ENV` as an outbox op records it, or None: a daemon command's
    write that fails over into the outbox keeps the time its work happened."""
    value = (os.environ if env is None else env).get(EVENT_AT_ENV, "").strip()
    return value[:64] or None


def session_id_from_env(env: Mapping[str, str] | None = None) -> str | None:
    """This conversation's id, for the surfaces that only need to NAME it.

    Deliberately NOT ``resolve_agent_session``, whose extra gates exist for
    transcript attribution: it returns None when ``captured`` is false and when
    the Codex tap is unpaired, because an unattributable session must not be
    stamped on a run. The tracking switch asks a different question -- WHICH
    conversation am I -- and a session nobody captures is still a session whose
    tracking the researcher may turn off. Gating this on capture is what made
    ``probe session status`` unreadable under pi.

    The env-var-per-agent knowledge stays in ``AGENTS`` and nowhere else: the
    CLI used to hardcode Claude Code's and Codex's own variables, so pi's
    ``PI_SESSION_ID`` was already in the table above and still resolved to
    nothing.
    """
    resolved = session_agent_from_env(env)
    return resolved[1] if resolved else None


def session_agent_from_env(env: Mapping[str, str] | None = None) -> tuple[str, str] | None:
    """``(agent_label, session_id)`` for this conversation: `session_id_from_env`
    plus WHICH coding agent's variable carried the id (daemon reads: `probe ask`
    and `probe session track` answer by that agent's "Who records" profile).
    Same resolution order, so the two can never name different sessions."""
    values = _env(env)
    # A DEDICATED marker first. `detect_agent` returns the first spec matching
    # any `detect_env`, and Codex's `CODEX_THREAD_ID` is both its marker and its
    # id -- so a stale Codex id exported into a pi shell detects as Codex and
    # wins, purely because Codex sits higher in the table. A variable that is
    # only ever a marker (`PI_CODING_AGENT`, `CODEX_SANDBOX`, `CLAUDECODE`) is
    # strictly better evidence of which agent is running than one that doubles
    # as payload, so it is consulted first. `detect_agent` itself is unchanged:
    # its ordering is load-bearing for attribution elsewhere.
    for candidate in AGENTS:
        if candidate.session_env is None:
            continue
        markers = [key for key in candidate.detect_env if key != candidate.session_env]
        if not markers or not any(values.get(key) for key in markers):
            continue
        session_id = values.get(candidate.session_env)
        if valid_session_id(session_id):
            assert isinstance(session_id, str)
            return (candidate.label, session_id)
    spec = detect_agent(env)
    if spec is not None and spec.session_env is not None:
        session_id = values.get(spec.session_env)
        if valid_session_id(session_id):
            assert isinstance(session_id, str)
            return (spec.label, session_id)
    # Detection FIRST, then any session variable we know of. The fallback runs
    # only when no agent marker matched at all, which is a shell someone set up
    # by hand -- and refusing those would be a regression: the two hardcoded
    # variables this replaced needed no marker, so `CLAUDE_CODE_SESSION_ID=x`
    # alone used to resolve and must keep resolving. Table order decides if a
    # hand-made env somehow carries two, which is deterministic and documented.
    for candidate in AGENTS:
        if candidate.session_env is None:
            continue
        session_id = values.get(candidate.session_env)
        if valid_session_id(session_id):
            assert isinstance(session_id, str)
            return (candidate.label, session_id)
    return None


def outdated_client(env: Mapping[str, str] | None = None) -> tuple[str, str] | None:
    """``(display_name, minimum_version)`` when the agent is too old to attribute.

    Distinguishes "your Claude Code predates session export" from "you are not
    running a coding agent", so the one-time upgrade nudge only fires at people
    it can actually help. None when there is nothing to say.
    """
    spec = detect_agent(env)
    if spec is None or not spec.captured or spec.min_version is None or spec.version_env is None:
        return None
    # Already attributing: nothing to nudge about.
    if resolve_agent_session(env) is not None:
        return None
    current = parse_version(_env(env).get(spec.version_env))
    if current is None or current >= spec.min_version:
        # Unknown or new-enough version: the session is missing for some other
        # reason, and telling someone to upgrade would be wrong.
        return None
    return (spec.display, ".".join(str(part) for part in spec.min_version))


#: This chat's Probe switch, for the server's session record (`session_marker.switch_report`;
#: app/capture/sessions/switch_report.py reads it).
AGENT_SWITCH_HEADER = "X-Probe-Agent-Switch"
DAEMON_SESSION_ENV = "PROBE_DAEMON_SESSION"
DAEMON_SWITCH_ENV = "PROBE_DAEMON_SWITCH"
_DAEMON_REPORT = re.compile(
    r"state=daemon;control=(?:auto|manual);by=(?:person|agent|auto|default|unrecorded);"
    r"recorder=daemon(?:;at=[0-9]{1,12}\.[0-9]{3})?"
)


def build_daemon_switch_env(session_id: str) -> dict[str, str]:
    """Snapshot only the watched chat's recording switch for one jailed CLI command."""
    value = _build_local_switch_headers(session_id).get(AGENT_SWITCH_HEADER, "")
    if not _DAEMON_REPORT.fullmatch(value):
        return {}
    return {DAEMON_SWITCH_ENV: f"{session_id} {value}"}


def build_switch_headers(session_id: str | None) -> dict[str, str]:
    """Prefer the live switch. A jailed CLI cannot read the machine's switch files."""
    local = _build_local_switch_headers(session_id)
    if local or not session_id or session_id != os.environ.get(DAEMON_SESSION_ENV):
        return local
    # The outbox can deliver a different chat's request. Never lend it the watched chat's switch.
    watched, _, value = os.environ.get(DAEMON_SWITCH_ENV, "").partition(" ")
    if watched == session_id and valid_session_id(watched) and _DAEMON_REPORT.fullmatch(value):
        return {AGENT_SWITCH_HEADER: value}
    return {}


def _build_local_switch_headers(session_id: str | None) -> dict[str, str]:
    if not session_id:
        return {}
    try:
        from probe.sdk import session_marker

        report = session_marker.switch_report(session_id)
    except Exception:
        return {}
    if report is None:
        return {}
    fields = [f"{key}={report[key]}" for key in ("state", "control", "by", "recorder")]
    if report.get("at") is not None:
        fields.append(f"at={report['at']:.3f}")
    return {AGENT_SWITCH_HEADER: ";".join(fields)}


def agent_session_headers(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Headers naming the current agent session, or ``{}`` — never a blank header."""
    resolved = resolve_agent_session(env)
    if resolved is None:
        return {}
    agent, session_id = resolved
    return {AGENT_HEADER: agent, AGENT_SESSION_HEADER: session_id}


#: The values `authored_by` takes on the wire. Spelled as literals rather
#: than imported from `probe.generated.models.Authorship` on purpose: this
#: module is stdlib-only (see the header — a Miles actor spilling metric
#: batches must not drag pydantic in), and the enum is a `StrEnum` whose members
#: serialize to exactly these strings. `agent/tests/test_authorship_default.py`
#: pins the spellings against the generated enum so they cannot drift.
#: `agent` is an agent's chosen words; `composed` is a placeholder Probe or a
#: library made up (a `ComposedName`), which anyone may replace and which never
#: overwrites a chosen name (409 `NAME_IS_KEPT`).
AUTHORSHIP_AGENT = "agent"
AUTHORSHIP_HUMAN = "human"
AUTHORSHIP_COMPOSED = "composed"

class ComposedName(str):
    """A run name Probe composed itself (a fallback, a trial number), so its run declares ``"composed"``
    and an agent may rename it. Mark it last: ``str()`` returns a plain str and drops the mark."""


def default_authorship(
    env: Mapping[str, str] | None = None, *, is_new_run_name: bool = False
) -> str | None:
    """``"agent"`` when a coding agent is driving this process, else ``None``.

    A NEW RUN'S NAME IS ``None`` UNDER AN AGENT TOO (``is_new_run_name``). The name a
    script gives its run is an identifier code reads (a pane finds ``baseline`` by it),
    and who typed it into the script is exactly what the environment cannot tell. Left
    undeclared, the server keeps it (`authorship_locked`), so the daemon never
    renames it. Names Probe makes up are `ComposedName` and declare.

    THE ONE HEURISTIC IN THE AUTHORSHIP PATH, and it answers the only question
    the environment can answer. Whether a PROGRAM is running the command is
    readable from `AGENTS`; who COMPOSED the words is not -- a researcher
    dictating a title to a coding agent and that agent inventing one are
    identical from here. `app/core/authorship.py` states the rule this obeys:
    "the writer says which it is". So the writer (the agent composing the
    command) overrides with `--authored-by`, and this only supplies the default
    when it says nothing.

    NONE, NEVER ``"human"``. A missing `authored_by` means "this caller has not
    been taught to say", and the server then applies its historical inference.
    Returning `"human"` here would be a NEW claim about a person, made by a
    heuristic, which is the exact move that module exists to prevent -- and it
    keeps a person typing in a bare terminal byte-identical on the wire to
    every release before this one.

    `detect_agent` rather than `resolve_agent_session`: the latter's extra gates
    (captured transcripts, a paired Codex tap) exist for ATTRIBUTION, and an
    agent whose session is not attributed (an unpaired Codex) is still a program
    composing a name.

    THE PROBE DAEMON COUNTS TOO. Its `probe` calls run with a stripped
    environment (`daemon/agent/tools/tools.py::_base_env`) that carries no coding-agent
    marker, only `PROBE_DAEMON_SESSION`. Without this check every name and
    description the daemon wrote arrived undeclared and was locked as a
    person's choice, and no agent could change it again.
    """
    e = _env(env)
    if e.get(DAEMON_SESSION_ENV):
        return AUTHORSHIP_AGENT
    if is_new_run_name:
        return None
    return AUTHORSHIP_AGENT if detect_agent(e) is not None else None
