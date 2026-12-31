"""HomeCopy: a scheduler job's queue on this machine's own disk that cannot send is also kept in the home other machines
mount, for a Probe service there to send once the scheduler says the job ended (a job SIGKILLed during an outage,
F3b/F3c, audit 12-13). Details: DESIGN.md."""

from __future__ import annotations

import contextlib
import errno
import json
import os
import re
import secrets
import shutil
import socket
import stat as stat_module
import threading
import time
from pathlib import Path

from probe.foundation.compat.compat import StrEnum
from probe.generated.units import BYTES_PER_MIB, SECONDS_PER_MINUTE

#: The copies in the home's outbox root (`<home outbox>/copies/<name>/`): no `rank-` name, so no drain reads one.
COPIES_DIRNAME = "copies"
#: A taken copy's name in the home's outbox root: a `rank-` queue every drain finds (`Journal.discover`), then the
#: copy's own name and a token of the take (`rank-copy-<name>-<token>`). The copy's machine reads it as proof of the take.
TAKEN_PREFIX = "rank-copy-"
#: A copy being taken, or held after a take it undid could not put it back, in the copies' folder
#: (`.taking-<name>-<token>`): no drain reads it, and its machine finds it there.
TAKING_PREFIX = ".taking-"
#: At the copy's top: whose writes it holds (`owners`, `JobInstance` records), written before any write of a new
#: owner goes in, and how big it is. A copy is taken only once every owner's scheduler says it ended.
DESCRIPTOR_FILE = "copy.json"
#: In the queue folder (this machine's own disk): the copy's random name (`id`), its owners (`owners.json`) and every
#: write and staged file it was given (`copied`, one name a line, written before the file goes to the home). Never
#: read from the home: a frozen home holds nothing here (S6).
RECORD_DIRNAME = ".home-copy"
_ID_PATTERN = re.compile(r"[0-9a-f]{16}\Z")
#: Where a save writes each file before its rename (removed when a copy is taken).
TEMP_DIRNAME = ".tmp"
#: At a taken copy's top: every file the copy held when it was taken (`{"files": [<path below the copy>, ...]}`),
#: written by the taker in `.taking-`, where no save lands, before the rename that makes the copy a queue. What its
#: machine hands off (`read_taken_names`): never what is left in the copy, whose drain removes each write it sends
#: (review of round 5 fixes on #7300). It lives and goes with the taken queue, the proof
#: (`journal.paths._SPENT_QUEUE_ENTRIES`).
TAKEN_LIST_FILE = "taken.json"
#: How often the keeper saves: only changed files are written.
SAVE_EVERY_SECONDS = 30.0
#: One copy holds at most this much. NFS's free space never shows a user's quota (an HPC home nearly always has
#: one): a job array in a long outage is held to this per job, then by the full-home pause below.
MAX_COPY_BYTES = 64 * BYTES_PER_MIB
#: At most this share of the home's free space (its own bytes counted back in) goes to one copy.
_ROOM_SHARE = 4
#: After the home said it is full (ENOSPC, or the user's quota: EDQUOT), a copy writes no new files for this long; it
#: still removes sent ones.
_FULL_PAUSE_SECONDS = 600.0
#: Lists a copy's own files whatever their size.
_NO_CAP = 1 << 62
#: What a save that hit them takes as a full home: no room, or the user's quota.
_FULL_ERRNOS = frozenset({errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)})
#: Never copied: a live SQLite file read mid-write is torn, and only finished deliveries are in it (receipts).
_SKIPPED_NAMES = frozenset({"receipts-v1.sqlite3"})
#: A big file's upload: its op goes in, never its staged bytes (`_read_portable_upload`: the copy names the file's own
#: path and the sha256 logged, for the machine that takes it to check, `multipart.resume_from_source`).
_MULTIPART_FOLDER = "multipart"
#: The folders of a queue's big-file uploads that hold one still to send.
_MULTIPART_WORK = frozenset({"multipart/ops", "multipart/held"})
#: What an upload whose bytes were never staged needs: no copy holds it, so the op stays out of the copy.
_UNSTAGED = "\0unstaged"
#: A big file's upload op (`multipart.KIND`; not imported: the copy's module stays light).
_MULTIPART_KIND = "multipart_upload"
#: The folders that hold writes still to send: a queue with a file in one keeps its copy.
WORK_FOLDERS = frozenset({"ops", "held", "failed", "spill", "waiting", "intents"}) | _MULTIPART_WORK
#: A queued op's file name starts with its place in line (`Journal._op_filename`): the copy takes writes in that order.
_QUEUE_ORDER = re.compile(r"\d{12}-")


class _NotReady(Exception):
    """A big file's upload the copy cannot hold now: left out of this save. ``is_changed``: its bytes are not the
    ones a copy already holds (changed, gone, or a file no other machine reads), so that copy goes too; else (a read
    that may pass) it stays."""

    def __init__(self, *, is_changed: bool) -> None:
        super().__init__()
        self.is_changed = is_changed


class CopyFate(StrEnum):
    """Where a queue's copy is, as its machine reads the home (`HomeCopy.read_fate`)."""

    #: No copy made yet (or the last one was removed): a save makes one.
    NEW = "new"
    #: In the copies' folder: saves keep it a mirror of the queue.
    HERE = "here"
    #: A service is taking it, or holds it after a take it undid: this machine waits, saves nothing, keeps sending.
    TAKING = "taking"
    #: Under a taken name: proof a service took it, so this machine hands its writes off (`hand_off_queue`).
    TAKEN = "taken"
    #: Made, and now nowhere: removed (an uninstall, by hand) or taken and pruned long ago. Neither made again nor
    #: handed off: this machine keeps every write and sends it.
    GONE = "gone"


class HomeCopy:
    """One queue's copy in the home (`find`). Every method touching the home blocks on it: run them off any write
    path (the keeper's thread)."""

    def __init__(self, queue: Path, folder: Path) -> None:
        from ...ops.ops import CREDENTIAL_NAMESPACE

        self.queue = queue
        #: The copy's top folder (`copies/<name>`), a queue root once taken.
        self.folder = folder
        #: Where the queue's own files go: the top, or `credential-v1/<fingerprint>` under it.
        self.target = folder / CREDENTIAL_NAMESPACE / queue.name if queue.parent.name == CREDENTIAL_NAMESPACE else folder
        self.record = queue / RECORD_DIRNAME
        #: Each copied file's name and its source's mtime (a copy carries its source's): only changes are written.
        self._copied: dict[str, int] | None = None
        #: Each copied file's size: the copy's own bytes, given back to its own room.
        self._sizes: dict[str, int] = {}
        #: Each op file's name, mtime, the staged bytes it needs and its producer, read once per change.
        self._ops: dict[str, tuple[int, str | None, str | None]] = {}
        #: A big file's staged copy (op id and identity) -> its (sha256, size), hashed here once when its drain has not.
        self._hashes: dict[str, tuple[str, int]] = {}
        #: A copied upload's op file: its file's path and (dev, ino, size, mtime_ns) when the copy last checked it.
        self._sources: dict[str, tuple[str, tuple]] = {}
        #: The names in the local `copied` list (each written once).
        self._listed: set[str] | None = None
        #: The copy's owners as last written (local and in the home).
        self._owners: list[dict] | None = None
        self._made: set[Path] = set()
        self._descriptor: dict | None = None
        #: How many writes the last save left out: for room, and for want of a scheduler job to own them.
        self.left_out = 0
        self.unowned = 0
        self._full_until = float("-inf")
        #: Why the last save copied less than the queue, for the keeper to say once.
        self.notice: str | None = None
        #: Removed (`remove`): its name is never used again; the keeper finds the queue's next copy (a new name).
        self.is_spent = False
        #: The taken queue that was this queue's copy (`rank-copy-<name>-<token>`), once `read_fate` found it TAKEN.
        self.taken_folder: Path | None = None

    @classmethod
    def find(cls, queue: str | Path) -> "HomeCopy | None":
        """The copy of ``queue`` when the home is storage other machines mount and ``queue`` is not in it: a queue
        on this machine's own disk, whose writes would otherwise wait for this machine (or go with it). Else None."""
        from probe.foundation.outbox_root import get_home_outbox_root

        from ...ops.ops import DELIVERY_NAMESPACE

        home = get_home_outbox_root()
        if Path(queue).name == DELIVERY_NAMESPACE or home is None or not is_home_multi_host(home):
            return None  # a receipt namespace goes with its queue's copy
        real = os.path.realpath(queue)
        home_real = os.path.realpath(home)
        if real == home_real or real.startswith(home_real.rstrip(os.sep) + os.sep):
            return None
        # A random name the queue folder keeps, not its path or inode: the next job on this node may queue at the same
        # path in a /tmp of its own (Slurm's job_container) on a reused inode (Devin and review on #7300).
        copy_id = _get_copy_id(Path(real) / RECORD_DIRNAME)
        if copy_id is None:
            return None
        return cls(Path(queue), home / COPIES_DIRNAME / f"{_get_host_label()}-{copy_id}")

    def read_owners(self) -> list:
        """The scheduler job instances whose writes this queue's copy holds, from this machine's record ([] when no
        copy was made). Never touches the home."""
        from probe.foundation.job_state import JobInstance

        try:
            records = json.loads((self.record / "owners.json").read_bytes())
        except (OSError, ValueError):
            return []
        found = [JobInstance.from_record(record) for record in records] if isinstance(records, list) else []
        return [one for one in found if one is not None]

    def read_fate(self) -> CopyFate:
        """Where this queue's copy is (`CopyFate`). A copy was made once this machine's record names its owners (they
        are written after its folder in the home, before any write goes in). A take moves it from the copies' folder to
        `.taking-` and then to a taken name, or back: read in that order, so a take moving on while this reads is
        never missed, and the folder read again last: a take undone while this read is HERE. TAKEN sets
        `taken_folder`, the taken queue that was this queue's copy. Touches the home: the keeper's thread."""
        self.taken_folder = None
        if self.folder.is_dir():
            return CopyFate.HERE
        if not (self.record / "owners.json").exists():
            return CopyFate.NEW
        name = self.folder.name
        if any(self.folder.parent.glob(f"{TAKING_PREFIX}{name}-*")):
            return CopyFate.TAKING
        home = self.folder.parent.parent
        taken = sorted(home.glob(f"{TAKEN_PREFIX}{name}-*"))
        if self.folder.is_dir():
            return CopyFate.HERE  # put back while this read
        if taken:
            self.taken_folder = taken[0]
            return CopyFate.TAKEN
        return CopyFate.GONE

    def save(self) -> int:
        """Make the copy match the queue within its room (`_choose`): changed files written, sent ones removed, the
        queue's kept key first, a write's staged bytes before it, and its owners in the descriptor before any of their
        writes. Only writes of a producer that ran in a scheduler job go in (`producers/*.json` `job`). Keyed writes are
        stamped possibly sent (`_stamp_possibly_sent`). How many files were written."""
        from probe.sdk.run.closing.pod_spill import make_spill_plan

        is_made = (self.record / "owners.json").exists()
        if self.is_spent or (is_made and not self.folder.is_dir()):
            # Made once and not here now (taken, being taken, removed): never made again under its name, which would
            # be taken again whole (review round 5 on #7300). The keeper reads where it went (`read_fate`).
            return 0
        members = {member.name: member for member in make_spill_plan(self.queue, max_bytes=_NO_CAP).members
                   if member.name.rsplit("/", 1)[-1] not in _SKIPPED_NAMES and _is_copied(member.name)}
        if self._copied is None:
            self._sizes, self._made = {}, set()
            self._copied = self._list_copied() if self.folder.is_dir() else {}
            self._descriptor = read_descriptor(self.folder) or None if self._copied else None
        if self._owners is None:  # a restarted worker's: its owners stay, never fewer
            self._owners = [owner.to_record() for owner in self.read_owners()] or None
        wanted, owners = self._choose(members, self._get_room())
        if not any(_get_folder(name) in WORK_FOLDERS for name in wanted):
            if self._copied:
                self.remove()
            return 0  # nothing of a job's to keep
        temp = self.folder / TEMP_DIRNAME
        if not is_made:  # only a new copy makes its folder: one taken during this save must not come back (review)
            (self.folder.parent.parent).mkdir(parents=True, exist_ok=True, mode=0o700)
            self._make_folder(self.folder.parent)
            self._make_folder(self.folder)
        for folder in (self.target.parent, self.target, temp, self.record):
            if folder not in (self.folder.parent, self.folder):
                self._make_folder(folder)
        self._save_owners(owners)  # before any of their writes: a copy is never taken while one of them lives
        # A write this queue moved (`ops/` to `held/` or `failed/`) leaves its old place in the copy only once its new
        # one is there: a take between the two, or a save that stops at a full home, leaves it in the copy twice (one
        # send too many, which the keys absorb), never in neither while the take's list names it (review of round 5
        # fixes on #7300). A write no longer queued here (sent) goes at once.
        wanted_by_base: dict[str, list[str]] = {}
        for name in wanted:
            wanted_by_base.setdefault(name.rsplit("/", 1)[-1], []).append(name)
        stale = [name for name in self._copied if name not in wanted]
        self._drop([name for name in stale if name.rsplit("/", 1)[-1] not in wanted_by_base])
        written = 0
        try:
            if time.monotonic() < self._full_until:
                return 0
            # The key before any write: a copy cut short by a kill still goes out as its author (Devin on #7300).
            written = self._copy_kept_key(temp)
            for name, source in wanted.items():
                try:
                    stat = source.stat()
                    if self._copied.get(name) == stat.st_mtime_ns and not self._has_source_moved(name, source):
                        continue
                    self._write(temp, name, source, stat.st_mtime_ns)
                except _NotReady as not_ready:
                    # An older copy of a changed file goes, so no take holds a version the node moved past: the node
                    # keeps and sends it (Codex on #7334). A read that may pass keeps it (review of #7334).
                    if not_ready.is_changed and name in self._copied:
                        self._drop([name])
                    continue
                except FileNotFoundError:
                    if not source.exists():
                        continue  # sent meanwhile
                    raise  # the copy went (taken, removed): the next save starts over
                # Listed once it is there, never before: a write listed but never copied would leave this queue at
                # the hand-off and be in no copy. One copied but not listed (a kill in between) is sent twice, which
                # the server's keys absorb.
                self._note_copied(name)
                self._copied[name] = stat.st_mtime_ns
                self._sizes[name] = stat.st_size
                written += 1
        except OSError as error:
            if error.errno not in _FULL_ERRNOS:
                raise
            self._full_until = time.monotonic() + _FULL_PAUSE_SECONDS
            self.notice = (f"the home is full ({os.strerror(error.errno)}): no more queued writes are copied there for "
                           f"{int(_FULL_PAUSE_SECONDS // SECONDS_PER_MINUTE)} min; they wait on this machine alone")
        self._drop([name for name in stale if name in self._copied and all(
            new in self._copied for new in wanted_by_base.get(name.rsplit("/", 1)[-1], ()))])
        self._save_descriptor()
        return written

    def _drop(self, names: list[str]) -> None:
        """Remove ``names`` from the copy (gone from the queue, or moved and written at their new place)."""
        assert self._copied is not None
        for name in names:
            with contextlib.suppress(FileNotFoundError):
                (self.target / name).unlink()
            del self._copied[name]
            self._sizes.pop(name, None)

    def has_work(self) -> bool:
        """Does the queue still hold writes to send: queued, held back (`held/`, a 503 storm), dead letters, a busy
        append's spill, an upload waiting for its scan, or a receipt's intent? (Devin on #7300.)"""
        from probe.sdk.run.closing.pod_spill import make_spill_plan

        from probe.sdk.delivery.journal.row_log.row_log import count_unlanded_rows

        # Uncapped: the plan counts `waiting/` as staged bytes, which a cap of 0 would leave out.
        return count_unlanded_rows(self.queue) > 0 or any(
            _get_folder(member.name) in WORK_FOLDERS
            for member in make_spill_plan(self.queue, max_bytes=_NO_CAP).members)

    def remove(self) -> bool:
        """Delete the copy (the queue it kept is empty): first a rename out of the copies' folder, so a service taking
        it at the same moment either has it whole or not at all. Its record here goes only once the copy is gone, its
        name too: a later copy gets a new one, so a taken name never stands for a copy it was not (`read_fate`).
        Whether it is gone."""
        tomb = self.folder.parent / f".removing-{self.folder.name}-{os.getpid()}"
        try:
            os.rename(self.folder, tomb)
        except FileNotFoundError:
            if any(self.folder.parent.glob(f"{TAKING_PREFIX}{self.folder.name}-*")):
                return False  # mid-take: it may come back, and then it is still this queue's (the next wake looks)
            # never made, or taken
        except OSError:
            return False
        else:
            shutil.rmtree(tomb, ignore_errors=True)
        for name in ("copied", "owners.json", "id"):
            with contextlib.suppress(OSError):
                (self.record / name).unlink()
        self._copied, self._listed, self._owners, self._descriptor = None, None, None, None
        self.is_spent = True
        return True

    def _get_room(self) -> int:
        """How many bytes this copy may hold: `MAX_COPY_BYTES`, and a share of the home's free space (its own bytes
        counted back in). One `statvfs`, nothing read of other copies."""
        place = self.folder.parent.parent
        while not place.exists() and place.parent != place:
            place = place.parent  # the first save: its folders are made after this
        try:
            room = os.statvfs(place)
            free = room.f_bavail * room.f_frsize
        except OSError:
            free = 0
        return max(0, min(MAX_COPY_BYTES, (free + sum(self._sizes.values())) // _ROOM_SHARE))

    def _choose(self, members: dict, room: int) -> tuple[dict[str, Path], list[dict]]:
        """What goes in the copy within ``room`` bytes, and the owners of its writes: the queue's own files (status,
        run ids, producers) first, then its writes in queue order, each after the staged bytes it needs, until one does
        not fit (later ones wait too: a copy never holds a run's later writes without its earlier ones). What is in
        the copy stays while it is in the queue. A write left out: its bytes are not staged (sent from a copy, it would
        read its source path on whichever machine took it: Codex on F3b), or its producer ran in no scheduler job."""
        producers = _read_producer_jobs(self.queue)
        given = {name.rsplit("/", 1)[-1] for name in self._read_listed()}
        info = {name: self._read_op(name, member.path) for name, member in members.items()
                if name.endswith(".json") and _get_folder(name) in WORK_FOLDERS}
        self._ops = {name: entry for name, entry in self._ops.items() if name in info}
        claimed = {need for _, need, _ in info.values() if need is not None}
        own: list[list[str]] = []
        work: list[tuple[str, list[str], dict | None, bool]] = []
        self.unowned = 0
        for name in members:
            folder = _get_folder(name)
            if name in claimed or folder == "blobs":
                continue  # goes with its op
            if folder not in WORK_FOLDERS:
                own.append([name])
                continue
            _, need, producer = info.get(name, (0, None, None))
            job = producers.get(producer) if producer else None
            # Given to the copy before: it stays there while this queue holds it, moved to held/ or failed/, or its
            # producer no longer one job's, whatever the room says (the hand-off deletes it here by its name).
            is_given = name.rsplit("/", 1)[-1] in given
            if not is_given and ((need is not None and need not in members) or job is None):
                self.unowned += job is None and name in info
                continue
            work.append((name, [need, name] if need is not None and need in members else [name], job, is_given))
        work.sort(key=lambda item: _get_queue_order(item[0], members[item[0]].mtime))
        assert self._copied is not None
        chosen: dict[str, Path] = {}
        owners: dict[str, dict] = {json.dumps(owner, sort_keys=True): owner for owner in (self._owners or [])}
        size = sum(self._sizes.get(name, 0) for name in self._copied if name in members)
        self.left_out, is_full = 0, False
        for group, job, is_given in [(group, None, False) for group in own] + [entry[1:] for entry in work]:
            new = [name for name in group if name not in chosen and name not in self._copied]
            cost = sum(_get_size(members[name].path) for name in new)
            if new and not is_given and (is_full or size + cost > room):
                is_full = is_full or job is not None
                self.left_out += job is not None
                continue
            for name in group:
                chosen[name] = members[name].path
            size += cost
            if job is not None:
                owners.setdefault(json.dumps(job, sort_keys=True), job)
        self.notice = (f"{self.left_out} queued writes did not fit in the copy's room in the home; they wait on this "
                       "machine alone" if self.left_out else None)
        return chosen, list(owners.values())

    def _read_op(self, name: str, path: Path) -> tuple[int, str | None, str | None]:
        """Op file ``name``'s mtime, the staged bytes it needs and its producer id; read once per change."""
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            return 0, None, None
        cached = self._ops.get(name)
        if cached is not None and cached[0] == mtime:
            return cached
        try:
            entry = (mtime, *_read_op_facts(name, path.read_bytes()))
        except OSError:
            entry = (mtime, None, None)
        self._ops[name] = entry
        return entry

    def _list_copied(self) -> dict[str, int]:
        """What an earlier save left (a restarted worker's): each file's mtime is its source's."""
        from probe.sdk.run.closing.pod_spill import make_spill_plan

        copied = {}
        for member in make_spill_plan(self.target, max_bytes=_NO_CAP).members:
            with contextlib.suppress(OSError):
                stat = member.path.stat()
                copied[member.name] = stat.st_mtime_ns
                self._sizes[member.name] = stat.st_size
        return copied

    def _read_listed(self) -> set[str]:
        """The names in this machine's list of what the copy was given (`copied`)."""
        if self._listed is None:
            try:
                self._listed = {line for line in (self.record / "copied").read_text().split("\n") if line}
            except OSError:
                self._listed = set()
        return self._listed

    def _note_copied(self, name: str) -> None:
        """Add a write or staged file to this machine's list of what the copy was given, once it is there: once its job
        ended, this machine never sends what the copy holds (`hand_off_queue`)."""
        if _get_folder(name) not in WORK_FOLDERS | {"blobs"} or name in self._read_listed():
            return
        descriptor = os.open(self.record / "copied", os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "a") as handle:
            handle.write(name + "\n")
        self._listed.add(name)

    def _save_owners(self, owners: list[dict]) -> None:
        """Write the owners here when they changed, then in the home's descriptor when it does not name them yet (a
        restarted worker): never a write in the home before its owners."""
        from probe.foundation.durable.durable import write_text_atomic

        if owners != self._owners:
            write_text_atomic(self.record / "owners.json", json.dumps(owners) + "\n", mode=0o600)
            self._owners = owners
        if (self._descriptor or {}).get("owners") != owners:
            self._save_descriptor()

    def _save_descriptor(self) -> None:
        from probe.foundation.durable.durable import write_text_atomic

        record = {"source": str(self.queue), "host": socket.gethostname(), "owners": self._owners or [],
                  "bytes": sum(self._sizes.values()), "left_out": self.left_out, "unowned": self.unowned}
        if record != self._descriptor:
            write_text_atomic(self.folder / DESCRIPTOR_FILE, json.dumps(record) + "\n", mode=0o600)
            self._descriptor = record

    def _make_folder(self, folder: Path) -> None:
        """Make ``folder`` private (0700), once per copy: each level, not only the last (`mkdir(parents=True)`)."""
        if folder not in self._made:
            folder.mkdir(exist_ok=True, mode=0o700)
            self._made.add(folder)

    def _write(self, temp: Path, name: str, source: Path, mtime: int) -> None:
        """Copy ``source`` to the copy's ``name`` by way of the temp folder, keeping ``mtime``. An op file is read whole
        (and stamped, `_stamp_possibly_sent`; a big file's upload made portable, `_read_portable_upload`); staged bytes
        are streamed, never held in memory. Raises `_NotReady` for an upload that cannot go in yet."""
        data = self._read_portable_upload(source) if _get_folder(name) in _MULTIPART_WORK else None
        destination = self.target / name
        level = self.target
        for part in Path(name).parent.parts:
            level = level / part
            self._make_folder(level)
        staged = temp / f"{os.getpid()}-{threading.get_ident()}"
        descriptor = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            if data is not None:
                handle.write(data)
            elif name.endswith(".json"):
                handle.write(_stamp_possibly_sent(source.read_bytes()))
            else:
                with source.open("rb") as reader:
                    shutil.copyfileobj(reader, handle, BYTES_PER_MIB)
        os.utime(staged, ns=(mtime, mtime))
        os.replace(staged, destination)

    def _read_portable_upload(self, source: Path) -> bytes:
        """A big file's upload op as the copy holds it: never this machine's staged copy (its bytes stay here), but
        the file's own path, read in place and never deleted (`stage_mode: none`), and what was logged
        (`HOME_COPY_KEY`: this host, the sha256 and size) for the machine that takes the copy to check before a part
        goes (`resume_from_source`). The sha256 is its drain's, else hashed here once (an outage stops the drain
        before it hashes). Raises `_NotReady` unless the file is on storage other machines mount and holds those
        bytes now: else the node's staged copy is the only one, and the upload stays with the node (`_check_source`)."""
        from probe.sdk.artifact.storage_handlers.multipart.parts import _hash_staged
        from probe.sdk.artifact.storage_handlers.multipart.repoint import HOME_COPY_KEY

        from ...journal.contract import is_blob_name
        from ...journal.uploads import is_drain_fenced

        if is_drain_fenced():
            raise _NotReady(is_changed=True)  # a fenced caller's path never goes to an unfenced taker (review of #7334)
        try:
            op = json.loads(source.read_bytes())
        except ValueError:
            raise _NotReady(is_changed=False) from None  # torn mid-write: the next save
        state = op.get("multipart") if isinstance(op, dict) else None
        upload = op.get("upload") if isinstance(op, dict) else None
        if not isinstance(state, dict) or not isinstance(upload, dict):
            raise _NotReady(is_changed=True)
        sha, size = upload.get("blob"), upload.get("size_bytes")
        if not is_blob_name(sha) or not isinstance(size, int):
            identity = state.get("identity") if isinstance(state.get("identity"), dict) else {}
            key = ":".join(str(part) for part in (op.get("op_id"), *(identity.get(field) for field in (
                "dev", "ino", "size", "mtime_ns"))))
            if key not in self._hashes:
                try:
                    self._hashes[key] = _hash_staged(state)
                except Exception as error:  # noqa: BLE001 -- changed or gone mid-hash: left out until it can be said
                    raise _NotReady(is_changed=_is_changed(error)) from None
            sha, size = self._hashes[key]
        checked = self._check_source(op, state, upload.get("src_path"), sha, size)
        self._sources[str(source)] = (upload["src_path"], checked)
        # `checked`: the file's stat this copy holds, read back by a restarted keeper (`_read_checked`).
        state[HOME_COPY_KEY] = {"host": socket.gethostname(), "sha256": sha, "size": size,
                                "stage_mode": state.get("stage_mode"), "checked": list(checked)}
        state["stage_mode"] = "none"  # wherever the copy goes, no drain deletes the file it names
        state["staged_path"] = upload.get("src_path") or ""
        return json.dumps(op, separators=(",", ":")).encode()

    def _has_source_moved(self, name: str, op_file: Path) -> bool:
        """Whether a copied upload's file is no longer the one the copy checked (replaced, rewritten, gone): one stat
        each save, since the op itself stays as it was while an outage stalls it (review of #7334), off this thread
        and bounded (`_get_source_stat`). A read that may pass, or no answer, says no: the copy stays."""
        if _get_folder(name) not in _MULTIPART_WORK:
            return False
        known = self._sources.get(str(op_file))
        if known is None:
            known = self._read_checked(name)
            if known is None:
                return True  # a copy with no record of its check (an older keeper's): checked again
            self._sources[str(op_file)] = known
        found = _get_source_stat(known[0])
        if found is None:
            return False
        if isinstance(found, OSError):
            return _is_changed(found)
        return _get_signature(found) != known[1]

    def _read_checked(self, name: str) -> tuple[str, tuple] | None:
        """The file and stat the copy of ``name`` was checked against, from the copy itself: a restarted keeper reads
        it back rather than hash every big file again (review of #7334)."""
        from probe.sdk.artifact.storage_handlers.multipart.repoint import HOME_COPY_KEY

        try:
            op = json.loads((self.target / name).read_bytes())
        except (OSError, ValueError):
            return None
        state = op.get("multipart") if isinstance(op, dict) else None
        record = state.get(HOME_COPY_KEY) if isinstance(state, dict) else None
        source = (op.get("upload") or {}).get("src_path") if isinstance(op.get("upload"), dict) else None
        checked = record.get("checked") if isinstance(record, dict) else None
        if not isinstance(source, str) or not isinstance(checked, list) or len(checked) != 4:
            return None
        return source, tuple(checked)

    def _check_source(self, op: dict, state: dict, source: object, sha: str, size: int) -> tuple:
        """Raise `_NotReady` unless ``source`` (the logged file's own path) is on storage other machines mount and
        holds the logged bytes now: its staged file's own inode (a hardlink, or read in place), else hashed once.
        A file in node-local `/tmp` or rotated since (`os.replace`) is one no taker could send (adversarial review of
        #7334): the node keeps it, as before home copies held uploads. Returns the stat it checked (`_sources`)."""
        from probe.sdk.artifact.hashing import fingerprint

        if not isinstance(source, str) or not os.path.isabs(source) or not is_home_multi_host(Path(source)):
            raise _NotReady(is_changed=True)
        found = _get_source_stat(source)
        if found is None or isinstance(found, OSError):
            raise _NotReady(is_changed=found is not None and _is_changed(found))
        if not stat_module.S_ISREG(found.st_mode) or found.st_size != size:
            raise _NotReady(is_changed=True)
        identity = state.get("identity") if isinstance(state.get("identity"), dict) else {}
        checked = _get_signature(found)
        here = dict(zip(("dev", "ino", "size", "mtime_ns"), checked))
        if all(identity.get(field) == value for field, value in here.items()):
            return checked  # the staged bytes' own file: hashed above
        key = ":".join(str(part) for part in ("source", op.get("op_id"), *here.values()))
        if key not in self._hashes:
            try:
                self._hashes[key] = fingerprint(source)
            except OSError as error:
                raise _NotReady(is_changed=_is_changed(error)) from None
        if self._hashes[key][0] != sha:
            raise _NotReady(is_changed=True)
        return checked

    def _copy_kept_key(self, temp: Path) -> int:
        """The credential queue's kept key, so a drainer elsewhere sends its writes as their author (D6.2)."""
        from ..kept_key import KEY_FILE

        if self.target == self.folder or os.path.lexists(self.target / KEY_FILE):
            return 0
        try:
            data = (self.queue / KEY_FILE).read_bytes()
        except OSError:
            return 0
        staged = temp / f"{os.getpid()}-{threading.get_ident()}"
        descriptor = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(staged, self.target / KEY_FILE)
        return 1


def read_taken_names(taken: Path) -> set[str]:
    """The base names of every file the copy held when it was taken (`TAKEN_LIST_FILE` of the taken queue ``taken``:
    `HomeCopy.taken_folder`), for `hand_off_queue`; what its drain has sent since counts too. Touches the home: the
    keeper's thread. Raises OSError when the list cannot be read and ValueError when it does not parse: never "took
    nothing" (the caller keeps sending every write)."""
    found = json.loads((taken / TAKEN_LIST_FILE).read_bytes())
    files = found.get("files") if isinstance(found, dict) else None
    if not isinstance(files, list) or not all(isinstance(name, str) for name in files):
        raise ValueError(f"{taken / TAKEN_LIST_FILE} lists no files")
    return {name.rsplit("/", 1)[-1] for name in files}


def hand_off_queue(queue: Path, held: set[str]) -> int:
    """A service took the copy: it is now the only sender of what it was given (`copied`) and held when it was taken
    (``held``, `read_taken_names`), so this machine deletes those writes from its queue, under the queue's drain and
    append locks, and the staged bytes no write left here needs, and forgets the copy (a later outage makes a new one).
    A write it was given but the take did not hold (moved from `ops/` to `held/` here while the take landed mid-save)
    stays and goes from here: at worst sent twice, which the keys absorb, never lost (review on #7300). A write the
    copy has sent since its take leaves here too (review of round 5 fixes). How many files went; `TimeoutError` when a
    drain holds the lock past 30 s (the caller tries again)."""
    from probe.foundation.durable.durable import file_lock

    from ...journal.journal import Journal
    from ...ops.ops import DELIVERY_NAMESPACE
    from ..drain.lock import _take_drain_lock

    record = queue / RECORD_DIRNAME
    try:
        listed = {line for line in (record / "copied").read_text().split("\n") if line}
    except FileNotFoundError:
        listed = set()
    names = {name.rsplit("/", 1)[-1] for name in listed}
    writes = names & held
    removed = 0
    journals = [Journal(queue)]
    if (queue / DELIVERY_NAMESPACE).is_dir():
        journals.append(Journal.for_receipts(queue))
    for journal in journals:
        with journal.drain_lock.open("a+") as handle:
            if not _take_drain_lock(handle, wait_for_lock=True, timeout=30.0):
                raise TimeoutError(f"a drain holds {journal.drain_lock}")
            with file_lock(journal.append_lock):
                uploads = []
                for folder in WORK_FOLDERS:
                    base = journal.dir / folder
                    for path in base.rglob("*") if base.is_dir() else ():
                        if path.name in writes and path.is_file() and not path.is_symlink():
                            if folder in _MULTIPART_WORK:
                                with contextlib.suppress(OSError, ValueError):
                                    uploads.append(json.loads(path.read_bytes()))
                            with contextlib.suppress(FileNotFoundError):
                                path.unlink()
                                removed += 1
                if uploads:
                    from probe.sdk.artifact.storage_handlers.multipart.staging import release_discarded

                    # Their staged copies (gigabytes) go now: an emptied queue may see no later drain to collect them.
                    release_discarded(journal, uploads)
                # Staged bytes go only when no write left here needs them: two uploads of the same bytes share one
                # blob (Codex on #7300).
                needed = _list_needed_blobs(journal.dir)
                for path in (journal.dir / "blobs").iterdir() if (journal.dir / "blobs").is_dir() else ():
                    if path.name in names and path.name not in needed and path.is_file() and not path.is_symlink():
                        with contextlib.suppress(FileNotFoundError):
                            path.unlink()
                            removed += 1
    shutil.rmtree(record, ignore_errors=True)
    return removed


def _list_needed_blobs(queue: Path) -> set[str]:
    """The staged-bytes names the writes still in ``queue`` need."""
    needed = set()
    for folder in WORK_FOLDERS:
        base = queue / folder
        for path in base.rglob("*.json") if base.is_dir() else ():
            with contextlib.suppress(OSError):
                need = _read_op_facts(f"{folder}/{path.name}", path.read_bytes())[0]
                if need is not None:
                    needed.add(need.rsplit("/", 1)[-1])
    return needed


def _get_size(path: Path) -> int:
    """A file's bytes as it would sit in the copy (the spill plan's sizes carry a tar's slack)."""
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _read_producer_jobs(queue: Path) -> dict[str, dict | None]:
    """Each producer id of ``queue`` (and its receipt namespace) -> the scheduler job it ran in (`producers` records'
    `job`), None when it ran in none, or in more than one."""
    from ...ops.ops import DELIVERY_NAMESPACE

    found: dict[str, dict | None] = {}
    for folder in (queue / "producers", queue / DELIVERY_NAMESPACE / "producers"):
        for path in folder.glob("*.json") if folder.is_dir() else ():
            with contextlib.suppress(OSError, ValueError):
                record = json.loads(path.read_bytes())
                producer = record.get("producer_id") if isinstance(record, dict) else None
                if isinstance(producer, str):
                    job = record.get("job")
                    found[producer] = job if isinstance(job, dict) else None
    return found


def _get_queue_order(name: str, mtime: int) -> tuple:
    """A write's place in line: its file name's sequence (`_hold_transient` rewrites a held op, so never its mtime:
    round 4 H-a), then anything else by age."""
    base = name.rsplit("/", 1)[-1]
    return (0, base, 0) if _QUEUE_ORDER.match(base) else (1, "", mtime)


def _get_folder(name: str) -> str:
    """The first folder of ``name`` below the queue, its receipt namespace's prefix taken off."""
    from ...ops.ops import DELIVERY_NAMESPACE

    parts = name.split("/")
    if parts[0] == DELIVERY_NAMESPACE:
        parts = parts[1:]
    if parts[0] == _MULTIPART_FOLDER and len(parts) > 2:
        return f"{_MULTIPART_FOLDER}/{parts[1]}"  # a big file's own queue (`multipart/ops/`, `multipart/held/`)
    return parts[0] if len(parts) > 1 else ""


def _is_copied(name: str) -> bool:
    """Whether ``name`` (below the queue, or its receipt namespace) may go in a copy: of a big file's upload, only
    its op (`_MULTIPART_WORK`), never its staged bytes or a dead letter whose bytes went at its end."""
    folder = _get_folder(name)
    return folder in _MULTIPART_WORK or not (folder == _MULTIPART_FOLDER or folder.startswith(f"{_MULTIPART_FOLDER}/"))


def _get_host_label() -> str:
    """This machine's name as one plain folder-name part."""
    host = socket.gethostname().split(".")[0] or "host"
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in host)[:40]


def _get_copy_id(record: Path) -> str | None:
    """The queue folder's copy name (`RECORD_DIRNAME/id`), made at its first look: a link of a finished temp file
    beside it, so two workers racing to make it both read the one that won, and a kill leaves nothing but the record
    folder (a spent queue's entry). None when the folder cannot keep one."""
    path = record / "id"
    with contextlib.suppress(OSError, UnicodeDecodeError):
        text = path.read_text().strip()
        if _ID_PATTERN.match(text):
            return text
    temp = record / f"id.{os.getpid()}-{threading.get_ident()}"
    try:
        record.mkdir(exist_ok=True, mode=0o700)
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "w") as handle:
            handle.write(secrets.token_hex(8) + "\n")
        with contextlib.suppress(FileExistsError):
            os.link(temp, path)
    except OSError:
        return None
    finally:
        with contextlib.suppress(OSError):
            os.unlink(temp)
    with contextlib.suppress(OSError, UnicodeDecodeError):
        text = path.read_text().strip()
        if _ID_PATTERN.match(text):
            return text
    return None


def read_descriptor(folder: Path) -> dict:
    """A copy's descriptor (`DESCRIPTOR_FILE`), or {} when it has none or it does not parse."""
    with contextlib.suppress(OSError, ValueError):
        found = json.loads((folder / DESCRIPTOR_FILE).read_bytes())
        if isinstance(found, dict):
            return found
    return {}


def _get_source_stat(path: str) -> os.stat_result | OSError | None:
    """``path``'s stat, or the error it raised, on the home helper's thread (`run_home_look`): None when its storage
    did not answer in time, so a hung hard mount never holds the keeper's saves of small writes (S6)."""
    from probe.foundation.durable.home_look import run_home_look

    def look() -> os.stat_result | OSError:
        try:
            return os.stat(path)
        except OSError as error:
            return error

    return run_home_look(look, None, Path(path).parent)


def _get_signature(found: os.stat_result) -> tuple:
    """What says a file is the one checked: (dev, ino, size, mtime_ns)."""
    return found.st_dev, found.st_ino, found.st_size, found.st_mtime_ns


def _is_changed(error: BaseException) -> bool:
    """Whether a failed read says the bytes are not there (gone, not readable, changed mid-hash), not one that may
    pass (an NFS timeout, EIO): the second keeps a copy already made."""
    from probe.sdk.artifact.storage_handlers.multipart.repoint import NOT_HERE_ERRNOS

    return not isinstance(error, OSError) or error.errno in NOT_HERE_ERRNOS


def is_home_multi_host(home: Path) -> bool:
    """Is ``home`` storage other machines mount (a network filesystem, not a VM's share of its host)? From the
    mount table alone, never the home itself: a frozen home never holds a caller (S6). One rule for whether a copy is
    made (`HomeCopy.find`) and what a warning says of it (`describe_copy_fate`)."""
    from probe.foundation.os_backend import filesystems

    found = filesystems.get_mount_without_touching(home)
    return (found is not None and found[1] in filesystems.NETWORK_FSTYPES
            and found[1] not in filesystems.VM_SHARE_FSTYPES)


def _read_op_facts(name: str, data: bytes) -> tuple[str | None, str | None]:
    """The staged bytes the op file ``name`` (its bytes ``data``) needs, as a name below the queue (None for no upload;
    `_UNSTAGED` for bytes never staged, which no copy holds), and its producer id. A receipt's intent holds its op
    (`{"op": ...}`)."""
    from ...journal.contract import has_plain_names
    from ...journal.row_log.row_ops import SPLIT_PRODUCER_KEY
    from ...ops.ops import DELIVERY_NAMESPACE

    try:
        op = json.loads(data)
    except ValueError:
        return None, None
    if isinstance(op, dict) and isinstance(op.get("op"), dict):
        op = op["op"]
    if not isinstance(op, dict):
        return None, None
    producer = op.get("producer_id") or op.get(SPLIT_PRODUCER_KEY)
    producer = producer if isinstance(producer, str) else None
    if op.get("kind") == _MULTIPART_KIND:
        # Its own queue, written outside `_append`: its producer is `queued_by`. No staged bytes go with it.
        return None, producer or (op.get("queued_by") if isinstance(op.get("queued_by"), str) else None)
    upload = op.get("upload")
    if not isinstance(upload, dict):
        return None, producer
    if not upload.get("staged") or not has_plain_names(op):
        return _UNSTAGED, producer
    prefix = f"{DELIVERY_NAMESPACE}/" if name.startswith(f"{DELIVERY_NAMESPACE}/") else ""
    blob = upload.get("blob") or f"incoming-{op.get('op_id')}"  # as `Journal.blob_path` names it
    return f"{prefix}blobs/{blob}", producer


def _stamp_possibly_sent(data: bytes) -> bytes:
    """A copied op file stamped possibly sent now (`ops.mark_possibly_sent`): the machine may have sent it before it
    died, so a copy sent past the key's life is set aside, never applied twice. A receipt's intent has its op stamped
    too (round 4 M-b: `recover_intents` puts that op back in line). Anything else is copied as it is."""
    from ...ops.ops import mark_possibly_sent

    try:
        found = json.loads(data)
    except ValueError:
        return data
    if not isinstance(found, dict):
        return data
    moment = time.time()
    is_changed = mark_possibly_sent(found, moment)
    if isinstance(found.get("op"), dict):
        is_changed = mark_possibly_sent(found["op"], moment) or is_changed
    return json.dumps(found, separators=(",", ":")).encode() if is_changed else data


def describe_copy_fate() -> str:
    """What becomes of a throwaway disk's queued writes if this job is killed before its close (SIGKILL, out of
    memory), for a warning: kept in the home when other machines mount it and a scheduler here can later say the job
    ended, else lost. Reads only the mount table and this process's variables, never the home (S6)."""
    from probe.foundation.job_state import get_current_job
    from probe.foundation.outbox_root import get_home_outbox_root

    home = get_home_outbox_root()
    job = get_current_job()
    if home is not None and job is not None and is_home_multi_host(home):
        return (f"While Probe cannot be reached a copy also waits in {home / COPIES_DIRNAME}; Probe's service on a "
                f"machine that can ask {job.scheduler.capitalize()} about this job sends it once {job.describe()} "
                "has ended.")
    return ("Nothing outside this machine keeps a copy: a job killed before its close (SIGKILL, out of memory) "
            "while Probe cannot be reached loses them.")


def list_home_copies(*, besides: "list[Path] | tuple[Path, ...]" = ()) -> list[Path]:
    """Every copy waiting in the home, one held mid-take (`TAKING_PREFIX`) too (an uninstall clears their kept keys
    too). ``besides``: queues already listed; a copy this machine made of one of them, or of a credential queue under
    one, is left out (uninstall counts its writes once)."""
    from probe.foundation.outbox_root import get_home_outbox_root

    home = get_home_outbox_root()
    try:
        copies = sorted(child for child in (home / COPIES_DIRNAME).iterdir()
                        if (not child.name.startswith(".") or child.name.startswith(TAKING_PREFIX))
                        and child.is_dir() and not child.is_symlink()
                        ) if home is not None else []
    except OSError:
        return []
    if not besides:
        return copies
    listed = [os.path.realpath(queue) for queue in besides]
    host = socket.gethostname()

    def is_listed(folder: Path) -> bool:
        found = read_descriptor(folder)
        source = found.get("source")
        if found.get("host") != host or not isinstance(source, str):
            return False
        real = os.path.realpath(source)
        return any(real == queue or real.startswith(queue.rstrip(os.sep) + os.sep) for queue in listed)

    return [folder for folder in copies if not is_listed(folder)]
