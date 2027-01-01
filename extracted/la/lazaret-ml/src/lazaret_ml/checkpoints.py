"""Host-side checkpoints for public files with a pinned SHA-256.

Only one range at a time is mounted into a worker. The cache stays outside
every sandbox. Its contents are untrusted until the whole file matches the pin.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path

from lazaret_ml.paths import linked_part
from lazaret_ml.runs import PinnedFile, RunStateError, _FileLock


def _sync_directory(directory: Path) -> None:
    if os.name == "posix":
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


class CheckpointError(Exception):
    pass


def _directory(path: Path) -> None:
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise CheckpointError("unsafe checkpoint directory")


def _regular(path: Path, length: int) -> bool:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise CheckpointError("unsafe checkpoint file")
    return info.st_size == length


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class Checkpoints:
    root: Path
    chunk: int

    _used: dict[Path, list[Path]] = field(default_factory=dict, init=False)

    def _directory_for(self, repo: str, commit: str, file: PinnedFile) -> Path:
        key = json.dumps([repo, commit, file.path, file.size, file.sha256, self.chunk])
        return self.root / hashlib.sha256(key.encode()).hexdigest()

    @contextmanager
    def _locked(self, directory: Path) -> Iterator[None]:
        # Keep the lock inode outside the removable range directory.
        _directory(self.root)
        lock = directory.with_suffix(".lock")
        if lock.is_symlink():
            raise CheckpointError("unsafe checkpoint lock")
        try:
            with _FileLock(lock, timeout=0):
                _directory(directory)
                yield
        except RunStateError:
            raise CheckpointError(
                "another download is using these checkpoints; retry later"
            ) from None

    def recover(self, repo: str, commit: str, files: list[PinnedFile]) -> None:
        """Release space from interrupted assembly before the disk space check."""
        for file in files:
            if self.eligible(file):
                directory = self._directory_for(repo, commit, file)
                if directory.exists():
                    with self._locked(directory):
                        (directory / ".assembling").unlink(missing_ok=True)

    def clear(self) -> None:
        """Remove this request's ranges only after all download checks passed."""
        for directory, parts in self._used.items():
            with suppress(OSError, CheckpointError), self._locked(directory):
                for path in parts:
                    path.unlink(missing_ok=True)
                directory.rmdir()
        self._used.clear()

    def eligible(self, file: PinnedFile) -> bool:
        return bool(file.sha256) and file.size > self.chunk

    def assemble(
        self,
        repo: str,
        commit: str,
        file: PinnedFile,
        quarantine: Path,
        fetch: Callable[[Path, int, int], None],
    ) -> int:
        """Fetch missing ranges and return the number of bytes reused."""
        directory = self._directory_for(repo, commit, file)
        with self._locked(directory):
            staging = directory / ".assembling"
            staging.unlink(missing_ok=True)
            reused, parts = self._ranges(directory, file, quarantine, fetch)
            try:
                self._publish(staging, parts, file, quarantine)
            finally:
                staging.unlink(missing_ok=True)
            self._used[directory] = parts
            return reused

    def _ranges(
        self,
        directory: Path,
        file: PinnedFile,
        quarantine: Path,
        fetch: Callable[[Path, int, int], None],
    ) -> tuple[int, list[Path]]:
        reused = 0
        parts: list[Path] = []
        # Reuse one scratch mount so remote sync removes the previous range.
        with tempfile.TemporaryDirectory(dir=quarantine.parent) as tmp:
            stage = Path(tmp)
            for start in range(0, file.size, self.chunk):
                length = min(file.size - start, self.chunk)
                for saved in directory.glob(f"{start}.*"):
                    if _regular(saved, length) and saved.suffix == "." + _digest(saved):
                        reused += length
                        parts.append(saved)
                        break
                    saved.unlink()
                else:
                    fetch(stage, start, length)
                    part = stage / "files/part"
                    if linked_part(stage, "files/part") or not _regular(part, length):
                        raise CheckpointError("invalid checkpoint range file")
                    saved = directory / f"{start}.{_digest(part)}"
                    with part.open("r+b") as stream:
                        os.fsync(stream.fileno())
                    os.replace(part, saved)
                    _sync_directory(directory)
                    parts.append(saved)
        return reused, parts

    @staticmethod
    def _publish(staging: Path, parts: list[Path], file: PinnedFile, quarantine: Path) -> None:
        relative = f"files/{file.path}"
        target = quarantine / relative
        if (
            linked_part(quarantine, relative)
            or quarantine.resolve() not in target.resolve().parents
        ):
            raise CheckpointError("unsafe download path")
        target.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        with staging.open("xb") as out:
            for part in parts:
                with part.open("rb") as stream:
                    while data := stream.read(1024 * 1024):
                        digest.update(data)
                        if out.write(data) != len(data):
                            raise CheckpointError("short checkpoint assembly write")
            out.flush()
            os.fsync(out.fileno())
        if not _regular(staging, file.size):
            raise CheckpointError("incorrect assembled size")
        if digest.hexdigest() != file.sha256:
            for part in parts:
                part.unlink(missing_ok=True)
            raise CheckpointError("assembled file does not match the pinned SHA-256")
        # Both operations fail if another writer has already created the target.
        if os.name == "nt":
            staging.rename(target)
        else:
            os.link(staging, target)
        _sync_directory(target.parent)
