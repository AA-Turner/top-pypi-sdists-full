"""Prove the local sync binding and perform a same-volume, no-replace transfer.

Windows Cloud Files status is evidence from the local provider only. It cannot
certify a remote ACL, a completed upload or a server-side backup.
"""

from __future__ import annotations

import ctypes as c
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path

from agntspace.automation import file_inboxes as queue
from agntspace.infra import source_bindings, source_probe


def require(condition):
    if not condition:
        raise ValueError("File inbox authority is unavailable or changed")


def _cloud_root(path: Path) -> int:
    """CF_SYNC_ROOT_INFO_BASIC and CF_SYNC_ROOT_INFO_PROVIDER from cfapi.h."""
    if os.name != "nt":
        raise ValueError("A verified Windows OneDrive registration is required")
    from ctypes import wintypes as w

    class Provider(c.Structure):
        _fields_ = [("status", w.DWORD), ("name", w.WCHAR * 256), ("version", w.WCHAR * 256)]

    lookup = c.WinDLL("cldapi").CfGetSyncRootInfoByPath
    lookup.restype = c.c_long
    lookup.argtypes = [w.LPCWSTR, c.c_int, w.LPVOID, w.DWORD, c.POINTER(w.DWORD)]
    root = c.c_ulonglong()
    status = Provider()
    for kind, buffer in ((0, root), (2, status)):
        length = w.DWORD()
        require(lookup(str(path), kind, c.byref(buffer), c.sizeof(buffer), c.byref(length)) == 0)
        require(length.value == c.sizeof(buffer))
    # CF_PROVIDER_STATUS_IDLE. Busy, unavailable or disconnected providers wait.
    require(root.value and status.status == 1 and "onedrive" in status.name.casefold())
    return root.value


def connections(channels: list[queue.Channel]) -> str:
    """Reconstruct authority from corroborated account, shell and sync registrations."""
    rows = source_bindings.discover()
    pins = []
    cache = {}
    for channel in channels:
        if channel.name == "downloads":
            require(channel.root == Path.home() / "Downloads")
            require(not any(queue._overlap(channel.root, item.root) for item in rows))
            continue
        root = channel.root.parent if channel.name == "library" else channel.root
        if channel.name == "library":
            require(channel.root == root / "Library")
        kind = "business" if channel.name == "archer" else "personal"
        (binding,) = [r for r in rows if r.root == root]
        require(
            binding.verified and binding.kind == kind and binding.authority and binding.scope_id
        )
        for folder in (root, channel.root, channel.inbox, *(r.target for r in channel.rules)):
            require(folder.is_relative_to(root))
            require(not any(r.root != root and folder.is_relative_to(r.root) for r in rows))
            if folder not in cache:
                queue._directory(folder)
                cache[folder] = _cloud_root(folder)
            require(cache[folder] == cache[root])
        pins.append((kind, binding.authority, binding.scope_id, cache[root]))
    require(pins)
    return queue._fingerprint(pins)


def folders(channels):
    result = []
    for channel in channels:
        for folder in (channel.root, channel.inbox, *(r.target for r in channel.rules)):
            queue._directory(folder)
            result.append((folder, queue._arrival_id(folder.lstat())))
    return queue._fingerprint(result)


def stamp(path: Path) -> dict:
    item = source_probe.probe(path, hash_local=True)
    require(item.availability == "local" and item.sha256)
    return {
        "id": item.item_id,
        "revision": item.version,
        "sha256": item.sha256,
        "size": item.size,
        "mtime_ns": item.mtime_ns,
        "change_ns": item.change_ns,
    }


def same_item(before, after):
    # A legitimate rename can advance the change token. Every later use checks
    # the complete post-move stamp including that new token.
    return all(before[k] == after[k] for k in ("id", "revision", "size", "sha256", "mtime_ns"))


@contextmanager
def _locked(path, *, folder):
    api = source_probe._windows()
    flags = source_probe._NO_RECALL | (0x02000000 if folder else 0)
    # Share read and (for directories) write, never deletion. Request DELETE
    # on the document itself so the checked handle is also the rename handle.
    handle = api.CreateFileW(
        "\\\\?\\" + str(path), 0x80 if folder else 0x10080, 3 if folder else 1, None, 3, flags, None
    )
    if handle == source_probe._INVALID:
        raise c.WinError(c.get_last_error())
    try:
        source_probe._check_path(handle, path)
        yield handle
    finally:
        api.CloseHandle(handle)


def _windows_move(source, target, expected, verify):
    """Lock both paths, then rename the verified source handle without replacement."""
    from ctypes import wintypes as w

    class Rename(c.Structure):
        _fields_ = [("flags", w.DWORD), ("root", w.HANDLE), ("size", w.DWORD), ("first", w.WCHAR)]

    with ExitStack() as stack:
        # Keep all mutable ancestors stable, including a common account parent.
        for parent in dict.fromkeys((*source.parents, *target.parents)):
            if parent != parent.parent:
                stack.enter_context(_locked(parent, folder=True))
        handle = stack.enter_context(_locked(source, folder=False))
        verify()
        item = source_probe._win_info(handle).result("windows_file_id", expected["sha256"])
        require(
            item.availability == "local"
            and item.item_id == expected["id"]
            and item.version == expected["revision"]
            and item.change_ns == expected["change_ns"]
        )
        source_probe._check_path(handle, source)
        name = ("\\\\?\\" + str(target)).encode("utf-16-le")
        buffer = c.create_string_buffer(c.sizeof(Rename) + len(name))
        details = Rename.from_buffer(buffer)
        details.size = len(name)
        c.memmove(c.addressof(buffer) + Rename.first.offset, name, len(name))
        rename = source_probe._windows().SetFileInformationByHandle
        rename.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD]
        rename.restype = w.BOOL
        if not rename(handle, 3, buffer, len(buffer)):  # FileRenameInfo, ReplaceIfExists = FALSE
            raise c.WinError(c.get_last_error())


def transfer(source, target, expected, verify):
    """Only invoked by the scheduler with an already durable write-ahead record."""
    require(not os.path.lexists(target) and source.name == target.name)
    require(stamp(source) == expected)
    if os.name == "nt":
        _windows_move(source, target, expected, verify)
    else:
        verify()
        snapshot = source.lstat()
        require(stamp(source) == expected)
        queue._file(source, target, snapshot)
