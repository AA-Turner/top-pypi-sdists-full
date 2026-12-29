"""Pin operator-approved recovery locations. No drive-letter-only trust."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
from pathlib import Path

from agntspace.infra.vault_archive import authenticate, local_path


def _disks(path: Path) -> set[int]:
    """Windows local drive extents. Fail closed on network, unknown or spanned drives."""
    if os.name != "nt":
        raise ValueError("Physical disk verification requires Windows")
    import ctypes as ct
    from ctypes import wintypes as wt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    open_volume = kernel.CreateFileW
    open_volume.restype = wt.HANDLE
    open_volume.argtypes = [
        wt.LPCWSTR,
        wt.DWORD,
        wt.DWORD,
        ct.c_void_p,
        wt.DWORD,
        wt.DWORD,
        wt.HANDLE,
    ]
    ioctl = kernel.DeviceIoControl
    ioctl.argtypes = [
        wt.HANDLE,
        wt.DWORD,
        ct.c_void_p,
        wt.DWORD,
        ct.c_void_p,
        wt.DWORD,
        ct.POINTER(wt.DWORD),
        ct.c_void_p,
    ]
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    if len(path.drive) != 2 or kernel.GetDriveTypeW(path.anchor) not in (2, 3):
        raise ValueError("A local disk is required")
    handle = open_volume("\\\\.\\" + path.drive, 0, 7, None, 3, 0, None)
    if handle == wt.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        # VOLUME_DISK_EXTENTS contains an aligned DISK_EXTENT array.
        buffer = ct.create_string_buffer(32)
        returned = wt.DWORD()
        if not ioctl(handle, 0x00560000, None, 0, buffer, len(buffer), ct.byref(returned), None):
            raise ct.WinError(ct.get_last_error())
        if returned.value < 32 or int.from_bytes(buffer.raw[:4], "little") != 1:
            raise ValueError("Unverified volume")
        return {int.from_bytes(buffer.raw[8:12], "little")}
    finally:
        kernel.CloseHandle(handle)


def _personal(path: Path) -> Path:
    consumer = os.environ.get("OneDriveConsumer")  # noqa: SIM112 - Windows account variable
    if not consumer:
        raise ValueError("Personal OneDrive unavailable")
    root = Path(consumer).resolve(strict=True)
    if path.absolute() != root / "AgntSpace Recovery":
        raise ValueError("Unexpected sync destination")
    # Files On-Demand uses reparse points. Allow only the cloud tag here,
    # never a directory symlink or a junction to another account.
    st = path.lstat()
    tag = getattr(st, "st_reparse_tag", 0)
    if stat.S_ISLNK(st.st_mode) or (tag and tag & 0xFFFF0FFF != 0x9000001A):
        raise ValueError("Redirected sync destination")
    if path.resolve(strict=True) != path:
        raise ValueError("Redirected sync destination")
    return path


def location(kind: str, folder: Path, vault: Path, home: Path) -> dict:
    if kind == "external":
        folder = local_path(folder)
        for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            if os.environ.get(var) and folder.is_relative_to(Path(os.environ[var]).resolve()):
                raise ValueError("Choose a non-synced external folder")
        if _disks(folder) & (_disks(vault) | _disks(home)):
            raise ValueError("External backup requires a different physical disk")
    elif kind == "onedrive":
        folder = _personal(folder)
    else:
        raise ValueError("Unknown destination")
    if not folder.is_dir() or any(
        folder.is_relative_to(p) or p.is_relative_to(folder) for p in (vault, home)
    ):
        raise ValueError("Backup location must be separate")
    st = folder.stat()
    if not st.st_ino:
        raise ValueError("Unverifiable directory identity")
    return {"path": str(folder), "device": str(st.st_dev), "inode": str(st.st_ino)}


def checked(kind: str, pin: dict, vault: Path, home: Path) -> Path:
    folder = Path(pin["path"])
    if location(kind, folder, vault, home) != pin:
        raise ValueError("Recovery destination changed")
    return folder


def publish(kind: str, pin: dict, vault: Path, home: Path, source: Path, secret: str, name: str):
    folder = checked(kind, pin, vault, home)
    if shutil.disk_usage(folder).free < source.stat().st_size:
        raise OSError("Insufficient destination space")
    temp = folder / (name + ".partial")
    final = folder / name
    # Only encrypted bytes leave the machine. A crash can leave an ignored
    # partial file. Never remove an existing backup or publish on read failure.
    with source.open("rb") as src, temp.open("xb") as dst:
        shutil.copyfileobj(src, dst, length=1024**2)
        dst.flush()
        os.fsync(dst.fileno())
    authenticate(temp, secret)
    with source.open("rb") as src, temp.open("rb") as dst:
        if (
            hashlib.file_digest(src, "sha256").digest()
            != hashlib.file_digest(dst, "sha256").digest()
        ):
            raise ValueError("Recovery copy does not match local snapshot")
    checked(kind, pin, vault, home)
    if final.exists():
        raise FileExistsError("Snapshot exists")
    temp.rename(final)
