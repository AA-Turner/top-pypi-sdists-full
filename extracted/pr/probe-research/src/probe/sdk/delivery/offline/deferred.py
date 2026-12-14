"""A run opened while Probe is unreachable (outbox T9.8): its create goes first in the ordinary outbox, its writes
follow as `local:<key>`, and the outbox's own drain creates it and sends them once Probe answers (DESIGN.md)."""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import weakref
from pathlib import Path
from typing import Any

from ... import errors
from ....foundation.durable.durable import now_iso, write_text_atomic
from ...client import FROM_ENV, RunHome, print_notice, resolve_run_home
from ...artifact.storage_handlers.multipart import FEATURE as MULTIPART_FEATURE
from ...run.run import Run, guard_run
from probe.generated.enums import OnSlugTaken
from ..journal.journal import Journal
from ..journal.paths import default_root
from ..ops.awaited import say_home_notes
from ..ops.ops import CHILD_CREATE_KIND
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
        return (
            f"probe: run {self.id} closed {status}; it is in the outbox and goes to Probe, with the run's "
            "data, once Probe answers"
        )

    def finish(self, *args: Any, **kw: Any):
        result = super().finish(*args, **kw)
        self._stop_landing_watch()
        if not getattr(self, "attached", False) or getattr(self, "_sends_terminal_status", True):
            try:
                self._client.deferred_drainer.start_for_close()
            except Exception:  # noqa: BLE001 -- the service's own sweep sends it later
                pass
        return result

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


def open_deferred_run(
    kw: dict, *, client: Any, sent: dict | None, base: str | os.PathLike | None = None, parent: str | None = None,
    waits_for: str | None = None,
) -> DeferredRun:
    """Open the run ``probe.init()``, `probe exec`, `run child` or `run fork` could not create: Probe did not answer
    (D1) and nothing came back. ``client``: the online client that tried; ``sent``: the create it sent and got no
    run for (its request is kept and replayed only if the server says that key already made a run, as offline).
    ``parent``: the run id (or `local:<key>`) whose home the run takes when its create is delivered, for a child
    whose parent's row could not be read. ``heartbeat=False`` (a detached CLI run) opens it with no beats. Raises
    ValidationError when the run cannot wait for Probe (an `on_conflict` or a hand-off only the server can settle)."""
    # `on_slug_taken` too: the CLI's `refuse` asks while someone waits; a queued create takes `next_free`
    # (`_make_deferred_body`), so a create delivered hours later is never refused over its slug (D29).
    kw = {k: v for k, v in kw.items()
          if k not in ("capture_outputs", "outputs", "ignore", "capture_reads", "on_slug_taken")}
    liveness = {k: kw.pop(k, None) for k in _LIVENESS_FIELDS}
    if liveness["awaiting_attach"] or ((sent or {}).get("body") or {}).get("awaiting_attach"):
        raise errors.ValidationError("a hand-off's job joins with a token only Probe can mint")
    _settle_as_retry(kw, sent)
    on_conflict, sent_body = _check_offline_conflict(kw, sent, fallback=True)
    settings = client.settings
    started_at = now_iso()
    is_beating = liveness["heartbeat"] is not False
    if parent is not None and sent is None:
        run_home = RunHome(None, None, None)  # the parent's home, read at delivery: never the session's
    else:
        run_home = resolve_run_home(kw.get("project"), kw.get("experiment"), settings)
    if kw.get("project") is FROM_ENV:
        kw["project"], kw["experiment"] = run_home.project, run_home.experiment

    def make_body(body: dict) -> dict:
        return _make_deferred_body(
            body, started_at=started_at, is_launcher=bool(liveness["launcher"]), is_beating=is_beating
        )

    if sent is not None:
        key, body, create, home, _ = _create_from_sent(kw, sent, sent_body, on_conflict, make_body)
    else:
        key, body, create, home, _ = _create_from_init(kw, on_conflict, make_body, run_home, home_of_run=parent)
    ref = local_ref(key)
    journal = Journal(Path(client.journal.dir), context=dict(client.journal.context or {}))
    journal.attribution = client.journal.attribution
    is_child = bool(create.get("home_of_run")) or str((create.get("body") or {}).get("parent_run_id") or "").startswith(
        LOCAL_PREFIX
    )
    with refuse_unwritable_queue(journal.dir):
        _write_deferred_manifest(get_deferred_root(base) / key, journal, key, ref, started_at, body, home)
        op = journal._base_op(CHILD_CREATE_KIND if is_child else CREATE_KIND, ref)
        op["create"] = create
        journal._append(op, admitted=True)
    if is_child:
        journal._ask_worker_for(CHILD_CREATE_KIND)  # a live older worker steps aside after its pass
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
    if is_beating:
        run._start_landing_watch()
    from probe.sdk.diagnostics import mark_run_opened_during

    mark_run_opened_during(run)  # opened inside init's `except`: that error is not its death
    # `waits_for`: Probe answers, but the run's project or experiment create waits in this outbox (#6849 R3-2).
    from ..outbox.drainer import is_sending_own_queue

    if is_sending_own_queue():
        # N1 (a known limit): the machine service drains no sandboxed job's folder, and a deferred run has no
        # sender of its own here; moving the process to a service of its own would stop its other clients.
        when = "`probe outbox drain` runs outside this sandbox"
    else:
        when = "that create lands" if waits_for else "Probe answers"
    _say(
        f"probe: {waits_for or 'Probe could not be reached'}; run {ref} records into the outbox at {journal.dir} and "
        f"is created, with everything it logs, once {when}"
    )
    print_notice(run_home, None)
    return run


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
    key = ref[len(LOCAL_PREFIX):] if ref.startswith(LOCAL_PREFIX) else ""
    if not key or Path(key).name != key or key == "..":
        return None
    manifest = read_manifest(get_deferred_root(base) / key)
    if manifest is None or manifest.get("run_ref") != ref or not manifest.get("queue"):
        return None
    return manifest


def attach_deferred_run(ref: str, *, settings: Any, base: str | os.PathLike | None = None) -> DeferredRun | None:
    """Join the deferred run ``ref`` (``local:<key>``) its launcher opened on this machine, or None when it is not
    one: same queue, no second create, no beats (the launcher beats)."""
    manifest = read_deferred_manifest(ref, base)
    if manifest is None:
        return None
    key = manifest["creation_key"]
    journal = Journal(Path(manifest["queue"]), context=manifest.get("context") or None)
    drainer = Drainer(journal.dir, can_fork=True)
    run = _open_offline_handle(
        settings, journal, ref, key, {"name": manifest.get("name")}, manifest.get("recorded_at") or now_iso(),
        client=DeferredClient(settings, journal, drainer=drainer), run_class=DeferredRun, liveness_mode=None,
    )
    run._deferred_base = base
    run.attached = True
    run._is_metadata_unread = True  # its launcher's metadata is not here: a PATCH from this handle would replace it
    _say(f"probe: attached to run {ref} via PROBE_RUN_ID (it waits in the outbox for Probe)")
    return run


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
            del run
        interval = _heartbeat_interval()
        if interval <= 0:
            return
        beats = beats or _make_beat_transport(client)
        _send_beat_quietly(beats, landed)
        wait = interval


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
