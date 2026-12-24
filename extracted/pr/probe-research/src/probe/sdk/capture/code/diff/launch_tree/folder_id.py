"""An id of the folder a run started in, for the server to tell folders apart by: one alert speaks for the runs of one
folder. A hash, so it says nothing. The rules, and why: ../DESIGN.md."""

from __future__ import annotations

import hashlib
import os

from probe.foundation.identity import read_linux_machine_id

_ID_CHARS = 16


def build_folder_id(folder: str) -> str | None:
    """The same for every run of one folder, from any machine that shares it. None when the folder is not here."""
    try:
        path = os.path.realpath(folder, strict=True)
        found, root = os.stat(path), os.stat(os.sep)
    except (OSError, ValueError):
        return None
    where = locate_folder(found, root, read_linux_machine_id())
    return hashlib.sha256("\0".join([path, *where]).encode("utf-8", "surrogateescape")).hexdigest()[:_ID_CHARS]


def locate_folder(found: os.stat_result, root: os.stat_result, machine_id: str) -> tuple[str, str]:
    """`(machine, folder number)`: which of the folders with one path this is. ``machine_id`` is empty in a container.

    On a machine's own disk: the machine. On a disk others can mount (NFS, a pod's volume): the folder's number there,
    which every machine reads alike. In a container's image: neither, so a hundred pods of one image are one folder."""
    is_on_root = found.st_dev == root.st_dev
    is_network_disk = not is_on_root and hasattr(os, "major") and os.major(found.st_dev) == 0
    machine = "" if is_network_disk else machine_id
    return machine, "" if is_on_root or machine else str(found.st_ino)
