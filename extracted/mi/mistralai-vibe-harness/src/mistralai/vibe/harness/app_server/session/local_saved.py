"""Saved Sessions that a manager does not hold: find, read, list and check them for a reopen."""

import asyncio
import math
import stat
import threading
from collections import OrderedDict, deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from ...core import protocol as core_protocol
from ...runtime.agents.control_plane import (
    CHILD_SESSION_REQUIRES_PARENT,
    SESSION_CONFIG_MISMATCH,
    SESSION_UNREADABLE,
    SessionControlPlaneError,
)
from ...runtime.agents.models import FailedChild, IdleChild, ProvisioningChild, RunningChild
from ...runtime.hosts.local.journal import JsonFileSessionJournal
from ...runtime.logging import get_logger
from ...runtime.model import read_without_string_field, validate_saved_state
from ...runtime.session import runtime_state
from ...runtime.session.configuration import MOVE_WRITABLE_CONFIG_FIELDS, WRITABLE_CONFIG_FIELDS
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.journal import SessionJournal
from ...runtime.session.runtime_state import SavedByNewerBuildError
from ...runtime.session.state import RuntimeSessionState
from ...runtime.session.transaction import export_checkpoint_conversation
from .cold_history import ColdHistory
from .local_listing import (
    ListingContext,
    decode_listing_cursor,
    encode_listing_cursor,
    list_catalog,
)
from .local_record import LocalSessionProcedureError, LocalSessionRecord
from .local_store import (
    DEFAULT_FENCE_METADATA_BYTES,
    DEFAULT_MAX_SAVED_EVENTS_BYTES,
    LocalSessionLock,
    LocalSessionSnapshot,
    SavedSessionFence,
    SnapshotVersion,
    is_own_folder,
    load_fresh_summary,
    load_saved_resident_snapshot,
    load_saved_session,
    load_saved_snapshot,
    load_snapshot,
    read_delete_plan,
    read_saved_fence_with_stat,
    refuse_saved_by_newer_build,
    saved_by_newer_build,
    saved_snapshot_stat,
    snapshot_version_from_stat,
)
from .models.state import Session
from .procedures.session import CatalogListParams, CatalogListResponse

logger = get_logger(__name__)


DEFAULT_FENCE_CACHE_ENTRIES = 256
_DEFAULT_SAVED_EVENT_POLL_INTERVAL_SECONDS = 0.05
_DEFAULT_SAVED_EVENT_MAX_BATCH_SIZE = 1000
_DEFAULT_SAVED_WINDOW_RETRIES = 3


@dataclass(frozen=True, slots=True)
class SavedEventsReadPolicy:
    """Bounds and polling policy for lock-free reading and tailing of saved event files."""

    poll_interval_seconds: float = _DEFAULT_SAVED_EVENT_POLL_INTERVAL_SECONDS
    max_batch_size: int = _DEFAULT_SAVED_EVENT_MAX_BATCH_SIZE
    window_retries: int = _DEFAULT_SAVED_WINDOW_RETRIES
    max_event_file_bytes: int = DEFAULT_MAX_SAVED_EVENTS_BYTES

    def __post_init__(self) -> None:
        if (
            isinstance(self.poll_interval_seconds, bool)
            or not math.isfinite(self.poll_interval_seconds)
            or self.poll_interval_seconds <= 0
        ):
            raise ValueError("Saved events poll_interval_seconds must be finite and positive")
        for name, value in (
            ("max_batch_size", self.max_batch_size),
            ("window_retries", self.window_retries),
            ("max_event_file_bytes", self.max_event_file_bytes),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"Saved events {name} must be an integer of at least 1")


DEFAULT_SAVED_EVENTS_READ_POLICY = SavedEventsReadPolicy()


@dataclass(frozen=True, slots=True)
class SavedSessionsPolicy:
    """Serve the root Sessions saved under the manager's file journals, held or not.

    The manager then lists saved Sessions (``session_ids`` names them), reads them without
    their lock, reopens one on its first command or subscription, and lets an idle one that no
    client follows leave memory. ``lock_factory`` replaces the default ``FileSessionLock`` per
    Session. ``events_read_policy`` bounds lock-free reading and tailing of saved event files.
    """

    session_ids: Callable[[], Iterable[str]]
    lock_factory: Callable[[str], LocalSessionLock] | None = None
    events_read_policy: SavedEventsReadPolicy = DEFAULT_SAVED_EVENTS_READ_POLICY


class SessionStorage:
    """How a manager treats Sessions that earlier processes saved: by default, it does not.

    Only ``reopen`` brings a saved Session back, and the manager serves only the Sessions it
    holds. ``SavedSessions`` serves saved Sessions instead.
    """

    # When set, the manager also:
    # - reopens a saved Session it does not hold on a command or subscription, so an idle
    #   Session may leave memory;
    # - refuses an event cursor from before the events a reopen finds saved, as one older than
    #   the retained events, rather than read on from the first event it holds.
    serves_saved_sessions = False

    def lock(self, session_id: str) -> LocalSessionLock | None:
        """The application's lock for ``session_id``, or ``None`` for the default file lock."""
        return None

    async def snapshot(self, session_id: str) -> LocalSessionSnapshot | None:
        """The read model saved for a Session this manager does not hold, or ``None``."""
        return None

    async def read_fence(
        self, session_id: str, *, check_journal: bool = True
    ) -> SavedSessionFence | None:
        """Lightweight saved event-log fence metadata for a Session not held in memory."""
        return None

    async def read_saved(
        self, session_id: str, resident_history_bytes: int | None
    ) -> tuple[LocalSessionSnapshot | None, ColdHistory | None]:
        """``snapshot``, and the history entries it left in the file, if any."""
        return await self.snapshot(session_id), None

    async def list_roots(
        self, params: CatalogListParams, records: Mapping[str, LocalSessionRecord], owner: str
    ) -> CatalogListResponse:
        """Page root Sessions newest first."""
        return list_catalog(records, params, owner)

    async def saved_root(self, session_id: str) -> Session | None:
        """The catalog entry of a saved root that ``list_roots`` lists and this manager does not
        hold, or ``None``."""
        return None


class SavedSessions(SessionStorage):
    """The root Sessions saved under one journal directory, read from their files.

    Nothing here takes a Session's lock, so another process may hold a Session and change it
    meanwhile: a read shows its last save.
    """

    serves_saved_sessions = True

    def __init__(
        self, journal_factory: Callable[[str], SessionJournal], policy: SavedSessionsPolicy
    ) -> None:
        self._journal_factory = journal_factory
        self._policy = policy
        # Each listed catalog entry with the read model version it was read from, so a listing
        # parses only the read models saved since the last one.
        self._entries: dict[str, tuple[SnapshotVersion, Session]] = {}
        # Stat-cached lightweight fence metadata for concurrent lock-free event-log tails.
        self._fences_lock = threading.Lock()
        self._fences: OrderedDict[
            str,
            tuple[
                tuple[int, int, int, int, int] | None,
                tuple[int, int, int, int, int],
                SavedSessionFence,
            ],
        ] = OrderedDict()

    def lock(self, session_id: str) -> LocalSessionLock | None:
        factory = self._policy.lock_factory
        return factory(session_id) if factory is not None else None

    async def snapshot(self, session_id: str) -> LocalSessionSnapshot | None:
        """The read model saved for ``session_id``, or ``None`` when no Session is saved.

        Both the journal and the read model must exist, as ``reopen`` requires, so a read never
        serves a Session that a command could not reopen.
        """
        snapshot, _cold = await self.read_saved(session_id, None)
        return snapshot

    async def read_saved(
        self, session_id: str, resident_history_bytes: int | None
    ) -> tuple[LocalSessionSnapshot | None, ColdHistory | None]:
        """``snapshot`` with only the newest history entries within ``resident_history_bytes``
        (``None`` reads the whole history), and the older entries left in the file, read from the
        file this read took. The caller retires them when it is done with them.

        An older entry that cannot be decoded refuses the read, as the whole read does.
        """
        return await read_saved_files(self._journal_factory, session_id, resident_history_bytes)

    async def read_fence(
        self, session_id: str, *, check_journal: bool = True
    ) -> SavedSessionFence | None:
        """Read stat-cached lightweight fence metadata for ``session_id`` without locking."""
        return await asyncio.to_thread(
            self._read_fence_sync, session_id, check_journal=check_journal
        )

    def _read_fence_sync(
        self, session_id: str, *, check_journal: bool = True
    ) -> SavedSessionFence | None:
        journal = file_journal(self._journal_factory, session_id)
        if journal is None:
            return None
        try:
            journal_stat = journal.path.lstat()
        except FileNotFoundError:
            with self._fences_lock:
                self._fences.pop(session_id, None)
            return None
        except OSError as error:
            with self._fences_lock:
                self._fences.pop(session_id, None)
            raise SessionControlPlaneError(
                SESSION_UNREADABLE,
                f"The saved local Session {session_id!r} cannot be read",
            ) from error
        if not stat.S_ISREG(journal_stat.st_mode):
            with self._fences_lock:
                self._fences.pop(session_id, None)
            raise SessionControlPlaneError(
                SESSION_UNREADABLE,
                f"The saved local Session {session_id!r} cannot be read",
            )
        snapshot_stat = saved_snapshot_stat(journal.path)
        if snapshot_stat is None:
            with self._fences_lock:
                self._fences.pop(session_id, None)
            return None
        journal_key = (
            journal_stat.st_dev,
            journal_stat.st_ino,
            journal_stat.st_mtime_ns,
            journal_stat.st_ctime_ns,
            journal_stat.st_size,
        )
        snapshot_key = (
            snapshot_stat.st_dev,
            snapshot_stat.st_ino,
            snapshot_stat.st_mtime_ns,
            snapshot_stat.st_ctime_ns,
            snapshot_stat.st_size,
        )
        cached_journal_key: tuple[int, int, int, int, int] | None = None
        with self._fences_lock:
            cached = self._fences.get(session_id)
            if cached is not None:
                cached_journal_key, cached_snapshot_key, cached_fence = cached
                if cached_snapshot_key == snapshot_key and (
                    not check_journal or cached_journal_key == journal_key
                ):
                    self._fences.move_to_end(session_id)
                    return cached_fence
            need_journal_check = check_journal and cached_journal_key != journal_key
        loaded = read_saved_fence_with_stat(
            journal.path,
            session_id,
            check_journal=need_journal_check,
            max_metadata_bytes=DEFAULT_FENCE_METADATA_BYTES,
            journal_stat=journal_stat,
            snapshot_stat=snapshot_stat,
        )
        with self._fences_lock:
            if loaded is None:
                self._fences.pop(session_id, None)
                return None
            fence, read_stat = loaded
            read_snapshot_key = (
                read_stat.st_dev,
                read_stat.st_ino,
                read_stat.st_mtime_ns,
                read_stat.st_ctime_ns,
                read_stat.st_size,
            )
            verified_journal_key = journal_key if need_journal_check else cached_journal_key
            self._fences[session_id] = (verified_journal_key, read_snapshot_key, fence)
            self._fences.move_to_end(session_id)
            while len(self._fences) > DEFAULT_FENCE_CACHE_ENTRIES:
                self._fences.popitem(last=False)
        return fence

    async def list_roots(
        self, params: CatalogListParams, records: Mapping[str, LocalSessionRecord], owner: str
    ) -> CatalogListResponse:
        """Page root Sessions newest first: those a manager holds, then the saved others.

        A held Session wins over the saved entry of the same Session, which may be older.
        """
        context = ListingContext(
            owner=owner,
            procedure="app_server/catalog/list",
            scope=f"saved:{params.include_archived}",
            order="created_descending",
        )
        cursor = decode_listing_cursor(params.page.cursor, context)
        after = _decode_cursor_key(cursor) if cursor is not None else None
        sessions = {
            record.session_id: record.state.session
            for record in records.values()
            if record.state is not None and record.parent_session_id is None
        }
        sessions.update(await asyncio.to_thread(self._read_entries, set(sessions)))
        listed = sorted(
            (
                session
                for session in sessions.values()
                if (params.include_archived or session.archived_at is None)
                and (after is None or _catalog_key(session) < after)
            ),
            key=_catalog_key,
            reverse=True,
        )
        selected = listed[: params.page.limit]
        return CatalogListResponse(
            items=[session.model_copy(deep=True) for session in selected],
            next_cursor=encode_listing_cursor(
                context, f"{selected[-1].created_at}:{selected[-1].id}"
            )
            if len(listed) > params.page.limit
            else None,
        )

    async def saved_root(self, session_id: str) -> Session | None:
        """The catalog entry of ``session_id`` when ``list_roots`` would list it from its saved
        files: a root that ``session_ids`` names and whose entry can be read. Unreadable files
        give ``None``, as the listing leaves them out."""
        return await asyncio.to_thread(self._read_root_entry, session_id)

    def _read_root_entry(self, session_id: str) -> Session | None:
        try:
            if session_id not in set(self._policy.session_ids()):
                return None
        except OSError as error:
            logger.warning("local_saved_sessions_unlistable", error=str(error))
            return None
        journal = saved_journal(self._journal_factory, session_id)
        if journal is None:
            return None
        try:
            entry, _cached = read_session_summary(journal.path, session_id)
        except (OSError, SessionControlPlaneError):
            return None
        if entry is None or entry.parent_session_id is not None:
            return None
        return entry

    def _read_entries(self, held: set[str]) -> dict[str, Session]:
        """The catalog entries of the saved Sessions not in ``held``, read in one worker thread."""
        try:
            session_ids = list(self._policy.session_ids())
        except OSError as error:
            # The held Sessions are still listed.
            logger.warning("local_saved_sessions_unlistable", error=str(error))
            return {}
        entries: dict[str, Session] = {}
        cache: dict[str, tuple[SnapshotVersion, Session]] = {}
        for session_id in session_ids:
            if session_id in held:
                continue
            journal = saved_journal(self._journal_factory, session_id)
            if journal is None:
                continue
            try:
                entry = self._read_entry(journal.path, session_id, cache)
            except (OSError, SessionControlPlaneError) as error:
                # One unreadable Session must not hide the others.
                logger.warning(
                    "local_session_entry_unreadable", session_id=session_id, error=str(error)
                )
                continue
            # A child is listed with its root, not as a root.
            if entry is not None and entry.parent_session_id is None:
                entries[session_id] = entry
        # Sessions no longer saved, or now held, leave the cache.
        self._entries = cache
        return entries

    def _read_entry(
        self, journal_path: Path, session_id: str, cache: dict[str, tuple[SnapshotVersion, Session]]
    ) -> Session | None:
        """The catalog entry of one saved Session, parsed again only when its read model changed."""
        entry, next_cached = read_session_summary(
            journal_path, session_id, self._entries.get(session_id)
        )
        if next_cached is not None:
            cache[session_id] = next_cached
        return entry


def read_session_summary(
    journal_path: Path,
    session_id: str,
    cached: tuple[SnapshotVersion, Session] | None = None,
) -> tuple[Session | None, tuple[SnapshotVersion, Session] | None]:
    """Read one saved Session's catalog entry from its summary sidecar or snapshot fallback.

    Reuses ``cached`` when the read model's stat version matches. The fallback reads the entry
    from the head of the read model (see ``load_saved_session``). Blocking.
    """
    snapshot_stat = saved_snapshot_stat(journal_path)
    if snapshot_stat is None:
        return None, None
    version = snapshot_version_from_stat(snapshot_stat)
    if version is not None and cached is not None and cached[0] == version:
        return cached[1], cached
    summary = load_fresh_summary(journal_path, session_id, snapshot_stat)
    entry = summary.session if summary is not None else load_saved_session(journal_path, session_id)
    next_cached = (version, entry) if version is not None and entry is not None else None
    return entry, next_cached


@dataclass(frozen=True, slots=True)
class InspectedUnloadedChild:
    """Summary and descendant structure of one idle or failed child read without locking.

    ``subtree_running`` is true when the child or one of its descendants runs a Turn, so the
    subtree must reopen eagerly.
    """

    child: IdleChild | FailedChild
    session: Session | None
    subtree_running: bool
    descendants: tuple["InspectedUnloadedChild", ...] = ()


def inspect_unloaded_children(
    journal_factory: Callable[[str], SessionJournal],
    children: Sequence[IdleChild | FailedChild],
) -> dict[str, InspectedUnloadedChild]:
    """Read lightweight summaries for deferred children and detect the subtrees that run a Turn.

    A deferred child runs a Turn when its own summary says so, even though its parent holds it
    as idle or failed (its own subagent's result woke it), or when one of its descendants does.

    Reads ``<stem>.summary.json`` (falling back to ``<stem>.record.json``) without acquiring
    locks or restoring Core. Reads ``session.json`` only when ``has_children`` is not ``False``.
    Blocking: call from a worker thread.
    """
    seen: set[str] = set()
    return {
        str(child.session_id): _inspect_unloaded_child(journal_factory, child, seen)
        for child in children
    }


def _inspect_unloaded_child(
    journal_factory: Callable[[str], SessionJournal],
    child: IdleChild | FailedChild,
    seen: set[str],
) -> InspectedUnloadedChild:
    child_id = str(child.session_id)
    if child_id in seen:
        return InspectedUnloadedChild(child=child, session=None, subtree_running=False)
    seen.add(child_id)
    session, _, has_children = _read_saved_status(journal_factory, child_id)
    # A child can run a Turn while its parent still holds it as idle or failed: work it
    # started woke it (builtins.wake_idle_on_commands). A stale summary falls back to the
    # snapshot, so only a stop after the journal commit that starts the Turn and before the
    # snapshot is saved leaves the child unloaded.
    if session is not None and session.status == "running":
        return InspectedUnloadedChild(child=child, session=session, subtree_running=True)
    if has_children is False:
        return InspectedUnloadedChild(child=child, session=session, subtree_running=False)
    saved = read_saved_children(journal_factory, child_id)
    if any(isinstance(entry, RunningChild) for entry in saved):
        return InspectedUnloadedChild(child=child, session=session, subtree_running=True)
    descendants = tuple(
        _inspect_unloaded_child(journal_factory, entry, seen)
        for entry in saved
        if isinstance(entry, IdleChild | FailedChild)
    )
    return InspectedUnloadedChild(
        child=child,
        session=session,
        subtree_running=any(d.subtree_running for d in descendants),
        descendants=descendants,
    )


def saved_running_turn_id(
    journal_factory: Callable[[str], SessionJournal], session_id: str
) -> str | None:
    """Return the root or shallowest minimum running subagent Turn ID on disk, lock-free.

    Each Session's own saved end decides, not its root's: a root closed alone leaves its
    subagents running.
    """
    _, turn_id, has_children = _read_saved_status(journal_factory, session_id, need_turn_id=True)
    if turn_id is not None or has_children is False:
        return turn_id
    seen = {session_id}
    children = read_saved_children(journal_factory, session_id)
    level: list[Sequence[RunningChild | IdleChild | FailedChild]] = [children] if children else []
    while level:
        running_turns: list[str] = []
        next_parents: list[str] = []
        for child in (c for batch in level for c in batch):
            if (cid := str(child.session_id)) in seen:
                continue
            seen.add(cid)
            if isinstance(child, RunningChild):
                session, _, _ = _read_saved_status(journal_factory, cid)
                if session is None or session.status != "terminated":
                    running_turns.append(str(child.turn_id))
                continue
            session, turn_id, has_children = _read_saved_status(
                journal_factory, cid, need_turn_id=True
            )
            if session is not None and session.status == "terminated":
                continue
            if turn_id is not None:
                running_turns.append(turn_id)
            elif has_children is not False:
                next_parents.append(cid)
        if running_turns:
            return min(running_turns)
        level = [
            batch for pid in next_parents if (batch := read_saved_children(journal_factory, pid))
        ]
    return None


def _read_saved_status(
    journal_factory: Callable[[str], SessionJournal],
    session_id: str,
    *,
    need_turn_id: bool = False,
) -> tuple[Session | None, str | None, bool | None]:
    """The Session entry, the ID of its running Turn and whether it has children, lock-free.

    The Turn ID is only filled when ``need_turn_id``, which reads the whole record when the summary
    cannot serve it.
    """
    journal = saved_journal(journal_factory, session_id)
    if journal is None:
        return None, None, False
    if (snapshot_stat := saved_snapshot_stat(journal.path)) is None:
        return None, None, None
    summary = load_fresh_summary(journal.path, session_id, snapshot_stat)
    if summary is not None and (not need_turn_id or summary.session.status != "running"):
        return summary.session, None, summary.has_children
    try:
        if not need_turn_id:
            # Only the catalog entry is wanted, not the active Turn's ID.
            return load_saved_session(journal.path, session_id), None, None
        snapshot = load_snapshot(journal.path, session_id)
    except (OSError, SessionControlPlaneError) as error:
        logger.warning("local_session_entry_unreadable", session_id=session_id, error=str(error))
        return None, None, None
    if snapshot is None:
        return None, None, None
    return (
        snapshot.state.session,
        snapshot.state.active_turn_id,
        summary.has_children if summary else None,
    )


class _SavedChildren(BaseModel):
    """The two fields of a saved Runtime state the children read needs: validating the journal
    against it builds no Python object for the others."""

    model_config = ConfigDict(extra="ignore")

    session_id: str | None = None
    children: dict[str, object] | None = None


_SAVED_CHILD_MODELS: dict[str, type[RunningChild | IdleChild | FailedChild]] = {
    "running": RunningChild,
    "idle": IdleChild,
    "turn_failed": FailedChild,
}


def read_saved_children(
    journal_factory: Callable[[str], SessionJournal], session_id: str
) -> list[RunningChild | IdleChild | FailedChild]:
    """Read a saved Session's admitted child records from its journal without restoring Core.

    Returns an empty list when the journal is missing or unreadable. Blocking.
    """
    journal = saved_journal(journal_factory, session_id)
    if journal is None:
        return []
    try:
        saved = _SavedChildren.model_validate_json(journal.path.read_bytes())
    except (OSError, ValueError):
        return []
    if saved.session_id != session_id:
        return []
    children: list[RunningChild | IdleChild | FailedChild] = []
    for entry in (saved.children or {}).values():
        if not isinstance(entry, dict):
            continue
        child_type = entry.get("type")
        if not isinstance(child_type, str):
            continue
        model = _SAVED_CHILD_MODELS.get(child_type)
        if model is None:
            continue
        try:
            children.append(validate_saved_state(model, entry))
        except ValueError:
            continue
    return children


async def read_saved_files(
    journal_factory: Callable[[str], SessionJournal],
    session_id: str,
    resident_history_bytes: int | None,
) -> tuple[LocalSessionSnapshot | None, ColdHistory | None]:
    """The read model saved for ``session_id``, read without its lock, or ``None`` when no
    Session is saved under ``journal_factory``.

    With ``resident_history_bytes``, it holds only the newest history entries within that
    budget, and the older entries stay in the file, read from the file this read took: the
    caller retires them when it is done. ``None`` reads the whole history. A Session that a newer
    build saved is refused with ``STORE_REQUIRES_NEWER_READER``; damaged files with
    ``SESSION_UNREADABLE``.
    """
    journal = await asyncio.to_thread(saved_journal, journal_factory, session_id)
    if journal is None:
        return None, None
    await asyncio.to_thread(refuse_saved_by_newer_build, journal.path, session_id)
    if resident_history_bytes is None:
        return await load_saved_snapshot(journal.path, session_id), None
    return await load_saved_resident_snapshot(
        journal.path, session_id, resident_history_bytes, check_cold=True, pin=True
    )


def saved_journal(
    journal_factory: Callable[[str], SessionJournal], session_id: str
) -> JsonFileSessionJournal | None:
    """The journal of ``session_id`` when a Session is saved under it, else ``None``.

    A Session is saved once its journal file exists; reads, listings and reopens all start
    here. Blocking: call it from a worker thread.
    """
    journal = file_journal(journal_factory, session_id)
    if journal is None or not journal.path.exists():
        return None
    return journal


def journal_behind_broken_link(
    journal_factory: Callable[[str], SessionJournal], session_id: str
) -> bool:
    """Whether the journal of ``session_id``, which ``saved_journal`` does not find, may be
    missing only through a link, so its files are not known to be gone: the journal file is a
    link that leads to no file, or the Session's own folder (``is_own_folder``: named after the
    Session) is a link, which may lead to no folder, or to an empty one, as a storage that is
    not mounted leaves it. A folder that Sessions share is not one Session's: its other
    Sessions show whether it is there; nor is a folder named otherwise, whose missing journal
    counts as gone. Any other error reading the entry is not an answer either. Blocking: call
    it from a worker thread.
    """
    journal = file_journal(journal_factory, session_id)
    if journal is None:
        return False
    try:
        journal.path.lstat()
    except FileNotFoundError:
        folder = journal.path.parent
        return is_own_folder(folder, session_id) and folder.is_symlink()
    except OSError:
        return True
    return True


def file_journal(
    journal_factory: Callable[[str], SessionJournal], session_id: str
) -> JsonFileSessionJournal | None:
    """The file journal of ``session_id``, saved or not; ``None`` when it has none.

    Only a file journal can hold a Session from an earlier process.
    """
    try:
        journal = journal_factory(session_id)
    except ValueError:
        # The ID cannot name a journal, so no Session is saved under it.
        return None
    return journal if isinstance(journal, JsonFileSessionJournal) else None


async def saved_tree(
    journal_factory: Callable[[str], SessionJournal],
    root_session_id: str,
    held_children: Mapping[str, Iterable[str]],
) -> list[str]:
    """The Sessions of the tree under ``root_session_id``, each before its parent: the root last.

    A Session's children are those its saved journal names, ended ones included, and those
    ``held_children`` gives by parent, with the Sessions the plan of a delete of the root cut off
    partway names. A saved child that names another parent is refused with
    ``session_unreadable``: the tree is inconsistent, and deleting it could remove another one.
    """
    found: dict[str, None] = {}
    pending: deque[tuple[str, str | None]] = deque([(root_session_id, None)])
    while pending:
        session_id, parent_session_id = pending.popleft()
        if session_id in found:
            continue
        found[session_id] = None
        pending.extend((child_id, session_id) for child_id in held_children.get(session_id, ()))
        journal = await asyncio.to_thread(saved_journal, journal_factory, session_id)
        state = await load_saved_journal(journal, session_id) if journal is not None else None
        if state is None:
            continue
        if parent_session_id is not None and state.parent_session_id != parent_session_id:
            raise SessionControlPlaneError(
                SESSION_UNREADABLE,
                f"The saved local Session {session_id!r} does not belong to {parent_session_id!r}",
            )
        pending.extend(
            (
                str(
                    child.request.session_id
                    if isinstance(child, ProvisioningChild)
                    else child.session_id
                ),
                session_id,
            )
            for child in state.children.values()
        )
    # Found level by level, so each Session comes after all of its descendants once reversed.
    discovered = list(reversed(found))
    journal = file_journal(journal_factory, root_session_id)
    plan = await asyncio.to_thread(read_delete_plan, journal.path) if journal is not None else None
    if not plan:
        return discovered
    # An earlier delete cut off partway: its plan still names the subagents whose journals,
    # and so whose own subagents, are already gone.
    planned = [session_id for session_id in plan if session_id != root_session_id]
    known = set(planned)
    tree = {*found, *known}
    # Those found above were checked against the parent that named them.
    for session_id in known - found.keys():
        # A planned Session still saved must belong to this tree, as a named child must.
        journal = await asyncio.to_thread(saved_journal, journal_factory, session_id)
        state = await load_saved_journal(journal, session_id) if journal is not None else None
        if state is not None and state.parent_session_id not in tree:
            raise SessionControlPlaneError(
                SESSION_UNREADABLE,
                f"The saved local Session {session_id!r} does not belong to "
                f"{root_session_id!r}'s tree",
            )
    new = [session_id for session_id in discovered[:-1] if session_id not in known]
    return [*new, *planned, root_session_id]


async def load_saved_journal(
    journal: JsonFileSessionJournal, session_id: str, *, without_checkpoint: bool = False
) -> RuntimeSessionState | None:
    """Load the journal saved for ``session_id``; ``None`` when none is, or it is another's.

    ``without_checkpoint`` leaves out the Core checkpoint, the largest part of the journal, for a
    reader that does not restore Core: its ``core_checkpoint`` is empty, so a newer build's
    checkpoint version is not checked: the caller holds the writer lock, whose whole-journal read
    refused it already. A damaged journal is refused as unreadable, not as a Runtime error.
    """
    try:
        if without_checkpoint:
            state = await asyncio.to_thread(_load_without_checkpoint, journal.path)
        else:
            state = await journal.load()
    except SavedByNewerBuildError as error:
        raise saved_by_newer_build(session_id) from error
    except ValueError as error:
        raise SessionControlPlaneError(
            SESSION_UNREADABLE, f"The saved local Session {session_id!r} cannot be read"
        ) from error
    # A copied Session folder holds its source's journal, which is not this Session.
    return state if state is not None and state.session_id == session_id else None


def _load_without_checkpoint(path: Path) -> RuntimeSessionState | None:
    if not path.exists():
        return None
    # The checkpoint's own version is checked by the writer lock's whole-journal read, which
    # every reopen takes first.
    return runtime_state.load(read_without_string_field(path, "core_checkpoint"))


async def export_saved_conversation(
    journal_path: Path, session_id: str
) -> core_protocol.ConversationSeed | None:
    """Export a saved Session's ``ConversationSeed`` read-only, or ``None`` if absent."""
    state = await load_saved_journal(JsonFileSessionJournal(journal_path), session_id)
    if state is None:
        return None
    return await asyncio.to_thread(
        export_checkpoint_conversation, state.config, state.core_checkpoint
    )


def check_reopen(
    snapshot: LocalSessionSnapshot,
    definition: SessionDefinition | None,
    *,
    parent_session_id: str | None,
) -> None:
    """Refuse a reopen outside the Session's place in its tree, or with other resources.

    A child reopens only under its saved parent. ``definition``, when given, must declare the
    saved resources; its Agent configuration may differ.
    """
    session_id = snapshot.session_id
    lineage = snapshot.lineage
    if parent_session_id is None and lineage is not None:
        raise child_reopen_refusal(session_id, lineage.root_session_id)
    if parent_session_id is not None and (
        lineage is None or lineage.parent_session_id != parent_session_id
    ):
        raise SessionControlPlaneError(
            SESSION_UNREADABLE,
            f"Local Session {session_id!r} is not saved as a child of {parent_session_id!r}",
        )
    if definition is not None and snapshot.definition.model_dump(
        exclude={"agent_config"}
    ) != definition.model_dump(exclude={"agent_config"}):
        raise SessionControlPlaneError(
            SESSION_CONFIG_MISMATCH,
            f"Local Session {session_id!r} was saved with other tools, hooks, MCP "
            "servers, connectors or sandbox; reopen it with the Agent that created it",
        )


def check_saved_root(journal_path: Path, session_id: str) -> None:
    """Refuse to reopen a saved subagent on its own, from its files read without its lock.

    Only the process holding its tree takes a subagent's lock, so another process's reopen of
    that tree's root never finds it held. Blocking.
    """
    # A newer build's read model may not parse here: refuse it before reading it, as the locked
    # read does.
    refuse_saved_by_newer_build(journal_path, session_id)
    session, _ = read_session_summary(journal_path, session_id)
    if session is not None and session.parent_session_id is not None:
        raise child_reopen_refusal(session_id, session.root_session_id)


def child_reopen_refusal(session_id: str, root_session_id: str) -> SessionControlPlaneError:
    """The refusal of a reopen of the saved child ``session_id`` without its root."""
    return SessionControlPlaneError(
        CHILD_SESSION_REQUIRES_PARENT,
        f"Local Session {session_id!r} is a subagent; reopen its root Session {root_session_id!r}",
    )


def with_committed_config(
    snapshot: LocalSessionSnapshot, state: RuntimeSessionState, *, binds_workdir: bool = False
) -> LocalSessionSnapshot:
    """``snapshot`` with the fields that the Runtime journal ``state`` committed for the last
    configuration write, or ``snapshot`` itself when it already names them.

    A configuration write commits its definition with its history in the journal, then saves
    the read model. When that save failed, or the process stopped in between, the read model
    still names the previous configuration. Only the fields a write changes come from the
    journal: the read model keeps those a binding sets in each process, such as the sandbox.
    A journal that holds no definition, such as one saved by an earlier release, leaves the
    read model's configuration. With ``binds_workdir``, the bindings keep the definition's
    workdir, so the fields a move commits with its ``relocation`` checkpoint, ``workdir`` and
    what the new folder brings, come from the journal too.
    """
    committed = state.agent_definitions.get(state.active_capability_revision)
    if committed is None:
        return snapshot
    saved = snapshot.agent_config
    differing = sorted(
        field
        for field in (
            _COMMITTED_CONFIG_FIELDS | MOVE_WRITABLE_CONFIG_FIELDS
            if binds_workdir
            else _COMMITTED_CONFIG_FIELDS
        )
        if getattr(committed.agent_config, field) != getattr(saved, field)
    )
    if not differing:
        return snapshot
    logger.warning(
        "local_session_reopened_with_committed_config",
        session_id=snapshot.session_id,
        capability_revision=state.active_capability_revision,
        fields=differing,
    )
    written = committed.agent_config.model_copy(deep=True)
    config = saved.model_copy(update={field: getattr(written, field) for field in differing})
    return snapshot.model_copy(update={"agent_config": config})


# What a configuration write changes, so what a reopen takes from the journal.
_COMMITTED_CONFIG_FIELDS = WRITABLE_CONFIG_FIELDS | {"completion", "compaction_completion"}


def _catalog_key(session: Session) -> tuple[int, str]:
    return (session.created_at, session.id)


def _decode_cursor_key(cursor: str) -> tuple[int, str]:
    created_at, _, session_id = cursor.partition(":")
    try:
        return (int(created_at), session_id)
    except ValueError as error:
        raise LocalSessionProcedureError("Invalid Session listing cursor") from error


__all__ = [
    "DEFAULT_SAVED_EVENTS_READ_POLICY",
    "InspectedUnloadedChild",
    "SavedEventsReadPolicy",
    "SavedSessions",
    "SavedSessionsPolicy",
    "SessionStorage",
    "check_reopen",
    "export_saved_conversation",
    "file_journal",
    "inspect_unloaded_children",
    "load_saved_journal",
    "read_saved_children",
    "read_saved_files",
    "read_session_summary",
    "saved_journal",
    "saved_running_turn_id",
    "saved_tree",
    "with_committed_config",
]
