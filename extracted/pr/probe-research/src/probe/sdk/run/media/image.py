"""`probe.Image`: an image from a file, a PIL image or an array (encoded as PNG with the standard library)."""

from __future__ import annotations

import io
import os
import struct
import zlib
from typing import Any

from .media import Media

#: PNG colour types by channel count: grey, grey + alpha, RGB, RGBA.
_COLOUR_TYPES = {1: 0, 2: 4, 3: 2, 4: 6}
#: Leading sizes read as (channels, height, width) when the last size cannot be a channel count.
_CHANNELS_FIRST = (1, 2, 3, 4)


class Image(Media):
    """One image for `probe.log({"samples/cover": probe.Image(pixels)}, step=...)` or a sample's `files=`. `data` is a
    file path (uploaded as is), a PIL image, or an array: (height, width), (height, width, channels) or
    (channels, height, width) as torch gives it, with 1-4 channels; uint8, or floats in [0, 1]."""

    MEDIA = "image"

    def __init__(self, data: Any, *, caption: str | None = None) -> None:
        super().__init__(caption=caption)
        self.width: int | None = None
        self.height: int | None = None
        self._png: bytes | None = None
        if isinstance(data, (str, os.PathLike)):
            self._set_path(data)
            return
        self._ext = "png"
        if hasattr(data, "save") and hasattr(data, "size"):  # a PIL image
            out = io.BytesIO()
            data.save(out, format="PNG")
            self._png = out.getvalue()
            self.width, self.height = (int(side) for side in data.size)
            return
        pixels = to_pixels(data)
        self.height, self.width = int(pixels.shape[0]), int(pixels.shape[1])
        self._png = encode_png(pixels)

    def _get_facts(self) -> dict[str, Any]:
        return {"width": self.width, "height": self.height}

    def _encode(self) -> bytes:
        return self._png or b""


def to_pixels(data: Any):
    """`data` as a (height, width, channels) uint8 numpy array. Raises on a shape that is not an image."""
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy ships beside every array a caller could pass
        raise TypeError("probe.Image: an array needs numpy; or pass a file path or a PIL image") from None
    if hasattr(data, "detach"):  # a torch tensor
        data = data.detach().cpu().numpy()
    pixels = np.asarray(data)
    if pixels.ndim == 3 and pixels.shape[0] in _CHANNELS_FIRST and pixels.shape[2] not in _COLOUR_TYPES:
        pixels = pixels.transpose(1, 2, 0)
    if pixels.ndim == 2:
        pixels = pixels[:, :, None]
    if pixels.ndim != 3 or pixels.shape[2] not in _COLOUR_TYPES or 0 in pixels.shape:
        raise ValueError(f"probe.Image: expected (height, width[, channels]) pixels, got shape {tuple(pixels.shape)}")
    if pixels.dtype == np.uint8:
        return pixels
    if pixels.dtype.kind == "b" or pixels.dtype.kind not in "fiu":
        raise ValueError(f"probe.Image: pixels must be numbers, got {pixels.dtype}")
    if pixels.dtype.kind == "f":
        if not np.isfinite(pixels).all():
            raise ValueError("probe.Image: pixels hold NaN or infinity")
        return (np.clip(pixels, 0.0, 1.0) * 255).round().astype(np.uint8)
    return np.clip(pixels, 0, 255).astype(np.uint8)


def encode_png(pixels) -> bytes:
    """A (height, width, channels) uint8 array as PNG bytes: one IDAT, no row filters."""
    height, width, channels = pixels.shape
    rows = b"".join(b"\x00" + pixels[row].tobytes() for row in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, _COLOUR_TYPES[channels], 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(rows, 6))
            + _chunk(b"IEND", b""))  # fmt: skip


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
