"""Workspace image validation shared by Harness adapters."""

from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import re
import stat
from typing import BinaryIO


MAX_IMAGES = 8
_MAX_BYTES = 20 * 1024 * 1024


def image_kind(path: str) -> str:
    """Validate the original path before any path normalization or file access."""
    relative = PurePosixPath(path)
    uri = re.match(r"^(?:[a-z][a-z0-9+.-]*:/|https?:|file:|data:)", str(relative), re.IGNORECASE)
    if (uri or relative.is_absolute() or ".." in relative.parts or "\\" in path or "\x00" in path
            or path.endswith(("/", "/."))):
        raise ValueError("Expected a relative POSIX workspace path without a URI or .. segments")
    kind = relative.suffix[1:].lower()
    if kind not in {"png", "jpg", "jpeg", "webp"}:
        raise ValueError("Attachment path must end in .png, .jpg, .jpeg or .webp")
    return "jpeg" if kind == "jpg" else kind


def matches_image_header(kind: str, data: bytes) -> bool:
    # AW substitutes a text placeholder when it cannot recognize the image header.
    return (
        (kind == "png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (kind == "jpeg" and len(data) >= 4 and data.startswith(b"\xff\xd8\xff"))
        or (kind == "webp" and data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    )


@dataclass(frozen=True)
class ImageFile:
    path: Path
    kind: str
    size: int
    _stream: BinaryIO

    def read(self) -> bytes:
        self._stream.seek(0)
        data = self._stream.read(self.size)
        if len(data) != self.size:
            raise ValueError("Image size changed during read")
        return data


@contextmanager
def _open_image(workspace: Path, path: str, remaining: int) -> Iterator[ImageFile]:
    kind = image_kind(path)
    # Pin each directory before opening the next component to prevent symlink swaps.
    *parents, name = PurePosixPath(path).parts
    with ExitStack() as stack:
        parent = os.open(workspace, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        stack.callback(os.close, parent)
        for part in parents:
            parent = os.open(part, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY, dir_fd=parent)
            stack.callback(os.close, parent)
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
        stack.callback(os.close, fd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Image attachment must be a regular file")
        if info.st_size > remaining:
            raise ValueError("Images exceed 20 MiB in total")
        if not matches_image_header(kind, os.read(fd, 12)):
            raise ValueError("Image header does not match its extension")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            yield ImageFile(workspace / path, kind, info.st_size, stream)


def validated_images(workspace: Path, paths: Sequence[str]) -> Iterator[ImageFile]:
    """The validated descriptor stays open only until the iterator advances."""
    if len(paths) > MAX_IMAGES:
        raise ValueError(f"Too many image attachments (maximum {MAX_IMAGES})")
    remaining = _MAX_BYTES
    root = workspace.absolute()
    for path in paths:
        with _open_image(root, path, remaining) as image:
            remaining -= image.size
            yield image
