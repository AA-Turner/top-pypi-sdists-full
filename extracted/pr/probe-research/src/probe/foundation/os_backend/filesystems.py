"""Which network filesystem a folder sits on, if any: Linux mountinfo, macOS statfs, a Windows remote drive.

Stdlib-only and never raises: an answer we cannot get is None ("not known to be remote").
"""

from __future__ import annotations

import os
from pathlib import Path
import sys

#: Filesystem types whose locks and writes are network round trips (Linux names; macOS's own below).
NETWORK_FSTYPES = frozenset({
    "nfs", "nfs4", "cifs", "smb3", "smbfs", "ceph", "fuse.ceph", "fuse.cephfs", "lustre", "gpfs",
    "glusterfs", "fuse.glusterfs", "beegfs", "afs", "ocfs2", "gfs2", "fuse.sshfs", "fuse.s3fs",
    "fuse.gcsfuse", "fuse.juicefs", "fuse.rclone", "fuse.mountpoint-s3", "afpfs", "webdav",
})

MOUNTINFO = Path("/proc/self/mountinfo")


def get_network_fstype(path: str | Path) -> str | None:
    """The network filesystem type ``path`` (or its nearest existing parent) is on, e.g. ``"nfs4"``;
    None for a local disk or when the OS will not say."""
    try:
        folder = _find_existing_parent(Path(path).expanduser())
        if os.name == "nt":
            return _get_windows_remote(folder)
        if sys.platform == "darwin":
            fstype = _get_darwin_fstype(folder)
        else:
            mountinfo = MOUNTINFO.read_text(encoding="utf-8", errors="replace")
            fstype = find_mount_fstype(mountinfo, str(folder.resolve()))
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        return None
    return fstype if fstype in NETWORK_FSTYPES else None


def find_mount_fstype(mountinfo: str, target: str) -> str | None:
    """The fstype of the longest mount point in ``mountinfo`` (proc(5) format) holding the absolute,
    resolved path ``target``."""
    best, best_type = -1, None
    for line in mountinfo.splitlines():
        fields, _, after = line.partition(" - ")
        parts = fields.split()
        if len(parts) < 5 or not after:
            continue
        point = _decode_mount_point(parts[4])
        inside = target == point or target.startswith(point.rstrip("/") + "/")
        if inside and len(point) >= best:  # `>=`: a later mount over the same point wins
            best, best_type = len(point), after.split()[0]
    return best_type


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
