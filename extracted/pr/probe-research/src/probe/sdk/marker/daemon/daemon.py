# ---------------------------------------------------------------------------
# THE DAEMON'S WRITE LEASE. `<sessions_dir>/<sid>.writer`, JSON written ONLY by the tap plugin's companion worker
# (tap/companion_lease.py) and read here by the CLI write gate, the hooks and the status line:
#
#   {"v": 1, "writer": "daemon", "pid": 123, "expires_at": 1790000000.0, "renewed_at": 1789999940.0, "reason": null}
#
# The STATE says what the researcher wants; the LEASE says whether the daemon is actually doing it. `daemon` + a live
# lease: the daemon records and the CLI refuses the agent's ambient writes. `daemon` + no live lease (never started,
# crashed, hung past a cycle, out of budget, unauthorized): DEGRADED, and the agent records exactly as under `full` --
# fall back to the agent, never to silence. The worker renews only when a cycle FINISHES in time, so a hung model
# call lets the lease lapse rather than holding writing hostage. UNREADABLE, MALFORMED, UNKNOWN-VERSION or EXPIRED
# all read as "no live lease": fail-open on purpose, a broken file hands writing back to the agent. The format is a
# CONTRACT between two packages (tests/test_companion_lease_contract.py writes it with the worker and reads it here).
# ---------------------------------------------------------------------------

#: THE DAEMON HANDED WRITING BACK. Injected on the next prompt after the lease
#: lapses (tracking_guard) -- a dead worker cannot announce its own death, and an
#: agent told "the daemon records" has no other reason to look -- and at session
#: start when the daemon cannot run at all (version_check). `{reason}` is a
#: phrase from `DAEMON_REASON_WORDS`.
DAEMON_DEGRADED_NOTICE = (
    "Probe is in the `daemon` state, but the daemon is {reason}, so recording is back with "
    "you. Record the work as it happens, per `track-work`."
)
DAEMON_NOT_STARTED = "not-started"
#: No lease, and no word from the Probe service about this chat's worker (no `<sid>.worker` stamp), past
#: DAEMON_START_GRACE_S from the chat's own start: nothing asked for a worker, so the Probe service is not running
#: (`get_daemon_outage`).
DAEMON_SERVICE_DOWN = "service_down"
#: `probe session state on` could not start recording this chat, and nothing has since (`is_start_blocked`).
DAEMON_CANNOT_START = "cannot_start"
DAEMON_REASON_WORDS = {
    DAEMON_NOT_STARTED: "not running",
    "expired": "not responding",
    "gateway": "unable to reach its model",
    "budget": "out of budget",
    "unauthorized": "signed out of Probe",
    "error": "hitting an error",
    "disk_full": "out of disk space",
    DAEMON_SERVICE_DOWN: "not running because the Probe service isn't running",
    DAEMON_CANNOT_START: "unable to start in this chat",
}
#: The reasons a restart is the fix for, and `gateway` (its worker retries only while something runs it, R38):
#: `DAEMON_SERVICE_DOWN` instead while nothing supervises the worker (D6).
DAEMON_RESTART_REASONS = (DAEMON_NOT_STARTED, "expired", "error", "gateway")

#: How the npx launcher is typed in a fix: it runs wherever Probe is installed, an old CLI included.
PROBE_LAUNCHER = "npx -y probe-research@latest"
#: A chat `/probe on` does not bring back (`can_probe_on_restart`), or one the Probe service can't be told up for.
_RESTART_FIX = f"send its logs with `{PROBE_LAUNCHER} doctor --send`"
#: With the Probe service up, `/probe on` records a chat whose recording ended again and asks for the worker of one
#: it records (daemon-resume-false-outage B3, B6): `can_probe_on_restart`.
PROBE_ON_RESTART_FIX = "type `/probe on` to restart it"
#: The fix on Windows, for every reason: the Probe service, and so the Probe daemon, never runs there (service-only
#: D16), so neither `/probe on` nor `doctor --send` brings it back; inline is the way (F4).
DAEMON_WINDOWS_FIX = "none on Windows, where the Probe daemon doesn't run (it runs on macOS and Linux)"
#: The way back the researcher's line and the banner promise, left off on Windows, where none comes.
_PROBE_ON_HANDBACKS = ("; `/probe on` hands back once the Probe daemon is fixed",
                       "; /probe on hands back once the Probe daemon is fixed")
#: The outages a revive ends (B6); `gateway` keeps its own rule (R38).
_REVIVED_REASONS = (DAEMON_NOT_STARTED, "expired", "error")
#: How a recording ended that no revive undoes (`recorders.dormant.KEPT_DOWN`, R18): its file swapped, or dropped
#: by the server.
_KEPT_DOWN_ENDS = ("refused", "dropped")
#: THE fix for each reason the Probe daemon is down (`DAEMON_REASON_WORDS`; daemon-resume-false-outage D4). The
#: banner, the researcher's line and the agent's line all read it. Every command here is a real one (test: U17).
DAEMON_FIXES = {
    DAEMON_NOT_STARTED: _RESTART_FIX,
    "expired": _RESTART_FIX,
    "error": _RESTART_FIX,
    "unauthorized": "ask your agent to sign in to Probe",
    "gateway": "none needed, it retries by itself once its model answers",
    "disk_full": "free disk space, then it retries by itself",
    "budget": "none needed: this chat switches to inline by itself while the team's Probe daemon allowance is spent",
    DAEMON_SERVICE_DOWN: f"run `{PROBE_LAUNCHER} service start`",
    DAEMON_CANNOT_START: f"run `{PROBE_LAUNCHER} doctor`",
}
#: How a text says no run waits yet (`describe_waiting_runs`).
NONE_WAITING = "none waiting yet"
#: What the researcher sees while this chat's Probe daemon is down (`FAILURE_MESSAGES[DAEMON_STOPPED]`;
#: approved text: `~/daemon-prompts/reads/researcher-facing/failure-messages.NEW.md`). `{waiting}`:
#: `describe_waiting_runs`.
DAEMON_STOPPED_TEXT = (
    "The Probe daemon is {reason}, so it can't file this chat's runs ({waiting}). Fix: {fix}. Or switch this chat "
    "to inline now: type `/probe inline` and your agent records and files them; `/probe on` hands back once the "
    "Probe daemon is fixed."
)
#: ...while it is signed out: their agent signs in, so no command here (12-31: a person was handed the agent's).
DAEMON_SIGNED_OUT_TEXT = (
    "The Probe daemon is {reason}, so it can't file this chat's runs ({waiting}). Your agent can fix it: ask it to "
    "sign in to Probe.")
#: The agent's own text then, whoever sets the chat's switch: it signs in, and hands nobody a line.
DAEMON_SIGNED_OUT_AGENT = (
    "The Probe daemon is {reason}, so it can't file this chat's runs ({waiting}). To fix it, {fix}.")
#: The line the agent ends its reply with, as written (D4: at most 260 characters without `{waiting}`).
DAEMON_FOOTER_FIX = " Fix: {fix}."
DAEMON_FOOTER_FILED = (
    "The Probe daemon is {reason}, so I switched this chat to inline and filed its runs myself." + DAEMON_FOOTER_FIX)
DAEMON_FOOTER_RECORDING = (
    "The Probe daemon is {reason}, so I switched this chat to inline and record it myself." + DAEMON_FOOTER_FIX)
DAEMON_FOOTER_WAITING = (
    "The Probe daemon is {reason}, so this chat's runs wait here ({waiting}). Fix: {fix}, or type `/probe inline` "
    "to have me file them.")
#: A switched chat's way back, after its fix; left off a fix that already ends with it.
PROBE_ON_TAIL = ", then type `/probe on`"
#: ...and in its place, where the chat goes back to `on` at a later message (`will_return_by_itself`).
RETURNS_BY_ITSELF = " It goes back by itself."
#: The agent's text (Q3, D7): an auto chat whose Probe daemon needs a person switches to inline itself and files the
#: runs (D14); a manual chat tells the researcher the fix and `/probe inline`, never asking or switching. Each hands
#: over the footer as written: told to say the fix in their own words, agents left it out (filing gate, 3 of 12).
DAEMON_DOWN_AGENT_AUTO = (
    "The Probe daemon is {reason}, so it can't file this chat's runs ({waiting}). Switch this chat to inline now "
    "(`probe session state inline`) and file them yourself with `track-work` (`probe session project set <project>`). "
    "Then end your reply to the researcher with this line, as written: \"{footer}\""
)
#: `DAEMON_DOWN_AGENT_AUTO` while no run waits yet (the refusal of a Probe write): nothing is filed yet, so the line
#: says the switch and the fix, not "filed its runs".
DAEMON_DOWN_AGENT_AUTO_NONE_WAITING = (
    "The Probe daemon is {reason}, so it can't record or file this chat ({waiting}). Switch this chat to inline now "
    "(`probe session state inline`) and record it yourself with `track-work`. Set the project before the first run "
    "(`probe session project set <project>`). Then end your reply to the researcher with this line, as written: \"{footer}\""
)
DAEMON_DOWN_AGENT_MANUAL = (
    "The Probe daemon is {reason}, so it can't file this chat's runs ({waiting}). Don't ask and don't switch: the "
    "switch is the researcher's. Then end your reply to the researcher with this line, as written: \"{footer}\""
)
#: An auto chat whose Probe daemon comes back by itself (D7: not `needs_person`): it stays, and its runs wait here
#: and are filed once the Probe daemon is back.
DAEMON_DOWN_AGENT_AUTO_WAIT = (
    "The Probe daemon is {reason}, so it can't file this chat's runs yet ({waiting}); it files them once it is back. "
    "Don't switch this chat. Then end your reply to the researcher with this line, as written: \"{footer}\""
)
#: The job's stderr banner (`make_daemon_down_banner`), at `probe.init` and again at `finish` while it waits.
DAEMON_DOWN_BANNER_TITLE = "PROBE DAEMON NOT RUNNING"
DAEMON_DOWN_BANNER_BODY = (
    "The Probe daemon is {reason}, so it can't file run \"{name}\" yet.\n"
    "Training continues. The run waits on this machine and is filed as soon as the Probe daemon is back, or this "
    "chat switches to inline.\n"
    "Fix: {fix}\n"
    "Or switch this chat to inline now: type /probe inline (your agent then files the runs itself); /probe on "
    "hands back once the Probe daemon is fixed."
)
_BANNER_WIDTH = 72


def get_daemon_words(reason: "str | None") -> str:
    """The plain words for why the Probe daemon is down (`DAEMON_REASON_WORDS`)."""
    return DAEMON_REASON_WORDS.get(reason or "", DAEMON_REASON_WORDS[DAEMON_NOT_STARTED])


def _is_sign_in_the_fix(reason: "str | None") -> bool:
    """Does a sign-in on this computer end outage `reason`? Never on Windows (`DAEMON_WINDOWS_FIX`)."""
    return reason == "unauthorized" and os.name != "nt"


def get_daemon_agent_fix(reason: "str | None", session_id: "str | None" = None, is_auto: "bool | None" = None) -> str:
    """`get_daemon_down_fix` for an agent to run: signed out, its own sign-in, then the chat's switch (`--manual` in
    a chat whose switch is the researcher's, D7)."""
    if not _is_sign_in_the_fix(reason):
        return get_daemon_down_fix(reason, session_id)
    if is_auto is None:
        is_auto = session_id is None or is_auto_chat(session_id)
    return rewrite_manual_flag(
        f"{SIGN_IN_AGAIN_HINT}; then run `probe session state on{'' if is_auto else ' --manual'}`")


def get_daemon_down_fix(reason: "str | None", session_id: "str | None" = None) -> str:
    """The fix for `reason` (`DAEMON_FIXES`); an unknown reason gets the restart's. `/probe on` for chat `session_id`
    when that brings it back (`can_probe_on_restart`); `DAEMON_WINDOWS_FIX` on Windows. (`get_daemon_fix` is the status
    line's short hint.)"""
    if os.name == "nt":
        return DAEMON_WINDOWS_FIX
    if session_id and can_probe_on_restart(session_id, reason):
        return PROBE_ON_RESTART_FIX
    return rewrite_manual_flag(DAEMON_FIXES.get(reason or "", _RESTART_FIX))


def describe_waiting_runs(names: "list[str]") -> str:
    """`2 waiting: "a", "b"`, or `NONE_WAITING`."""
    if not names:
        return NONE_WAITING
    return "%d waiting: %s" % (len(names), quote_run_names(names))


def quote_run_names(names: "list[str]") -> str:
    """`"a", "b"`."""
    return ", ".join('"%s"' % name for name in names)


def make_daemon_down_line(reason: "str | None", names: "list[str]", session_id: "str | None" = None) -> str:
    """The researcher's line while the Probe daemon is down (`DAEMON_STOPPED_TEXT`, `DAEMON_SIGNED_OUT_TEXT`)."""
    if _is_sign_in_the_fix(reason):
        return DAEMON_SIGNED_OUT_TEXT.format(reason=get_daemon_words(reason), waiting=describe_waiting_runs(names))
    return _drop_handback(DAEMON_STOPPED_TEXT).format(reason=get_daemon_words(reason),
                                                      waiting=describe_waiting_runs(names),
                                                      fix=get_daemon_down_fix(reason, session_id))


def _drop_handback(text: str) -> str:
    """Template `text` without its `/probe on` way back on Windows, where the Probe daemon never runs (F4). Before
    its values go in: a run's name is never cut."""
    for handback in _PROBE_ON_HANDBACKS if os.name == "nt" else ():
        text = text.replace(handback, "")
    return text


def make_daemon_down_footer(reason: "str | None", names: "list[str]", is_switched: bool,
                            session_id: "str | None" = None) -> str:
    """The line the agent ends its reply with (D4): switched to inline (the way back after the fix: by itself, or
    `/probe on`), or its runs wait."""
    fix = get_daemon_down_fix(reason, session_id)
    words, waiting = get_daemon_words(reason), describe_waiting_runs(names)
    if not is_switched:
        return DAEMON_FOOTER_WAITING.format(reason=words, waiting=waiting, fix=fix)
    template = DAEMON_FOOTER_FILED if names else DAEMON_FOOTER_RECORDING
    if session_id and will_return_by_itself(session_id, reason):
        if fix == PROBE_ON_RESTART_FIX:  # the return asks for the restart itself: nothing is left to fix
            template, fix = template.replace(DAEMON_FOOTER_FIX, ""), ""
        return template.format(reason=words, fix=fix.replace(PROBE_ON_TAIL, "")) + RETURNS_BY_ITSELF
    if "`/probe on`" not in fix and os.name != "nt":  # `/probe on` after the fix, unless it is that or none comes (B6)
        fix += PROBE_ON_TAIL
    return template.format(reason=words, fix=fix)


def make_daemon_down_agent_text(reason: "str | None", names: "list[str]", is_auto: bool,
                                should_switch: "bool | None" = None, session_id: "str | None" = None) -> str:
    """The agent's text while the Probe daemon is down: switch itself in an auto chat that needs it (`should_switch`,
    by default `is_auto`; D7: `is_auto and needs_person(...)`), wait in any other auto chat, tell in a manual one. Signed out,
    it signs in, in either."""
    if _is_sign_in_the_fix(reason):
        return DAEMON_SIGNED_OUT_AGENT.format(reason=get_daemon_words(reason), waiting=describe_waiting_runs(names),
                                              fix=get_daemon_agent_fix(reason, session_id, is_auto))
    is_switched = is_auto if should_switch is None else is_auto and should_switch
    if is_switched:
        text = DAEMON_DOWN_AGENT_AUTO if names else DAEMON_DOWN_AGENT_AUTO_NONE_WAITING
    else:
        text = DAEMON_DOWN_AGENT_AUTO_WAIT if is_auto else DAEMON_DOWN_AGENT_MANUAL
    return text.format(reason=get_daemon_words(reason), waiting=describe_waiting_runs(names),
                       footer=make_daemon_down_footer(reason, names, is_switched, session_id))


def get_outage_agent_text(session_id: str, reason: "str | None" = None) -> "str | None":
    """The agent's text for this chat's outage now (`reason`, when its caller read it), or None while there is none:
    whether to switch (D7) and its waiting runs read here."""
    reason = reason or get_daemon_outage(session_id)
    if reason is None:
        return None
    is_auto = is_auto_chat(session_id)
    return make_daemon_down_agent_text(reason, get_waiting_names(session_id), is_auto,
                                       is_auto and needs_person(session_id, reason), session_id)


def make_daemon_down_banner(reason: "str | None", name: str, session_id: "str | None" = None) -> str:
    """The boxed stderr banner for run `name`, waiting while the Probe daemon is down. Its chat's agent reads it."""
    body = _drop_handback(DAEMON_DOWN_BANNER_BODY).format(reason=get_daemon_words(reason), name=name,
                                                          fix=get_daemon_agent_fix(reason, session_id))
    return make_banner(DAEMON_DOWN_BANNER_TITLE, body)


def make_banner(title: str, body: str) -> str:
    """A boxed stderr banner: `title` on its top edge, `body`'s paragraphs (one per line) wrapped inside."""
    inner = _BANNER_WIDTH - 4
    lines = []
    for paragraph in body.split("\n"):
        lines += textwrap.wrap(paragraph, inner, break_long_words=False, break_on_hyphens=False) or [""]
    top = "┌─ %s " % title
    return "\n".join([top + "─" * max(0, _BANNER_WIDTH - len(top) - 1) + "┐",
                      *("  " + line for line in lines),
                      "└" + "─" * (_BANNER_WIDTH - 2) + "┘"])


#: The worker let go of its lease to hand over (`probe.daemon.lease.REASON_HANDOVER`) to a new daemon process: an
#: update, the Probe service restarting or stopping, a resumed session's worker, a session moved to the service. A
#: successor takes the lease within seconds, so nothing is back with the agent and it says so: the degraded notice
#: was false here, and an agent that took it recorded beside the daemon. One released over DAEMON_HANDOVER_STALE_S
#: ago (its `renewed_at` is the release time) had no successor: it reads as a lease that lapsed (`expired`), and the
#: agent records again. An update holds new workers back while it runs (minutes, for a new CLI): while that hold or
#: its barrier is up the hand-over is live, and the count runs from the later of the release and the hold's end
#: (`_update_hold`).
DAEMON_HANDOVER = "handover"
DAEMON_HANDOVER_STALE_S = 120.0
#: A worker waiting for the chat's worker lock renews its hand-over ask (`<state>/daemon/<sid>.handover`) at least
#: this often (`daemon.worker.loop.HANDOVER_FRESH_S`): one this fresh says a worker is on its way.
HANDOVER_ASK_FRESH_S = 10.0
DAEMON_HANDOVER_NOTICE = (
    "Probe's daemon is handing over to a new daemon process and keeps recording this session. "
    "Nothing for you to do."
)
#: The Probe service's `starting` stamp stands (`is_start_told`): the agent is told so, never to record meanwhile.
DAEMON_STARTING_NOTICE = (
    "Probe's daemon is starting and records this session once it is up. Nothing for you to do."
)
#: In each of the Probe service's machine folders (`service_root()/<key>`): the update's hold on new daemon workers
#: (`probe.service.barrier.HOLD_NAME`), stamped when it ends (`barrier.HOLD_RELEASED_NAME`), and its barrier
#: (`probe.service.paths.BARRIER_NAME`; never the root's: no service lives there, F1 N1). Older than these they
#: are stale (`barrier.HOLD_MAX_AGE_S`, `barrier.MAX_AGE_S`). tests/test_daemon_hooks.py holds them equal.
UPDATE_HOLD_NAME = "workers.hold"
UPDATE_HOLD_RELEASED_NAME = "workers.released"
UPDATE_BARRIER_NAME = "update.barrier"
UPDATE_HOLD_MAX_AGE_S = 45 * 60
UPDATE_BARRIER_MAX_AGE_S = 15 * 60


def service_root() -> Path:
    """The Probe service's folders (`probe.service.paths.root_dir`):
    `~/.local/state/probe/service`, never moved by XDG_STATE_HOME; on Windows
    `%LOCALAPPDATA%\\probe\\service`."""
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else _home() / "AppData" / "Local"
        return base / "probe" / "service"
    return _home() / ".local" / "state" / "probe" / "service"


def _mtime(path: Path) -> "float | None":
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def get_own_service_folder() -> "Path | None":
    """This computer's own folder of the Probe service: `service_root()` (the machine's, never a copy's
    `PROBE_SERVICE_ROOT`: a copy's service records no chat, D13) joined with the machine key its one owner names
    (`paths.get_machine_key_info()`; a home shared by several computers holds one folder per computer): the hooks' copy
    beside this file (`_service_paths.py`), else the CLI's own package. Never a copy of the key rule here. None when
    the owner won't load or answer, is older than `get_machine_key_info` (it can't tell a misread id), read this
    computer's id as its hostname though it has one (FU1-D8), or names no folder that is there (a service that never
    ran here): the readers then read every machine folder, as before (FU1-D2: no outage claimed on a guess). Never
    raises."""
    try:
        paths = _load_hooks_sibling("_service_paths")
        if paths is None:
            from probe.foundation.service_api import paths  # noqa: PLC0415
        info = paths.get_machine_key_info()  # one snapshot: its key and its flag come from one settle
        if info.is_id_misread:
            return None
        folder = service_root() / info.key
        return folder if folder.is_dir() else None
    except Exception:  # noqa: BLE001 -- a damaged plugin folder, no home: every folder, as before
        return None


def _update_hold(now: float) -> "tuple[bool, float]":
    """`(up, ended_at)`: is an update holding new daemon workers back (its hold
    or its barrier, fresh, its owner not known gone, in this computer's machine
    folder of this user's service: `_list_service_folders`), and when did the
    last hold end (0 when never)? Never raises."""
    up, ended = False, 0.0
    for folder in _list_service_folders() or []:
        for name, max_age in ((UPDATE_HOLD_NAME, UPDATE_HOLD_MAX_AGE_S), (UPDATE_BARRIER_NAME, UPDATE_BARRIER_MAX_AGE_S)):
            at = _mtime(folder / name)
            if at is not None and now - at < max_age and _is_hold_owner_alive(folder / name) is not False:
                up = True
        ended = max(ended, _mtime(folder / UPDATE_HOLD_RELEASED_NAME) or 0.0)
    return up, ended


def _is_hold_owner_alive(path: Path) -> "bool | None":
    """Does the process that wrote this hold or barrier (`{"pid", "start_time", ...}`, `barrier._write`) still run?
    The service's own rule (`barrier.workers_held`, `barrier._blocks`): a record gone or unparseable, or naming no pid
    or start, holds nothing (False); one that won't read for another reason (EACCES, EIO) can't tell (None); unknown
    (None) counts as alive. An update that crashed mid-way leaves its hold behind:
    without this a stale `workers.hold` hid `service_down` for its whole UPDATE_HOLD_MAX_AGE_S. None on Windows, where
    `os.kill(pid, 0)` would end the process."""
    if os.name == "nt":
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        pid, start = _to_pid(data["pid"]), str(data.get("start_time") or "")
    except FileNotFoundError:
        return False
    except OSError:
        return None
    except (ValueError, TypeError, KeyError, AttributeError):
        return False
    if pid is None or pid == 1 or not start:
        return False
    alive = _is_process_alive(pid, start)
    # The service writes the hold itself: its pid namespace, beside its lock, says whether this one's view is the truth.
    return _is_gone_here(path.with_name(SERVICE_LOCK_NAME), [str(pid), start]) if alive is False else alive


def daemon_degraded_notice(reason: "str | None") -> str:
    if reason == DAEMON_HANDOVER:
        return DAEMON_HANDOVER_NOTICE
    return DAEMON_DEGRADED_NOTICE.format(reason=DAEMON_REASON_WORDS.get(reason or "", "not running"))


#: `X-Probe-Key-Limit` and the daemon's value (`probe.foundation.key_limit`): every request with the daemon's
#: key carries it beside the key, here too (the hooks send with it).
KEY_LIMIT_HEADER = "X-Probe-Key-Limit"
DAEMON_KEY_LIMIT = "daemon"


def load_machine_key(context: "dict | None") -> str:
    """The context's `token` when it is marked as the machine key, else "". Twin of
    `probe.sdk.settings.machine_key.load_machine_key`, stdlib for the hooks (tests pin the two)."""
    import hashlib  # noqa: PLC0415 -- only on the key paths, never the status line's

    token = context.get("token") if isinstance(context, dict) else None
    if not isinstance(token, str) or not token.strip():
        return ""
    token = token.strip()
    fingerprint = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
    if context.get("token_kind") != "machine" or context.get("token_sha256") != fingerprint:
        return ""
    return token


def load_daemon_key(context: "dict | None") -> str:
    """The daemon's key of a context as the daemon reads it (`model.endpoint`, less the environment): the
    machine key, else the legacy `companion_token`; "" without one."""
    context = context if isinstance(context, dict) else {}
    legacy = context.get("companion_token")
    return load_machine_key(context) or (legacy.strip() if isinstance(legacy, str) else "")


def companion_key_held(config: "dict | None" = None) -> bool:
    """Does the active context hold a key the daemon works with (the machine key, else `companion_token`)?

    Without it the worker can never take the lease, so nothing should tell the
    agent the daemon records. Reads the same file the CLI and the tap do.
    """
    return bool(load_daemon_key(get_active_context(config)))


def _hash_key(key: str) -> str:
    """The short hash a file may name a key by, never the key itself."""
    import hashlib  # noqa: PLC0415 -- only when a record is written or exists, never on the status line's path

    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def get_daemon_key_id() -> str:
    """`_hash_key` of the key the daemon works with now (`companion_key_held`), "" without one."""
    key = load_daemon_key(get_active_context(None))
    return _hash_key(key) if key else ""


LEASE_SUFFIX = ".writer"
#: The once-per-change record of which handback notice was last shown; the guard
#: hook and pi's extension share it, so one change is never announced twice.
NOTIFIED_SUFFIX = ".writer-notified"
LEASE_VERSION = 1
DAEMON_LIVE = "live"
DAEMON_DEGRADED = "degraded"

#: A lease released for good (`lease.REASON_STOPPED`: the chat's end, inline, off): no worker holds it (D1b).
LEASE_STOPPED = "stopped"

#: `<sid>.worker`: what the Probe service last did about this chat's daemon worker, by wall clock, so the status
#: line, `probe statusline show` and pi can tell a worker that is starting from one that never will.
#: `{"state": "starting" | "gave_up" | "crash_loop", "at": <unix seconds>}`; the Supervisor writes it on spawn and
#: on give-up (`probe.service.sessions.workers`).
WORKER_SUFFIX = ".worker"
WORKER_STARTING = "starting"
WORKER_GAVE_UP = "gave_up"
WORKER_CRASH_LOOP = "crash_loop"
#: Any other exit (a crash before the third, a retry later): the launch it stamped is over; the service restarts it.
WORKER_EXITED = "exited"
WORKER_CRASH_BACKOFF_S, WORKER_LIBS_RETRY_S = 30.0, 300.0  # its restart's waits (`workers.*`, held equal by a test)
WORKER_STATES = (WORKER_STARTING, WORKER_GAVE_UP, WORKER_CRASH_LOOP, WORKER_EXITED)
#: How long a spawned worker may go without its first lease before the line says `daemon not recording`.
DAEMON_START_GRACE_S = 120.0


def get_worker_stamp_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + WORKER_SUFFIX)


def write_worker_stamp(session_id: str, state: str, now: "float | None" = None) -> bool:
    """Record what the service just did about this chat's worker. True when it landed; never raises."""
    if not valid_session_id(session_id) or state not in WORKER_STATES:
        return False
    record = {"state": state, "at": time.time() if now is None else now}
    try:
        return _publish_atomically(get_worker_stamp_path(session_id), json.dumps(record) + "\n")
    except OSError:
        return False


def read_worker_stamp(session_id: str) -> "dict | None":
    """The worker stamp when well-formed, else None (no stamp: an older service, or no worker asked for yet)."""
    if not valid_session_id(session_id):
        return None
    try:
        data = json.loads(get_worker_stamp_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("state") not in WORKER_STATES:
        return None
    try:
        at = float(data.get("at"))
    except (TypeError, ValueError, OverflowError):  # OverflowError: an int too big for a float
        return None
    return {"state": data["state"], "at": at} if math.isfinite(at) else None


def is_worker_starting(session_id: str, now: "float | None" = None) -> "bool | None":
    """Whether a chat with no lease yet is still STARTING: True within DAEMON_START_GRACE_S of the service asking for
    its worker, False after that or once the service gave up, None with no stamp (an older service: keep today's
    rule, a held key reads as starting)."""
    stamp = read_worker_stamp(session_id)
    if stamp is None:
        return None
    if stamp["state"] != WORKER_STARTING:
        return False
    at = time.time() if now is None else now
    return 0 <= at - stamp["at"] <= DAEMON_START_GRACE_S


def is_daemon_starting(session_id: str, daemon: "tuple | None", config: "dict | None" = None) -> bool:
    """Is a daemon chat with no worker yet still STARTING (no note)? No worker holds its lease (`not-started`), the
    daemon's key is held (without it no worker ever can) and the service asked for it at most DAEMON_START_GRACE_S
    ago, or with no stamp the chat itself started at most that long ago, or an update or the chat's worker lock holds
    it (`_is_worker_on_its_way`): when `get_daemon_outage` reads no outage, with the key held. One rule for the line,
    `probe statusline show` and pi's footer; a keyless chat's line says so at once, while the notices wait out the
    start."""
    if daemon is None or daemon[1] != DAEMON_NOT_STARTED or not companion_key_held(config):
        return False
    return not is_start_blocked(session_id) and _is_worker_on_its_way(session_id)


def is_start_told(session_id: str, daemon: "tuple | None", state: "str | None" = None) -> bool:
    """Do the agent's notices say `DAEMON_STARTING_NOTICE` for `daemon` (`daemon_status`'s answer), not that recording is
    back with it? Only while the Probe service's `starting` stamp stands (at most DAEMON_START_GRACE_S old), it is no
    outage (`get_daemon_outage`: what the worker wrote after the stamp counts) and the daemon's key is held. A
    hand-over has its own words. (`is_daemon_starting` is the status line's, which also takes a chat with no stamp.)"""
    if daemon is None or daemon[0] == DAEMON_LIVE or daemon[1] == DAEMON_HANDOVER:
        return False
    return (is_worker_starting(session_id) is True and get_daemon_outage(session_id, state) is None
            and companion_key_held())


def write_daemon_told(session_id: str, status: str) -> None:
    """The guard's once-per-change record (NOTIFIED_SUFFIX) after another hook told the agent `status` (`live`,
    `starting`, `handover`, `degraded`), so its next prompt announces only a change from that. Its prompt count
    stays. Never raises."""
    if not valid_session_id(session_id):
        return
    path = sessions_dir() / (session_id + NOTIFIED_SUFFIX)
    try:
        last = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        last = {}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**(last if isinstance(last, dict) else {}), "status": status}), encoding="utf-8")
    except OSError:
        pass


def get_line_outage(session_id: str, state: "str | None" = None, config: "dict | None" = None) -> "str | None":
    """Why the status line notes a daemon chat's Probe daemon (its `daemon not recording`, and `probe statusline
    show`'s reason and fix), or None for no note: `get_daemon_outage`'s answer, so a hand-over or a successor starting
    is no note and the cause is the notices' (`unauthorized`, `service_down`), except that a chat with no worker and
    no daemon key is `unauthorized` at once (no worker ever can; the notices wait out the start). pi's footer:
    `getLineOutage`."""
    daemon = daemon_status(session_id, state)
    if daemon is None or daemon[0] == DAEMON_LIVE:
        return None
    outage = get_daemon_outage(session_id, state)
    if outage is None and daemon[1] == DAEMON_NOT_STARTED and not companion_key_held(config):
        return "unauthorized"
    return outage


def lease_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + LEASE_SUFFIX)


def read_lease(session_id: str) -> "dict | None":
    """The lease file's content when it is well-formed, else None. No liveness check."""
    if not valid_session_id(session_id):
        return None
    try:
        data = json.loads(lease_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("v") != LEASE_VERSION:
        return None
    if data.get("writer") != "daemon":
        return None
    try:
        float(data.get("expires_at"))
    except (TypeError, ValueError):
        return None
    return data


def lease_live(session_id: str, now: "float | None" = None) -> bool:
    lease = read_lease(session_id)
    if lease is None or lease.get("reason"):
        return False
    return float(lease["expires_at"]) > (time.time() if now is None else now)


def daemon_status(
    session_id: str, state: "str | None" = None, now: "float | None" = None
) -> "tuple[str, str | None] | None":
    """`(live|degraded, reason)` for a session in the `daemon` state, else None (a read-only seat has no daemon).

    `reason` is what the worker recorded when it released the lease
    (`unauthorized`, `budget`, `gateway`, `handover`), `expired`
    when the lease simply lapsed (or a hand-over no successor took up within
    DAEMON_HANDOVER_STALE_S of its release or of the end of the update hold it
    waited for), or `not-started` when no worker holds it: no lease, one released `stopped` (D1b: the no-lease
    rules decide, so an old worker's late release defeats no ordering), or a hand-over whose successor gave up (D3).
    """
    if state is None:
        state = session_state(session_id)
    if state != STATE_DAEMON or is_read_only_seat():
        return None
    lease = read_lease(session_id)
    if lease is None or lease.get("reason") == LEASE_STOPPED:
        return (DAEMON_DEGRADED, DAEMON_NOT_STARTED)
    if lease.get("reason") == DAEMON_HANDOVER:
        try:
            released = float(lease.get("renewed_at") or lease["expires_at"])
        except (TypeError, ValueError):
            released = 0.0
        stamp = read_worker_stamp(session_id)
        if stamp is not None and stamp["state"] in (WORKER_GAVE_UP, WORKER_CRASH_LOOP) and stamp["at"] >= released:
            return (DAEMON_DEGRADED, DAEMON_NOT_STARTED)  # its successor gave up: told at once, with its cause
        at = time.time() if now is None else now
        if at - released > DAEMON_HANDOVER_STALE_S:
            up, ended = _update_hold(at)
            if not up and at - max(released, ended) > DAEMON_HANDOVER_STALE_S:
                return (DAEMON_DEGRADED, "expired")  # no successor took it up
    if lease.get("reason"):
        return (DAEMON_DEGRADED, str(lease["reason"]))
    if float(lease["expires_at"]) <= (time.time() if now is None else now):
        return (DAEMON_DEGRADED, "expired")
    return (DAEMON_LIVE, None)


def get_daemon_outage(session_id: str, state: "str | None" = None, now: "float | None" = None) -> "str | None":
    """THE one answer to "is this chat's Probe daemon down, and why" (daemon-files-runs D24): a `DAEMON_REASON_WORDS`
    key, or None while it runs, hands over, or has no worker yet and is still starting: the Probe service's stamp
    says so (`is_worker_starting`), or with no stamp, within DAEMON_START_GRACE_S of the chat's own start
    (`_is_chat_starting`). An update holding workers or a worker waiting for the chat's lock reads as starting,
    stamped or not (`_is_worker_on_its_way`). A `gateway` lease whose worker is gone reads as no worker (R38: nothing
    retries its model). A restart reason (`DAEMON_RESTART_REASONS`) reads `DAEMON_SERVICE_DOWN` when nothing that
    supervises the worker is known to run (`_is_service_running` is False, never None; D6: only then does `service
    start` help); a chat with no worker is otherwise `not-started`, or `unauthorized` without the daemon's key. A chat
    whose recording could not start (`is_start_blocked`) is down at once, before any grace or hold: `service_down`,
    else `unauthorized`, else `cannot_start`. The
    hooks, the SDK's banner, the researcher's line and pi's copy (`daemonNotice.getDaemonOutage`) all read it; the
    status line's `is_daemon_starting` is its no-outage answer for a chat with no worker, and also needs the key."""
    status = daemon_status(session_id, state, now)
    if status is None or status[0] == DAEMON_LIVE or status[1] == DAEMON_HANDOVER:
        return None
    if is_start_blocked(session_id):
        if _is_service_running(session_id) is False:
            return DAEMON_SERVICE_DOWN
        return DAEMON_CANNOT_START if companion_key_held() else "unauthorized"
    reason = status[1] or "expired"
    if reason == DAEMON_NOT_STARTED:
        if _is_worker_on_its_way(session_id, now):
            return None
    elif _is_successor_starting(session_id, now):
        return None
    elif reason == "gateway" and _is_lease_worker_gone(session_id, now):
        reason = DAEMON_NOT_STARTED  # R38: no worker is left to retry its model
    if reason in DAEMON_RESTART_REASONS and _is_service_running(session_id) is False:
        return DAEMON_SERVICE_DOWN  # nothing runs that would bring the worker back
    if reason == DAEMON_NOT_STARTED and not companion_key_held():
        return "unauthorized"
    return reason


def is_signed_out_here(session_id: str) -> bool:
    """Is this `on` chat with no worker on a computer with no key? None ever comes, whatever its start's grace: what
    session start tells the person, told to the agent with the sign-in to run."""
    status = daemon_status(session_id)
    return status is not None and status[1] == DAEMON_NOT_STARTED and not companion_key_held()


def needs_person(session_id: str, reason: "str | None") -> bool:
    """Can this chat's Probe daemon come back from outage `reason` only through a person (D7)? Then an auto chat
    switches to inline and files its runs itself; otherwise it stays, and its runs wait. A refused key, a full disk,
    the Probe service down, a recording that could not start (`cannot_start`), a worker the service gave up on (`gave_up`) and `budget` (it switches by itself, as
    before): yes. A crash loop (the service keeps retrying, R30), a worker asked for after the lease, within the
    grace (a retry since the read) and `gateway` (its worker runs, R38): no. `not-started`, `expired` and `error`
    with the Probe service up, the chat not kept down and not recorded now: no, a revive brings it back (B6,
    `can_come_back`); else they and an unknown reason: yes."""
    if reason in (DAEMON_SERVICE_DOWN, DAEMON_CANNOT_START, "unauthorized", "disk_full", "budget"):
        return True
    stamp = read_worker_stamp(session_id)
    if stamp is not None and stamp["state"] == WORKER_GAVE_UP:
        return True
    if stamp is not None and stamp["state"] == WORKER_CRASH_LOOP:
        return False
    if is_worker_starting(session_id) is True and (read_lease(session_id) is None or _is_successor_starting(session_id)):
        return False  # asked for after the lease: a retry, not the launch of the worker that just let go
    if can_come_back(session_id, reason):
        return False  # its next hook event or `/probe on` records it again, its worker with it (B6)
    return reason != "gateway"


def can_come_back(session_id: str, reason: "str | None") -> bool:
    """Does outage `reason` end by itself (daemon-resume-false-outage B6)? When `/probe on` would end it
    (`can_probe_on_restart`) and a revive can happen: the running Probe service does not record the chat now (a
    revive leaves a recorded chat as it is, so its worker down needs a person). Files and a pid check only, as pi
    reads it."""
    return can_probe_on_restart(session_id, reason) and not _is_recorded_now(session_id)


def can_probe_on_restart(session_id: str, reason: "str | None") -> bool:
    """Does `/probe on` end outage `reason` (B3, B6)? `not-started`, `expired` or `error` while the Probe service runs
    (`_is_service_running`: known up, never a guess) and its ended row did not end REFUSED or dropped (R18): it
    records a chat whose recording ended again, and restarts the worker of one it records now (`WorkerHost.retry`).
    Not a recorded chat whose worker may still run, stuck: its lease lapsed while its writer may run (hung), or it
    was launched past DAEMON_START_GRACE_S ago and wrote none (stuck starting): `/probe on` asks such a worker to hand
    over, and a daemon-host run stuck mid-call never does (only killing the host, every chat's, would end it)."""
    if reason not in _REVIVED_REASONS or _is_service_running(session_id) is not True or _is_kept_down(session_id):
        return False
    if reason == "expired":
        return not _is_recorded_now(session_id) or _is_lease_pid_gone(session_id)
    return reason != DAEMON_NOT_STARTED or not _is_stuck_starting(session_id)


def _is_stuck_starting(session_id: str) -> bool:
    """For a chat with no lease from its last launch: was that launch past DAEMON_START_GRACE_S ago, with the chat still
    recorded? Its worker may still run, stuck."""
    stamp = read_worker_stamp(session_id)  # one read: a crash meanwhile is not stuck
    return (stamp is not None and stamp["state"] == WORKER_STARTING
            and time.time() - stamp["at"] > DAEMON_START_GRACE_S and _is_recorded_now(session_id))


def _list_service_folders() -> "list[Path] | None":
    """The machine folders the outage readers read (never the root: no service lives there, F1 N1): this computer's
    own (`get_own_service_folder`), whose files each reader reads as it is (gone: none there; unreadable: can't
    tell), so another computer's service on a shared home never answers for this one's. Only when the owner can't
    say: every one of `service_root()`'s, [] with none, None when the root won't list."""
    own = get_own_service_folder()
    if own is not None:
        return [own]
    try:
        return [p for p in service_root().iterdir() if p.is_dir()]
    except FileNotFoundError:
        return []  # no service folder (pi's `serviceFolders` reads it so too)
    except (OSError, RuntimeError):
        return None


def _read_recorders(folder: Path) -> dict:
    """A service folder's `recorders.json` (rewritten at most once a second), {} when it won't read."""
    try:
        with open(folder / "recorders.json", encoding="utf-8") as handle:
            saved = json.load(handle)
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def _is_kept_down(session_id: str) -> bool:
    """Did the chat's ended row in a machine folder's `recorders.json` (`dormant`; `_list_service_folders`) end
    REFUSED or dropped by the server? A service root that won't list says yes (no `/probe on` promised on a guess)."""
    folders = _list_service_folders()
    if folders is None:
        return True
    for folder in folders:
        rows = _read_recorders(folder).get("dormant")
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and row.get("sid") == session_id and row.get("ended_kind") in _KEPT_DOWN_ENDS:
                return True
    return False


def _is_recorded_now(session_id: str) -> bool:
    """Does the running Probe service record this chat now: its own machine folder's (the one whose `service.lock`
    names a live process) `recorders.json` lists it in `sessions`? A stale file a killed service left in another
    folder counts for nothing."""
    for folder in _list_service_folders() or []:
        if _is_pid_file_alive(folder / SERVICE_LOCK_NAME) is not True:
            continue
        recorded = _read_recorders(folder).get("sessions")
        rows = recorded if isinstance(recorded, list) else []
        if any(isinstance(row, dict) and row.get("sid") == session_id for row in rows):
            return True
    return False


def _is_worker_on_its_way(session_id: str, now: "float | None" = None) -> bool:
    """A daemon chat with no lease whose worker is still coming (no outage): the Probe service asked for it within
    DAEMON_START_GRACE_S (`is_worker_starting`), or, with no stamp, the chat started within it (`_is_chat_starting`);
    or, with no stamp or one `starting` or `exited`, an update or the chat's worker lock holds it (`_is_worker_held`:
    a worker behind an older one's queue can wait past the grace; an update's stop ends in `exited`). A service that
    gave up (`gave_up`, `crash_loop`) is never overridden by a hold: a stale `workers.hold` would hide it for good."""
    stamp = read_worker_stamp(session_id)
    starting = is_worker_starting(session_id, now)
    if starting or (starting is None and _is_chat_starting(session_id, now)):
        return True
    if stamp is not None and stamp["state"] in (WORKER_GAVE_UP, WORKER_CRASH_LOOP):
        return False
    return _is_worker_held(session_id, now)


def _is_chat_starting(session_id: str, now: "float | None" = None) -> bool:
    """A daemon chat with no lease and no worker stamp is still starting within DAEMON_START_GRACE_S of its own start:
    when its switch moved to `daemon` (`<sid>.state`'s mtime), which is when a running Probe service asks for its
    worker and stamps it. Past that with no stamp, nothing asked: the Probe service is not running."""
    try:
        started = state_path(session_id).stat().st_mtime
    except OSError:
        return True  # unreadable: no outage claimed on a guess
    at = time.time() if now is None else now
    return at - started <= DAEMON_START_GRACE_S


def _is_worker_held(session_id: str, now: "float | None" = None) -> bool:
    """Is this chat's worker kept back by something that runs, so no stamp says `starting` yet: an update holding new
    workers (`_update_hold`, up to UPDATE_HOLD_MAX_AGE_S), or a worker waiting for the chat's worker lock (the
    Supervisor's `waiting_for_lock` and the waiting worker renew its hand-over ask every few seconds while an older
    worker finishes its queue: fresh within HANDOVER_ASK_FRESH_S). Files only, so pi reads it alike."""
    at = time.time() if now is None else now
    if _update_hold(at)[0]:
        return True
    stem = "".join(c for c in session_id if c.isalnum() or c in "-_") or "session"  # `workers.safe_sid`
    asked = _mtime(sessions_dir().parent / "daemon" / (stem + ".handover"))
    return asked is not None and 0 <= at - asked <= HANDOVER_ASK_FRESH_S


#: Where a tap keeps a chat's watcher pid (`tap.config.pid_file`: `<dir>/<prefix>-watcher-<sid>.pid`): the folder
#: this names when absolute, else /tmp.
WATCHER_DIR_ENV = "PROBE_TAP_WATCHER_DIR"
SERVICE_LOCK_NAME = "service.lock"
#: Beside `service.lock`: `<pid> <start> <pid namespace>`, the service's own pid namespace (`/proc/self/ns/pid`), its
#: first two words the lock's (`service.server.main._name_holder`). A sidecar, not a third word in the lock: every
#: release's guard reads the lock as `<pid> <start>` (`partition`), the guard of the version being replaced included.
SERVICE_PIDNS_NAME = "service.pidns"


def _is_service_running(session_id: str) -> "bool | None":
    """Is something running that supervises this chat's Probe daemon: the Probe service (the process its `service.lock`
    names, `<pid> <start>`, in this computer's machine folder: `_list_service_folders`), or an older tap's own watcher of this chat
    (`tap watch`, its pid file)? True when one is; False only when each is known gone; None when it can't tell (a
    watcher on Windows, where no pid check is safe; an unreadable service folder or lock, a start time it can't read,
    a pid namespace that hides the process): no "the Probe service isn't running" on a guess. On Windows the Probe
    service is known not to run: it never runs there (service-only D16)."""
    folders = [] if os.name == "nt" else _list_service_folders()  # on Windows: none
    if folders is None:
        return None
    pid_files = [folder / SERVICE_LOCK_NAME for folder in folders]
    given = os.environ.get(WATCHER_DIR_ENV, "")
    watchers = Path(given) if given and os.path.isabs(given) else Path("/tmp")
    answers: "list[bool | None]" = []
    try:
        pid_files += [watchers / name for name in os.listdir(watchers) if name.endswith("-watcher-%s.pid" % session_id)]
    except FileNotFoundError:
        pass  # no watcher folder: no watcher
    except OSError:
        answers.append(None)  # a watcher it can't list may run: can't tell
    # On Windows `os.kill(pid, 0)` would end the process: a watcher there can't be told.
    answers += [None if os.name == "nt" else _is_pid_file_alive(path) for path in pid_files]
    return True if True in answers else (None if None in answers else False)


def _is_pid_file_alive(path: Path) -> "bool | None":
    """Does the process a pid file names (`<pid>` or `<pid> <start>`, `procid.alive`'s pair) still run? False when the
    file is gone or names no live process (a reused pid included: its start differs); None when that can't be told
    (the file won't read, is half-written or corrupt, the start time won't read, a process this one's pid
    namespace may hide: `_is_gone_here`; a zero-byte file, a lock never written to). Never raises:
    every hook and the status line read it."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    except (OSError, ValueError):  # ValueError: not UTF-8
        return None
    if not text:
        return None
    if "\ufffd" in text:
        return None  # a stand-in for bytes that were not UTF-8 (pi reads those as this character): can't tell
    parts = text.split()
    pid = _to_pid(parts[0]) if parts else None
    if pid is None:
        return None  # no pid in it (blank, corrupt): neither alive nor gone on a guess
    if pid == 1:
        return False
    alive = _is_process_alive(pid, parts[1] if len(parts) >= 2 else None)
    # Not this process (no such pid, a zombie, a reused pid) is gone only where this one's pids are the truth: a pid in
    # a sandbox's own namespace may name an unrelated local process while the service runs in another one.
    return _is_gone_here(path, parts) if alive is False else alive


#: `pid_t` is 32-bit: no kernel hands out a pid this big, and `os.kill` raises OverflowError on one.
_PID_LIMIT = 2 ** 31


def _to_pid(value: object) -> "int | None":
    """A pid file's word or a record's `pid` as a process id (1-10 ASCII digits, or a whole JSON number), or None:
    anything else (a sign, a fraction, a bool, zero, past `pid_t`). pi's `toPid` reads one alike."""
    if isinstance(value, str):
        value = int(value) if value.isascii() and value.isdigit() and len(value) <= 10 else None  # int() raises past 4,300
    elif isinstance(value, float) and value.is_integer():  # JSON's `5.0`: pi's numbers have no int/float split
        value = int(value)
    return value if type(value) is int and 0 < value < _PID_LIMIT else None


def _is_process_alive(pid: int, start: "str | None") -> "bool | None":
    """`procid.alive` read from a hook: True for that exact process (or, with no `start`, any process with that pid);
    False when no process this one can see has the pid, it is a zombie, or its start time differs (a reused pid); None
    when that can't be told (no /proc: macOS, where the start time is `ps`'s)."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass  # alive, another user's: its start time says whether it is the same process
    except OSError:
        return None
    if start is None:
        return True  # a bare pid (an older tap's watcher file): alive is all it says
    try:
        stat = Path("/proc/%d/stat" % pid).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    fields = stat[stat.rfind(")") + 2:].split()
    if len(fields) < 20:
        return None
    return fields[0] != "Z" and fields[19] == start  # field 22, starttime: `procid.proc_linux`


def _is_gone_here(path: Path, parts: "list[str]") -> "bool | None":
    """A pid file whose pid names no process this one can see, or names another one (a zombie, a reused pid): gone
    (False) when this process sees the machine's pids
    (the root pid namespace; macOS, which has none), or when the Probe service named its pid namespace beside this
    lock (`SERVICE_PIDNS_NAME`) and it is this process's own: a service that died in this container. Else None: a
    sandbox or container whose pids hide the process, a lock with no namespace beside it (an older service), or, on
    Linux, a namespace that won't read (unshared without its own /proc). `_is_in_child_pid_namespace` reads an
    unreadable one as the machine's; here that would say `service_down` on a guess."""
    try:
        own = os.readlink("/proc/self/ns/pid")
    except OSError:
        return None if sys.platform.startswith("linux") else False
    if own == _ROOT_PID_NAMESPACE:
        return False
    return False if _read_service_pidns(path, parts) == own else None


def _read_service_pidns(path: Path, parts: "list[str]") -> "str | None":
    """The pid namespace the service that wrote this `service.lock` named beside it, or None (another pid file, no
    sidecar, or one an earlier service wrote: its `<pid> <start>` is not the lock's)."""
    if path.name != SERVICE_LOCK_NAME or len(parts) < 2:
        return None
    try:
        words = path.with_name(SERVICE_PIDNS_NAME).read_text(encoding="utf-8").split()
    except (OSError, ValueError):  # ValueError: not UTF-8
        return None
    return words[2] if len(words) == 3 and words[:2] == parts[:2] else None


def _is_lease_worker_gone(session_id: str, now: "float | None" = None) -> bool:
    """R38: the lease's worker (`pid`) is known gone (`_is_gone_here`) and no next one comes (never over `gave_up` or
    `crash_loop`): none held, none in an update's hand-over grace, none the service restarts (`exited` after the
    lease, within the grace and its longest wait). An odd pid, Windows or a hidden process reads as still there."""
    written, at = (read_lease(session_id) or {}).get("renewed_at"), time.time() if now is None else now
    stamp = read_worker_stamp(session_id) or {"state": None, "at": 0.0}
    wait = DAEMON_START_GRACE_S + max(2 * WORKER_CRASH_BACKOFF_S, WORKER_LIBS_RETRY_S)
    restarts = stamp["state"] == WORKER_EXITED and stamp["at"] >= (written if type(written) in (int, float) else 0)
    if stamp["state"] not in (WORKER_GAVE_UP, WORKER_CRASH_LOOP) and (
            _is_worker_held(session_id, at) or 0 <= at - _update_hold(at)[1] <= DAEMON_HANDOVER_STALE_S
            or (restarts and 0 <= at - stamp["at"] <= wait)):
        return False  # its next worker comes
    return _is_lease_pid_gone(session_id)


def _is_lease_pid_gone(session_id: str) -> bool:
    """Is the process that wrote the lease (`pid`) known gone (`_is_gone_here`)? An odd pid, Windows or a hidden
    process reads as still there."""
    pid = (read_lease(session_id) or {}).get("pid")
    if os.name == "nt" or type(pid) not in (int, float) or not 1 < pid < 2 ** 31 or pid != int(pid):
        return False
    alive = _is_process_alive(int(pid), None)
    return alive is False and _is_gone_here(lease_path(session_id), [str(int(pid))]) is False


def _is_successor_starting(session_id: str, now: "float | None" = None) -> bool:
    """The lease is a previous worker's: the Probe service asked for a new one after it was last written, within
    DAEMON_START_GRACE_S (a crash respawned: the lease lapsed, `expired`). Not an outage until that grace runs out; a
    lease the new worker wrote is read as it is. A `stopped` release never gets here (`daemon_status`, D1b)."""
    stamp = read_worker_stamp(session_id)
    lease = read_lease(session_id)
    if stamp is None or lease is None or is_worker_starting(session_id, now) is not True:
        return False
    try:
        written = float(lease.get("renewed_at") or lease.get("expires_at") or 0)
    except (TypeError, ValueError, OverflowError):
        return False
    return written <= stamp["at"]


