"""A run opened while Probe is unreachable (outbox T9.8): its create goes first in the ordinary outbox, its writes
follow as `local:<key>`, and the outbox's own drain creates it and sends them once Probe answers (DESIGN.md)."""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import weakref
from pathlib import Path
from typing import Any

from ... import errors
from ....foundation.safe_warn import safe_warn as _diagnostics
from ....foundation.durable.durable import now_iso, write_text_atomic
from ... import session_marker
from ...client import RunHome, get_filer_session, print_notice, resolve_run_home
from ...artifact.storage_handlers.multipart import FEATURE as MULTIPART_FEATURE
from ...run.run import Run, guard_run
from probe.generated.enums import OnSlugTaken
from ..journal.journal import Journal
from ..journal.paths import default_root
from ..ops.awaited import say_home_notes
from ..ops.ops import CHILD_CREATE_KIND, HOME_OF_SESSION_KEY, WAITING_CREATE_KIND
from ..outbox.drainer import Drainer
from .client import OfflineClient
from .offline import (
    CREATE_KIND,
    LOCAL_PREFIX,
    MANIFEST_NAME,
    MANIFEST_SCHEMA,
    OfflineRun,
    _check_offline_conflict,
    _create_from_init,
    _create_from_sent,
    _open_offline_handle,
    is_description_kept,
    local_ref,
    refuse_unwritable_queue,
)
from .queue import read_manifest, read_mapping

#: Where a deferred run's manifest lives (`<outbox>/deferred/<key>/offline.json`): the queue is the outbox's own.
DEFERRED_DIRNAME = "deferred"
#: How often the run looks for its create's server id, and asks for a drain, until the create lands.
LANDING_POLL_SECONDS = 5.0
#: `probe.init()` keywords that shape the create's liveness, not its row: the deferred create always beats.
_LIVENESS_FIELDS = ("heartbeat", "launcher", "awaiting_attach")


def get_deferred_root(base: str | os.PathLike | None = None) -> Path:
    """Where deferred runs keep their manifests: ``<outbox>/deferred``, at the outbox ROOT (a rank's
    child joins its launcher's run by the key alone)."""
    return (Path(base).expanduser() if base is not None else default_root()) / DEFERRED_DIRNAME


class DeferredClient(OfflineClient):
    """An `OfflineClient` over the outbox queue the online client would have written to: no request leaves
    this process (a `local:` path the server cannot read never goes out live); the outbox's drain sends it."""

    #: An offline run's, and a big file's parts: the outbox's drain asks the server it sends to before the first part
    #: (`multipart_upload._check_server_takes_parts`), so the file is staged and queued, never a pointer (T9.10).
    DEFERRED_FEATURES = OfflineClient.DEFERRED_FEATURES | {MULTIPART_FEATURE}

    def __init__(self, settings: Any, journal: Journal, *, drainer: Drainer) -> None:
        super().__init__(settings, journal)
        self.deferred_drainer = drainer

    def ask_for_drain(self) -> None:
        """Ask the outbox's drain to run now. Blocks while the Probe service starts: a beat thread's call."""
        self.deferred_drainer.kick(force=True)


@guard_run
class DeferredRun(OfflineRun):
    """An `OfflineRun` whose queue is the ordinary outbox and whose create the outbox's own drain sends. Once that
    create lands, this handle beats the run from a thread of its own until it closes."""

    is_deferred = True
    #: The outbox root its manifest lives under (`get_deferred_root`); None is this machine's.
    _deferred_base: str | os.PathLike | None = None
    #: What its queue waits for, as its close says it.
    _sent_when: str = "Probe answers"
    #: The chat whose project its create waits for (`create_waiting_run`, daemon-files-runs B4), else None.
    _waiting_session: str | None = None
    #: The run whose create that is, when it is not this one's: the waiting run at the top of a child's chain.
    _waiting_parent: str | None = None

    @property
    def offline_dir(self) -> Path:
        return get_deferred_root(self._deferred_base) / self.id[len("local:"):]

    @property
    def url(self) -> str | None:
        """The run's dashboard page once its create landed (``landed_id``); None until then: a `local:` id has no
        page, and a link a script saves now must not be a dead one."""
        landed = self.landed_id
        if landed is None:
            return None
        from ...reads.links import entity_url

        return entity_url("run", landed, api_base_url=self._client.settings.base_url)

    #: `Run.snapshot`, unlike an offline run's: its execution record, code bytes and row queue in the outbox
    #: like every write of this run (T9.11), and land, env_ref included, once its create does.
    snapshot = Run.snapshot

    def _get_close_notice(self, status: str) -> str:
        throwaway = self._get_throwaway_reason()
        if throwaway is not None:
            return (f"probe: run {self.id} closed {status}; it waits in the outbox at {self._client.journal.dir}, on "
                    f"throwaway storage ({throwaway}): waiting for Probe to take it")
        return (
            f"probe: run {self.id} closed {status}; it is in the outbox and goes to Probe, with the run's "
            f"data, once {self._sent_when}"
        )

    def finish(self, *args: Any, **kw: Any):
        from ...run.handle import _UNSET

        is_first = getattr(self, "_finish_result", _UNSET) is _UNSET
        started = time.monotonic()  # the caller's limit counts from here, the close's own work included
        result = super().finish(*args, **kw)
        self._stop_landing_watch()
        if not getattr(self, "attached", False) or getattr(self, "_sends_terminal_status", True):
            try:
                self._client.deferred_drainer.start_for_close()
            except Exception:  # noqa: BLE001 -- the service's own sweep sends it later
                pass
            if is_first and kw.get("wait", True) and not getattr(self, "attached", False):
                self._wait_on_throwaway(kw.get("flush_timeout"), started=started)
        return result

    def _get_throwaway_reason(self) -> str | None:
        """Why this run's outbox goes with this machine (`ephemeral`: a container's disk, a tmpfs, a disposable
        machine's local disk), else None, unknown included. Asked once."""
        if not hasattr(self, "_throwaway_reason"):
            try:
                from ...run.launch import ephemeral

                where = ephemeral.describe(str(self._client.journal.dir))
                self._throwaway_reason = None if where.get("durable", True) else str(where.get("reason") or "a disposable disk")
            except Exception:  # noqa: BLE001 -- unknown: as a durable disk
                self._throwaway_reason = None
        return self._throwaway_reason

    def _wait_on_throwaway(self, flush_timeout: float | None, *, started: float | None = None) -> None:
        """A run never created whose outbox goes with this machine (T11 S7: a container ran a whole job through an
        outage and lost every point) waits, as a created run's close does there, for Probe to create it and take its
        writes: the caller's limit, else the throwaway cap (`drain.THROWAWAY_WAIT_SECONDS`), a SIGTERM's grace, and
        the waiter's own outage and stall rules. No spill (no run, no URL): what is left is said plainly."""
        reason = self._get_throwaway_reason()
        if reason is None:
            return
        from ...run.closing.drain import THROWAWAY_WAIT_SECONDS
        from ...run.launch import preempt
        from ..outbox.waiter import DeliveryWaiter, describe

        ending = preempt.ending()
        limit = self._resolve_finish_timeout(flush_timeout, default=None)
        start = time.monotonic() if started is None else started
        deadline = start + (THROWAWAY_WAIT_SECONDS if limit is None else limit)
        if ending is not None:  # a SIGTERM's grace, and never past a shorter limit the caller set
            deadline = ending.deadline if limit is None else min(ending.deadline, deadline)
        if self._waiting_session is not None and not self._wait_for_chat_project(deadline, reason):
            return
        asking = threading.Lock()

        def ask_off_thread() -> None:
            """Ask for a drain on a thread of its own (the ask blocks while a service starts): never past the
            deadline on this one, and one ask at a time."""
            if not asking.acquire(blocking=False):
                return

            def ask() -> None:
                try:
                    self._client.ask_for_drain()
                except Exception:  # noqa: BLE001 -- the next kick asks again
                    pass
                finally:
                    asking.release()

            threading.Thread(target=ask, name=f"probe-deferred-ask-{self.id[6:14]}", daemon=True).start()

        why = ""
        try:
            waited = DeliveryWaiter(self._client.journal, self.id, kick_own=ask_off_thread, deadline=deadline).wait()
        except Exception as exc:  # noqa: BLE001 -- the close is queued; say what is at stake
            waited, why = None, _diagnostics.describe(exc)
        if waited is not None and waited.is_delivered:
            self.say_where_filed()
            _say(f"probe: run {self.id} reached Probe with everything it logged")
            return
        why = why if waited is None else describe(waited)  # the waiter's own sentence: why, and what to do
        _diagnostics.warn(
            f"probe: run {self.id} never reached Probe ({why}). Its writes wait in {self._client.journal.dir}, on "
            f"throwaway storage ({reason}), and are lost when it goes unless Probe answers first."
        )

    def _wait_for_chat_project(self, deadline: float, reason: str) -> bool:
        """A waiting run's create (or, for a child, its parent's) is held until its chat has a project (B4), and nothing
        of the run goes before it: on a throwaway disk its close first waits for that project, never as a stalled
        delivery. A running Probe daemon gets its usual pick (`HOME_WAIT_S`, never past ``deadline``); anything else
        none, since only the agent or the researcher sets it then, and the agent may be waiting on this very job; nor
        does a project set for another server or team, which never files it here. True once the project is set (the
        close then waits for delivery as any run's); else the loud banner and False: a missing or late filer never
        stops training (B4), and the run is never said to have "never reached Probe"."""
        from ...client import HOME_POLL_S, HOME_WAIT_S

        session_id = str(self._waiting_session)
        is_held, elsewhere = self._read_chat_hold(session_id)
        if not is_held:
            return True
        if (elsewhere is None and session_marker.session_state(session_id) == session_marker.STATE_DAEMON
                and session_marker.get_daemon_outage(session_id) is None):
            until = min(deadline, time.monotonic() + HOME_WAIT_S)
            try:
                while time.monotonic() < until:
                    time.sleep(max(0.0, min(HOME_POLL_S, until - time.monotonic())))
                    is_held, elsewhere = self._read_chat_hold(session_id)
                    if not is_held:
                        return True
                    if elsewhere is not None:
                        break
            except KeyboardInterrupt:  # a Ctrl-C stops the wait, as the waiter's does: the banner still says it
                pass
        if elsewhere is not None:
            from ..ops.waiting_creates import NAME_IT_ONLINE, describe_home_elsewhere_fix

            fix = describe_home_elsewhere_fix(session_id, NAME_IT_ONLINE)
            fix, once = fix[:1].upper() + fix[1:], ""
        else:
            fix, once = f"This chat's project: {describe_waiting_fix(session_id)}", WAITING_FILED_ONCE_SET
        _say(session_marker.make_banner(WAITING_ON_THROWAWAY_TITLE, WAITING_ON_THROWAWAY_BODY.format(
            name=getattr(self, "name", None) or self.id, queue=self._client.journal.dir, once=once, reason=reason,
            fix=fix)))
        return False

    def say_where_filed(self) -> None:
        """Once a run that waited for its chat's project (``_waiting_session``; a waiting run's child too) landed, the
        filed line an in-process run says (`make_session_notice`: the project, and who set it), once per run: by the
        landing watch while the job lives, else by the close on a throwaway disk once it is delivered. Without it an
        agent read the run as having no project (12-15 smoke S1). A project that can't be read here says nothing.
        Never raises."""
        if self._waiting_session is None or getattr(self, "_has_said_where_filed", False):
            return
        self._has_said_where_filed = True
        try:
            from ...client import make_session_notice
            from ..ops.waiting_creates import HOME_PROJECT_KEY, load_chat_home

            record, _ = load_chat_home(str(self._waiting_session), self._client.settings)
            bound = _get_bound_project(read_mapping(self._client.journal.dir), self.id, HOME_PROJECT_KEY)
            if record is None or (bound is not None and bound != "id:" + str(record["project_id"])):
                return  # none, or the chat moved to another project since this run was bound: never a wrong name
            line = make_session_notice(record)
        except Exception:  # noqa: BLE001 -- the run landed; this line is only said
            return
        if line is not None:
            _say(line)

    def _read_chat_hold(self, session_id: str) -> "tuple[bool, dict | None]":
        """`(is_held, elsewhere)`: whether its create has not landed while chat ``session_id`` has no project this
        run's login can file it in, and the chat's project record when one is set for another server or team. A project
        already in its create holds it no more, whatever the chat's says (`project set --session` with two accounts)."""
        from ..ops.waiting_creates import load_chat_home

        if self.landed_id is not None or (read_mapping(self._client.journal.dir).get(self.id[len("local:"):])
                                          or {}).get("id"):
            return False, None
        record, elsewhere = load_chat_home(session_id, self._client.settings)
        return record is None and not self._is_waiting_create_filed(session_id), elsewhere

    def _is_waiting_create_filed(self, session_id: str) -> bool:
        """Does the create it waits behind (its own, or `_waiting_parent`'s) have its project, or has it landed? One file
        read, which the chat's waiting list names: every look of a close asks, so never a scan of the queue. False for
        what can't be read."""
        ref = self._waiting_parent or self.id
        for entry in session_marker.read_waiting_runs(session_id):
            if entry["ref"] == ref:
                try:
                    op = json.loads((Path(entry["queue"]) / "ops" / entry["op"]).read_text())
                    return bool(op["create"].get("project"))
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    break
        # Off the list: landed, if its id is recorded (written before the drain takes it off).
        return bool((read_mapping(self._client.journal.dir).get(ref[len("local:"):]) or {}).get("id"))

    def _start_landing_watch(self) -> None:
        """Beat the run once the drain records its id (`local_runs.json` beside the queue)."""
        self._landing_stop = threading.Event()
        watch = threading.Thread(
            target=_watch_for_landing,
            args=(weakref.ref(self), self._landing_stop, self._client),
            name=f"probe-deferred-{self.id[6:14]}",
            daemon=True,
        )
        self._landing_thread = watch
        watch.start()

    def _stop_landing_watch(self) -> None:
        stop = getattr(self, "_landing_stop", None)
        if stop is not None:
            stop.set()

    @property
    def landed_id(self) -> str | None:
        """The run's server id once its create landed (the drain recorded it), else None."""
        return getattr(self, "_landed_id", None)


#: The server feature that makes a resent create under one `creation_key` return the run the first made (0268).
CREATION_REPLAY_FEATURE = "run_creation_key"
#: What a run opened while Probe is off on this computer, or its login refused for good, waits for.
SIGNED_IN_AGAIN = "this computer is signed in again"


def is_deferrable(exc: BaseException, client: Any) -> bool:
    """Whether a failed run create may open the run deferred (D1): Probe did not answer (unreachable, a 5xx, 408 or
    429), and the create did not come back (a second run would be wrong). A create that may have landed is resent
    only to a server this client already knows replays it by its 0268 key: an older one would make a second run.
    Never after Probe refused the create (a 409 whose resume or rewind then failed: that reopen may have landed)."""
    from ..sender.resend_rule import is_queueable
    from ..transport.failures import outcome_unknown

    if not is_queueable(exc):
        return False
    sent = getattr(client, "_last_run_create", None)
    if not isinstance(sent, dict):
        return True  # no create went out: nothing of it can have landed
    if sent.get("landed") or sent.get("refused"):
        return False
    known = getattr(client, "_server_features_cache", None)
    return not outcome_unknown(exc) or (known is not None and CREATION_REPLAY_FEATURE in known)


def get_known_run_id(ref: str, queue: str | os.PathLike) -> str | None:
    """The run ``ref`` names without asking Probe: an id (``<uuid>``, ``id:<uuid>``), or a deferred run's
    `local:<key>` (its server id once ``queue``'s drain recorded it). None for a slug: only Probe can read one."""
    from ...client import _is_uuid

    ref = ref.strip()
    if ref.startswith(LOCAL_PREFIX):
        key = ref[len(LOCAL_PREFIX):]
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            return None
        entry = read_mapping(Path(queue)).get(key) or {}
        return str(entry["id"]) if entry.get("id") else ref
    bare = ref[len("id:"):] if ref.startswith("id:") else ref
    return str(bare).lower() if _is_uuid(bare) and len(bare) == 36 else None


def _find_op_file(journal: Journal, op_id: str) -> str | None:
    """The name of a queued op's file in ``ops/`` (`{seq}-{ns}-{op_id}.json`), or None once it left the queue."""
    suffix = f"-{op_id}.json"
    try:
        return next((name for name in os.listdir(journal.ops_dir) if name.endswith(suffix)), None)
    except OSError:
        return None


def open_deferred_run(
    kw: dict, *, client: Any, sent: dict | None, base: str | os.PathLike | None = None, parent: str | None = None,
    waits_for: str | None = None, cause: BaseException | None = None,
) -> DeferredRun:
    """Open the run ``probe.init()``, `probe exec`, `run child` or `run fork` could not create: Probe did not answer
    (D1) and nothing came back. ``client``: the online client that tried; ``sent``: the create it sent and got no
    run for (its request is kept and replayed only if the server says that key already made a run, as offline).
    ``parent``: the run id (or `local:<key>`) whose home the run takes when its create is delivered, for a child
    whose parent's row could not be read. ``cause``: what failed, for the line that says why it waits.
    ``heartbeat=False`` (a detached CLI run) opens it with no beats. Raises
    ValidationError when the run cannot wait for Probe (an `on_conflict` or a hand-off only the server can settle)."""
    # `on_slug_taken` too: the CLI's `refuse` asks while someone waits; a queued create takes `next_free`
    # (`_make_deferred_body`), so a create delivered hours later is never refused over its slug (D29).
    kw = {k: v for k, v in kw.items()
          if k not in ("capture_outputs", "outputs", "ignore", "capture_reads", "on_slug_taken")}
    liveness = {k: kw.pop(k, None) for k in _LIVENESS_FIELDS}
    if liveness["awaiting_attach"] or ((sent or {}).get("body") or {}).get("awaiting_attach"):
        raise errors.ValidationError("a hand-off's job joins with a token only Probe can mint")
    until = SIGNED_IN_AGAIN if errors.get_retired_line(cause) else "Probe answers"
    _settle_as_retry(kw, sent, why=errors.describe_unreachable(cause), until=until)
    on_conflict, sent_body = _check_offline_conflict(kw, sent, fallback=True)
    settings = client.settings
    started_at = now_iso()
    is_beating = liveness["heartbeat"] is not False
    if parent is not None and sent is None:
        run_home = RunHome(None, None, None)  # the parent's home, read at delivery: never the session's
    else:
        run_home = resolve_run_home(kw.get("project"), kw.get("experiment"), settings, question=kw.get("question"))
    if run_home.is_from_env:  # no project named (or FROM_ENV): the defaults, read now (D1)
        kw["project"], kw["experiment"] = run_home.project, run_home.experiment
    # None set yet, in a chat with a filer: the create waits for the chat's project (B4); else refused with the fix.
    waiting_session = get_filer_session(settings) if (
        run_home.source is None and parent is None and sent is None) else None

    def make_body(body: dict) -> dict:
        return _make_deferred_body(
            body, started_at=started_at, is_launcher=bool(liveness["launcher"]), is_beating=is_beating
        )

    if sent is not None:
        key, body, create, home, _ = _create_from_sent(kw, sent, sent_body, on_conflict, make_body)
    else:
        key, body, create, home, _ = _create_from_init(kw, on_conflict, make_body, run_home, home_of_run=parent,
                                                       home_of_session=waiting_session)
    ref = local_ref(key)
    if not create.get(HOME_OF_SESSION_KEY):
        waiting_session = None  # it names its own experiment's project after all
    journal = Journal(Path(client.journal.dir), context=dict(client.journal.context or {}))
    journal.attribution, journal.surface = client.journal.attribution, client.journal.surface
    parent_ref = create.get("home_of_run") or (create.get("body") or {}).get("parent_run_id")
    is_child = bool(create.get("home_of_run")) or str(parent_ref or "").startswith(LOCAL_PREFIX)
    kind = CHILD_CREATE_KIND if is_child else WAITING_CREATE_KIND if waiting_session else CREATE_KIND
    with refuse_unwritable_queue(journal.dir):
        _write_deferred_manifest(get_deferred_root(base) / key, journal, key, ref, started_at, body, home)
        op = journal._base_op(kind, ref)
        op["create"] = create
        op_id = journal._append(op, admitted=True)
    if kind == WAITING_CREATE_KIND:
        # The hooks name it while it waits (D25): listed with its queued op's file, it lives exactly as long as that
        # op (`session_marker.read_waiting_runs`), so a drain that lands it first leaves nothing listed.
        op_name = _find_op_file(journal, op_id)
        if op_name is not None:
            session_marker.add_waiting_run(str(waiting_session), ref, body.get("name"), str(journal.dir), op_name)
    if kind != CREATE_KIND:
        journal._ask_worker_for(kind)  # a live older worker steps aside after its pass
    drainer = Drainer(
        journal.dir,
        can_fork=bool(getattr(client, "_default_transport", False)),
        credential_env=getattr(client, "_worker_credentials", None),
    )
    run = _open_offline_handle(
        settings, journal, ref, key, body, started_at,
        client=DeferredClient(settings, journal, drainer=drainer), run_class=DeferredRun, liveness_mode=None,
    )
    run._deferred_base = base
    run._sent_when = until
    # A child's create waits behind its parent's (`home_of_run`): a parent waiting for its chat's project holds it too.
    run._waiting_session = waiting_session
    if not waiting_session and is_child and str(parent_ref or "").startswith(LOCAL_PREFIX):
        run._waiting_session, run._waiting_parent = find_waited_run(journal, str(parent_ref))
    if is_beating:
        run._start_landing_watch()
    from probe.sdk.diagnostics import mark_run_opened_during

    mark_run_opened_during(run)  # opened inside init's `except`: that error is not its death
    # `waits_for`: Probe answers, but the run's project or experiment create waits in this outbox (#6849 R3-2).
    from ..outbox.drainer import is_sending_own_queue

    # N1 (a known limit): the machine service drains no sandboxed job's folder, and a deferred run has no sender of
    # its own here; moving the process to a service of its own would stop its other clients.
    is_sandboxed = is_sending_own_queue()
    if waiting_session:
        say_waiting(waiting_session, ref, body.get("name"), journal.dir,
                    sent_when=SANDBOX_DRAIN_WHEN if is_sandboxed else None)
        return run
    if is_sandboxed:
        when = SANDBOX_DRAIN_WHEN
    else:
        when = "that create lands" if waits_for else until
    _say(
        f"probe: {waits_for or errors.describe_unreachable(cause)}; run {ref} records into the outbox at {journal.dir} and "
        f"is created, with everything it logs, once {when}"
    )
    print_notice(run_home, None)
    return run


#: What an inline chat's waiting run waits for (D14, D22: inline is the other chat with a filer): the agent is the
#: filer, so the line says who sets the project and how, where the agent reads it at once.
INLINE_FILER_SETS = (
    "this chat's project, which you set: this chat is inline, so you file its runs (`probe session project set "
    "<project>`: the researcher's project, or one that fits from `probe project suggest`; create one only when none "
    "fits)"
)
#: A waiting run's close on a throwaway disk while its chat still has no project (B4, T8): the banner's title and
#: body (`session_marker.make_banner`, as the Probe daemon's outage banner). ``fix``: who sets the chat's project
#: (`describe_waiting_fix`), or why one set for another server or team never files it and how to name one here
#: (`describe_home_elsewhere_fix`); ``once``: WAITING_FILED_ONCE_SET while the chat has none, else nothing (the one
#: it has never files it).
WAITING_ON_THROWAWAY_TITLE = "PROBE RUN NOT FILED YET"
WAITING_ON_THROWAWAY_BODY = (
    "Run \"{name}\" waits in this machine's outbox at {queue} for this chat's project{once}.\n"
    "This disk looks throwaway ({reason}), so the run is lost if it goes away first.\n"
    "{fix}."
)
WAITING_FILED_ONCE_SET = ", and is filed there once it is set"
#: When a sandboxed job's queued run is sent: the machine service drains no sandbox's folder (N1).
SANDBOX_DRAIN_WHEN = "`probe outbox drain` runs outside this sandbox"


def say_waiting(session_id: str, ref: str, name: str | None, queue: Path, *, sent_when: str | None = None) -> None:
    """A waiting run's stderr, after its create is safely queued (D23): the boxed banner while the Probe daemon is
    down (B5), else where it waits and who sets the chat's project. ``sent_when``: what else must happen before it is
    sent, said with the banner too: a sandboxed job's `probe outbox drain` outside the sandbox (N1), an offline run's
    `probe sync` (P25)."""
    outage = session_marker.get_daemon_outage(session_id)
    if outage:
        _say(session_marker.make_daemon_down_banner(outage, name or ref, session_id))
        if sent_when is None:
            return
    who = ("the Probe daemon to pick this chat's project" if session_marker.session_state(session_id)
           == session_marker.STATE_DAEMON else INLINE_FILER_SETS)
    then = f"once that is set and {sent_when}, it is filed there" if sent_when else "then it is filed there"
    _say(f"probe: run {ref} records into the outbox at {queue} and waits for {who}; {then}, with everything it "
         "logs. Training goes on.")


def find_waited_run(journal: Journal, ref: str) -> "tuple[str | None, str | None]":
    """`(chat, run)`: the chat whose project the run ``ref`` (`local:<key>`) still waits for, through its queued parents,
    as the drain reads it (`waiting_creates.get_waited_chat`), and the waiting run at the top: a grandchild of a
    waiting run waits for that run's chat too. `(None, None)` once a run on the way landed (its id recorded beside ``journal``: no queue read) or waits for nothing. Each run's
    ops are read oldest first, stopping at its create."""
    from ..ops.ops import RUN_CREATE_KINDS
    from ..ops.waiting_creates import get_waited_chat

    top = ref

    def find_create(run_ref: str) -> "dict | None":
        nonlocal top
        top = run_ref  # the walk ends at the run that waits
        if get_known_run_id(run_ref, journal.dir) != run_ref:
            return None  # landed: its create left the queue
        try:
            names = sorted(name for name in os.listdir(journal.ops_dir) if name.endswith(".json"))
        except OSError:
            return None
        for name in names:
            try:
                op = json.loads((journal.ops_dir / name).read_text())
            except (OSError, ValueError):
                continue
            if isinstance(op, dict) and op.get("run_ref") == run_ref and op.get("kind") in RUN_CREATE_KINDS:
                return op
        return None

    chat = get_waited_chat(ref, find_create)
    return (chat, top) if chat is not None else (None, None)


def describe_waiting_fix(session_id: str) -> str:
    """What sets the project of chat ``session_id``, for a run that still waits for it (`probe sync`'s line): the
    fix the run's own line and the Probe daemon's banner name (B4, B5, D22)."""
    state = session_marker.session_state(session_id)
    if state == session_marker.STATE_DAEMON:
        outage = session_marker.get_daemon_outage(session_id, state)
        if outage is None:
            return "the Probe daemon sets it when it next reads that chat (`probe session project show` prints it)"
        return (f"the Probe daemon is {session_marker.get_daemon_words(outage)}, so it can't set it. Fix: "
                f"{session_marker.get_daemon_agent_fix(outage, session_id)}. Or type `/probe inline` there and set it with "
                "`probe session project set <project>`")
    if session_marker.is_inline(session_id, state):
        return "that chat is inline, so its agent sets it: `probe session project set <project>`"
    return "type `/probe on` in that chat for the Probe daemon to set it"


def _settle_as_retry(
    kw: dict, sent: dict | None, *, why: str = "Probe could not be reached", until: str = "Probe answers"
) -> None:
    """E7: a deferred create never reopens a run. ``auto`` (the default), ``resume`` and ``Rewind(step)`` become
    ``supersede``: a run of the same ``external_id`` opens as a retry of it (``<id>-rN``, linked) once Probe answers.
    A reopen landing hours later could fence a newer attempt's live writer, and a Rewind deletes points (D9).
    The offline fallback settles the same way (D33): ``why`` it records offline, ``until`` when it is delivered."""
    from ...client import Rewind

    on_conflict = kw.get("on_conflict")
    if on_conflict not in (None, "auto", "resume") and not isinstance(on_conflict, Rewind):
        return
    external_id = kw.get("external_id") or ((sent or {}).get("body") or {}).get("external_id")
    kw["on_conflict"] = "supersede" if external_id is not None else None
    if external_id is not None:
        # Offline nobody knows yet whether a run of the key exists: the line says both outcomes (#17).
        _say(
            f"probe: {why}, so a run of {external_id!r} is not resumed or rewound: this attempt opens as a retry "
            f"of it ({external_id}-rN, linked to it) once {until}, if one exists, else as {external_id!r} itself"
        )


def read_deferred_manifest(ref: str, base: str | os.PathLike | None = None) -> dict | None:
    """The manifest of the deferred run ``ref`` (``local:<key>``) opened on this machine, or None when it is not
    one: what its launcher typed (name, slug, project, experiment), which a joining `probe.init()` is checked
    against as online (D30)."""
    return _find_deferred_manifest(ref, base)[0]


def _find_deferred_manifest(ref: str, base: str | os.PathLike | None) -> tuple[dict | None, Any]:
    """`read_deferred_manifest`, and the outbox root it was found under."""
    key = ref[len(LOCAL_PREFIX):] if ref.startswith(LOCAL_PREFIX) else ""
    if not key or Path(key).name != key or key == "..":
        return None, base
    for root in [base] if base is not None else _get_launcher_roots():
        manifest = read_manifest(get_deferred_root(root) / key)
        if manifest is not None and manifest.get("run_ref") == ref and manifest.get("queue"):
            return manifest, root
    return None, base


def _get_launcher_roots() -> list:
    """Where a launcher on this machine may have opened a deferred run: this process's root, then each job's own
    outbox beside its service (a launcher that moved to a service of its own queues there, and its child does not
    inherit that pick)."""
    from probe.foundation.outbox_root import get_job_outbox_roots

    from ..journal.paths import _fallback_roots

    roots = [default_root()]
    try:
        roots += [root for root in get_job_outbox_roots(_fallback_roots()) if root not in roots]
    except OSError:
        pass
    return roots


def attach_deferred_run(ref: str, *, settings: Any, base: str | os.PathLike | None = None) -> DeferredRun | None:
    """Join the deferred run ``ref`` (``local:<key>``) its launcher opened on this machine, or None when it is not
    one: same queue, no second create, no beats (the launcher beats)."""
    manifest, base = _find_deferred_manifest(ref, base)
    if manifest is None:
        return None
    key = manifest["creation_key"]
    journal = Journal(Path(manifest["queue"]), context=manifest.get("context") or None)
    drainer = Drainer(journal.dir, can_fork=True)
    run = _open_offline_handle(
        settings, journal, ref, key, _read_launcher_text(manifest), manifest.get("recorded_at") or now_iso(),
        client=DeferredClient(settings, journal, drainer=drainer), run_class=DeferredRun, liveness_mode=None,
    )
    run._deferred_base = base
    run.attached = True
    run._is_description_kept = bool(manifest.get("is_description_kept"))  # an older SDK's does not say
    run._is_metadata_unread = True  # its launcher's metadata is not here: a PATCH from this handle would replace it
    _say(f"probe: attached to run {ref} via PROBE_RUN_ID (it waits in the outbox for Probe)")
    return run


def _read_launcher_text(manifest: dict) -> dict:
    """What the launcher typed of the run, as its create's body holds it."""
    intent = manifest.get("intent")
    return {"name": manifest.get("name"), "description": manifest.get("description"),
            "metadata": {"intent": intent} if intent else {}}


def _say(line: str) -> None:
    """One line on stderr: stdout is a CLI's answer (`RUN=$(probe run child ...)` reads the id there)."""
    try:
        print(line, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


def _make_deferred_body(body: dict, *, started_at: str, is_launcher: bool, is_beating: bool = True) -> dict:
    """``body`` as a deferred create: an owned run with the client's real start, beating unless a detached CLI
    opened it, no lease (the late beat is a run-level one), and a taken slug renumbered, never refused (D29). A
    copy: a kept sent request must stay byte for byte."""
    out = json.loads(json.dumps(body))
    for signal in ("liveness_protocol", "writer", "awaiting_attach", "offline"):
        out.pop(signal, None)
    if out.get("slug") is not None:
        out["on_slug_taken"] = OnSlugTaken.next_free.value
    out["heartbeat"] = is_beating
    if is_launcher:
        out["launcher"] = True
    out["started_at"] = out.get("started_at") or started_at
    return out


def _write_deferred_manifest(
    directory: Path, journal: Journal, key: str, ref: str, started_at: str, body: dict, home: dict
) -> None:
    """The run's manifest: which queue holds it, so `probe exec`'s child joins it there (`attach_deferred_run`)."""
    from ... import agent_session

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "deferred": True,
        "creation_key": key,
        "run_ref": ref,
        "recorded_at": started_at,
        "queue": str(journal.dir),
        "context": journal.context,
        "name": body.get("name"),
        # Whether the launcher's name is kept (D30): a script's `probe.init(name=...)` renames only a name that is not.
        "is_name_kept": bool(body.get("name"))
        and body.get("authored_by") not in (agent_session.AUTHORSHIP_AGENT, agent_session.AUTHORSHIP_COMPOSED),
        "description": body.get("description"),
        "is_description_kept": is_description_kept(body),
        "intent": (body.get("metadata") or {}).get("intent"),
        "slug": body.get("slug"),
        "project": home.get("project"),
        "experiment": home.get("experiment"),
    }
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_text_atomic(directory / MANIFEST_NAME, json.dumps(manifest, indent=2) + "\n", mode=0o600)


def _watch_for_landing(run_ref: weakref.ref, stop: threading.Event, client: DeferredClient) -> None:
    """Until the run closes: ask for a drain and look for the create's id; once it is there, beat the run as its
    owner (a run-level beat, epoch 1) every heartbeat interval. Never raises."""
    from ...run.closing.heartbeat import _heartbeat_interval

    key = None
    beats = None
    wait = 0.0
    while not stop.wait(wait):
        run = run_ref()
        if run is None:
            return
        key = key or str(run.id)[len("local:"):]
        landed = run.landed_id
        del run
        if landed is None:
            entry = read_mapping(client.journal.dir).get(key) or {}
            if not entry.get("id"):
                _ask_quietly(client)
                wait = LANDING_POLL_SECONDS
                continue
            landed = str(entry["id"])
            say_home_notes(entry)  # where it went, when its home was taken meanwhile (review of #6849 R6-1)
            run = run_ref()
            if run is None:
                return
            run._landed_id = landed
            run.say_where_filed()  # a run that waited for its chat's project: where it was filed, and who set it
            del run
        interval = _heartbeat_interval()
        if interval <= 0:
            return
        beats = beats or _make_beat_transport(client)
        _send_beat_quietly(beats, landed)
        wait = interval


def _get_bound_project(mapping: dict, ref: str, key: str) -> "str | None":
    """The project (`id:<uuid>`) a landed waiting run's create was bound to (``key`` on its mapping entry), followed
    up a child's landed parents (`parent.ref`): a child is filed where its parent was. None when none says."""
    from ..ops.waiting_creates import MAX_PARENT_HOPS

    for _ in range(MAX_PARENT_HOPS):
        entry = mapping.get(str(ref)[len(LOCAL_PREFIX):]) if str(ref).startswith(LOCAL_PREFIX) else None
        if not isinstance(entry, dict):
            return None
        if entry.get(key):
            return str(entry[key])
        parent = entry.get("parent")
        ref = parent.get("ref") if isinstance(parent, dict) else None
    return None


def _make_beat_transport(client: DeferredClient) -> Any:
    from ..transport.transport import Transport

    return Transport(client.settings)


def _send_beat_quietly(transport: Any, run_id: str) -> None:
    from ..transport.deadlines import disable_retries

    try:
        with disable_retries():
            transport.request(
                "POST", f"/v1/runs/{run_id}/heartbeat", params={"write_epoch": 1}, json_body=None, idempotent=True
            )
    except Exception:  # noqa: BLE001 -- the next beat is its retry
        pass


def _ask_quietly(client: DeferredClient) -> None:
    try:
        client.ask_for_drain()
    except Exception:  # noqa: BLE001 -- the service's own sweep asks again
        pass
