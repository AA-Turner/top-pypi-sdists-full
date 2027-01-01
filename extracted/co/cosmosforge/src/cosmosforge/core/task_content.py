"""Hash task trees independently of archive metadata and the root directory name."""

import hashlib
import os
import stat
from pathlib import Path


def content_hash(root: Path) -> str:
    digest = hashlib.sha256()

    def field(value: bytes) -> None:
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)

    def visit(directory: Path) -> None:
        for path in sorted(directory.iterdir()):
            field(os.fsencode(path.relative_to(root).as_posix()))
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                digest.update(b"L")
                field(os.fsencode(os.readlink(path)))
            elif stat.S_ISDIR(mode):
                digest.update(b"D")
                visit(path)
            elif stat.S_ISREG(mode):
                digest.update(b"X" if mode & stat.S_IXUSR else b"F")
                with path.open("rb") as stream:
                    digest.update(os.fstat(stream.fileno()).st_size.to_bytes(8, "big"))
                    while chunk := stream.read(1024 * 1024):
                        digest.update(chunk)
            else:
                raise ValueError(f"unsupported task entry: {path.relative_to(root)}")

    visit(root)
    return digest.hexdigest()
