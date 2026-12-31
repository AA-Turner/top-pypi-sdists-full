"""A deferred run's Ray workers get their run token through Ray's internal KV (outbox T9.9, E9): the driver mints it
once the run's create lands, for a day, and renews it while it lives; a worker that started with none then moves its
own queued writes into that token's queue.
Each such worker keeps a note in the KV from its attach until all its writes moved (`worker_note`); the driver's
release names every note still there on the run's loss report, however the worker ended."""

from __future__ import annotations

import atexit
import contextlib
import json
import logging
import os
import random
import socket
import threading
import time
import uuid
import weakref
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from probe.generated.api_paths import RUN_TOKENS
from probe.generated.units import SECONDS_PER_DAY

from . import ray_kv
from .offline import LOCAL_PREFIX, local_ref
from .queue import _write_mapping, read_mapping
from .ray_kv import ANSWER_VERSION, KV_NAMESPACE, RayTokenStore, get_left_prefix, get_token_key  # noqa: F401 -- served here
from .worker_note import WorkerNote, adopt_gone_notes, count_left, get_note

logger = logging.getLogger(__name__)

#: How often each side looks (the drain's own cadence), with jitter.
POLL_SECONDS = 5.0
#: A worker still waiting after a minute looks this often: 1,000 workers make ~33 KV reads a second, not 200.
SLOW_POLL_SECONDS = 30.0
SLOW_AFTER_SECONDS = 60.0
#: The driver's mint after a 5xx or no answer backs off up to this; after a 401 it looks this often for a new login.
MINT_BACKOFF_MAX_SECONDS = 60.0
#: The workers' token lives a day, not the server's 30-day default: the KV entry and the workers' env outlive a
#: driver killed by SIGTERM or OOM (no exit hook runs), so the token dies with it a day later at most.
WORKER_TOKEN_TTL_SECONDS = SECONDS_PER_DAY
#: While the driver lives it mints again this often, which moves the run's one expiry (the server keeps the later
#: one): a job of any length keeps its token, with ~20 h of slack for an outage between two renewals.
RENEW_SECONDS = 4 * 3600.0
#: What a launcher says when Probe refuses its workers' token (`_rl_owner._mint_run_token` says it too).
MINT_REFUSED = ("Probe could not mint a run token for the Ray workers (%s: %s); they will record nothing. "
                "Set %s to a credential they may carry.")
#: What a launcher says when its credential is refused (401) as it mints: it looks again for a new login.
MINT_SIGNED_OUT = ("Probe refused this launcher's credential (%s) as it minted its Ray workers' run token: sign in "
                   "again on this machine (`probe login`); the workers get their token then")
#: The same when that credential is this process's environment's: no login replaces it in a running job.
MINT_ENV_REFUSED = ("Probe refused this launcher's %s (%s) as it minted its Ray workers' run token: a running job "
                    "cannot take a new one, so its workers keep what they log on their machines (the run's loss "
                    "report names them); this job needs a fresh %s")
#: What a launcher says when the token its workers hold can no longer be renewed.
RENEW_REFUSED = ("Probe would not renew the Ray workers' run token of run %s (%s: %s): it ends at %s, and what they "
                 "write after that stays queued on their machines")
#: A 401 as it renews: the workers hold the token already, and it ends at its expiry unless a login comes first.
RENEW_SIGNED_OUT = ("Probe refused this launcher's credential (%s) as it renewed the Ray workers' run token of run %s: "
                    "it ends at %s unless this machine signs in again before then (`probe login`), and what they "
                    "write after that stays queued on their machines")
RENEW_ENV_REFUSED = ("Probe refused this launcher's %s (%s) as it renewed the Ray workers' run token of run %s: it "
                     "ends at %s, since a running job cannot take a fresh one, and what they write after that stays "
                     "queued on their machines")
#: A worker's note still in the KV at the launch's end, as the run's loss report names it (`end_token_publish`): one
#: line per worker. Its count is from the worker's last look, so a floor.
LEFT_DETAIL = ("at least that many, as its last look counted them: queued on {host} in {outbox} by a Ray worker (pid "
               "{pid}) that ended before sending them ({why}){big}; that machine has no Probe credential: sign in "
               "there, then `probe outbox drain`")
#: A note whose worker ended before its first look counted a write.
UNCOUNTED_DETAIL = ("how many unknown: a Ray worker (pid {pid}) on {host}, queuing in {outbox}, ended before its "
                    "first look counted its writes ({why}); that machine has no Probe credential: sign in there, "
                    "then `probe outbox drain`")
#: Big-file uploads stay in the worker's outbox root (no move takes them); the drain a worker holding the run's
#: token starts there sends them, binding the run from the id recorded beside the token's queue (#6859 R5-M3).
BIG_DETAIL = (", {n} of them big-file uploads, which the drain of a worker there holding the run's token sends; "
              "without one, `probe outbox drain` under a login there must send them; each has {days} days from its "
              "first send to finish")
#: Notes as the publisher last read them: Ray's KV could not be read at the release (shut down first, #6859 R3-M1).
SNAPSHOT_DETAIL = (" (read {age} s before the job ended, since Ray's KV could not be read at its end, as when Ray is "
                   "shut down first: it may have sent them since)")
#: Beside the notes as last read before the token was published: a worker whose note went in after that read is
#: named nowhere (#6859 R4 low); once published, a later worker takes the token on its first look (R5-M2).
LATER_DETAIL = ("queued by the run's Ray workers that started after {at}: they may hold more writes; count unknown "
                "(Probe last read their notes in Ray's KV then, {age} s before the job ended); a worker machine without "
                "a Probe credential keeps them: sign in there, then `probe outbox drain`")
#: The release could not read the workers' notes and never read them before: one line, its count unknown.
UNREAD_DETAIL = ("queued by the run's Ray workers, how many unknown: Probe could not read their notes in Ray's KV as "
                 "the job ended; a worker machine without a Probe credential may still hold them: sign in there, "
                 "then `probe outbox drain`")


#: A closing worker's last look waits on Ray's KV (and on the look-out's look in progress) for what is left of its
#: close's deadline, at least `LAST_LOOK_MIN_SECONDS`, at most `LAST_LOOK_MAX_SECONDS` (#6859 R4-M1).
LAST_LOOK_MIN_SECONDS = 0.2
LAST_LOOK_MAX_SECONDS = 5.0
#: The driver's release waits on Ray's KV this long in all (its read of the notes, then its deletes); past it, it
#: names the notes as last read. The exit hook's delete of the token shares the bound: 10 s in all at exit.
RELEASE_KV_SECONDS = 10.0
#: launch id -> when its release's time on Ray's KV ends (monotonic), for the exit hook's delete.
_RELEASE_ENDS_AT: dict[str, float] = {}


def make_transport(settings: Any) -> Any:
    """The driver's transport for the mint (a seam tests replace)."""
    from ..transport.transport import Transport

    return Transport(settings)


def _get_pause(seconds: float) -> float:
    """``seconds`` ± 50%: workers and drivers started together spread out."""
    return random.uniform(seconds / 2, seconds * 1.5)


# -- the driver's half -------------------------------------------------------------------------------------------------


class _Publication:
    def __init__(self) -> None:
        self.stop = threading.Event()
        self.is_published = False
        #: Why Probe refused the token (warned once), else None.
        self.refusal: str | None = None
        #: Whether the last mint was a 401 (the launcher's credential refused), and the env variable it came from.
        self.is_signed_out = False
        self.env_credential: str | None = None
        #: Whether this process was ever connected to Ray: no Ray, no workers, nothing they could leave behind.
        self.has_ray = False
        #: The launch's worker notes as the publisher's loop last read them, and when (monotonic): the release's
        #: fallback once Ray is shut down before it, as a Miles script may (#6859 R3-M1). None: never read.
        self.notes: list[tuple[str, dict]] | None = None
        self.notes_read_at = 0.0
        #: The same read's wall-clock time (UTC), as the release names it.
        self.notes_read_on: datetime | None = None
        #: Whether the token was in the KV at that read: a worker started after it takes the token on its first look,
        #: so only a read before the publish leaves later workers unnamed (#6859 R5-M2).
        self.was_published_at_read = False
        #: Takes back the SIGTERM close's delete of the token (`_forget_at_sigterm`) once the launch ends, so a
        #: process that runs many launches does not keep one closing step per launch (review of #6926 F6).
        self.unforget: Any = None


#: Launches whose token this process publishes: one look-out each, however often their workers' env is built.
_PUBLISHING: dict[str, _Publication] = {}
_PUBLISHING_LOCK = threading.Lock()


def start_token_publish(run: Any, launch_id: str, worker_token_env: str = "PROBE_TOKEN") -> None:
    """Once ``run``'s deferred create lands and this process is connected to Ray, mint its run token once and put
    `{v, run id, epoch, token, expires_at}` in Ray's KV under ``launch_id``, for the launch's workers. Once per
    launch; ends once published, refused (warned, as online), released (`end_token_publish`) or the run is gone.
    Never raises."""
    with _PUBLISHING_LOCK:
        if launch_id in _PUBLISHING:
            return
        publication = _PUBLISHING[launch_id] = _Publication()
    key = str(run.id)[len(LOCAL_PREFIX):]
    thread = threading.Thread(
        target=_publish,
        args=(weakref.ref(run), launch_id, key, Path(run._client.journal.dir), run._client.settings, worker_token_env,
              publication),
        name=f"probe-worker-token-{key[:8]}", daemon=True,
    )
    thread.start()


def _publish(run_ref: weakref.ref, launch_id: str, key: str, queue: Path, settings: Any, worker_token_env: str,
             publication: _Publication) -> None:
    """`start_token_publish`'s thread: mint once the create lands and Ray is up, put the answer in the KV, then mint
    again every `RENEW_SECONDS` to move the token's expiry, until released or the run is gone. On Ray it also reads
    the workers' notes on the workers' own cadence, for a release that comes after Ray is shut down."""
    minter = _Minter(settings, worker_token_env)
    answer: dict | None = None  # what the KV holds for the workers, once put
    minted: dict | None = None  # a mint not in the KV yet
    mint_at = read_at = 0.0  # when the next mint (or renewal) may go, and the next read of the notes
    is_minting = True  # until refused: the notes are still read
    started = time.monotonic()
    while run_ref() is not None and not publication.stop.is_set():
        pause = _get_pause(POLL_SECONDS)
        try:
            run_id = answer["run_id"] if answer else (read_mapping(queue).get(key) or {}).get("id")
            # Not before `ray.init`: a token minted then would go nowhere (Miles and verl build the env before it).
            is_ready = ray_kv.STORE.is_ready()
            publication.has_ray = publication.has_ray or is_ready
            if is_minting and run_id and is_ready and time.monotonic() >= mint_at:
                if minted is None:
                    minted, pause = minter.mint(str(run_id), answer)
                    mint_at = time.monotonic() + pause
                    publication.is_signed_out, publication.env_credential = minter.is_signed_out, minter.env_credential
                    if minter.refusal is not None:
                        if answer is None:
                            publication.refusal = minter.refusal
                        is_minting = False  # warned: a refused first mint means no token; a refused renewal, one that ends
                if minted is not None:
                    fresh = {"v": ANSWER_VERSION, "creation_key": key, "run_id": str(run_id),
                             # A deferred create never reopens (E7): the run it made is fresh, at its first epoch.
                             "write_epoch": 1,
                             # A renewal keeps the token workers took: every token of a run shares its one expiry.
                             "token": (answer or minted)["token"], "expires_at": minted.get("expires_at")}
                    if ray_kv.STORE.put(get_token_key(launch_id), json.dumps(fresh).encode()):
                        if publication.stop.is_set():  # released as it was put: the release's delete came first
                            _forget_token(launch_id)
                            return
                        if answer is None:
                            atexit.register(_forget_token, launch_id)  # the KV keeps it otherwise, for the cluster's life
                            publication.unforget = _forget_at_sigterm(launch_id)
                            if publication.stop.is_set():  # released meanwhile: its release took back none
                                publication.unforget()
                        answer, minted, publication.is_published = fresh, None, True
                        mint_at, pause = time.monotonic() + RENEW_SECONDS, RENEW_SECONDS
            if is_ready and time.monotonic() >= read_at:
                is_slow = time.monotonic() - started > SLOW_AFTER_SECONDS
                read_at = time.monotonic() + _get_pause(SLOW_POLL_SECONDS if is_slow else POLL_SECONDS)
                publication.notes, publication.notes_read_at = _read_notes(launch_id, publication), time.monotonic()
                publication.notes_read_on = datetime.now(timezone.utc)
                publication.was_published_at_read = publication.is_published
            if is_ready:
                pause = min(pause, max(read_at - time.monotonic(), 0.0))
        except Exception as exc:  # noqa: BLE001 -- the next look tries again
            logger.debug("probe: the Ray workers' run token is not handed over yet (%s)", type(exc).__name__)
        publication.stop.wait(pause)


class _Minter:
    """The driver's mints of one launch's token. A 401 waits for a new sign-in on this machine (the credential is read
    again on each try); 403 and the other refusals (400, 404, 409, 422) stop, warned; a 5xx, 408, 429 or no answer
    backs off, up to a minute."""

    def __init__(self, settings: Any, worker_token_env: str) -> None:
        self.settings, self.worker_token_env = settings, worker_token_env
        self.backoff = POLL_SECONDS
        self.is_signed_out = False
        #: The env variable the refused credential came from (no login replaces it in a running job), else None.
        self.env_credential: str | None = None
        self.refusal: str | None = None

    def mint(self, run_id: str, answer: dict | None) -> tuple[dict | None, float]:
        """A token (None while there is none: see `refusal`) and how long to wait for the next look. ``answer`` is
        what the KV holds already: this mint renews it."""
        from ... import errors
        from ..sender.resend_rule import is_queueable

        if self.is_signed_out:
            self.settings = _read_login(self.settings)
        try:
            minted = _mint(run_id, self.settings)
        except Exception as exc:  # noqa: BLE001 -- sorted here: a refusal ends it, the rest waits
            if isinstance(exc, errors.AuthError) and not isinstance(exc, errors.UnroutableEndpointError):
                if not self.is_signed_out:
                    self._warn_signed_out(run_id, answer, getattr(exc, "status", None) or type(exc).__name__)
                self.is_signed_out = True
                return None, _get_pause(MINT_BACKOFF_MAX_SECONDS)
            if not is_queueable(exc):
                return self._refuse(run_id, answer, type(exc).__name__, str(exc))
            pause, self.backoff = _get_pause(self.backoff), min(self.backoff * 2, MINT_BACKOFF_MAX_SECONDS)
            logger.debug("probe: the Ray workers' run token was not minted yet (%s)", type(exc).__name__)
            return None, pause
        self.is_signed_out, self.env_credential, self.backoff = False, None, POLL_SECONDS
        if not minted.get("token"):
            return self._refuse(run_id, answer, "ValueError", "its answer held no token")
        return minted, _get_pause(POLL_SECONDS)

    def _warn_signed_out(self, run_id: str, answer: dict | None, status: Any) -> None:
        """Once per run of 401s: a login on this machine helps, an env credential does not; a renewal's token lives on
        to its expiry."""
        self.env_credential = env = _get_env_credential(self.settings)
        expires_at = (answer or {}).get("expires_at") or "its expiry"
        if answer is not None and env:
            logger.warning(RENEW_ENV_REFUSED, env, status, run_id, expires_at)
        elif answer is not None:
            logger.warning(RENEW_SIGNED_OUT, status, run_id, expires_at)
        elif env:
            logger.warning(MINT_ENV_REFUSED, env, status, env)
        else:
            logger.warning(MINT_SIGNED_OUT, status)

    def _refuse(self, run_id: str, answer: dict | None, kind: str, why: str) -> tuple[None, float]:
        self.refusal = f"{kind}: {why}"
        if answer is None:
            logger.warning(MINT_REFUSED, kind, why, self.worker_token_env)
        else:
            logger.warning(RENEW_REFUSED, run_id, kind, why, answer.get("expires_at") or "its expiry")
        return None, 0.0


def _get_env_credential(settings: Any) -> str | None:
    """The env variable ``settings``' credential came from (PROBE_TOKEN, PROBE_RUN_TOKEN, PROBE_SERVICE_TOKEN), else
    None (the login file's, or one handed in)."""
    from ...settings.settings import RUN_TOKEN_ENV, SERVICE_TOKEN_ENV, TOKEN_ENV, read_env_token

    bearer_of = getattr(settings, "get_api_bearer", None)
    bearer = bearer_of() if callable(bearer_of) else getattr(settings, "token", None)
    if not bearer:
        return None
    env = os.environ
    if bearer == read_env_token(env):
        return TOKEN_ENV if TOKEN_ENV in env else RUN_TOKEN_ENV
    return SERVICE_TOKEN_ENV if bearer == (env.get(SERVICE_TOKEN_ENV) or "").strip() else None


def _read_login(settings: Any) -> Any:
    """After a 401: this machine's credential now (a `probe login` since), for the same server. A credential from
    this process's env outranks the file and never changes in a running job (`MINT_ENV_REFUSED` says so). Another
    account's login on this Unix user is taken too: the config file does not name its user, and Probe was down when
    the launch began, so who minted first is not known here (a gap: DESIGN.md E9)."""
    from ...settings.settings import resolve

    try:
        return resolve(base_url=getattr(settings, "base_url", None))
    except Exception:  # noqa: BLE001 -- an unreadable config: the old one, refused again, waits again
        return settings


def _mint(run_id: str, settings: Any) -> dict:
    transport = make_transport(settings)
    try:
        minted = transport.post(RUN_TOKENS.format(run_ref=run_id), json_body={"ttl_seconds": WORKER_TOKEN_TTL_SECONDS},
                                idempotent=True)
    finally:
        transport.close()
    return minted if isinstance(minted, dict) else {}


def _forget_at_sigterm(launch_id: str) -> Any:
    """Delete the token at a SIGTERM close too, which skips atexit (preempt's `_die`; #6859 R1-M5). Returns the call
    that takes it back (the launch's release)."""
    from ...run.launch import preempt

    return preempt.add_closing_step(lambda: _forget_token(launch_id))


def _forget_token(launch_id: str) -> None:
    """Delete ``launch_id``'s token from the KV, within what is left of its release's time when it was released."""
    ends_at = _RELEASE_ENDS_AT.get(launch_id)
    seconds = RELEASE_KV_SECONDS if ends_at is None else ends_at - time.monotonic()
    if seconds <= 0:
        return  # the release spent it on a KV that did not answer
    try:
        ray_kv.call_within(seconds, lambda: ray_kv.STORE.delete(get_token_key(launch_id)))
    except Exception:  # noqa: BLE001 -- best effort at exit
        pass


def end_token_publish(run: Any, launch_id: str | None) -> None:
    """``launch_id`` ended (its workers are released, or its run closes): stop publishing, delete its token from
    Ray's KV, and put each worker note still there on ``run``'s losses, one line per worker, with its machine, folder
    and count: a worker whose writes did not all move to the run's token (Ray stopped it first, the token came too
    late, or its move gave up). Ray shut down already, or its KV did not answer within `RELEASE_KV_SECONDS`: the
    notes as the publisher last read them, and one line for workers that started after that read when the token was
    not in the KV yet then. Never read: one line, its count unknown. Never raises; it and the exit hook's delete of
    the token wait on Ray's KV `RELEASE_KV_SECONDS` at most in all."""
    from ...run.losses import LossKind, find_run_losses

    if not launch_id:
        return
    with _PUBLISHING_LOCK:
        publication = _PUBLISHING.pop(launch_id, None)
    if publication is None:
        return  # this process published nothing for it: not a deferred launch
    publication.stop.set()
    if publication.unforget is not None:
        publication.unforget()  # this release deletes the token itself
    losses = find_run_losses(run)
    age: int | None = None  # how old the notes named are: None when read now
    ends_at = _RELEASE_ENDS_AT[launch_id] = time.monotonic() + RELEASE_KV_SECONDS
    try:
        notes = ray_kv.call_within(RELEASE_KV_SECONDS, lambda: _read_notes(launch_id, publication))
    except Exception as exc:  # noqa: BLE001 -- the KV may be gone with the cluster, or hung
        if publication.notes is None:
            logger.warning("probe: run %s: Probe could not read its Ray workers' notes as the job ended (%s): a "
                           "worker machine without a Probe credential may still hold writes (sign in there, then "
                           "`probe outbox drain`)", getattr(run, "id", "?"), type(exc).__name__)
            if losses is not None:
                losses.add(LossKind.WRITES, 1, UNREAD_DETAIL)
            return
        notes, age = publication.notes, round(time.monotonic() - publication.notes_read_at)
    why = _get_left_why(publication)
    for _, note in notes:
        if losses is not None:
            losses.add(LossKind.WRITES, *_get_note_line(note, why, age))
    if notes:
        logger.warning("probe: run %s: %d Ray worker(s) ended with writes left on their machines, which have no Probe "
                       "credential (%s): the run's loss report names each; sign in there, then `probe outbox drain`",
                       getattr(run, "id", "?"), len(notes), why)
    if age is not None:
        if not publication.was_published_at_read:
            _add_later_line(losses, publication, age)
        return  # Ray is gone: nothing to delete
    try:
        ray_kv.call_within(max(ends_at - time.monotonic(), 0.0), lambda: _clear(launch_id, notes))
    except Exception as exc:  # noqa: BLE001 -- the KV may be gone with the cluster, or hung
        logger.debug("probe: the Ray workers' token entries were not cleared (%s)", type(exc).__name__)


def _clear(launch_id: str, notes: list[tuple[str, dict]]) -> None:
    for key, _ in notes:
        ray_kv.STORE.delete(key)
    ray_kv.STORE.delete(get_token_key(launch_id))


def _add_later_line(losses: Any, publication: _Publication, age: int) -> None:
    """Named from the notes as last read: one line more, count unknown, for a worker whose note went in after."""
    from ...run.losses import LossKind

    if losses is None:
        return
    on = publication.notes_read_on
    at = on.strftime("%Y-%m-%d %H:%M:%S UTC") if on is not None else f"{age} s before the job ended"
    losses.add(LossKind.WRITES, 1, LATER_DETAIL.format(at=at, age=age))


def _get_note_line(note: dict, why: str, age: int | None) -> tuple[int, str]:
    """A note's loss line: its count (a floor) and detail. A note no look counted yet says how many is unknown."""
    count, big = _read_count(note), _read_count(note, "unmovable")
    where = {"host": note.get("host") or "?", "outbox": note.get("outbox") or "?", "pid": note.get("pid") or "?",
             "why": why}
    if count < 1:
        detail = UNCOUNTED_DETAIL.format(**where)
    else:
        detail = LEFT_DETAIL.format(**where, big=BIG_DETAIL.format(n=big, days=_get_staged_days()) if big else "")
    return max(count, 1), detail + (SNAPSHOT_DETAIL.format(age=age) if age is not None else "")


def _read_notes(launch_id: str, publication: _Publication) -> list[tuple[str, dict]]:
    """The notes ``launch_id``'s workers left in the KV: none when this process was never on Ray (no workers). Raises
    when it was and the KV cannot be read now."""
    if not ray_kv.STORE.is_ready():
        if publication.has_ray:
            raise ConnectionError("this process is no longer connected to Ray")
        return []
    found = []
    for key in ray_kv.STORE.list_keys(get_left_prefix(launch_id)):
        raw = ray_kv.STORE.get(key)
        note = json.loads(raw) if raw else None
        if isinstance(note, dict):
            found.append((key, note))
    return found


def _read_count(note: dict, field: str = "queued") -> int:
    try:
        return int(note.get(field) or 0)
    except (TypeError, ValueError):
        return 0


def _get_left_why(publication: _Publication) -> str:
    """Why the launch's workers with a note did not send their writes, as the run's loss report says it."""
    if publication.refusal:
        return f"Probe refused the run's token: {publication.refusal}"
    if not publication.is_published and publication.is_signed_out:
        return f"Probe refused the launcher's {publication.env_credential or 'credential'} as it minted the run's token"
    if not publication.is_published:
        return "the run was not created on Probe before the Ray job ended, so its token never reached it"
    return "the run's token reached it too late, or its move to that token did not finish"


# -- a worker's half ---------------------------------------------------------------------------------------------------


class TokenWait:
    """A tokenless worker's look-out for its run's token: ``ref`` is the run's `local:<key>`, fixed for its life;
    ``note`` its note in the KV, and ``note.root`` the queue its writes wait in."""

    def __init__(self, client: Any, launch_id: str, ref: str, note: WorkerNote) -> None:
        self.client, self.launch_id, self.ref, self.note = client, launch_id, ref, note
        self.stop = threading.Event()
        #: One look at a time: the look-out's, or the close's last.
        self.lock = threading.Lock()
        #: Held over each move to the token's queue (disk work, bounded by `move_lane`'s own limits), never over a KV
        #: call: a close the look-out's look keeps waiting on Ray's KV waits on this alone, then counts (#6859 R5-M1).
        self.move_lock = threading.Lock()
        #: Set by the close once it counts what is left: no move starts after that count.
        self.is_closed = False
        self.has_token = False
        #: Whether each gone predecessor's note on this host was dealt with (`adopt_gone_notes`), once it has the token.
        self.has_adopted = False
        self.left_line: str | None = None

    def should_look(self) -> bool:
        return not self.note.is_settled or (self.has_token and not self.has_adopted)

    def is_moving(self) -> bool:
        """Whether a look may move something now: the look-out keeps its fast cadence. Only big-file uploads left:
        no move takes them (the token's drain sends them from root), so it looks on the slow cadence."""
        note = self.note
        return self.has_token and (not self.has_adopted or (not note.is_settled and note.queued > note.unmovable))


def start_token_wait(client: Any, handle: Any, launch_id: str) -> TokenWait:
    """A worker of ``launch_id`` joined the deferred run ``handle`` with no credential: its writes queue unstamped in
    the outbox root, each under its producer id, and the look-out puts its note in Ray's KV. Look in the KV until the
    driver's token is there, then take it and move its own writes (`take_run_token`). The handle keeps the look-out,
    so its close takes a last look and says what it leaves behind (`record_left_without_token`). No KV call here."""
    ref = str(handle.id)
    _register_own_producer(client)
    note = get_note(client.journal, launch_id, ref)
    wait = TokenWait(client, launch_id, ref, note)
    handle.__dict__["_token_wait"] = wait
    threading.Thread(target=_wait_for_token, args=(wait, weakref.ref(handle)),
                     name=f"probe-worker-token-{launch_id[:8]}", daemon=True).start()
    return wait


def _register_own_producer(client: Any) -> None:
    """A client with no credential writes synchronously and names no producer, so its queued writes say nothing of
    which worker queued them, and workers sharing this outbox could not tell theirs apart. Give it a producer line,
    as an async SDK client has (sealed at its close), so each op carries its `producer_id`: a new one per process, so
    a worker Ray restarts never takes its predecessor's writes while that one lives (`adopt_gone_notes`)."""
    journal = client.journal
    if getattr(journal, "_producer_id", None) is not None:
        return
    try:
        journal.register_producer(f"sdk:{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}", role="sdk")
        client._seal_producer_on_close = True
    except Exception as exc:  # noqa: BLE001 -- accounting never blocks writes: its moves then take unstamped ones
        logger.debug("probe: this worker's writes carry no producer id (%s)", type(exc).__name__)


def _wait_for_token(wait: TokenWait, handle_ref: weakref.ref) -> None:
    """Put the note, then look for the token every 5 s ± 50% (30 s after a minute, but 5 s while the note is not in
    the KV as it should be); once it is taken, move this worker's writes on each look until one move takes all of
    them with none queued meanwhile (a write that read the old queue just before the switch lands there after the
    first move), which deletes its note. Each look also brings the note up to date. A failure (a full disk, a KV
    error, root's lock kept by a drain) is retried on the next look while the worker lives: never the end of it."""
    started = time.monotonic()
    while not wait.stop.is_set():
        handle = handle_ref()
        if handle is None:
            return
        wait.note.refresh()  # at attach first: from here, never on the write path (#6859 R3-S1)
        try:
            with wait.lock:
                if not wait.stop.is_set() and wait.should_look():
                    _look(wait, handle)
        except Exception as exc:  # noqa: BLE001 -- the next look tries again
            logger.debug("probe: this worker could not move its writes to its run token yet (%s)",
                         type(exc).__name__)
        wait.note.refresh()
        del handle
        is_busy = wait.is_moving() or not wait.note.is_synced()
        slow = not is_busy and time.monotonic() - started > SLOW_AFTER_SECONDS
        wait.stop.wait(_get_pause(SLOW_POLL_SECONDS if slow else POLL_SECONDS))


def _look(wait: TokenWait, handle: Any) -> bool:
    """One look, under ``wait.lock``: take the token when the KV has it, adopt gone predecessors' writes, then move
    this worker's own. True once its note is settled (none of its writes left in root, none queued meanwhile); else
    the note's count is what is left there. Raises what the move or the KV raised."""
    from ..outbox.drain.adoption import move_lane

    note = wait.note
    if not wait.has_token:
        answer = _read_answer(wait.launch_id)
        with wait.move_lock:
            if wait.is_closed or take_run_token(wait.client, handle, answer, ref=wait.ref, root=note.root,
                                                producer_id=note.producer_id) is None:
                return False
            wait.has_token = True
    if not wait.has_adopted:
        try:
            wait.has_adopted = adopt_gone_notes(note, wait.client.journal,
                                                move=lambda producer_id: _move_unless_closed(wait, producer_id))
        except Exception as exc:  # noqa: BLE001 -- its own move goes on; the next look tries again
            logger.debug("probe: this worker could not take a stopped worker's writes yet (%s)", type(exc).__name__)
    mark = note.get_mark()
    with wait.move_lock:
        if wait.is_closed:
            return False
        move_lane(note.root, wait.ref, wait.client.journal, producer_id=note.producer_id)
    left, unmovable = count_left(note.root, note.ref, note.producer_id)
    since = note.landed  # after the count: a write landing between is left out, so the count stays a floor
    if left == 0:
        return note.settle(mark)
    note.set_count(left, unmovable, since=since)
    return False


def _move_unless_closed(wait: TokenWait, producer_id: str) -> int | None:
    """Move a gone predecessor's writes (``producer_id``) to the token's queue under ``wait.move_lock``, as every
    move is; None once the close counted (no move starts after, #6859 R6-M1): that note stays for the release."""
    from ..outbox.drain.adoption import move_lane

    with wait.move_lock:
        if wait.is_closed:
            return None
        return move_lane(wait.note.root, wait.ref, wait.client.journal, producer_id=producer_id)


#: Launches whose answer was of a newer shape: warned once each.
_WARNED_VERSIONS: set[str] = set()


def _read_answer(launch_id: str) -> dict | None:
    raw = ray_kv.STORE.get(get_token_key(launch_id))
    answer = json.loads(raw) if raw else None
    if not isinstance(answer, dict):
        return None
    if answer.get("v") != ANSWER_VERSION:
        if launch_id not in _WARNED_VERSIONS:
            _WARNED_VERSIONS.add(launch_id)
            logger.warning("probe: this Ray worker's Probe cannot read the run token its launcher handed over "
                           "(answer version %r, this one reads %d): upgrade probe on the workers", answer.get("v"),
                           ANSWER_VERSION)
        return None
    if _is_expired(answer.get("expires_at")):
        return None
    return answer if answer.get("token") and answer.get("run_id") else None


def _is_expired(expires_at: Any) -> bool:
    if not isinstance(expires_at, str) or not expires_at:
        return False
    try:
        when = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)) <= datetime.now(timezone.utc)


#: `take_run_token`'s ``producer_id`` when every writer's writes of the run move.
_EVERY_PRODUCER = object()


def take_run_token(client: Any, handle: Any, answer: dict | None, *, ref: str | None = None, root: Any = None,
                   producer_id: Any = _EVERY_PRODUCER) -> Any:
    """Take the driver's ``answer`` (`{creation_key, run_id, write_epoch, token}`) for ``handle``'s run ``ref`` (its
    `local:<key>`): write with its token from now on, record its run id beside the new queue (the drain binds
    `local:` writes there: a run token cannot look a creation key up), move what ``producer_id`` queued in ``root``
    (the outbox root) into that queue, ask for a drain, and point the handle at the run, last, so a failure half way
    is taken again from the start. None (nothing done) while there is no answer for this run; else ``root``."""
    ref = ref or str(handle.id)
    if not answer or not ref.startswith(LOCAL_PREFIX) or local_ref(str(answer.get("creation_key"))) != ref:
        return None
    from ...settings.settings import TOKEN_ENV
    from ..journal.journal import Journal
    from ..outbox.drain.adoption import move_lane
    from ...keep_secrets import copy_run_reason

    token, run_id = str(answer["token"]), str(answer["run_id"])
    if root is None:
        root = Journal(client.journal.outbox_root, context=None)  # where a client with no credential queued
    if client.settings.token != token:
        os.environ[TOKEN_ENV] = token  # what `build_worker_env` would have set, had the token existed then
        left = client.journal
        client.use_run_token(token)
        try:
            left.seal_producer()  # its tokenless line (`_register_own_producer`) ends with the swap, not as a crash
        except Exception as exc:  # noqa: BLE001 -- accounting only: it reads as a crashed writer
            logger.debug("probe: this worker's tokenless producer line was not sealed (%s)", type(exc).__name__)
    _write_mapping(Path(client.journal.dir), ref[len(LOCAL_PREFIX):], run_id, via="ray-kv")
    own = {} if producer_id is _EVERY_PRODUCER else {"producer_id": producer_id}
    moved = move_lane(root, ref, client.journal, **own)
    _start_drain(client)
    copy_run_reason(ref, run_id)
    handle._data = {**handle._data, "id": run_id, "write_epoch": int(answer.get("write_epoch") or 1)}
    logger.info("probe: run %s is %s; this worker sends its queued writes (%s moved now) with the run's token", ref,
                run_id, "some" if moved is None else moved)
    return root


def _start_drain(client: Any) -> None:
    """Ask for a drain of this outbox with the run's token: a process that outlives this worker sends what moved."""
    from ...settings.settings import TOKEN_ENV
    from ..outbox.drainer import Drainer

    try:
        Drainer(client.journal.outbox_root, can_fork=client._default_transport,
                credential_env={TOKEN_ENV: client.settings.token}).kick(force=True)
    except Exception as exc:  # noqa: BLE001 -- the client's own drainer sends them on its next pass
        logger.debug("probe: no drain was started for the moved writes (%s)", type(exc).__name__)


def record_left_without_token(handle: Any, deadline: float | None = None) -> str | None:
    """At a tokenless worker's close, after one last look (`_look_last`): unless all its writes moved to the run's
    token, its note stays in Ray's KV with their count, for the driver's release to name on the run
    (`end_token_publish`), and the truth is said once: where they are and how to send them. Not on its own losses:
    its close is queued behind them, so it lands only once they do. That line, else None (all moved, none left, or
    no such worker). Only the last look's waits on Ray (its KV, and a look-out's look holding `wait.lock`) are bound
    by the close's ``deadline`` (monotonic; `_get_last_look_seconds`); its moves run here to their end, within
    `move_lane`'s own limits, so the line says what is left once they did (#6859 R5-M1). Never raises."""
    wait = handle.__dict__.get("_token_wait")
    if not isinstance(wait, TokenWait):
        return None
    if wait.left_line is not None:
        return wait.left_line
    from ....foundation.safe_warn import safe_warn

    wait.stop.set()
    note = wait.note
    try:
        left = _look_last(wait, handle, _RayWaits(_get_last_look_seconds(deadline)))
    except Exception as exc:  # noqa: BLE001 -- what is left, counted here
        logger.debug("probe: this worker's last look for its run token did not finish (%s)", type(exc).__name__)
        left = _count_here(note)
    if left is None or left[0] == 0:
        return None
    wait.left_line = _get_left_line(wait, *left)
    safe_warn.warn(wait.left_line)
    return wait.left_line


def _get_left_line(wait: TokenWait, queued: int, unmovable: int) -> str:
    """The close's one line on what this worker leaves in root."""
    note, days = wait.note, _get_staged_days()
    where = f"its {queued} queued write(s) stay in {note.root.dir} on this machine ({note.host})"
    if wait.has_token and unmovable == queued:
        return (f"probe: run {wait.ref}: this Ray worker's {queued} big-file upload(s) are still in {note.root.dir} "
                f"on this machine ({note.host}): the drain it started with the run's token sends them while this "
                "machine runs. If that drain ends first, sign in on this machine (`probe login`, or set PROBE_TOKEN) "
                f"and run `probe outbox drain`: each upload has {days} days from its first send to finish, then it "
                "is dropped.")
    what = ("holds the run's token, but its move of them to it did not finish" if wait.has_token
            else "ends before Probe handed it the run's token")
    return (f"probe: run {wait.ref}: this Ray worker {what}, and this machine has no Probe credential, so {where} "
            "and nothing here sends them. To send them, sign in on this machine (`probe login`, or set "
            "PROBE_TOKEN), then run `probe outbox drain`"
            + (f": each of its {unmovable} big-file upload(s) has {days} days from its first send to finish, then "
               "it is dropped." if unmovable else "."))


def _get_staged_days() -> int:
    """How many days a queued big-file upload is kept (`STAGED_TTL_SECONDS`, counted from its first send, #33)."""
    from ...artifact.storage_handlers.multipart import STAGED_TTL_SECONDS

    return max(round(STAGED_TTL_SECONDS / SECONDS_PER_DAY), 1)


def _get_last_look_seconds(deadline: float | None) -> float:
    """How long a closing worker's last look may wait on Ray in all: what is left of the close's ``deadline``, kept
    between `LAST_LOOK_MIN_SECONDS` and `LAST_LOOK_MAX_SECONDS` (the latter alone with no deadline)."""
    if deadline is None:
        return LAST_LOOK_MAX_SECONDS
    return min(LAST_LOOK_MAX_SECONDS, max(deadline - time.monotonic(), LAST_LOOK_MIN_SECONDS))


class _RayWaits:
    """A closing worker's time for waits on Ray, spent across its last look's KV calls; disk work spends none."""

    def __init__(self, seconds: float) -> None:
        self.left = seconds

    def acquire(self, lock: threading.Lock) -> bool:
        started = time.monotonic()
        try:
            return lock.acquire(timeout=max(self.left, 0.0))
        finally:
            self.left -= time.monotonic() - started

    def call(self, call: Any) -> Any:
        """``call()`` through `ray_kv.call_within` with the time left: raises `KVTimeout` past it."""
        started = time.monotonic()
        try:
            return ray_kv.call_within(self.left, call)
        finally:
            self.left -= time.monotonic() - started


def _look_last(wait: TokenWait, handle: Any, waits: _RayWaits) -> tuple[int, int] | None:
    """The close's last look: take a late token and move this worker's writes on this thread, then count what is left
    in root and bring the note to that count, or settle it. What is left (count, big-file uploads), else None. A
    look-out's look still holding `wait.lock` past ``waits`` (stuck on Ray's KV) is waited on only for a move in
    progress; then this counts, and no move starts after."""
    from ..outbox.drain.adoption import MOVE_LOCK_WAIT_SECONDS, MOVE_PROMOTE_SECONDS

    if not waits.acquire(wait.lock):
        is_moved = wait.move_lock.acquire(timeout=MOVE_LOCK_WAIT_SECONDS + MOVE_PROMOTE_SECONDS)
        wait.is_closed = True
        if is_moved:
            wait.move_lock.release()
        return None if wait.note.is_settled else _count_here(wait.note)
    try:
        return _look_closing(wait, handle, waits)
    finally:
        wait.is_closed = True
        wait.lock.release()


def _look_closing(wait: TokenWait, handle: Any, waits: _RayWaits) -> tuple[int, int] | None:
    """`_look_last` under ``wait.lock``: the look-out is not looking, so no move runs but this one. It moves this
    worker's own writes alone: a stopped predecessor's stay in root, named by its note at the release, so the close
    never waits on them nor leaves them half moved (#6859 R6-M1)."""
    from ..outbox.drain.adoption import move_lane

    note = wait.note
    if note.is_settled:
        return None
    try:
        if not wait.has_token:
            answer = waits.call(lambda: _read_answer(wait.launch_id))
            if take_run_token(wait.client, handle, answer, ref=wait.ref, root=note.root,
                              producer_id=note.producer_id) is not None:
                wait.has_token = True
    except Exception as exc:  # noqa: BLE001 -- Ray's KV did not answer in time, or a move failed: counted below
        logger.debug("probe: this worker's last look did not take everything (%s)", type(exc).__name__)
    mark = note.get_mark()
    if wait.has_token:
        try:
            if move_lane(note.root, wait.ref, wait.client.journal, producer_id=note.producer_id):
                _start_drain(wait.client)  # what this move took: the drain take_run_token kicked may have ended
        except Exception as exc:  # noqa: BLE001 -- what is left is counted below
            logger.debug("probe: this worker's last move failed (%s)", type(exc).__name__)
    queued, unmovable = _count_here(note)
    since = note.landed
    with contextlib.suppress(Exception):  # Ray's KV did not answer in time: the KV keeps the note as last put
        if queued == 0:
            waits.call(lambda: note.settle(mark))
        else:
            waits.call(lambda: note.set_count(queued, unmovable, since=since))
    return (queued, unmovable) if queued else None


def _count_here(note: WorkerNote) -> tuple[int, int]:
    """This worker's writes left in root, read from its disk alone (no KV call)."""
    try:
        return count_left(note.root, note.ref, note.producer_id)
    except Exception:  # noqa: BLE001 -- an unreadable queue: the count of what this worker queued
        return note.queued, note.unmovable
