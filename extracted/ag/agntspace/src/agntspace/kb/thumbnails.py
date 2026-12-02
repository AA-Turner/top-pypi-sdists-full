"""Small copies of wiki images for grids and cards (2026-11-23).

The wiki's image grid showed each tile from the original file. Measured on the
owner's wiki: the first 200 of 466 tiles were 127 MB of originals, up to 5 MB
each, for squares 180 px wide. A thumbnail is the same picture at the width the
tile needs, a few tens of kilobytes.

Engine only, no strategy: decode, apply the camera's rotation, scale down,
encode. Thumbnails are kept in memory, bounded by total bytes, and keyed by the
file's path, size and modification time, so a replaced file gets a new one.

Pillow is an optional dependency (the ``ocr`` extra). Without it, or for a file
it cannot read (SVG, a damaged file, a picture too large to decode safely),
``thumbnail_for`` returns ``None`` and the caller serves the original: a slower
tile, never a broken one.
"""
from __future__ import annotations

import io
import threading
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

# The widths a client may ask for. A request is served at the smallest of
# these that is at least as wide, so the cache holds a few sizes per image
# instead of one per pixel value asked.
THUMB_WIDTHS: tuple[int, ...] = (160, 320, 640, 1280)

# Vector art has no pixel size to reduce.
_PASS_THROUGH_SUFFIXES = frozenset({".svg"})

# An image no wider than the tile is still re-encoded when it is heavier than
# this: a 600 px PNG screenshot was 340 KB as a tile, 30 KB as WebP.
_REENCODE_OVER_BYTES = 48 * 1024

_CACHE_MAX_BYTES = 48 * 1024 * 1024


@dataclass(frozen=True)
class Thumbnail:
    data: bytes
    media_type: str
    etag: str


def snap_width(width: int) -> int:
    """The served width for a requested one."""
    for w in THUMB_WIDTHS:
        if width <= w:
            return w
    return THUMB_WIDTHS[-1]


class _ThumbCache:
    """Least-recently-used, bounded by the bytes it holds."""

    def __init__(self, max_bytes: int) -> None:
        self._max = max_bytes
        self._items: OrderedDict[tuple, Thumbnail] = OrderedDict()
        self._bytes = 0
        self._lock = threading.Lock()

    def get(self, key: tuple) -> Thumbnail | None:
        with self._lock:
            hit = self._items.get(key)
            if hit is not None:
                self._items.move_to_end(key)
            return hit

    def put(self, key: tuple, thumb: Thumbnail) -> None:
        with self._lock:
            old = self._items.pop(key, None)
            if old is not None:
                self._bytes -= len(old.data)
            self._items[key] = thumb
            self._bytes += len(thumb.data)
            while self._bytes > self._max and len(self._items) > 1:
                _, dropped = self._items.popitem(last=False)
                self._bytes -= len(dropped.data)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
            self._bytes = 0

    @property
    def held_bytes(self) -> int:
        return self._bytes


_cache = _ThumbCache(_CACHE_MAX_BYTES)


def reset_cache() -> None:
    """For tests."""
    _cache.clear()


def _render(path: Path, width: int, original_bytes: int) -> tuple[bytes, str] | None:
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    try:
        with Image.open(path) as img:
            # The camera's rotation is in the file's metadata; without this a
            # portrait photo is shown on its side.
            # An animation's tile is its first frame: one animated GIF in the
            # owner's library was 5 MB per tile, and the viewer plays the
            # original anyway.
            animated = getattr(img, "n_frames", 1) > 1
            if animated:
                img.seek(0)
            img = ImageOps.exif_transpose(img)
            narrow = img.width <= width
            if narrow and not animated and original_bytes <= _REENCODE_OVER_BYTES:
                # Already small and light: the original is the thumbnail.
                return None
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.getbands() or "transparency" in img.info else "RGB")
            if not narrow:
                height = max(1, round(img.height * width / img.width))
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            try:
                img.save(out, format="WEBP", quality=80, method=4)
                data = out.getvalue()
                if narrow and not animated and len(data) >= original_bytes:
                    # Re-encoding did not help; the original stays.
                    return None
                return data, "image/webp"
            except (OSError, KeyError, ValueError):
                # A Pillow built without WebP: JPEG for opaque pictures, PNG otherwise.
                out = io.BytesIO()
                if img.mode == "RGBA":
                    img.save(out, format="PNG", optimize=True)
                    return out.getvalue(), "image/png"
                img.save(out, format="JPEG", quality=82, optimize=True)
                return out.getvalue(), "image/jpeg"
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        # Not an image Pillow can read, a damaged file, or one too large to
        # decode safely. The caller serves the original.
        return None


def thumbnail_for(path: Path, width: int) -> Thumbnail | None:
    """A thumbnail of ``path`` at most ``width`` px wide (snapped to
    ``THUMB_WIDTHS``), or ``None`` when the original should be served."""
    if path.suffix.lower() in _PASS_THROUGH_SUFFIXES:
        return None
    try:
        stat = path.stat()
    except OSError:
        return None
    width = snap_width(width)
    key = (str(path), stat.st_size, stat.st_mtime_ns, width)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    rendered = _render(path, width, stat.st_size)
    if rendered is None:
        return None
    data, media_type = rendered
    thumb = Thumbnail(data=data, media_type=media_type, etag=f'"t-{stat.st_size:x}-{stat.st_mtime_ns:x}-{width}"')
    _cache.put(key, thumb)
    return thumb
