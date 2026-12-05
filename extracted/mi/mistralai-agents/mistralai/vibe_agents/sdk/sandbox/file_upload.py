"""How a sandbox that runs commands receives a bundle of files the SDK resolved."""

import base64
import shlex
import uuid
from collections.abc import Awaitable, Callable

EXTRACT_FILES_PROGRAM = """
import base64, fcntl, io, os, shutil, sys, tarfile
prefix, count, target, replace = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4] == "1"
bundle_directory = sys.argv[5]
parts = [f"{prefix}.{index:05d}" for index in range(count)]
data = io.BytesIO()
for part in parts:
    with open(part, encoding="ascii") as handle:
        data.write(base64.b64decode(handle.read()))
    os.remove(part)
data.seek(0)
destination = os.path.join(target, bundle_directory) if bundle_directory else target
parent = os.path.dirname(destination)
os.makedirs(parent, exist_ok=True)
stage = None
if replace or bundle_directory:
    stage = os.path.join(parent, ".agents-sdk-files-" + os.urandom(8).hex())
    os.mkdir(stage)
extraction_root = stage if stage else target
os.makedirs(extraction_root, exist_ok=True)
try:
    with tarfile.open(fileobj=data, mode="r:gz") as archive:
        files = [member for member in archive.getmembers() if member.isfile()]
        read_only = [member for member in files if not member.mode & 0o222]
        if not stage:
            real_root = os.path.realpath(extraction_root)
            for member in files:
                path = os.path.join(extraction_root, member.name)
                if (
                    os.path.realpath(path).startswith(real_root + os.sep)
                    and os.path.isfile(path)
                    and not os.access(path, os.W_OK)
                ):
                    os.remove(path)
        try:
            archive.extractall(extraction_root, filter="data")
        except TypeError:
            archive.extractall(extraction_root)
    # The data filter adds owner write permission; restore the requested read-only modes.
    for member in read_only:
        os.chmod(os.path.join(extraction_root, member.name), member.mode & 0o555)
    if stage:
        prepared = os.path.join(stage, bundle_directory) if bundle_directory else stage
        lock_path = os.path.join(parent, "." + os.path.basename(destination) + ".agents-sdk-files.lock")
        with open(lock_path, "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if os.path.isdir(destination) and not os.path.islink(destination):
                shutil.rmtree(destination)
            elif os.path.lexists(destination):
                os.remove(destination)
            os.rename(prepared, destination)
            if bundle_directory:
                os.replace(prepared + ".complete", destination + ".complete")
finally:
    if stage and os.path.isdir(stage):
        shutil.rmtree(stage)
"""
"""Run as ``python3 -I -c EXTRACT_FILES_PROGRAM PREFIX COUNT ROOT REPLACE BUNDLE_DIRECTORY``.

Decodes the base64 parts ``PREFIX.00000`` to ``PREFIX.<COUNT-1>``, deletes them, and extracts the
gzipped tar they form under ``ROOT``. ``REPLACE`` is ``1`` to replace what ``ROOT`` holds. A
non-empty ``BUNDLE_DIRECTORY`` publishes a shared materialization: it is extracted aside, then moved to
``ROOT/BUNDLE_DIRECTORY`` under a lock, with its ``.complete`` marker.
"""

UPLOAD_PART_BYTES = 3 * 1024 * 1024
_UPLOAD_DIR = "/tmp"  # noqa: S108


def upload_prefix() -> str:
    """A fresh prefix for one attempt's parts, so a retry never reads or deletes the parts of another one."""
    return f"{_UPLOAD_DIR}/agents-sdk-files-{uuid.uuid4().hex}"


async def upload_parts(
    data: bytes, prefix: str, parts: list[str], write: Callable[[str, bytes], Awaitable[None]]
) -> None:
    """Write `data` as base64 parts of at most UPLOAD_PART_BYTES, so no request carries the whole bundle.

    Each part is listed in `parts` before its write, so a cleanup also removes a part whose write failed.
    Each is encoded on its own, so only one encoded part is in memory at a time.
    """
    for start in range(0, len(data), UPLOAD_PART_BYTES):
        part = f"{prefix}.{len(parts):05d}"
        parts.append(part)
        await write(part, base64.b64encode(data[start : start + UPLOAD_PART_BYTES]))


def extract_files_command(prefix: str, count: int, root: str, *, replace: bool, bundle_directory: str) -> str:
    """The command that extracts the `count` parts at `prefix` under `root`."""
    return shlex.join(
        [
            "python3",
            "-I",
            "-c",
            EXTRACT_FILES_PROGRAM,
            prefix,
            str(count),
            root,
            "1" if replace else "0",
            bundle_directory,
        ]
    )


__all__ = ["EXTRACT_FILES_PROGRAM", "UPLOAD_PART_BYTES", "extract_files_command", "upload_parts", "upload_prefix"]
