"""KeptKey: the key a credential queue was written under, kept 0600 in its own folder until the queue is empty, so a
drainer no live process hands that key still sends the queue as its author (plan D6.2, Richard's T2 = C)."""

from __future__ import annotations

import contextlib
import json
import os
import stat
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import file_lock, write_text_atomic
from probe.foundation.tls.server_ca import CA_BUNDLE_ENV
from probe.generated.units import BYTES_PER_KIB
from probe.sdk.delivery.outbox.kept_key.watch_claims import WatchClaims
from probe.sdk.settings.ca_bundle import get_named_ca_env

#: In the credential queue's folder (`<outbox>/credential-v1/<fingerprint>/`), beside its `ops/`.
KEY_FILE = "kept-key.json"
#: The variables a kept key may hold: the one token the queue is named by (`PROBE_TOKEN`, or an ingest-only job's
#: `PROBE_INGEST_TOKEN`) and its server, never both tokens (`pick_own_variables`); with that server's own CA when the
#: job was given one in its environment.
KEY_VARIABLES = ("PROBE_TOKEN", "PROBE_INGEST_TOKEN", "PROBE_BASE_URL", CA_BUNDLE_ENV)
#: A kept key file is a few hundred bytes, a few KB with a CA; anything past this is not one.
_MAX_BYTES = 64 * BYTES_PER_KIB
#: How long `clear_if_empty` waits for the receipt namespace's append lock before it keeps the key for the next pass.
_RECEIPT_LOCK_WAIT_S = 1.0
#: At most this many queued writes are read to tell whether a refused key is dead (`_is_proven_dead`).
_DEAD_LOOK_LIMIT = 64


class KeptKey:
    """One credential queue's kept key. Never raises: a key that cannot be kept, read or removed leaves the queue's
    writes waiting for a process that holds the key, as before."""

    def __init__(self, folder: str | Path) -> None:
        self.folder = Path(folder)
        self.path = self.folder / KEY_FILE
        self.claims = WatchClaims(self.folder)

    @classmethod
    def find(cls, queue_dir: str | Path) -> "KeptKey | None":
        """The kept key of the credential queue ``queue_dir`` is, or holds as its receipt namespace; else None."""
        from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE

        path = Path(queue_dir)
        for folder in (path, path.parent):
            if folder.parent.name == CREDENTIAL_NAMESPACE:
                return cls(folder)
        return None

    def save(self, env: dict) -> bool:
        """Keep ``env``'s key when it is this queue's (`pick_own_variables`): written under a temp name created 0600 and
        renamed (`write_text_atomic`), so it is never readable by anyone else, not even for a moment; the folder
        made 0700. Whether it is kept."""
        kept = pick_own_variables(self.folder.name, env)
        if kept is None:
            return False
        try:
            self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.chmod(self.folder, 0o700)
            write_text_atomic(self.path, json.dumps({"fingerprint": self.folder.name, "env": kept}) + "\n", mode=0o600)
        except OSError:
            return False
        return True

    def save_if_missing(self, env: dict) -> None:
        """`save` unless a key is kept already: what a queued write calls, under the queue's append lock."""
        if not os.path.lexists(self.path):
            self.save(env)

    def keep_while_watched(self, env: dict, entry_path: Path) -> None:
        """Keep ``env``'s key from now until the watch entry at ``entry_path`` goes. No lock: the claim is on disk before
        the look for a key, and `clear_if_empty` looks for claims again after its delete."""
        if self.claims.save(entry_path):
            self.save_if_missing(env)

    def load(self) -> dict | None:
        """The kept variables, or None. Only a regular file (never a link) of this user's with no group or other
        bits, whose key is this queue's (`pick_own_variables`): any other file is never used."""
        try:
            descriptor = os.open(self.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        except OSError:
            return None
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or not _is_own(info):
                return None
            record = json.loads(os.read(descriptor, _MAX_BYTES).decode("utf-8"))
        except (OSError, ValueError):
            return None
        finally:
            os.close(descriptor)
        if not isinstance(record, dict) or record.get("fingerprint") != self.folder.name:
            return None
        env = record.get("env")
        return pick_own_variables(self.folder.name, env) if isinstance(env, dict) else None

    def load_usable(self) -> dict | None:
        """`load`'s variables when a drainer may still send with them, else None: never once the key's writes were
        adopted (they go with the login now, D6.1) or the key is proven dead (`_is_proven_dead`: the rescuer's,
        which adopts it for the same account)."""
        from probe.foundation.durable.home_look import HomeNotAnswering, use_bounded_home_reads
        from probe.sdk.delivery.outbox.drain.adoption import adopted_account

        env = self.load()
        if env is None:
            return None
        try:
            with use_bounded_home_reads():  # a home that cannot say whether it was adopted keeps the key back
                if adopted_account(self.folder.name) is not None:
                    return None
        except HomeNotAnswering:
            return None
        return None if _is_proven_dead(self.folder) else env

    def has_sendable_write(self, env: dict) -> bool:
        """Whether ``env`` (this queue's usable kept key, `load_usable`) sends one of its queued writes, its receipt
        namespace's included: a key holds one token, so a job with both keeps its personal one and its `/ingest`
        writes need the ingest token it never kept (`op_credential`). Reads up to the first write it sends, however
        many it cannot come first; the answer is kept until the queue changes (`_get_queue_marks`)."""
        from probe.sdk.delivery.outbox.drain.credentials import credential_fingerprint

        keys = {False: credential_fingerprint(env.get("PROBE_TOKEN"), None),
                True: credential_fingerprint(None, env.get("PROBE_INGEST_TOKEN"))}
        if self._has_sendable_row(keys):
            return True  # never remembered: rows come without a change in `ops/`
        marks = (_get_queue_marks(self.folder), tuple(sorted(keys.items())))
        known = _SENDABLE_LOOKS.get(str(self.folder))
        if known is not None and known[0] == marks:
            return known[1]
        answer = self._find_sendable_write(keys)
        if len(_SENDABLE_LOOKS) >= _SENDABLE_LOOKS_MAX:
            _SENDABLE_LOOKS.clear()
        _SENDABLE_LOOKS[str(self.folder)] = (marks, answer)
        return answer

    def _has_sendable_row(self, keys: dict) -> bool:
        """Whether a logged row not in line yet goes with one of ``keys``."""
        from probe.sdk.delivery.journal.row_log.row_log import read_unlanded_rows
        from probe.sdk.delivery.outbox.drain.credentials import op_credential

        for one in read_unlanded_rows(self.folder)[0]:
            fingerprint, is_ingest = op_credential(one.op)
            if fingerprint is None or fingerprint == keys[is_ingest]:
                return True
        return False

    def _find_sendable_write(self, keys: dict) -> bool:
        """`has_sendable_write`'s read of the queued writes, oldest first, up to the first ``keys`` send."""
        from probe.sdk.delivery.ops.ops import DELIVERY_NAMESPACE
        from probe.sdk.delivery.outbox.drain.credentials import op_credential

        for ops in (self.folder / "ops", self.folder / DELIVERY_NAMESPACE / "ops"):
            try:
                names = sorted(name for name in os.listdir(ops) if name.endswith(".json"))
            except OSError:
                continue
            for name in names:
                try:
                    fingerprint, is_ingest = op_credential(json.loads((ops / name).read_text()))
                except (OSError, ValueError):
                    continue
                if fingerprint is None or fingerprint == keys[is_ingest]:
                    return True
        return False

    def clear(self) -> bool:
        """Delete the kept key, and any temp copy a crash left mid-save, whatever the queue holds (an uninstall, an
        adoption). Whether none is left."""
        try:
            self.path.unlink(missing_ok=True)
            for leftover in self.folder.glob(f".{KEY_FILE}.*.tmp"):
                leftover.unlink(missing_ok=True)
            self.claims.clear()
        except OSError:
            return False
        return True

    def clear_if_empty(self, *, lock_timeout: float | None = None) -> bool:
        """Delete the kept key once nothing in its queue is left to send (`holds_nothing_unsent`: no write queued,
        failed, held, waiting, staged or spilled), its receipt namespace included (its delivered receipts are kept
        for good, so its existence says nothing). Under the queue's append lock and, when there is one, the receipt
        namespace's (every receipt write saves the key under it): a write queued meanwhile keeps the key or saves
        it again. Never while a run of it is watched (`WatchClaims`). One stat when none is kept. Whether one was deleted."""
        from probe.sdk.delivery.journal.paths import holds_nothing_unsent
        from probe.sdk.delivery.ops.ops import DELIVERY_NAMESPACE

        if not os.path.lexists(self.path) or self.claims.has_any():
            return False
        receipts = self.folder / DELIVERY_NAMESPACE
        try:
            with contextlib.ExitStack() as locks:
                locks.enter_context(file_lock(self.folder / ".append.lock", timeout=lock_timeout))
                has_receipts = receipts.is_dir()
                if has_receipts:
                    # A receipt write holds only this lock while it saves the key and queues its op.
                    locks.enter_context(file_lock(receipts / ".append.lock", timeout=_RECEIPT_LOCK_WAIT_S))
                if not holds_nothing_unsent(self.folder) or (has_receipts and not _holds_no_receipt_work(receipts)):
                    return False
                try:
                    text = self.path.read_bytes().decode("utf-8")
                except UnicodeDecodeError:  # damaged: no key to `load` either, so nothing worth putting back
                    text = None
                self.path.unlink(missing_ok=True)
                if (not has_receipts and receipts.exists()) or self.claims.has_any():
                    # Made since the look above, its lock not held: a receipt write there, or a run that registered, may
                    # have found the key still kept before this delete. Put back; the next pass decides again.
                    if text is not None:
                        write_text_atomic(self.path, text, mode=0o600)
                    return False
        except OSError:  # a busy lock (`AppendLockBusy`, a TimeoutError) or the disk: kept for the next pass
            return False
        return True


#: Queue folder -> (its marks and the key's fingerprints, whether that key sends a queued write): `has_sendable_write`'s
#: answers, so a queue of writes its key cannot send is read again only once it changed (the service looks each 60 s).
_SENDABLE_LOOKS: dict[str, tuple[tuple, bool]] = {}
#: Past this many folders the answers start over: a long-lived service sees many queues come and go.
_SENDABLE_LOOKS_MAX = 512


def _get_queue_marks(folder: Path) -> tuple:
    """What changes when a write is queued, sent or set aside in ``folder`` or its receipt namespace: each `.seq`
    and the `ops/` folder's change time. Read before the writes, so one queued meanwhile reads as a change."""
    from probe.sdk.delivery.ops.ops import DELIVERY_NAMESPACE

    marks = []
    for namespace in (folder, folder / DELIVERY_NAMESPACE):
        try:
            seq = (namespace / ".seq").read_text()
        except (OSError, UnicodeDecodeError):
            seq = None
        try:
            info = os.stat(namespace / "ops")
            ops = (info.st_mtime_ns, info.st_ctime_ns)
        except OSError:
            ops = None
        marks.append((seq, ops))
    return tuple(marks)


def pick_own_variables(fingerprint: str, env: dict) -> dict | None:
    """What a kept key of the queue ``fingerprint`` holds of ``env``: the one token the queue is named by
    (`PROBE_TOKEN`, else an ingest-only job's `PROBE_INGEST_TOKEN`) and `PROBE_BASE_URL`, never the other token (a
    `PROBE_TOKEN` job's settings carry the stored login's ingest token). None when neither token names the queue."""
    from probe.sdk.delivery.outbox.drain.credentials import credential_fingerprint

    def get_text(name: str) -> str | None:
        value = env.get(name)
        return value if isinstance(value, str) and value else None

    token, ingest, base_url = get_text("PROBE_TOKEN"), get_text("PROBE_INGEST_TOKEN"), get_text("PROBE_BASE_URL")
    if not fingerprint:
        return None
    if token and credential_fingerprint(token, None) == fingerprint:
        kept = {"PROBE_TOKEN": token}
    elif ingest and credential_fingerprint(None, ingest) == fingerprint:
        kept = {"PROBE_INGEST_TOKEN": ingest}
    else:
        return None
    if base_url:
        kept["PROBE_BASE_URL"] = base_url
        certificates = get_text(CA_BUNDLE_ENV)
        if certificates and len(certificates) <= _MAX_BYTES // 2:
            kept[CA_BUNDLE_ENV] = certificates
    return kept


def _holds_no_receipt_work(receipts: Path) -> bool:
    """Whether the receipt namespace ``receipts`` holds nothing unsent: no write queued (`holds_nothing_unsent`) and
    no intent a crashed append left for `recover_intents` to queue again."""
    from probe.sdk.delivery.journal.paths import holds_nothing_unsent

    if not holds_nothing_unsent(receipts):
        return False
    try:
        return not any(name.endswith(".json") for name in os.listdir(receipts / "intents"))
    except FileNotFoundError:
        return True


def _is_proven_dead(folder: Path) -> bool:
    """Whether the credential queue ``folder``'s key was refused itself (a 401, or a 403 saying it was revoked or
    expired: `op_shows_dead_credential`), as a pass recorded (`refused_fingerprints`) and a queued write of it shows,
    in the queue or its receipt namespace (a queue of receipts alone records its refusal there); or its run token
    ended (`run_token_ended` on a queued write). Reads at most `_DEAD_LOOK_LIMIT` writes per namespace."""
    from probe.sdk.delivery.ops.ops import DELIVERY_NAMESPACE

    return any(_has_dead_key(namespace) for namespace in (folder, folder / DELIVERY_NAMESPACE))


def _has_dead_key(namespace: Path) -> bool:
    """`_is_proven_dead` for one namespace of a credential queue: its status.json and its first queued writes. An ended
    run token never works again (Probe only moves a run's token generation forward), so a write marked with it needs
    no refusal on record: `probe outbox retry` cleared that, and this key would send the write straight back."""
    from probe.sdk.delivery.ops.ops import RUN_TOKEN_ENDED_KEY
    from probe.sdk.delivery.outbox.drain.adoption import op_shows_dead_credential

    was_refused = _was_refused(namespace)
    try:
        names = sorted(name for name in os.listdir(namespace / "ops") if name.endswith(".json"))
    except OSError:
        return False
    for name in names[:_DEAD_LOOK_LIMIT]:
        try:
            op = json.loads((namespace / "ops" / name).read_text())
        except (OSError, ValueError):
            continue
        if isinstance(op, dict) and (op.get(RUN_TOKEN_ENDED_KEY) or (was_refused and op_shows_dead_credential(op))):
            return True
    return False


def _was_refused(namespace: Path) -> bool:
    """Whether ``namespace``'s status.json records a refused credential."""
    from probe.sdk.delivery.status_fields import StatusField

    try:
        status = json.loads((namespace / "status.json").read_text())
    except (OSError, ValueError):
        return False
    return isinstance(status, dict) and bool(
        status.get(StatusField.REFUSED_FINGERPRINTS) or status.get(StatusField.AUTH_BLOCKED_SINCE))


def _get_stored_tokens(*, is_strict: bool = False) -> set | None:
    """Every token a login stored on this computer holds (each context's): a kept key never copies one, so none
    outlives its `probe logout`. None when the config cannot be read (``is_strict``: a corrupt one too, else empty)."""
    from probe.sdk.settings.settings import (
        CONTEXTS_KEY, INGEST_TOKEN_KEY, MCP_TOKEN_KEY, SERVICE_TOKEN_KEY, TOKEN_KEY, load_file,
    )

    try:
        contexts = load_file(strict=is_strict).get(CONTEXTS_KEY)
    except Exception:  # noqa: BLE001 -- an unreadable config: `keep_key_while_queued` keeps no key
        return None
    from probe.foundation.machine_slot import MACHINES_KEY

    keys = (TOKEN_KEY, INGEST_TOKEN_KEY, SERVICE_TOKEN_KEY, MCP_TOKEN_KEY, "companion_token")
    rows = [context for context in (contexts.values() if isinstance(contexts, dict) else []) if isinstance(context, dict)]
    # Each computer's slot on a shared home too (F1 D22): no kept key outlives that computer's `probe logout`.
    rows += [slot for context in rows if isinstance(context.get(MACHINES_KEY), dict)
             for slot in context[MACHINES_KEY].values() if isinstance(slot, dict)]
    return {row.get(key) for row in rows for key in keys if isinstance(row.get(key), str)}


def is_daemon_child() -> bool:
    """Whether this process is a command the Probe daemon runs (`PROBE_DAEMON_SESSION`, or settings read from the
    jail's stripped copy): its key is the daemon's companion key, never kept, and the daemon hands its queued writes
    over to its own queue (`probe_cli.handoff`)."""
    from probe.sdk.agent_session import DAEMON_SESSION_ENV
    from probe.sdk.settings.settings import CONFIG_COPY_PREFIX, config_path

    return bool(os.environ.get(DAEMON_SESSION_ENV)) or config_path().parent.name.startswith(CONFIG_COPY_PREFIX)


def _is_own(info: os.stat_result) -> bool:
    getuid = getattr(os, "getuid", None)
    return getuid is None or info.st_uid == getuid()


def find_key_to_keep(journal: Any, settings: Any) -> tuple[KeptKey, dict] | None:
    """``journal``'s kept key and the variables it may hold of ``settings``; None where none is kept: not a credential
    queue, another's token, one a stored login holds (`_get_stored_tokens`: the login sends its own token's writes, and
    its token leaves the disk with `probe logout`), or a daemon's command (`is_daemon_child`: its config copy holds no
    token to exclude, so the companion key would be kept)."""
    if is_daemon_child():
        return None
    kept = KeptKey.find(journal.dir)
    env = None if kept is None else pick_own_variables(kept.folder.name, {
        "PROBE_TOKEN": getattr(settings, "token", None),
        "PROBE_INGEST_TOKEN": getattr(settings, "ingest_token", None),
        "PROBE_BASE_URL": getattr(settings, "base_url", None),
        **get_named_ca_env(getattr(settings, "base_url", None)),
    })
    if env is None:
        return None
    stored = _get_stored_tokens()
    if stored is None or any(env.get(name) in stored for name in ("PROBE_TOKEN", "PROBE_INGEST_TOKEN")):
        return None
    return kept, env


def keep_key_while_queued(journal: Any, settings: Any) -> None:
    """Have every write ``journal`` (a credential queue) queues keep the key it is written under (``settings``'s),
    from inside the queue's append lock (`Journal.key_keeper`), so the key is on disk while any write waits. Which
    keys: `find_key_to_keep`."""
    found = find_key_to_keep(journal, settings)
    if found is not None:
        kept, env = found
        journal.key_keeper = lambda: kept.save_if_missing(env)


def _load_variables_to_use(journal: Any) -> dict | None:
    """The kept key of ``journal``'s credential queue when it is usable and this environment holds none of the queue's
    keys; else None."""
    from probe.sdk.delivery.outbox.drainers.detached import _env_fingerprints

    kept = KeptKey.find(journal.dir)
    return None if kept is None or kept.folder.name in _env_fingerprints() else kept.load_usable()


def get_kept_env(journal: Any) -> dict | None:
    """The environment a foreground drain of ``journal`` resolves its credentials from (`_settings_for_op`'s ``env``):
    this process's, the queue's kept key in place of every key variable. Never written into `os.environ`, which other
    threads read. None when `use_kept_key` would take nothing."""
    env = _load_variables_to_use(journal)
    if env is None:
        return None
    return {**{name: value for name, value in os.environ.items() if name not in KEY_VARIABLES}, **env}


@contextlib.contextmanager
def use_kept_key(journal: Any) -> Iterator[bool]:
    """Inside: a credential queue's drainer whose environment holds none of its keys has the kept one in its
    environment, so its writes go out with the key they were written under, by `_settings_for_op`'s fingerprint
    match as with any env key. Yields whether it took one; the environment is put back as it was after."""
    env = _load_variables_to_use(journal)
    before = {name: os.environ.get(name) for name in KEY_VARIABLES}
    try:
        if env is not None:
            _set_key_variables(env)
        yield env is not None
    finally:
        for name, value in before.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def replace_with_kept_key(journal: Any) -> bool:
    """Inside `use_kept_key`, after a pass that could send nothing: the kept key in place of this environment's, which
    holds none, or names another server than the writes'. False when there is none, or the pass went with it already."""
    kept = KeptKey.find(journal.dir)
    env = None if kept is None else kept.load_usable()
    if env is None or env == {name: os.environ[name] for name in KEY_VARIABLES if os.environ.get(name)}:
        return False
    _set_key_variables(env)
    return True


def _set_key_variables(env: dict) -> None:
    for name in KEY_VARIABLES:
        os.environ.pop(name, None)
    os.environ.update(env)


def has_possible_key(queue_dir: str | Path, op: dict) -> bool:
    """Whether a key saved on this machine may still send ``op``, queued in ``queue_dir``: its credential queue's kept
    one, usable or not, or any stored login's with its fingerprint. True when that cannot be told: a caller giving a
    write up needs a sure no."""
    from probe.foundation.durable.home_look import run_home_look
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE
    from probe.sdk.delivery.outbox.drain.credentials import credential_fingerprint, op_credential
    from probe.sdk.settings.settings import config_path

    wanted, _ = op_credential(op)
    if not wanted:
        return True
    own = KeptKey.find(queue_dir)
    root = Path(queue_dir) if own is None else own.folder.parent.parent
    for folder in {root / CREDENTIAL_NAMESPACE / wanted, *([] if own is None else [own.folder])}:
        try:
            os.lstat(folder / KEY_FILE)
        except FileNotFoundError:
            continue
        except OSError:
            pass
        return True
    # On the home's helper: a home that does not answer says nothing.
    tokens = run_home_look(lambda: _get_stored_tokens(is_strict=True), None, config_path().parent)
    return tokens is None or any(
        wanted in (credential_fingerprint(token, None), credential_fingerprint(None, token)) for token in tokens)


def is_own_key(root: str | Path, fingerprint: str) -> bool:
    """Whether the credential ``fingerprint`` is a job's own: its queue under the outbox ``root`` keeps the key, which is
    never a stored login's or the daemon's (`find_key_to_keep`). One stat."""
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE

    return os.path.lexists(Path(root) / CREDENTIAL_NAMESPACE / fingerprint / KEY_FILE)


def get_job_key_variables(root: str | Path, fingerprint: str, context: dict | None, *, is_ingest: bool) -> list[str]:
    """The variables that send a write of this ``context`` whose key ``fingerprint`` is a job's own; [] when a sign-in may.
    Besides a kept key (`is_own_key`) that is any ingest key a job had for itself: no sign-in or adoption ever sends an
    `/ingest` write."""
    from probe.sdk.delivery.outbox.drain.credentials import get_key_variables

    return get_key_variables(context, is_ingest=is_ingest) if is_ingest or is_own_key(root, fingerprint) else []


def find_refused_job_keys(root: str | Path, status: Mapping[str, Any]) -> dict[str, list[str]]:
    """Each refused key in the ``status`` of the outbox ``root`` -> the variables that send what it holds, [] for one a
    sign-in replaces: as the drain that met the refusal wrote them, else (an older release's) by the key kept for it."""
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE
    from probe.sdk.delivery.outbox.waiter.incomplete import get_recovery_server
    from probe.sdk.delivery.status_fields import StatusField
    from probe.sdk.settings.settings import BASE_URL_ENV, INGEST_TOKEN_ENV, TOKEN_ENV

    recorded = status.get(StatusField.REFUSED_KEY_VARIABLES) or {}
    found = {}
    for fingerprint in status.get(StatusField.REFUSED_FINGERPRINTS) or {}:
        if fingerprint in recorded:
            found[fingerprint] = recorded[fingerprint]
        else:
            env = KeptKey(Path(root) / CREDENTIAL_NAMESPACE / fingerprint).load() or {} if is_own_key(root, fingerprint) else None
            found[fingerprint] = [] if env is None else [INGEST_TOKEN_ENV if INGEST_TOKEN_ENV in env else TOKEN_ENV]
            if env and get_recovery_server(env.get(BASE_URL_ENV)):
                found[fingerprint].append(BASE_URL_ENV)
    return found


def is_sign_in_needed(root: str | Path, status: Mapping[str, Any]) -> bool:
    """Does a sign-in send what a refused credential of the outbox ``root`` holds, by its ``status``? No when each one
    refused is a job's own key (`find_refused_job_keys`), as on a machine that only ever had `PROBE_TOKEN`."""
    from probe.sdk.delivery.journal.status_file import auth_blocked_since

    return bool(auth_blocked_since(status, {key for key, variables in find_refused_job_keys(root, status).items() if not variables}))


def get_refused_key_variables(root: str | Path, status: Mapping[str, Any]) -> dict[str, list[str]]:
    """Each refused job key of the outbox ``root`` -> the variables that send what it holds (`find_refused_job_keys`), less
    those whose writes go out with the login by now."""
    from probe.sdk.delivery.outbox.drain.adoption import adopted_account

    return {key: variables for key, variables in find_refused_job_keys(root, status).items() if variables and adopted_account(key) is None}



def list_kept_key_queues(root: str | Path) -> list[Path]:
    """The credential queues under the outbox ``root`` holding a kept key file: one listing and a stat each."""
    from probe.sdk.delivery.journal.paths import credential_queue_dirs

    return [folder for folder in credential_queue_dirs(Path(root)) if os.path.lexists(folder / KEY_FILE)]


def list_unheld_kept_key_queues(root: str | Path) -> list[Path]:
    """The credential queues under the outbox ``root`` that keep a usable key (`KeptKey.load_usable`) this process's
    environment does not hold: no live process of their own is left to ask for their drains (D6.2, T9b). Not one that is
    empty and keeps its key for the watcher alone: there is nothing to drain."""
    from probe.sdk.delivery.journal.paths import holds_nothing_unsent
    from probe.sdk.delivery.outbox import env_fingerprints

    held = env_fingerprints()
    try:
        folders = list_kept_key_queues(root)
    except OSError:
        return []
    return [
        folder for folder in folders if folder.name not in held and KeptKey(folder).load_usable() is not None
        and not (WatchClaims(folder).has_any() and holds_nothing_unsent(folder))
    ]


def clear_kept_keys(roots: list) -> int:
    """Delete every kept key under the outbox ``roots`` (an uninstall: its accounts' keys go too). How many went."""
    cleared = 0
    for root in roots:
        try:
            for folder in list_kept_key_queues(root):
                cleared += KeptKey(folder).clear()
        except OSError:
            continue
    return cleared
