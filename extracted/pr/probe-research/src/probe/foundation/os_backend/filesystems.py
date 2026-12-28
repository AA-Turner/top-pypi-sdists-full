"""What storage a folder sits on: is it shared over a network, and do file locks there reach other hosts.

One mount table per process (Linux mountinfo, read lazily, once), macOS statfs, a Windows remote drive.
Stdlib-only and never raises: an answer we cannot get is "not known" (None / False). Why: DESIGN.md.
"""

from __future__ import annotations

import enum
import os
from pathlib import Path
import sys
from typing import NamedTuple

#: Filesystem types other hosts (or a VM's host) share: locks and writes there are network round trips, and the
#: folder can outlive this machine. Linux names; macOS's own are `afpfs`, `smbfs`, `nfs`, `webdav`.
NETWORK_FSTYPES = frozenset({
    "nfs", "nfs4",  # NFS v2/v3 and v4 (EFS, Filestore, NetApp)
    "cifs", "smb3", "smbfs",  # SMB / Azure Files
    "ceph", "cephfs", "fuse.ceph", "fuse.cephfs",  # CephFS: kernel client (both names) and ceph-fuse
    "lustre",  # Lustre (FSx for Lustre, most HPC scratch)
    "gpfs",  # IBM Spectrum Scale
    "glusterfs", "fuse.glusterfs",  # GlusterFS
    "beegfs",  # BeeGFS (HPC)
    "wekafs",  # WekaFS (GPU clouds)
    "panfs",  # Panasas PanFS (HPC)
    "afs",  # AFS / OpenAFS
    "ocfs2", "gfs2",  # shared-block cluster filesystems
    "virtiofs", "9p",  # a VM's share of its host's folders (Kata, Firecracker, WSL2 drives, Modal volumes)
    "davfs", "webdav", "afpfs",  # WebDAV (davfs2), macOS WebDAV and AFP
    "fuse.sshfs", "fuse.s3fs", "fuse.gcsfuse", "fuse.juicefs", "fuse.rclone", "fuse.mountpoint-s3",  # FUSE remotes
})

#: A VM's share of its own host's folders: network storage to the kernel, but usually one machine's durable home,
#: so the outbox stays there (`get_multi_host_fstype`), as its locks count as reaching (DESIGN.md).
VM_SHARE_FSTYPES = frozenset({"virtiofs", "9p"})

#: Shared filesystems whose locks stop at this host whatever the mount options say: the server or FUSE daemon
#: implements no locking, so the kernel grants every lock locally.
_HOST_LOCAL_LOCK_FSTYPES = frozenset({
    "fuse.sshfs", "fuse.s3fs", "fuse.gcsfuse", "fuse.rclone", "fuse.mountpoint-s3", "davfs",
    "beegfs",  # tuneUseGlobalFileLocks defaults to false, and the mount does not say
})

#: A bucket mounted as a folder: it has no disk, so the free space it reports is made up.
OBJECT_STORE_FSTYPES = frozenset({
    "fuse.s3fs", "fuse.gcsfuse", "fuse.goofys", "fuse.mountpoint-s3", "fuse.blobfuse", "fuse.blobfuse2", "fuse.rclone",
})

#: A disk only one machine can have mounted: whoever sees the same file here asks the same kernel for its locks.
#: Named one by one, so a type nobody checked counts as not known. Not `overlay`: a file under one is another inode to
#: whoever opens it on the disk below, whose lock then reads as free.
ONE_MACHINE_FSTYPES = frozenset({
    "ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "bcachefs", "jfs", "tmpfs",  # Linux
    "apfs", "hfs",  # macOS
})

MOUNTINFO = Path("/proc/self/mountinfo")


class LockKind(enum.Enum):
    """flock(2) whole-file locks (Python's `fcntl.flock`, every lock Probe takes) or fcntl(2) POSIX record locks."""

    FLOCK = "flock"
    FCNTL = "fcntl"


class LockReach(str, enum.Enum):
    """Which processes a flock(2) lock in a folder keeps out, as the folder's own disk says it."""

    MACHINE = "machine"  # all there can be: only one machine has the disk
    SHARED = "shared"  # those of other machines too, by way of the file server


class Mount(NamedTuple):
    """One mountinfo line: where, what type, and its mount and superblock options (``"key=value"`` kept whole)."""

    point: str
    fstype: str
    options: frozenset = frozenset()

    @property
    def is_network(self) -> bool:
        return self.fstype in NETWORK_FSTYPES

    def has_host_local_locks(self, kind: LockKind = LockKind.FLOCK) -> bool:
        """Do ``kind`` locks here keep out only processes on this host, while other hosts share the folder?"""
        if not self.is_network:
            return False
        if self.fstype in _HOST_LOCAL_LOCK_FSTYPES:
            return True
        local = _get_local_lock_kinds(self.fstype, self.options)
        return kind in local


def _get_local_lock_kinds(fstype: str, options: frozenset) -> frozenset:
    """The lock kinds a mount's options make host-local (nfs(5), mount.cifs(8), gfs2(5), ocfs2, Lustre manual)."""
    both = frozenset(LockKind)
    if fstype in ("nfs", "nfs4"):
        if "nolock" in options:  # NFS v2/v3: no NLM; since 2.6.37 it implies local_lock=all
            return both
        mechanism = next((o.split("=", 1)[1] for o in options if o.startswith("local_lock=")), "none")
        return {"all": both, "flock": frozenset({LockKind.FLOCK}), "posix": frozenset({LockKind.FCNTL})}.get(
            mechanism, frozenset())
    if fstype in ("cifs", "smb3") and "nobrl" in options:  # no byte-range locks sent: the VFS keeps both
        return both
    if fstype in ("gfs2", "ocfs2") and "localflocks" in options:
        return both
    if fstype == "lustre" and "localflock" in options:
        return both
    if fstype == "afs":  # whole-file flocks go to the server; byte-range locks never do
        return frozenset({LockKind.FCNTL})
    return frozenset()


# -- the mount table ---------------------------------------------------------------------------

_tables: dict = {}


def get_mounts() -> tuple[Mount, ...]:
    """Every mount, longest point first; of two on one point, the one on top first. Read once per process
    (`refresh` forgets it); empty where there is no mountinfo (macOS, Windows) or it cannot be read."""
    source = MOUNTINFO
    table = _tables.get(source)
    if table is None:
        try:
            text = source.read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            text = ""
        table = _tables[source] = parse_mountinfo(text)
    return table


def refresh() -> None:
    """Forget the mount table (a mount appeared or went); the next question reads it again."""
    _tables.clear()


def parse_mountinfo(mountinfo: str) -> tuple[Mount, ...]:
    """proc(5) mountinfo lines as Mounts, in `get_mounts`' order."""
    found = []
    for line in mountinfo.splitlines():
        fields, _, after = line.partition(" - ")
        parts, tail = fields.split(), after.split()
        if len(parts) < 6 or not tail:
            continue
        options = set(parts[5].split(","))
        if len(tail) >= 3:
            options.update(tail[2].split(","))
        found.append(Mount(_decode_mount_point(parts[4]), tail[0], frozenset(options)))
    found.reverse()  # later lines are mounted over earlier ones; the sort below is stable
    found.sort(key=lambda mount: len(mount.point), reverse=True)
    return tuple(found)


def find_mount_in(mounts: tuple[Mount, ...], target: str) -> Mount | None:
    """The mount holding the absolute path ``target`` (``mounts`` in `get_mounts`' order)."""
    for mount in mounts:
        if target == mount.point or target.startswith(mount.point.rstrip("/") + "/"):
            return mount
    return None


def find_mount_fstype(mountinfo: str, target: str) -> str | None:
    """The fstype of the mount in ``mountinfo`` text holding the absolute, resolved path ``target``."""
    mount = find_mount_in(parse_mountinfo(mountinfo), target)
    return mount.fstype if mount is not None else None


# -- the questions -----------------------------------------------------------------------------


def get_mount(path: str | Path) -> Mount | None:
    """The mount holding ``path``'s real location (its nearest existing parent); None off Linux or when unknown."""
    try:
        target = str(_find_existing_parent(Path(path).expanduser()).resolve())  # the walk mounts an automount
        mount = find_mount_in(get_mounts(), target)
        if mount is not None and mount.fstype == "autofs":  # mounted since the table was read
            refresh()
            mount = find_mount_in(get_mounts(), target)
        return mount
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        return None


def get_network_fstype(path: str | Path) -> str | None:
    """The network filesystem type ``path`` (or its nearest existing parent) is on, e.g. ``"nfs4"``;
    None for a local disk or when the OS will not say."""
    try:
        if os.name == "nt":
            return _get_windows_remote(_find_existing_parent(Path(path).expanduser()))
        if sys.platform == "darwin":
            fstype = _get_darwin_fstype(_find_existing_parent(Path(path).expanduser()))
        else:
            mount = get_mount(path)
            fstype = mount.fstype if mount is not None else None
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        return None
    return fstype if fstype in NETWORK_FSTYPES else None


def get_multi_host_fstype(path: str | Path) -> str | None:
    """`get_network_fstype`, but None for a VM's share of its own host's folders (`VM_SHARE_FSTYPES`): the type
    of storage other machines may mount too, where the outbox does not stay (audit 12-13 D11)."""
    fstype = get_network_fstype(path)
    return None if fstype in VM_SHARE_FSTYPES else fstype


def are_locks_host_local(path: str | Path, kind: LockKind = LockKind.FLOCK) -> bool:
    """True when ``path`` is on storage other hosts share but its ``kind`` locks keep out only this host's
    processes, as the mount says (NFS ``nolock``/``local_lock=``, SMB ``nobrl`` ...). False for a local disk, for
    shared storage whose locks reach every host, and whenever it cannot be told (macOS, Windows, no mountinfo)."""
    if sys.platform != "linux":
        return False
    mount = get_mount(path)
    return mount is not None and mount.has_host_local_locks(kind)


def get_lock_reach(path: str | Path) -> LockReach | None:
    """How far file locks beside ``path`` reach; None when nobody can say (a VM's share of its host's folders, a type
    not known here, Windows). An NFS server's own disk is `MACHINE` there and `SHARED` on its clients, whose locks it
    does not show: only two processes with one answer see each other's locks."""
    if os.name == "nt":
        return None
    try:
        if sys.platform == "darwin":
            mount = Mount("", _get_darwin_fstype(_find_existing_parent(Path(path).expanduser())) or "")
        else:
            mount = get_mount(path)
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        return None
    if mount is None:
        return None
    if mount.fstype in ONE_MACHINE_FSTYPES:
        return LockReach.MACHINE
    is_shared = mount.is_network and mount.fstype not in VM_SHARE_FSTYPES and sys.platform == "linux"
    return LockReach.SHARED if is_shared and not mount.has_host_local_locks() else None


def get_mount_without_touching(path: str | Path) -> tuple[str, str] | None:
    """(mount point, fstype) holding ``path``, read from mountinfo alone: nothing under ``path`` is stat'ed, so a
    hard mount that stopped answering cannot hang it (Linux only; None elsewhere or when unknown)."""
    if sys.platform != "linux":
        return None
    try:
        mount = find_mount_in(get_mounts(), os.path.abspath(os.path.expanduser(str(path))))
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        return None
    return (mount.point, mount.fstype) if mount is not None else None


def _find_existing_parent(folder: Path) -> Path:
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    return folder


def _decode_mount_point(field: str) -> str:
    """mountinfo writes space, tab, newline and backslash as octal escapes (``\\040``)."""
    for code, char in (("\\040", " "), ("\\011", "\t"), ("\\012", "\n"), ("\\134", "\\")):
        field = field.replace(code, char)
    return field


def _get_darwin_fstype(folder: Path) -> str | None:
    """``statfs(2)``'s ``f_fstypename`` (64-bit-inode layout: 16 bytes at offset 72)."""
    import ctypes

    libc = ctypes.CDLL(None, use_errno=True)
    call = getattr(libc, "statfs$INODE64", None) or libc.statfs
    buffer = ctypes.create_string_buffer(4096)
    if call(os.fsencode(str(folder)), buffer) != 0:
        return None
    return buffer.raw[72:88].split(b"\0", 1)[0].decode("ascii", "replace") or None


def _get_windows_remote(folder: Path) -> str | None:
    """``"remote drive"`` for a UNC path or a drive ``GetDriveTypeW`` calls DRIVE_REMOTE (4)."""
    import ctypes

    anchor = folder.resolve().anchor
    if anchor.startswith("\\\\"):
        return "remote drive"
    drive_remote = 4
    return "remote drive" if ctypes.windll.kernel32.GetDriveTypeW(anchor) == drive_remote else None
