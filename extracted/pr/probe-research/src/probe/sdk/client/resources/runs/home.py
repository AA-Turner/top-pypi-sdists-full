"""Where a run opens when its caller names no project: ONE order for the SDK, the CLI and
offline runs (session-project D3). Network-free: the create path checks what it names
(twin: app/runs). A run naming no project reads the defaults (`FROM_ENV`, daemon-files-runs B1);
with none set, a daemon session waits for the daemon's pick, a person at a terminal is asked, and
anything else is refused saying what fits (plan T2, T3)."""

from __future__ import annotations

import contextlib
import enum
import os
import sys
import time
from collections.abc import Callable, Iterator, Mapping
from typing import Any, NamedTuple

from probe.foundation.compat.compat import StrEnum

from .... import agent_session, errors, session_marker, writer_requests
from ....settings.settings import ProjectSource, Settings
from ....settings.hosted import is_same_service

#: The run metadata key that says which unnamed home a run opened in (D4).
HOME_SOURCE_KEY = "home_source"
#: The run metadata key set (true) when the caller named no project, or passed `FROM_ENV` (D76, B1).
HOME_FROM_ENV_KEY = "home_from_env"
#: The run metadata key for how long the run waited for the daemon's pick, in seconds.
HOME_WAIT_KEY = "home_wait_s"
#: The marks that say where a run's project came from and how long it waited for it: what a chat's project bound into
#: a waiting run's create carries, and what an explicit project (`probe sync --project`) drops.
HOME_MARK_KEYS = (HOME_SOURCE_KEY, HOME_WAIT_KEY)
#: How long a run waits for the daemon to pick its session's project, in seconds. A writer
#: request queued behind a bite already running waits for it (~70 s seen), then ~20 s to pick.
HOME_WAIT_S = 90.0
HOME_POLL_S = 0.5
#: What the waiting run asks the session's daemon writer (`probe ask --writer`'s file format).
HOME_REQUEST_TEXT = "A run is starting and needs this session's project: set it now with `probe session project set`."
#: How an `id:` ref is spelled: only ever the id (`Client._project_named`).
ID_PREFIX = "id:"


class ProjectFromEnv(enum.Enum):
    """The type of `FROM_ENV`, a value of `project=` (D26): a sentinel, so no slug can spell it."""

    FROM_ENV = "from_env"

    def __repr__(self) -> str:
        return "probe.FROM_ENV"


#: `project=probe.FROM_ENV`: take the run's project from `PROBE_PROJECT`, else this session's
#: project, else `probe project use`. Naming no project means the same (B1, replacing R22);
#: kept for existing scripts and launchers (D5; CLI alias: `--project-from-env`).
FROM_ENV = ProjectFromEnv.FROM_ENV


class HomeSource(StrEnum):
    """Which rule named a run's home (`resolve_run_home`), first match wins."""

    EXPLICIT = "explicit"  # project= / experiment= (--project / --experiment), or resolve(project=)
    ENV = "env"  # PROBE_PROJECT
    SESSION = "session"  # this session's project (`probe session project set`), the daemon's or an inline chat's agent's
    CONTEXT = "context"  # this computer's active project (`probe project use`)
    PICKED = "picked"  # typed by the person at this terminal when nothing named one (`ProjectPicker`)


#: Homes nobody typed for this run: kept in its metadata (D76: `env` too).
RECORDED_SOURCES = frozenset({HomeSource.ENV, HomeSource.SESSION, HomeSource.CONTEXT, HomeSource.PICKED})
#: The ones also said aloud on stderr (`make_notice`): a job's own PROBE_PROJECT is not news.
NOTICED_SOURCES = frozenset({HomeSource.SESSION, HomeSource.CONTEXT, HomeSource.PICKED})

_NOTICE_REASONS = {
    HomeSource.SESSION: "this session's project",
    HomeSource.CONTEXT: "this computer's active project from `probe project use`",
    HomeSource.PICKED: "picked just now",
}
#: Who set this session's project (the record's `set_by`), as the notice names it; a record an older CLI wrote names
#: no one, so the notice claims no one.
_SESSION_SETTERS = {
    session_marker.HOME_SET_BY_DAEMON: "set by the Probe daemon",
    session_marker.HOME_SET_BY_CHAT: "set in this chat with `probe session project set`",
    session_marker.HOME_SET_BY_EXAMPLE: "set by `probe example start`",
}


class MissingHome(StrEnum):
    """Why nothing will name a run's home (`get_missing_home_case`); each has its own fix."""

    HAND_RUN = "hand_run"  # no coding agent in the environment: a person ran it
    JOB = "job"  # nor one here, on a machine a scheduler started (`ephemeral.MACHINE_MARKERS`): a launcher's job, or
    #              a person or an agent's tmux on a rented pod, which looks the same from here
    NOT_DAEMON = "not_daemon"  # an agent session the Probe daemon does not record
    DAEMON_DOWN = "daemon_down"  # the `daemon` state, but its worker is not running
    DAEMON_SLOW = "daemon_slow"  # the daemon did not pick one within HOME_WAIT_S
    DAEMON_ITSELF = "daemon_itself"  # the daemon's own `probe` command (`PROBE_DAEMON_SESSION`)
    ELSEWHERE = "elsewhere"  # the session's project is set, but on another server or team


#: Every way to name a project, for the agent cases.
_NAME_ONE = ("Set PROBE_PROJECT=<slug>, or pass project= (CLI: --project), or run `probe project use <slug>`; "
             "if none fits, `probe project create <slug> --kind <kind> --group <topic> --name \"...\"`.")
#: For a run started on this machine: by a person, or by an agent whose session its tmux lost.
_HAND_RUN_FIX = (
    "Set PROBE_PROJECT=<slug>, or pass project= "
    '(probe.init(project="<slug or id>"); CLI: --project), or set one for this computer: '
    "probe project use <slug>. Your projects: probe project suggest. "
    "None fits: probe project create <slug> --kind <kind> --group <topic> --name \"...\". "
    "Started by a coding agent outside `probe exec` (tmux, nohup, a remote controller)? Run "
    "`eval \"$(probe session env)\"` in the agent's shell first (tmux: start its own server, "
    "`tmux -L <new name> new-session ...`; one already up keeps the chat it was started from).")
MISSING_HOME_FIXES = {
    MissingHome.HAND_RUN: "probe: this run needs a project. " + _HAND_RUN_FIX,
    MissingHome.JOB: (
        "probe: this run needs a project. If a launcher submitted this job, it passed none on: in the launcher, add "
        "probe.job_env() to the job's environment before submitting (probe.job_env(has_own_token=True) when the job's "
        "spec brings its own token; it stops there when no project is set), or set PROBE_PROJECT=<slug> in the job. "
        "If you started it on this machine: " + _HAND_RUN_FIX),
    MissingHome.NOT_DAEMON: (
        "probe: this run needs a project. The Probe daemon does not record this session, so nothing "
        "will set this session's project (`probe session project show`). Type `/probe on` for the Probe daemon to "
        "file this chat's runs, or name one: " + _NAME_ONE),
    MissingHome.DAEMON_DOWN: (
        "probe: this run needs a project. This session's Probe daemon is not running, so nothing will "
        "set this session's project; `probe doctor` says why. " + _NAME_ONE),
    MissingHome.DAEMON_ITSELF: (
        "probe: this run needs a project, and the Probe daemon picks this session's project itself: "
        "pass --project, or set the session's project first (`probe session project set <project>`)."),
    MissingHome.ELSEWHERE: (
        "probe: this run needs a project. This session's project is set on another Probe server or "
        "team than this run's credential (`probe session project show`). " + _NAME_ONE),
    MissingHome.DAEMON_SLOW: (
        f"probe: this run needs a project. The Probe daemon did not set this session's project within "
        f"{int(HOME_WAIT_S)} s (`probe session project show` prints it once set). " + _NAME_ONE),
}


class RunHome(NamedTuple):
    """`(project, experiment, source)` as refs the create path takes; `source` is None when
    nothing names a home. `name`: the session home's slugs, for the notice and its errors.
    `waited_s`: how long the run waited for the daemon to pick it (`wait_for_session_home`).
    `is_from_env`: the caller named no project (or passed `FROM_ENV`), so the defaults are read (P13).
    `set_by`: who set the session home (`session_marker.HOME_SET_BY_*`), None when its record does not say."""

    project: str | None
    experiment: str | None
    source: HomeSource | None
    name: str | None = None
    waited_s: float | None = None
    is_from_env: bool = False
    set_by: str | None = None

    @property
    def is_machine_wide(self) -> bool:
        """Named by `probe project use`, which every chat on this machine shares."""
        return self.source is HomeSource.CONTEXT


def get_session_id(env: Mapping[str, str] | None = None) -> str | None:
    """This conversation's id: the coding agent's own variable, else the one a launcher or the
    daemon forwarded (`PROBE_AGENT_SESSION`, which every daemon `probe` call carries)."""
    own = agent_session.session_id_from_env(env)
    if own:
        return own
    forwarded = agent_session.forwarded_agent_session(env)
    return forwarded[1] if forwarded else None


def load_customer_id(settings: Settings) -> str | None:
    """The team this credential belongs to, from what this machine already recorded
    (no request), or None when it never looked."""
    from ....delivery.outbox.drain.accounts import recorded_account
    from ....delivery.outbox.drain.credentials import credential_fingerprint

    account = recorded_account(credential_fingerprint(settings.token, None))
    if account is not None:
        return account[0]
    from ....delivery.offline.offline import cached_identity

    return cached_identity(settings).get("customer_id")


def is_same_team(settings: Settings, base_url: object, customer_id: object) -> bool:
    """Are these this credential's server and team? A team nobody recorded, on either side, is not."""
    return bool(customer_id) and is_same_service(base_url, settings.base_url) and (
        load_customer_id(settings) == str(customer_id))


def load_session_home(settings: Settings, env: Mapping[str, str] | None = None, *,
                      session_id: str | None = None) -> dict | None:
    """This session's run home, when it was decided on this credential's server and team
    (Codex O2); else None. A team this machine never looked up is not a mismatch: a home
    from another team names ids this one does not have, so its create fails loudly.
    `session_id`: another chat's than `env`'s."""
    session_id = session_id or get_session_id(env)
    record = session_marker.read_run_home(session_id) if session_id else None
    if record is None or not is_same_service(record["base_url"], settings.base_url):
        return None
    team = record.get("customer_id")
    if team and load_customer_id(settings) not in (None, team):
        return None
    return record


def load_session_workspace(settings: Settings, env: Mapping[str, str] | None = None) -> str | None:
    """The workspace this session's new projects go in (`probe example start`, D68), when it was
    set on this credential's server and team; else None. The same checks as `load_session_home`."""
    session_id = get_session_id(env)
    record = session_marker.read_session_workspace(session_id) if session_id else None
    if record is None or not is_same_service(record["base_url"], settings.base_url):
        return None
    team = record.get("customer_id")
    if team and load_customer_id(settings) not in (None, team):
        return None
    return str(record["workspace_id"])


def resolve_run_home(
    project: str | ProjectFromEnv | None,
    experiment: str | None,
    settings: Settings,
    env: Mapping[str, str] | None = None,
    *,
    question: str | None = None,
) -> RunHome:
    """The run's home: what the caller named; naming no project (or `FROM_ENV`), `PROBE_PROJECT`,
    else this session's project, else `probe project use` (B1). `resolve(project=)` in code is
    named too. A named experiment with no project and no `question=` opens an existing one by its
    tenant-wide lookup, never scoped to an ambient project (D2b); with `question=` it is created
    in the default's project (D1)."""
    if project is FROM_ENV:
        return _load_default_home(settings, env, experiment)
    if project or (experiment and question is None):
        return RunHome(project, experiment, HomeSource.EXPLICIT)
    if settings.project and settings.project_source in (ProjectSource.EXPLICIT, None):
        # Named in code (`resolve(project=)`, `Settings(project=)`), not found in the environment.
        return RunHome(settings.project, experiment, HomeSource.EXPLICIT)
    return _load_default_home(settings, env, experiment)


def _load_default_home(settings: Settings, env: Mapping[str, str] | None, experiment: str | None) -> RunHome:
    """The home of a run naming no project: the first default set, in the one order (D2, D3);
    `source` None when none is."""
    source = settings.project_source
    if settings.project and source is not ProjectSource.CONTEXT:
        found = HomeSource.ENV if source is ProjectSource.ENV else HomeSource.EXPLICIT
        return RunHome(settings.project, experiment, found, is_from_env=True)
    record = load_session_home(settings, env)
    if record is not None:
        return _home_from_record(record, experiment=experiment)
    if settings.project:
        return RunHome(settings.project, experiment, HomeSource.CONTEXT, is_from_env=True)
    return RunHome(None, experiment, None, is_from_env=True)


def _home_from_record(record: dict, waited_s: float | None = None, *, experiment: str | None = None) -> RunHome:
    """A session home record as a `FROM_ENV` run's home: its project by id, so a renamed one is
    still found, beside the run's own `experiment` when it names one. Never the record's
    experiment (an older CLI wrote one): a run joins an experiment only by naming it, since only
    the run knows whether it answers that experiment's question."""
    project = ID_PREFIX + record["project_id"]
    return RunHome(project, experiment or None, HomeSource.SESSION, record["project"], waited_s, is_from_env=True,
                   set_by=_get_known_setter(record.get("set_by")))


def _get_known_setter(set_by: object) -> "str | None":
    """The record's `set_by` when it names a known setter, else None: the notice then claims no one. One that is not
    a string (a hand-edited or corrupt record) is said and ignored, never a crash: a label never stops a run."""
    if set_by is None or (isinstance(set_by, str) and set_by in _SESSION_SETTERS):
        return set_by
    if not isinstance(set_by, str):
        _say(f"probe: this chat's project record names who set it as {type(set_by).__name__}, not a name; ignored")
    return None


def get_missing_home_case(env: Mapping[str, str] | None = None) -> MissingHome | None:
    """Why nothing will name this run's home, or None when this session's daemon is running or starting
    and may still pick it (`wait_for_session_home`). Local files only."""
    session_id = get_session_id(env)
    if not session_id:
        # A coding agent with no session id (an older one) is still no person at a prompt.
        if agent_session.detect_agent(env):
            return MissingHome.NOT_DAEMON
        from ....run.launch import ephemeral

        return MissingHome.JOB if ephemeral.has_machine_marker(env) else MissingHome.HAND_RUN
    if (env if env is not None else os.environ).get(agent_session.DAEMON_SESSION_ENV):
        return MissingHome.DAEMON_ITSELF  # the daemon's own command: it would wait for itself
    state = session_marker.session_state(session_id)
    if state != session_marker.STATE_DAEMON:
        return MissingHome.NOT_DAEMON
    # The one owner says whether the Probe daemon is down (D24): a live lease, a fresh hand-over, or a worker still
    # starting (no lease yet) is not, so a hand-off waits for its pick (D21).
    return MissingHome.DAEMON_DOWN if session_marker.get_daemon_outage(session_id, state) else None


def build_missing_home_error(env: Mapping[str, str] | None = None) -> errors.ProjectRequired:
    """`ProjectRequired` with the fix that fits why no default named a home (`get_missing_home_case`)."""
    case = get_missing_home_case(env)
    return errors.ProjectRequired(MISSING_HOME_FIXES[case] if case is not None else "")


def wait_for_session_home(
    settings: Settings,
    env: Mapping[str, str] | None = None,
    *,
    experiment: str | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> RunHome:
    """Ask this session's daemon writer to pick the session's project and wait for it, at most
    HOME_WAIT_S, saying so on stderr; a daemon that stops meanwhile ends the wait early.
    The home is a project; a named `experiment` rides beside it. Raises `ProjectRequired` (the fix
    for that case) when no project came."""
    session_id = get_session_id(env)
    if _is_home_elsewhere(settings, env):
        raise errors.ProjectRequired(MISSING_HOME_FIXES[MissingHome.ELSEWHERE])
    try:
        writer_requests.write_writer_request(session_id, HOME_REQUEST_TEXT)
    except (OSError, RuntimeError):
        pass  # best effort: the writer still sees the agent's request in the transcript
    _say(f"probe: waiting for the daemon to pick this session's project (up to {int(HOME_WAIT_S)} s)...")
    started = clock()
    while True:
        record = load_session_home(settings, env)
        if record is not None:
            return _home_from_record(record, waited_s=round(clock() - started, 1), experiment=experiment)
        if _is_home_elsewhere(settings, env):
            raise errors.ProjectRequired(MISSING_HOME_FIXES[MissingHome.ELSEWHERE])
        case = get_missing_home_case(env)
        if case is None and clock() - started >= HOME_WAIT_S:
            case = MissingHome.DAEMON_SLOW
        if case is not None:
            raise errors.ProjectRequired(MISSING_HOME_FIXES[case])
        sleep(HOME_POLL_S)


def _is_home_elsewhere(settings: Settings, env: Mapping[str, str] | None) -> bool:
    """The session has a home record, but for another server or team: waiting cannot help."""
    session_id = get_session_id(env)
    if not session_id or session_marker.read_run_home(session_id) is None:
        return False
    return load_session_home(settings, env) is None


#: A run in a chat with a filer that cannot wait in the outbox (an `on_conflict` only Probe can settle).
HOME_NOT_SET_YET = ("probe: this run needs a project, and this chat's project is not set yet (`probe session project "
                    "show` prints it once set). " + _NAME_ONE)


class HomeWaitsForFiler(errors.WaitsInOutbox, errors.TransportError):
    """No project yet, in a chat with a filer (B4): the run opens at once and its create waits in the outbox for the
    chat's project (`create_waiting_run`, `open_past_held_home`). Met by a caller that cannot defer as Probe not
    answering, like `HeldHomeWaits`; ``refusal`` is the `ProjectRequired` it raises when the run cannot wait."""

    def __init__(self, session_id: str, refusal: str):
        super().__init__(f"the run waits in the outbox for the project of chat {session_id}")
        setattr(self, "unreachable", True)
        self.session_id = session_id
        self.refusal = refusal


def get_filer_session(settings: Settings, env: Mapping[str, str] | None = None) -> str | None:
    """The chat whose filer sets this run's project, when the run may wait for it in the outbox (B4, D22): state
    `daemon`, or inline (the agent sets it), and not the Probe daemon's own command. None for any other chat, or one
    whose project is set on another server or team (waiting cannot help it)."""
    session_id = get_session_id(env)
    if not session_id or (env if env is not None else os.environ).get(agent_session.DAEMON_SESSION_ENV):
        return None
    state = session_marker.session_state(session_id)
    if state != session_marker.STATE_DAEMON and not session_marker.is_inline(session_id, state):
        return None
    return None if _is_home_elsewhere(settings, env) else session_id


def ask_filer_for_home(session_id: str) -> None:
    """A run in this chat waits for its project (B4): a Probe daemon that runs or is starting (the one owner says,
    D24) picks it from its requests when it reads. An inline chat's agent is told by the run's own line. Never
    raises."""
    if (session_marker.session_state(session_id) == session_marker.STATE_DAEMON
            and session_marker.get_daemon_outage(session_id) is None):
        try:  # best effort, as `wait_for_session_home`
            writer_requests.write_writer_request(session_id, HOME_REQUEST_TEXT)
        except (OSError, RuntimeError):
            pass


#: A hand-off launch (`probe exec` handing its job to a scheduler) can't wait in the outbox: its job joins with a
#: token only Probe mints (D21). Refused before it launches, so nothing is lost.
HAND_OFF_NOT_LAUNCHED = "Nothing was launched: a job that runs elsewhere needs its project first."
HAND_OFF_DAEMON_DOWN = (
    "probe: this run needs a project, and the Probe daemon is {reason}, so it can't set this chat's project. "
    + HAND_OFF_NOT_LAUNCHED + " Fix: {fix}. Or type `/probe inline` and set the chat's project "
    "(`probe session project set <project>`), or set PROBE_PROJECT=<slug> or pass --project.")
HAND_OFF_SLOW_TAIL = " " + HAND_OFF_NOT_LAUNCHED + " Or type `/probe inline` and set the chat's project yourself."
HAND_OFF_INLINE = (
    "probe: this run needs a project. " + HAND_OFF_NOT_LAUNCHED + " Set this chat's project first "
    "(`probe session project set <project>`), or set PROBE_PROJECT=<slug> or pass --project.")


def _wait_for_hand_off_home(client: Any, env: Mapping[str, str] | None, session_id: str, home: RunHome) -> RunHome:
    """D21: a hand-off waits for the Probe daemon's pick as before (<= HOME_WAIT_S), then is refused before it
    launches, with the Probe daemon's fix and `/probe inline`. An inline chat's agent sets it: refused at once."""
    if session_marker.session_state(session_id) != session_marker.STATE_DAEMON:
        raise errors.ProjectRequired(HAND_OFF_INLINE)
    if get_missing_home_case(env) is None:
        try:
            return wait_for_session_home(client.settings, env, experiment=home.experiment)
        except errors.ProjectRequired as why:
            if get_missing_home_case(env) is not MissingHome.DAEMON_DOWN:
                raise errors.ProjectRequired(str(why) + HAND_OFF_SLOW_TAIL) from None
    reason = session_marker.get_daemon_outage(session_id) or session_marker.DAEMON_NOT_STARTED
    raise errors.ProjectRequired(HAND_OFF_DAEMON_DOWN.format(
        reason=session_marker.get_daemon_words(reason), fix=session_marker.get_daemon_agent_fix(reason, session_id)))


def find_missing_home(
    client: Any, env: Mapping[str, str] | None = None, *, home: RunHome | None = None, is_hand_off: bool = False
) -> RunHome:
    """Nothing named the run's home and no default is set (`home`, from `resolve_run_home`): in a chat with a filer,
    raise `HomeWaitsForFiler` (the run opens at once and waits in the outbox, B4), or for a hand-off wait for the
    Probe daemon's pick (D21); with no agent chat, ask the person at this terminal; otherwise raise
    `ProjectRequired` with the fix that fits the case."""
    home = home or RunHome(None, None, None)
    case = get_missing_home_case(env)
    session_id = get_filer_session(client.settings, env) if home.is_from_env else None
    if session_id is not None and is_hand_off:
        return _wait_for_hand_off_home(client, env, session_id, home)
    if session_id is not None:
        ask_filer_for_home(session_id)
        down = case is MissingHome.DAEMON_DOWN
        raise HomeWaitsForFiler(session_id, MISSING_HOME_FIXES[MissingHome.DAEMON_DOWN] if down else HOME_NOT_SET_YET)
    if _is_home_elsewhere(client.settings, env):
        raise errors.ProjectRequired(MISSING_HOME_FIXES[MissingHome.ELSEWHERE])
    if case in (MissingHome.HAND_RUN, MissingHome.JOB):  # a person can sit at a terminal inside a pod
        from ..projects.picker import ProjectPicker

        picker = ProjectPicker(client, env=env)
        if picker.can_ask():
            client.ensure_authenticated()  # a person signs in first, not mid-prompt
            picked = picker.pick()
            if picked is not None:
                return RunHome(ID_PREFIX + picked["id"], home.experiment, HomeSource.PICKED,
                               picked.get("slug"), is_from_env=home.is_from_env)
        if is_hand_off:  # this process IS the launcher, a CI job's too: never told to fix "the launcher"
            raise errors.ProjectRequired(MISSING_HOME_FIXES[MissingHome.HAND_RUN])
    raise build_missing_home_error(env)


def mark_home_source(home: RunHome, run_kw: dict) -> None:
    """Record an unnamed home's source in the run's `metadata` (D4, D76), how long it waited,
    and whether the caller named no project (`home_from_env`, D3)."""
    marks: dict[str, Any] = {}
    if home.source in RECORDED_SOURCES:
        marks[HOME_SOURCE_KEY] = home.source.value
        if home.waited_s is not None:
            marks[HOME_WAIT_KEY] = home.waited_s
    if home.is_from_env:
        marks[HOME_FROM_ENV_KEY] = True
    if marks:
        run_kw["metadata"] = {**(run_kw.get("metadata") or {}), **marks}


def make_notice(home: RunHome, filed_in: str | None) -> str | None:
    """The one line saying where a run went and why, for a home nobody typed (D4). A session home names who set it
    only when its record says (`set_by`)."""
    reason = _NOTICE_REASONS.get(home.source) if home.source is not None else None
    where = home.name or filed_in or home.project or home.experiment
    if reason is None or not where:
        return None
    if home.source is HomeSource.SESSION and home.set_by in _SESSION_SETTERS:
        reason = f"{reason}, {_SESSION_SETTERS[home.set_by]}"
    if home.waited_s is None:
        return f"probe: run filed in {where} ({reason}; pass project= or --project to choose another)"
    if home.set_by == session_marker.HOME_SET_BY_DAEMON:
        return f"probe: run filed in {where} (picked by the daemon after {home.waited_s:g} s)"
    return f"probe: run filed in {where} ({reason}, after {home.waited_s:g} s)"


def make_session_notice(record: dict) -> str | None:
    """`make_notice` for a run filed in a chat's project (``record``, `session_marker.read_run_home`), after it waited
    for it: the same line an in-process run says, naming the project and who set it. None when it names none."""
    return make_notice(_home_from_record(record), None)


def print_notice(home: RunHome, filed_in: str | None) -> None:
    """`make_notice` on stderr. Never raises: the run is already open."""
    line = make_notice(home, filed_in)
    if line is not None:
        _say(line)


def _say(line: str) -> None:
    """One line on stderr; never raises (a closed stderr is no reason to fail a run)."""
    try:
        print(line, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


@contextlib.contextmanager
def explain_missing_home(home: RunHome) -> Iterator[None]:
    """A session home whose project is gone (deleted, in the trash, another
    team's) fails naming the home and the fix, never falling through elsewhere (review F3)."""
    try:
        yield
    except errors.RosError as exc:
        gone = isinstance(exc, errors.NotFoundError) or exc.in_trash
        if home.source is not HomeSource.SESSION or not gone:
            raise
        named = errors.ProjectNotFound(
            f"this session's project {home.name} was not found with this credential ({exc}). "
            "`probe session project show` prints it; pass project= or --project to file this run elsewhere.",
            status=exc.status,
            detail=exc.detail,
        )
        named.in_trash = exc.in_trash
        raise named from exc
