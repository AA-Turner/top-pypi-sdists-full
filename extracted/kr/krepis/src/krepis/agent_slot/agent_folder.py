"""Read and write, as root, files in a folder that an agent's container can change.

The container may put a link in the place of any folder or file there. So every folder is opened by descriptor, each
name below the mounted one without following a link, and every read, write and rename is relative to that descriptor."""
from __future__ import annotations

import contextlib
import os
import re
import stat
from pathlib import Path

#: A file that the host copies into the agent's inputs folder: a plain name, so a copy never leaves the folder.
INPUT_NAME = r"^[a-z0-9][a-z0-9._-]{0,63}$"
#: The endings of what a job with rows writes there (`krepis.agent_slot.job`), which no input may have.
JOB_ENDINGS = (".new.json", ".given.json")

_FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def is_rows(name: str) -> bool:
    """Whether a job may watch the input `name`."""
    return re.fullmatch(INPUT_NAME, name) is not None and name.endswith(".json") and not name.endswith(JOB_ENDINGS)


def open_folder(root: Path, *below: str, create: bool = False) -> int:
    """The descriptor of `root/<below>`, for the caller to close. `create` makes the folders below `root`."""
    fd = os.open(root, _FOLDER)
    for name in below:
        try:
            if create:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(name, 0o755, dir_fd=fd)
            inner = os.open(name, _FOLDER, dir_fd=fd)
        finally:
            os.close(fd)
        fd = inner
    return fd


def read(folder: int, name: str, limit: int) -> bytes:
    """OSError when the file is missing or a link, ValueError when it is not a regular file of at most `limit` bytes."""
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            data = handle.read(limit + 1)
    finally:
        os.close(fd)
    # Checked on what was read, not on the size before it: the container can still be writing the file.
    if len(data) > limit:
        raise ValueError("more than the limit")
    return data


def write(folder: int, name: str, data: bytes) -> None:
    """Replaces the file whole, readable by the container's user."""
    temporary = f".{name}.tmp"
    with contextlib.suppress(FileNotFoundError):
        os.unlink(temporary, dir_fd=folder)
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=folder)
    with os.fdopen(fd, "wb") as handle:
        os.fchmod(fd, 0o644)
        _ = handle.write(data)
    os.rename(temporary, name, src_dir_fd=folder, dst_dir_fd=folder)
