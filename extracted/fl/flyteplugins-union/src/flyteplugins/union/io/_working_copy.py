"""A local Volume working copy that outlives the process.

``flyte mount volume`` on a laptop is not the same problem as a mount in a pod.
The credential expires, the wifi goes, the lid closes, the machine reboots --
and the data written through the mount lives in a local metadata store and a
local staging directory, where until it is sealed it exists **nowhere else**.

So this module has one job, and it is not bookkeeping:

    Unsealed local work is never destroyed except by an explicit instruction
    from the user.

``docs/design-local-working-copy.md`` is the long form. The short form is four
rules, each chosen because it makes a class of bug impossible rather than
unlikely:

**An existing metadata store is the truth.** There is no "is the local store
trustworthy" predicate here, because there is no decision to make: if
``<family>/index/`` exists, it is authoritative and nothing materializes over it.
A predicate could be computed from stale state, or be a lie, or fail in the
destructive direction -- all three happened in the first implementation. None of
them can happen to a rule with no inputs.

**"Is there unsealed work?" is a filesystem fact.** No flag records it, so
there is no window where a crash leaves a flag disagreeing with reality.
``index/`` exists if and only if there is an unpublished metadata index, and
:func:`materialize_into` builds into ``index.incoming-<pid>/`` then
``rename()``s it into place, so a half-restored store is never visible as
``index/``; :func:`drop_meta` renames aside before deleting, so a seal is
equally atomic. Two states, and a crash at any instant lands in one of them.

Note that unsealed work is that index **or** chunks written and never
uploaded -- see :func:`unsealed_work`, which has been wrong in both directions
and now reports either.

**Ownership is an flock held for the whole mount.** The kernel drops it when the
holder dies, however it dies, which is the exact semantics wanted and the one
thing a pid file cannot imitate -- ``kill(pid, 0)`` cannot tell a dead owner
from a recycled pid. Every read-then-act sequence runs inside
:func:`owned`, so a decision cannot go stale between being made and being used.

**A check that fails says nothing about the world.** Three states wherever two
feel natural -- *present*, *absent* and **unknown** -- and only the first two
may authorize anything destructive. This is the rule that was missing longest:
twelve separate defects here came from concluding that something was safe to
remove because something else was *not there*, when the absence was really a
failed look. :func:`descriptor_state`, :func:`cache_is_readable` and
:func:`_remove_descriptor_or_raise` exist for it, and the design doc lists them
all.

Layout::

    ~/.flyte-volume/<family>/
      copy.json                write-once: which fork this machine uses
      copy.lock                flock target; held for the life of a mount
      owner.json               who holds the lock, for `unmount` to signal
      index/                   the index; its presence == unpublished work
      index.incoming-<pid>/    a materialize in progress (never adopted)
      cache/<uuid>/raw         chunks already local
      cache/<uuid>/rawstaging  writes not yet uploaded
      logs/                    mount daemon logs

**Why the family is the key.** The family (``chunk_prefix``, JuiceFS's
``Format.Name``) is the *storage* identity: exactly the set of versions whose
chunk keys are interchangeable, and it is inherited by every fork and commit.
That makes it right for the cache and for this directory -- it is what survives
a fork. It would be wrong for the metadata index, since a base and its fork
share a family but are different volumes; two mounts sharing one meta dir
corrupt both. The index stays keyed on the volume name, and what makes it
*stable* across restarts is that the fork name recorded here never changes.

Nothing here touches the network.
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import re
import shutil
import signal
import stat
import tempfile
import time
from typing import Iterator, List, Optional

from pydantic import BaseModel

try:  # POSIX only. The CLI imports this module on Windows too, where a
    # working copy is simply unsupported -- so the import must not fail,
    # and the refusal has to come from the one function that needs it.
    import fcntl
except ImportError:  # pragma: no cover - exercised by a delattr test
    fcntl = None  # type: ignore[assignment]

#: Bumped when the on-disk shape changes incompatibly. A copy written by a
#: newer client is left strictly alone rather than guessed at -- the cost of
#: being wrong here is someone's unpublished work.
SCHEMA_VERSION = 1

DESCRIPTOR_FILENAME = "copy.json"
LOCK_FILENAME = "copy.lock"
#: NOT "meta".
#:
#: ``Volume._default_meta_dir()`` is ``<state>/<volume name>/meta``, and this
#: directory is ``<state>/<family>/...`` -- and a volume carrying no explicit
#: ``chunk_prefix`` takes its family from its name, so for the common case the
#: two were the SAME path. That matters because a mount with no working copy
#: (``--read-only``, ``--no-fork``, a platform without flock,
#: ``create volume --mount``) writes its store there and records no descriptor.
#: The whole safety argument for cleaning up a store that no descriptor names
#: depends on such a store being abandoned, and the collision made that false:
#: an interrupted ``--no-fork`` mount left real unsealed work in a directory
#: that looked exactly like an orphan.
#:
#: A different name makes the two paths disjoint by construction, so the
#: invariant holds because of the layout rather than because of a rule someone
#: has to remember.
META_DIRNAME = "index"
CACHE_DIRNAME = "cache"
LOGS_DIRNAME = "logs"
INCOMING_PREFIX = "index.incoming-"
OUTGOING_PREFIX = "index.sealed-"
#: Left by ``_base_volume._publish_dir`` when it moves a store aside to
#: rename a new one into place, and only if it then died mid-swap. Swept
#: with the rest: it is never adopted, so it is only ever wasted space.
REPLACED_PREFIX = "index.replaced-"

_DEFAULT_STATE_ROOT = os.path.join(os.path.expanduser("~"), ".flyte-volume")


class StorageIdentity(BaseModel):
    """Where this working copy's bytes live, in enough detail to tell two
    volumes apart.

    Compared field by field by :meth:`matches`, never by string-munging a URI.
    The first implementation compared bucket URIs with a normalizer that both
    rejected valid dotted bucket names and accepted two *different* endpoints
    as equal -- so "is this the same volume?" could answer yes across storage
    backends. An endpoint or a region that differs makes this a different
    volume even when the bucket name is identical.
    """

    model_config = {"frozen": True}

    scheme: str
    #: The WHOLE bucket URI, path included -- ``s3://bucket/team-a``, not
    #: ``bucket``. Keeping only the host made ``s3://bucket/team-a`` and
    #: ``s3://bucket/team-b`` compare equal, and a volume with no explicit
    #: ``chunk_prefix`` takes its family from its name, so two volumes called
    #: "dataset" under different prefixes shared a family as well. The pair
    #: was then accepted as the same volume and the wrong fork resumed.
    bucket: str
    #: Where versions are written. Part of the identity for the same reason.
    metadata_prefix: Optional[str] = None
    endpoint: Optional[str] = None
    region: Optional[str] = None
    #: JuiceFS ``Format.Name`` -- the chunk prefix, i.e. the family.
    format_name: Optional[str] = None
    #: JuiceFS ``Format.UUID`` -- identifies the lineage.
    uuid: Optional[str] = None

    def _namespace(self) -> tuple:
        """The fields that decide WHERE the bytes and the index live.

        Compared exactly, with ``None`` a value in its own right rather than a
        wildcard: "I did not record an endpoint" and "the endpoint is
        example.com" are different storage, and treating the unknown as
        agreement is how a mismatch gets accepted. There are no descriptors in
        the wild to be lenient towards, so there is no reason to be.
        """
        return (
            self.scheme,
            self.bucket.rstrip("/"),
            (self.metadata_prefix or "").rstrip("/"),
            self.endpoint,
            self.region,
        )

    def matches(self, other: "StorageIdentity") -> bool:
        """True only if this is the same storage namespace and lineage."""
        if self._namespace() != other._namespace():
            return False
        # Genuinely sometimes unknown -- a backend need not report a UUID, and
        # an older volume carries no chunk_prefix -- so here, and only here,
        # unknown is not a clash.
        for field in ("format_name", "uuid"):
            mine, theirs = getattr(self, field), getattr(other, field)
            if mine is not None and theirs is not None and mine != theirs:
                return False
        return True

    #: Field -> how to name it to a human, in the order worth reporting.
    _FIELD_LABELS = (
        ("scheme", "storage backend"),
        ("bucket", "bucket"),
        ("metadata_prefix", "metadata prefix"),
        ("endpoint", "endpoint"),
        ("region", "region"),
        ("format_name", "volume family"),
        ("uuid", "lineage id"),
    )

    def explain_difference(self, other: "StorageIdentity") -> str:
        """Name what actually differs, for a refusal message.

        :meth:`describe` deliberately hides a metadata prefix that sits under
        the bucket, because printing both put two near-identical URIs on one
        line. That is right for a listing and wrong for a refusal: two
        namespaces differing only in that prefix describe *identically*, so the
        message became "belongs to X, but you asked for X" -- a correct refusal
        that tells the user nothing and leaves them nowhere to go.

        A refusal has to be actionable, so it reports the fields, not the
        summary.
        """
        diffs = []
        for field, label in self._FIELD_LABELS:
            mine, theirs = getattr(self, field), getattr(other, field)
            if field == "metadata_prefix":
                mine, theirs = (mine or "").rstrip("/") or None, (theirs or "").rstrip("/") or None
            if field == "bucket":
                mine, theirs = mine.rstrip("/"), theirs.rstrip("/")
            if field in ("format_name", "uuid") and (mine is None or theirs is None):
                continue  # unknown is tolerated for the lineage fields
            if mine != theirs:
                diffs.append(f"{label}: {mine or '(none)'} vs {theirs or '(none)'}")
        if not diffs:
            # Should not happen if the caller checked matches() first, but a
            # refusal that cannot say why must still not claim they are equal.
            return "they differ in a way this client cannot describe"
        return "; ".join(diffs)

    def describe(self) -> str:
        """One short phrase naming where this lives, for a human.

        Deliberately not every field. ``metadata_prefix`` is usually the bucket
        plus "/versions", so printing both put two nearly identical URIs on one
        line and pushed it past the terminal width -- noise that buries the
        thing the reader came for. It is only shown when it is somewhere a
        reader would not have guessed from the bucket. Equality still compares
        every field; this is for display.
        """
        at = f" at {self.endpoint}" if self.endpoint else ""
        prefix = (self.metadata_prefix or "").rstrip("/")
        bucket = self.bucket.rstrip("/")
        under = ""
        if prefix and not prefix.startswith(bucket):
            under = f" (versions in {prefix})"
        return f"{bucket}{under}{at}"


class WorkingCopy(BaseModel):
    """The write-once descriptor of a local working copy.

    Every field is a fact that cannot change for the life of the copy, which is
    why this is written exactly once and never updated. The first
    implementation had thirteen fields and mutated seven of them during a mount
    (``served_at``, ``pid``, ``dirty``, ``stopping``, ``synced_locator``,
    ``meta_dir``, ``storage_uuid``); a record nobody mutates cannot be read
    stale, cannot be torn by a concurrent writer, and needs no fsync ordering
    against anything else.

    Anything that *does* change -- whether a mount is live, whether there is
    unsealed work -- is derived from the filesystem instead. See
    :func:`owner` and :func:`has_unsealed_work`.
    """

    model_config = {"frozen": True}

    schema_version: int = SCHEMA_VERSION
    #: The storage family: ``chunk_prefix`` / JuiceFS ``Format.Name``.
    family: str
    #: The fork this machine uses. Stable across restarts, which is what makes
    #: the name-keyed metadata directory stable across restarts.
    fork_name: str
    #: The version this copy was forked from.
    base_locator: str
    #: The fork itself, published at create time. A mount resumes this.
    fork_locator: str
    #: The artifact the base came from, if it was named that way.
    artifact: Optional[str] = None
    artifact_version: Optional[str] = None
    storage: StorageIdentity
    #: The fork's own serialized Volume record -- exactly what
    #: ``Volume.from_locator`` would download from ``fork_locator``.
    #:
    #: Kept here so a resume needs **no network**. That is the whole point on a
    #: plane: the chunks are in the cache, the index is in ``index/``, and if
    #: rebuilding the Volume object still required fetching ``metadata.json``
    #: from the bucket, an offline resume would fail at the last step with
    #: everything it needed already on disk. The fork's record never changes
    #: after it is published, so this is as write-once as the rest.
    volume_json: str
    created_at: str

    @property
    def handle(self) -> str:
        """What a user types to name this copy to ``status``/``forget``/``unmount``.

        Those resolve a family, an artifact or a fork name (see :func:`find`),
        so the family is a fine fallback.
        """
        return self.artifact or self.family

    @property
    def naming_flags(self) -> str:
        """How to name this volume to ``flyte mount volume``, as flags.

        NOT ``--artifact {handle}``. ``mount volume`` resolves an artifact
        through the control plane, and the family is a chunk prefix, not an
        artifact name -- so for a copy created from ``--locator`` or ``--run``
        there is no artifact of that name and the suggestion is a dead end.
        A locator always resolves and needs no control plane, which makes it
        the safe thing to print when there is no artifact.
        """
        if self.artifact:
            at = f" --version {self.artifact_version}" if self.artifact_version else ""
            return f"--artifact {self.artifact}{at}"
        return f"--locator {self.base_locator}"


# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------


def state_root() -> str:
    return os.environ.get("FLYTE_VOLUME_STATE_DIR") or _DEFAULT_STATE_ROOT


class UnsafeFamily(ValueError):
    """A family name that would resolve outside the state root."""

    def __init__(self, family: str):
        self.family = family
        super().__init__(
            f"{family!r} is not a usable volume family name: it would resolve outside the local state directory"
        )


def copy_dir(family: str) -> str:
    """The directory holding one working copy.

    Validates here rather than in the callers, because a family is a path
    segment and everything below deletes recursively. ``is_safe_family``
    existed and the mount path called it; ``forget`` did not, so
    ``flyte forget volume ../something --discard`` took the lock on, and then
    removed, a directory outside the state root entirely. A guard that each
    caller has to remember is a guard that one of them will not.
    """
    if not is_safe_family(family):
        raise UnsafeFamily(family)
    return os.path.join(state_root(), family)


def descriptor_path(family: str) -> str:
    return os.path.join(copy_dir(family), DESCRIPTOR_FILENAME)


def lock_path(family: str) -> str:
    return os.path.join(copy_dir(family), LOCK_FILENAME)


def meta_dir(family: str) -> str:
    return os.path.join(copy_dir(family), META_DIRNAME)


def cache_dir(family: str) -> str:
    return os.path.join(copy_dir(family), CACHE_DIRNAME)


def log_dir(family: str) -> str:
    return os.path.join(copy_dir(family), LOGS_DIRNAME)


# --------------------------------------------------------------------------
# The descriptor: written once, read many
# --------------------------------------------------------------------------


class WorkingCopyExists(RuntimeError):
    """A descriptor is already on disk for this family."""


def create(copy: WorkingCopy) -> None:
    """Write ``copy``'s descriptor, atomically, exactly once.

    Refuses rather than overwriting: a second descriptor for the same family
    would mean two forks believing they own one directory, and the loser's
    metadata store would be adopted by the winner's identity.
    """
    d = copy_dir(copy.family)
    os.makedirs(d, exist_ok=True)
    path = descriptor_path(copy.family)
    if os.path.exists(path):
        raise WorkingCopyExists(path)
    body = copy.model_dump_json(indent=2) + "\n"
    # O_EXCL is the actual guard; the exists() above is only for a better
    # message. Two processes racing here must not both believe they created it.
    fd = None
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".copy-", suffix=".json")
        # utf-8 explicitly, not the locale codec: JSON is utf-8 by spec, and a
        # fork name carrying a non-ASCII character (a person's name in a
        # hostname-derived default, say) would otherwise be written in cp1252
        # on Windows -- or fail to be written at all -- and a descriptor
        # written on one platform must read back on another.
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fd = None
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        os.link(tmp, path)
    except FileExistsError as exc:
        raise WorkingCopyExists(path) from exc
    finally:
        if fd is not None:
            os.close(fd)
        if tmp is not None:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
    # required=True, the creation-side counterpart to :func:`retire`'s. The
    # mount materializes the index immediately after this returns, so "the link
    # exists now" is not enough: if the directory entry is lost to a crash
    # while the index survives, the user is left with a store holding their
    # only unsealed work and no descriptor to rebuild the fork from -- an
    # orphan, whose only advertised route is to discard it.
    _fsync_dir(d, required=True)


def load(family: str) -> Optional[WorkingCopy]:
    """Read the descriptor, or None if there is none.

    A descriptor that cannot be parsed, or that a newer client wrote, returns
    None *without* being touched. The caller then treats the copy as
    unreadable, which is a refusal -- never a licence to start over, because
    whatever is in ``index/`` beside it may be someone's only copy.
    """
    path = descriptor_path(family)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict) or int(raw.get("schema_version", 0)) > SCHEMA_VERSION:
        return None
    # A descriptor has to agree with the directory it was found in. Its
    # `family` is used as a path by everything that acts on the copy, so a file
    # claiming to belong somewhere else is either corrupt or hostile -- and
    # "unreadable" is the honest classification either way, because this client
    # cannot act on it safely. Without this, `list_all()` happily returned a
    # copy whose family was "../evil" and the first command to use it crashed.
    if raw.get("family") != family:
        return None
    try:
        return WorkingCopy.model_validate(raw)
    except Exception:
        return None


def list_all() -> List[WorkingCopy]:
    root = state_root()
    out: List[WorkingCopy] = []
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return out
    for name in names:
        # Skipped rather than reported: a name this client could never have
        # written is not one of its copies, and passing it on would raise
        # UnsafeFamily out of a read-only listing. A leftover directory with a
        # space in its name should not make `status` traceback.
        if not is_safe_family(name):
            continue
        copy = load(name)
        if copy is not None:
            out.append(copy)
    return out


def unreadable_families() -> List[str]:
    """Family directories holding a descriptor this client cannot parse.

    Separate from :func:`list_all`, which returns parsed copies. Without this
    a newer client's working copy is invisible to ``status`` -- the user sees
    "no local working copies" while a directory of their unsealed work sits
    on disk, and has no reason to go looking for the recovery command.
    """
    out: List[str] = []
    try:
        names = sorted(os.listdir(state_root()))
    except OSError:
        return out
    for name in names:
        if not is_safe_family(name):
            continue  # See list_all: not ours, and would raise out of a listing.
        if descriptor_state(name) == "unreadable":
            out.append(name)
    return out


def find(handle: str) -> Optional[WorkingCopy]:
    """Resolve what a user typed: a family, an artifact name, or a fork name."""
    direct = load(handle)
    if direct is not None:
        return direct
    for copy in list_all():
        if handle in (copy.artifact, copy.fork_name, copy.family):
            return copy
    return None


def _fsync_dir(path: str, *, required: bool = False) -> None:
    """Make a rename or link durable, so a crash cannot un-create it.

    ``required`` decides what an unprovable fsync means. Where durability is
    only an optimisation -- a descriptor that may or may not survive a crash,
    when either outcome is safe -- a failure is ignored. Where the NEXT step
    depends on this one having survived, it has to raise: "the directory was
    not fsynced" is *unknown*, not proof that the change will persist, and
    treating it as success is how :func:`retire` could delete the index
    durably while leaving the descriptor removal to be undone by a power loss
    -- resurrecting the pre-seal fork and rolling the branch back, which is
    the exact failure that function's ordering exists to prevent.
    """
    if os.name == "nt":
        # Windows has no directory fsync: opening a directory as a file fails
        # with EACCES, so `required` could never be satisfied and `create`
        # would fail outright. This is a platform capability, not a failure to
        # prove durability, and it is narrow on purpose -- a genuine EACCES on
        # POSIX must still raise. A working copy needs flock anyway, which
        # Windows also lacks, so the durability contract here is POSIX-only by
        # the same token.
        return
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError as e:
        if required:
            raise RuntimeError(f"could not open {path} to make the change durable ({e.strerror})") from e
        return
    try:
        os.fsync(fd)
    except OSError as e:
        if required:
            raise RuntimeError(f"could not fsync {path} ({e.strerror})") from e
    finally:
        os.close(fd)


# --------------------------------------------------------------------------
# Unsealed work: a filesystem fact, not a flag
# --------------------------------------------------------------------------


def index_presence(family: str) -> str:
    """``"present"``, ``"absent"`` or ``"unknown"``.

    ``index/`` appears only by an atomic rename of a fully materialized store
    and disappears only after a successful seal or an explicit discard, so
    *present* and *absent* are both correct after a crash at any instant.

    The third answer is about this process's ability to look, not about the
    store. ``os.path.isdir`` swallows an OSError and returns False, so an index
    that exists but cannot be stat'd reported "no unsealed work" -- and
    ``forget`` then deleted it without asking. The docstring here used to claim
    outright that there was no third state. There was; it was just invisible.
    """
    path = meta_dir(family)
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return "absent"
    except OSError:
        return "unknown"
    if not stat.S_ISDIR(st.st_mode):
        # Something is there and it is not a directory. Not a store, and not
        # something to quietly replace either.
        return "unknown"
    try:
        # Readable as well as present: the callers that matter are about to
        # either mount it or delete it.
        os.listdir(path)
    except OSError:
        return "unknown"
    return "present"


def has_unsealed_work(family: str) -> bool:
    """Whether ``index/`` holds an unpublished metadata index.

    False for both "absent" and "unknown"; callers that are about to delete
    something must use :func:`index_presence` instead, because for them those
    two are not the same answer.
    """
    return index_presence(family) == "present"


@contextlib.contextmanager
def materialize_into(family: str) -> Iterator[str]:
    """Yield a staging path to build a metadata store in, then publish it atomically.

    The yielded directory is ``index.incoming-<pid>``. On a clean exit it is
    ``rename()``d to ``index/``; on any exception it is removed. ``rename(2)``
    within one directory is atomic, so ``index/`` is never a partially restored
    store -- which matters because a partial store that *looked* complete would
    be adopted as authoritative on the next mount.

    Refuses if ``index/`` already exists. Materializing over local work is the
    one thing this module exists to prevent, so it is not reachable by mistake:
    callers that mean to replace it must :func:`discard` first, which is what
    the user's explicit instruction maps onto.
    """
    presence = index_presence(family)
    if presence == "present":
        raise RuntimeError(
            f"refusing to materialize over the existing metadata store at {meta_dir(family)}: "
            "it holds work that was never sealed"
        )
    if presence == "unknown":
        raise RuntimeError(
            f"cannot tell whether {meta_dir(family)} already holds a metadata store, so this will not "
            "risk replacing one"
        )
    d = copy_dir(family)
    os.makedirs(d, exist_ok=True)
    staging = os.path.join(d, f"{INCOMING_PREFIX}{os.getpid()}")
    if os.path.exists(staging):
        shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging)
    try:
        yield staging
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    os.rename(staging, meta_dir(family))
    _fsync_dir(d)


def drop_meta(family: str) -> bool:
    """Remove ``index/`` after a successful seal, atomically.

    Renames aside first, so the instant ``index/`` stops existing is the instant
    the work stops being unsealed -- a crash during the delete cannot leave a
    directory that looks like live work.

    Call this ONLY once the publish has succeeded. Everything the mount wrote
    is in the new version by then, and the chunk cache is a sibling, so the
    expensive thing to re-fetch is kept.
    """
    src = meta_dir(family)
    if not os.path.isdir(src):
        return False
    aside = os.path.join(copy_dir(family), f"{OUTGOING_PREFIX}{int(time.time())}-{os.getpid()}")
    os.rename(src, aside)
    _fsync_dir(copy_dir(family))
    shutil.rmtree(aside, ignore_errors=True)
    return True


def discard(family: str) -> bool:
    """Throw away unsealed local work, because the user said to.

    Identical mechanics to :func:`drop_meta`; a separate name because the
    meaning is the opposite and the call sites should not be confusable. Only
    ever reached from an explicit ``--discard`` / ``--discard-local``.
    """
    return drop_meta(family)


def sweep_incoming(family: str) -> int:
    """Remove abandoned ``index.incoming-*`` directories, returning the count.

    These are materializes that died before their rename. They are never
    adopted, so they are only wasted space -- but a laptop that loses power
    mid-restore repeatedly should not accumulate them.
    """
    d = copy_dir(family)
    n = 0
    try:
        names = os.listdir(d)
    except OSError:
        return 0
    for name in names:
        if name.startswith((INCOMING_PREFIX, OUTGOING_PREFIX, REPLACED_PREFIX)):
            shutil.rmtree(os.path.join(d, name), ignore_errors=True)
            n += 1
    return n


# --------------------------------------------------------------------------
# Ownership: one flock, held for the whole mount
# --------------------------------------------------------------------------


OWNER_FILENAME = "owner.json"


class WorkingCopyBusy(RuntimeError):
    """Another process owns this working copy.

    Carries whatever the holder published about itself, which may be nothing:
    a holder that has the lock but has not yet written its identity is still a
    holder, and "busy, owner unknown" is the honest answer.
    """

    def __init__(self, family: str, holder: Optional["Owner"]):
        self.family = family
        self.holder = holder
        who = f"pid {holder.pid} ({holder.purpose})" if holder else "another process"
        super().__init__(f"working copy {family!r} is in use by {who}")


class Owner(BaseModel):
    model_config = {"frozen": True}

    pid: int
    purpose: str
    since: str
    mount_path: Optional[str] = None


def is_supported() -> bool:
    """Whether this platform can hold a working copy at all.

    A working copy needs ``flock`` to guarantee one writer, and Windows has no
    ``fcntl``. Callers check this and fall back to a plain mount rather than
    refusing: the working copy is an *enhancement* -- resume, ``status``,
    ``unmount`` -- and mounting a volume worked on Windows before it existed.
    Making the default path fail there would be a regression dressed up as
    safety.
    """
    return fcntl is not None


class PlatformUnsupported(RuntimeError):
    """This platform has no ``flock``, so ownership cannot be enforced."""


def owner_path(family: str) -> str:
    return os.path.join(copy_dir(family), OWNER_FILENAME)


def _write_owner(family: str, owner: Owner) -> None:
    """Publish who holds the lock, untearably.

    Written by rename, so a reader never sees half a record. Only ever called
    while holding the lock, which is what makes "lock held => this pid is the
    live holder" true: a holder that died before this wrote released the lock
    on the way out, so a reader that finds the lock *held* and this file
    present is looking at the real owner. That is why no process start time is
    needed to detect a recycled pid -- liveness comes from the kernel, not from
    the pid.
    """
    d = copy_dir(family)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".owner-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(owner.model_dump_json() + "\n")
        os.replace(tmp, owner_path(family))
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def read_owner(family: str) -> Optional[Owner]:
    """The owner record on disk, whether or not the lock is held.

    With the lock HELD this is the live owner (see :func:`_write_owner`). With
    it free the record is a stale one, and that is still useful: when a CLI is
    killed, the kernel drops ``copy.lock`` but the record it wrote survives,
    and its ``mount_path`` is the only remaining trace of where the orphaned
    client is still serving. Callers must know which case they are in --
    :func:`owner` is the one that answers "is anybody here now".
    """
    try:
        with open(owner_path(family), "r", encoding="utf-8") as fh:
            return Owner.model_validate(json.load(fh))
    except Exception:
        # Unreadable, truncated, or written by a newer client. "Owner unknown"
        # is the honest answer.
        return None


@contextlib.contextmanager
def owned(family: str, *, purpose: str, mount_path: Optional[str] = None) -> Iterator[None]:
    """Hold exclusive ownership of a working copy for the duration of the block.

    **Every** read-then-act sequence belongs inside this. The first
    implementation acquired its lease *after* deciding what to restore, so two
    processes that both respected the lease could still destroy each other's
    work: one decided "the local store is stale, replace it", the other wrote
    through a mount and exited, and then the first acted on its stale decision.
    A decision made inside the lock, and used inside the same lock, cannot go
    stale.

    Released by closing the descriptor. The kernel also releases it if this
    process dies for any reason, which is the property that makes a crashed
    mount recoverable without anyone having to clean up a stale marker.

    **On ``fork``**: an flock belongs to the open file description, so a child
    inherits the *same* lock, and an explicit ``LOCK_UN`` in either process
    releases it for both. The daemon path therefore has the child open its own
    lock after forking and the parent never open one at all -- so there is no
    descriptor to hand over and no way to unlock someone else's hold.
    """
    if fcntl is None:
        raise PlatformUnsupported(
            "a local Volume working copy needs flock, which this platform does not provide; "
            "mount without a working copy instead"
        )
    d = copy_dir(family)
    os.makedirs(d, exist_ok=True)
    fd = os.open(lock_path(family), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
                raise
            raise WorkingCopyBusy(family, read_owner(family)) from exc
        _write_owner(
            family,
            Owner(
                pid=os.getpid(),
                purpose=purpose,
                since=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                mount_path=mount_path,
            ),
        )
        try:
            yield
        finally:
            # Best effort: the next holder overwrites it anyway. A stale file
            # left by a holder that was KILLED is not junk -- it is the only
            # remaining trace of where that mount was, and the resume path
            # reads it for exactly that (see :func:`read_owner`). So this
            # removal marks a CLEAN exit, and its absence is informative too.
            with contextlib.suppress(OSError):
                os.unlink(owner_path(family))
    finally:
        # Close, never LOCK_UN: see the fork note above.
        os.close(fd)


#: Badger's own directory lock, inside the store under :func:`meta_dir`. It is
#: held by the juicefs CLIENT, not by this process -- which is the whole point
#: of checking it separately (see :func:`store_lock_state`).
_STORE_LOCK_RELPATH = ("badger", "LOCK")


def store_lock_path(family: str) -> str:
    return os.path.join(meta_dir(family), *_STORE_LOCK_RELPATH)


def store_lock_state(family: str) -> str:
    """``"free"`` | ``"held"`` | ``"unknown"`` -- whether a live juicefs client
    still holds this copy's metadata store.

    This is a DIFFERENT question from :func:`owner`, and the difference is a
    bug that reached a user. ``copy.lock`` is held by the CLI process for the
    life of a mount, so ``SIGKILL`` on the CLI makes the kernel drop it and
    ``owner()`` correctly reports nobody. The juicefs client is a child that
    is *not* killed with it: it survives, keeps serving the mount, and keeps
    Badger's directory lock. So a resume asked "is another CLI running?",
    heard no, and walked into

        Cannot acquire directory lock ... Another process is using this Badger
        database. err: resource temporarily unavailable

    from ``juicefs config``, with a FATAL and a traceback. Two locks, two
    lifetimes; the one that gates the store is this one.

    Answered by probing the lock rather than by trusting a recorded pid, for
    the same reason :func:`owner` does: the kernel releases it when its holder
    dies, so a probe cannot mistake a dead holder for a live one or a recycled
    pid for its original. ``"unknown"`` is kept distinct from ``"free"`` --
    only an answer, never the absence of one, may let a resume proceed.
    """
    if fcntl is None:  # pragma: no cover - Windows, where a copy is unsupported
        # No answer is available, and "no answer" is not "free": see the
        # three-state rule in the docstring.
        return "unknown"
    path = store_lock_path(family)
    try:
        fd = os.open(path, os.O_RDWR)
    except FileNotFoundError:
        # No store, or a store that has never been opened: nothing holds it.
        return "free"
    except NotADirectoryError:
        return "free"
    except OSError:
        # Cannot even open it -- say so rather than guessing either way.
        return "unknown"
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return "held"
    except OSError:
        return "unknown"
    else:
        # Took it, so nobody held it. Give it straight back: this is a probe,
        # and the client is about to want it.
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        return "free"
    finally:
        with contextlib.suppress(OSError):
            os.close(fd)


def store_lock_holder(family: str) -> Optional[int]:
    """The pid recorded in the store's lock file, if there is one.

    Badger writes the owning pid into ``LOCK`` as text (verified against
    1.5.0-union.4: a seven-byte ``"346221\\n"``), so the holder can be named
    without asking the system who holds an flock -- for which there is no
    portable call. ``lsof`` was the first attempt and is the wrong tool twice
    over: it is not installed everywhere, and it answers about open file
    descriptors, which is a different question from what this file records.

    **A LABEL, NOT LIVENESS.** The file is left behind by a holder that died,
    so this pid may be dead, or recycled onto an unrelated process. Only
    :func:`store_lock_state` may decide anything; this exists so a message can
    say *which* process, and callers must have established "held" first.
    """
    try:
        with open(store_lock_path(family), "r", encoding="utf-8") as fh:
            text = fh.read(64).strip()
    except OSError:
        return None
    return int(text) if text.isdigit() else None


def owner(family: str) -> Optional[Owner]:
    """Who owns this copy right now, or None if nobody does.

    Answered by trying the lock, not by asking whether a pid exists. A probe
    that takes the lock for an instant and gives it back cannot mistake a dead
    owner for a live one, and cannot mistake a recycled pid for its original.
    """
    if fcntl is None:
        return None
    path = lock_path(family)
    if not os.path.exists(path):
        return None
    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return None
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return read_owner(family) or Owner(pid=0, purpose="unknown", since="")
        return None
    finally:
        os.close(fd)


class OwnerChanged(RuntimeError):
    """The holder is not the one the caller meant to signal."""


def request_stop(family: str, *, expect: Optional[Owner] = None) -> Optional[Owner]:
    """Ask the owning process to stop. Returns the owner signalled, or None.

    The pid is used *only* to deliver a signal, and only when the lock is
    currently held -- so it is the live holder's pid rather than a guess. It is
    never consulted to decide whether anything may be deleted.

    ``expect`` guards the gap between a caller observing a holder and asking
    it to stop. Without it, an owner that exits in that window and is replaced
    by a fresh mount gets the signal meant for its predecessor -- so ``unmount``
    stops a mount that had only just started. There is no way to close the
    window completely, because the kernel will not name a lock's holder; this
    narrows it to the moment between these two probes and turns a wrong kill
    into a refusal.
    """
    holder = owner(family)
    if expect is not None and holder is not None and holder.pid != expect.pid:
        raise OwnerChanged(
            f"working copy {family!r} is now held by pid {holder.pid}, not pid {expect.pid}; not signalling it"
        )
    if holder is None or holder.pid <= 0:
        return None
    try:
        os.kill(holder.pid, signal.SIGTERM)
    except ProcessLookupError:
        return None
    except PermissionError:
        return holder
    return holder


def wait_until_released(family: str, *, timeout: float = 60.0, interval: float = 0.25) -> bool:
    """Block until nobody owns the copy, or the timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if owner(family) is None:
            return True
        time.sleep(interval)
    return owner(family) is None


# --------------------------------------------------------------------------
# Removing a copy
# --------------------------------------------------------------------------


def cache_is_readable(family: str) -> bool:
    """Whether the cache directory can actually be enumerated.

    Separate from "is it empty", because the helper that answers that question
    turns an OSError into an empty answer. For a predicate that gates a
    recursive delete, those two have to be told apart.
    """
    base = cache_dir(family)
    if not os.path.isdir(base):
        return True  # Nothing there is a real answer.

    # The WHOLE tree, recursively, because that is what the checks downstream
    # rely on. An earlier version enumerated only `<uuid>/rawstaging` and
    # missed two things: the `passthrough/` tree, which holds FUSE backing
    # files that are equally unuploaded, and any nested directory whose parent
    # lists fine but which cannot itself be traversed. `_unuploaded_files`
    # walks with `onerror` discarding failures, so either gap came back as "no
    # pending files" -- and `forget` deleted the cache.
    failed = False

    def note(_err: OSError) -> None:
        nonlocal failed
        failed = True

    for _root, _dirs, _files in os.walk(base, onerror=note):
        if failed:
            return False
    return not failed


def unsealed_work(family: str) -> "tuple[bool, str]":
    """Whether anything here was never published, and what it is.

    Unsealed work is **either** a metadata index or chunks that were written
    and never uploaded, and the two are independent. This definition has now
    been wrong in both directions. The first implementation counted only
    staged chunk bytes, so a mount that created and renamed directories --
    which stages nothing -- had its index deleted with a zero exit. I replaced
    that with "the index exists", which then missed the opposite case: after a
    seal retires the index, unuploaded chunks can still be sitting in
    ``rawstaging``, and ``forget`` would take a megabyte of someone's writes
    without a word.

    So: either, and say which.
    """
    presence = index_presence(family)
    if presence == "unknown":
        return True, "a metadata index this client cannot inspect, so it may hold unpublished work"
    index = presence == "present"
    staged = staged_bytes(family)
    if not staged:
        # The backend's own definition, which is wider than rawstaging alone:
        # it also counts FUSE passthrough backing files. `_base_volume` already
        # refuses to delete a cache holding these; `forget` had its own,
        # narrower idea and so could delete what that check protects.
        from flyteplugins.union.io._base_volume import _unuploaded_files

        if not cache_is_readable(family):
            # _unuploaded_files swallows an OSError from listdir and returns an
            # empty list, so an unreadable cache looked exactly like an empty
            # one -- and `forget` deleted it. "I could not inspect this" is not
            # "there is nothing in it", which is the same inference that has
            # now produced several separate defects in this module.
            return True, "a local cache this client cannot read, so it may hold writes that were never uploaded"
        pending = _unuploaded_files(cache_dir(family))
        if pending:
            return True, f"{len(pending)} file(s) of writes that were never uploaded"
    if index and staged:
        return True, f"a metadata index and {human_bytes(staged)} of writes that were never uploaded"
    if index:
        return True, "a metadata index that was never published"
    if staged:
        return True, f"{human_bytes(staged)} of writes that were never uploaded"
    return False, ""


class WorkingCopyDirty(RuntimeError):
    """The copy holds unsealed work and no explicit discard was given."""

    def __init__(self, family: str, path: str, what: str = "work that was never sealed"):
        self.family = family
        self.path = path
        self.what = what
        super().__init__(
            f"working copy {family!r} holds {what} ({path}). Mount it and seal it, or pass --discard to throw it away."
        )


def _remove_descriptor_or_raise(family: str) -> None:
    """Remove the descriptor, and prove it is gone.

    Every caller deletes the store immediately afterwards, and the descriptor
    is the one thing that must be gone first: left behind, it names the fork as
    it was BEFORE the publish, so the next mount rebuilds that and the work
    just published vanishes from the local branch.

    The first version suppressed OSError here and carried on. "unlink did not
    raise" was never checked and "unlink raised" was treated as equivalent to
    absence -- so a permission error or an EIO left the stale descriptor in
    place and still deleted the only index. Suppressing an error on the step
    that makes the NEXT step safe is how an ordering fix becomes a data-loss
    bug.
    """
    path = descriptor_path(family)
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass  # Already gone: exactly the state we want.
    except OSError as e:
        raise RuntimeError(
            f"could not remove {path} ({e.strerror}); leaving the local store alone, "
            "because removing it while this file remains would make the next mount "
            "restore a version older than the one just published"
        ) from e
    if os.path.lexists(path):
        raise RuntimeError(f"{path} is still present after removing it; leaving the local store alone")
    # required=True: every caller deletes the store next, and an unprovable
    # fsync here means the removal might not survive a crash while the
    # deletion does.
    try:
        _fsync_dir(copy_dir(family), required=True)
    except RuntimeError as e:
        raise RuntimeError(
            f"{e}; leaving the local store alone, because the descriptor removal is not provably durable"
        ) from e
    with contextlib.suppress(OSError):
        os.unlink(owner_path(family))


def retire(family: str) -> None:
    """End a working copy's life because its contents were published.

    **The caller must already hold the lock**, and must only call this once
    ``finalize`` has returned a locator.

    The descriptor goes as well as the store, and that is the whole point.
    Removing ``index/`` alone leaves a descriptor naming the fork as it was
    *before* the seal, so the next mount reports "Reusing", rebuilds the
    pre-seal index from ``volume_json``, and shows none of the work that was
    just published -- and a further edit and seal then publishes a new version
    from that stale state, rolling the branch back. The copy's life ends at the
    seal; the next mount starts from whatever the name now resolves to.

    The chunk cache is keyed on the family and deliberately survives, so the
    expensive thing to re-fetch is still local.
    """
    # ORDER MATTERS, and neither order is obviously right.
    #
    # Dropping meta/ first leaves a window -- a power loss, a SIGKILL, an EIO --
    # in which there is no store but the descriptor still names the PRE-seal
    # fork. The next mount would read that as a clean copy and rebuild the old
    # index: exactly the rollback this function exists to prevent.
    #
    # Removing the descriptor first leaves the opposite window: a meta/ with no
    # descriptor. That one is safe, and provably so rather than by luck. A
    # descriptor is always written BEFORE the store it describes (``create()``
    # runs before the mount materializes anything), so a store without a
    # descriptor can only be something already abandoned -- and it could not be
    # resumed anyway, because the record needed to rebuild the volume lived in
    # the descriptor. :func:`discard_orphan_store` cleans it up.
    _remove_descriptor_or_raise(family)
    drop_meta(family)
    sweep_incoming(family)


class OrphanedStore(RuntimeError):
    """A metadata store is present that no descriptor names."""

    def __init__(self, family: str, path: str):
        self.family = family
        self.path = path
        super().__init__(
            f"{path} holds a metadata store that no working copy names. "
            "It is probably left over from an interrupted publish. Mounting would adopt it as "
            "this volume's index, so this refuses instead; pass --discard-local to remove it."
        )


def descriptor_state(family: str) -> str:
    """``"ok"``, ``"unreadable"``, or ``"none"``.

    These are three different situations and conflating the last two cost the
    user their data once already. ``load()`` returns ``None`` both for a
    descriptor that is not there and for one this client cannot parse -- a
    newer ``schema_version``, or a torn write. Treating the second as the first
    meant an unreadable descriptor beside a real store looked like an orphan,
    so the recovery command deleted the store and then failed to replace the
    descriptor: the work was gone AND the family was still unusable.

    "I cannot read this" is not "this is not there".
    """
    path = descriptor_path(family)
    # lexists, not exists: a BROKEN SYMLINK named copy.json is a directory
    # entry that is there, and `exists` follows links and says it is not. That
    # sent it down the orphan path, which deleted the store and then could not
    # link a new descriptor over the dangling link -- work gone, family stuck.
    # Anything that is not a readable regular file is "unreadable", which has a
    # recovery path; "none" does not.
    if not os.path.lexists(path):
        return "none"
    if not os.path.isfile(path):
        return "unreadable"
    return "ok" if load(family) is not None else "unreadable"


def has_orphaned_store(family: str) -> bool:
    """A store with **no descriptor file at all** beside it.

    Expected only after a :func:`retire` that was interrupted between its two
    steps, and unresumable in any case -- the record needed to rebuild the
    volume lived in the descriptor that is gone.

    It is deliberately *not* deleted here. The argument that it must be
    abandoned rests on a layout invariant (nothing but a descriptor-owning
    mount writes this directory), and the first version of that argument was
    simply wrong: the directory used to be called ``meta``, which collided with
    the name-keyed path a ``--no-fork`` mount uses, so an interrupted one left
    real unsealed work looking exactly like an orphan. The layout is fixed now,
    but deleting someone's data on the strength of an invariant I believe in is
    the pattern this whole design exists to remove. So the caller refuses and
    the user decides.
    """
    return has_unsealed_work(family) and descriptor_state(family) == "none"


class UnreadableDescriptor(RuntimeError):
    """A descriptor is present that this client cannot parse."""

    def __init__(self, family: str, path: str, *, has_work: bool):
        self.family = family
        self.path = path
        self.has_work = has_work
        work = (
            " There is unsealed work beside it, which this client cannot resume because the record "
            "needed to rebuild the volume is in that file."
            if has_work
            else ""
        )
        super().__init__(f"{path} was written by a different version of this client and cannot be read.{work}")


def abandon_unreadable(family: str) -> None:
    """Remove an unreadable descriptor **and** anything beside it.

    The escape hatch, and the only caller is an explicit ``--discard-local`` or
    ``forget --discard``. It removes both, in that order, because leaving
    either one behind is what made the previous attempt at this unrecoverable:
    deleting only the store destroyed the work and still left a descriptor that
    blocked ``create()``.
    """
    _remove_descriptor_or_raise(family)
    drop_meta(family)
    sweep_incoming(family)


def discard_orphan_store(family: str) -> bool:
    """Remove an orphaned store. Only ever from an explicit ``--discard-local``."""
    if not has_unsealed_work(family):
        return False
    drop_meta(family)
    sweep_incoming(family)
    return True


def reset(family: str) -> None:
    """Remove the descriptor and any unsealed store, keeping the lock and cache.

    **The caller must already hold the lock.** This exists because the obvious
    way to write ``--discard-local`` -- discard, then ``forget``, then create a
    fresh copy -- deadlocks against itself: ``forget`` takes the lock the mount
    is already holding, fails as busy, and leaves the descriptor behind, so the
    subsequent create is refused as a duplicate.

    The lock file is deliberately NOT removed. Deleting it while holding it
    would let the next process create a new one and acquire that instead, and
    then two processes would each believe they own the copy.
    """
    # Descriptor FIRST, same as :func:`retire`, and for the same reason now
    # that it can fail. Discarding the index first meant a failure here left
    # the one combination that is actively bad -- no index, and a descriptor
    # still naming a fork -- with nothing lost by trying again. This way a
    # failure leaves everything exactly as it was and the user can retry.
    _remove_descriptor_or_raise(family)
    discard(family)
    sweep_incoming(family)


def forget(family: str, *, discard: bool = False) -> None:
    """Remove a working copy entirely.

    Both checks happen under the lock and in the same critical section as the
    delete, so neither can be made stale by a mount that starts in between:

    * a live owner means refuse -- raised as :class:`WorkingCopyBusy`;
    * unsealed work means refuse unless ``discard`` -- :class:`WorkingCopyDirty`.

    "Unsealed" is the presence of ``index/``, not a count of staged chunk bytes.
    The first implementation used staged bytes as the definition, and a mount
    that only created or renamed directories stages nothing -- so real work in
    the metadata index was deleted with a zero exit and no prompt.
    """
    with owned(family, purpose="forget"):
        dirty, what = unsealed_work(family)
        if dirty and not discard:
            raise WorkingCopyDirty(family, copy_dir(family), what)
        # Everything EXCEPT the lock pathname, which must outlive this block.
        #
        # flock applies to the INODE, not the name. Deleting copy.lock while
        # holding it does not keep anyone out: a concurrent mount recreates the
        # pathname, gets a brand new inode, locks that, and proceeds -- so two
        # processes each hold "the" lock and the rmtree runs concurrently with
        # the new mount writing its descriptor. An earlier version of this
        # function removed the whole directory and a comment here asserted it
        # was safe. It was not.
        #
        # What is left behind is an empty directory and a lock file. That is
        # not a copy: load() finds no descriptor and reports None, which is
        # what every caller tests.
        # The descriptor first, and proven: it is what makes the copy exist as
        # far as every other command is concerned. Suppressing the error here
        # let this report "Forgot x" while leaving a descriptor behind, so the
        # copy kept showing up in `status` and the next `create` failed as a
        # duplicate -- a false success, which is its own kind of wrong answer.
        _remove_descriptor_or_raise(family)
        shutil.rmtree(meta_dir(family), ignore_errors=True)
        shutil.rmtree(cache_dir(family), ignore_errors=True)
        shutil.rmtree(log_dir(family), ignore_errors=True)
        sweep_incoming(family)
        # The data directories use ignore_errors on purpose: failing to remove
        # them leaves the user's bytes in place, which is the safe direction,
        # and the copy is already gone as a logical object.


# --------------------------------------------------------------------------
# Sizes, for `status`
# --------------------------------------------------------------------------


def _tree_bytes(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path, onerror=lambda _e: None):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def staged_bytes(family: str) -> int:
    """Bytes written through a mount that the object store does not have yet.

    JuiceFS stages pending uploads under ``<cache>/<uuid>/rawstaging``, so this
    is the answer to "how much would I lose", and the number worth printing
    before someone closes a laptop.
    """
    total = 0
    base = cache_dir(family)
    try:
        uuids = os.listdir(base)
    except OSError:
        return 0
    for u in uuids:
        total += _tree_bytes(os.path.join(base, u, "rawstaging"))
    return total


def cache_bytes(family: str) -> int:
    """Bytes of chunk cache -- what makes a mount usable offline."""
    total = 0
    base = cache_dir(family)
    try:
        uuids = os.listdir(base)
    except OSError:
        return 0
    for u in uuids:
        total += _tree_bytes(os.path.join(base, u, "raw"))
    return total


def meta_bytes(family: str) -> int:
    return _tree_bytes(meta_dir(family))


def human_bytes(n: int) -> str:
    units = ("B", "KiB", "MiB", "GiB", "TiB")
    f = float(n)
    for unit in units:
        if f < 1024 or unit == units[-1]:
            return f"{f:.0f} {unit}" if unit == "B" else f"{f:.1f} {unit}"
        f /= 1024
    return f"{f:.1f} TiB"


_SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


def is_safe_family(family: str) -> bool:
    """Guard against a family name that would escape the state root.

    A family comes from a volume's ``Format.Name``, which is server-side data,
    so it is not user input -- but it is interpolated into a path, and a
    ``../`` in it would make every delete above point somewhere else.
    """
    return bool(family) and bool(_SAFE_NAME.match(family)) and family not in (".", "..")
