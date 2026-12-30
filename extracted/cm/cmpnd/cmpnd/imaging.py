"""Optional image thumbnailing for oversized image inputs/outputs.

When a captured field is an oversized inline image data URI, the truncator would
otherwise discard every pixel and keep a 1000-char base64 fragment. If Pillow is
installed (`cmpnd[images]`), `image_thumbnail` decodes that data URI, downscales
it, and returns a small complete JPEG data URI that fits well under the field
size cap — so the trace page can show what the image was instead of an opaque
fragment.

Everything here is best-effort and must never raise into the capture path:
Pillow missing, an unparseable URI, a decode failure, or an implausibly large
source all return ``None``, and the caller falls back to plain-string
truncation. Only raster formats are handled; SVG and other non-raster or vector
mimes are refused (an SVG is markup, not pixels to resample).
"""

from __future__ import annotations

import base64
import binascii
import io
import re

_THUMBNAIL_JPEG_QUALITY = 70

# The thumbnail is sized to a BYTE budget, not a fixed pixel dimension: it should
# be as large as fits the field's own size budget (the caller passes its max_size)
# so the preview is as detailed as the truncation system already allows. Starting
# from the source's NATIVE size, it encodes and — if that overflows the budget —
# halves the longest edge and re-encodes, until the data URI fits. So an image
# already small enough is returned at full resolution with no resize, and a large
# one is scaled down just enough to fit. No pixel dimension is hard-coded anywhere.

# Bytes reserved for the envelope around _preview ({"_truncated":…,"_type":"image",
# "_size_chars":<N>,"_preview":"<uri>"}) so the whole envelope, not just the URI,
# serializes within the budget. Generous — covers the keys, a large _size_chars,
# and JSON punctuation.
_ENVELOPE_HEADROOM = 160

# Fallback budget when a caller doesn't pass one. Mirrors models._MAX_FIELD_JSON_SIZE
# (not imported: models imports this module, so importing it back would cycle);
# models.truncate_field passes its actual max_size, which is the real bound.
_DEFAULT_FIELD_BUDGET = 65536

# Refuse sources larger than this before decoding: a bound on the synchronous
# capture-path work, and a first guard against decompression bombs (the pixel
# ceiling below is the second).
_MAX_DECODE_BYTES = 8 * 1024 * 1024

# A conservative pixel ceiling so a small compressed payload can't expand into a
# huge bitmap on decode (decompression bomb). Enforced strictly against the
# declared image size read from the header BEFORE any pixel decode, so an
# oversized image is rejected outright rather than merely warned about. We never
# read or write Pillow's process-global Image.MAX_IMAGE_PIXELS, so this ceiling
# holds regardless of the host's Pillow configuration and never perturbs it.
_MAX_IMAGE_PIXELS = 24_000_000

# Raster mimes we thumbnail. SVG and other vector/non-raster mimes are excluded
# (an SVG is markup, not pixels to resample).
_RASTER_MIMES = ("png", "jpeg", "jpg", "gif", "webp", "bmp")

# Finds the first embedded raster image and captures its base64 body (up to the
# first non-base64 char, such as the closing quote in JSON). A captured field is
# rarely a bare image, so the search accepts the image nested in a wrapper. DSPy
# serializes a dspy.Image inside custom-type markers, and the block inside them
# depends on the DSPy version:
# - DSPy 3.4 writes `{"type": "image_url", "image_url": {"url": "data:image/…"}}`,
#   so the base64 body follows a data URI header.
# - DSPy 3.5 writes `{"type": "image", "media_type": "image/png", "data": "…"}`,
#   so the base64 body is the `data` value that follows a raster `media_type`.
#   A remote image has a `url` in place of `data` and holds no bytes.
_RASTER_MIME_RE = "image/(?:" + "|".join(_RASTER_MIMES) + ")"
_BASE64_RE = r"([A-Za-z0-9+/]+=*)"
_DSPY34_DATA_URI_RE = "data:" + _RASTER_MIME_RE + ";base64," + _BASE64_RE
_DSPY35_IMAGE_PART_RE = r'"media_type":\s*"' + _RASTER_MIME_RE + r'",\s*"data":\s*"' + _BASE64_RE + '"'
_DATA_IMAGE_RE = re.compile(_DSPY34_DATA_URI_RE + "|" + _DSPY35_IMAGE_PART_RE)


def _extract_image_bytes(value: str) -> bytes | None:
    """Return the decoded bytes of the first embedded raster image in ``value``,
    or None if there is none or it exceeds the size bound.
    """
    match = _DATA_IMAGE_RE.search(value)
    if match is None:
        return None
    b64 = match.group(1) or match.group(2)
    # Cheap size gate on the encoded text before decoding (base64 is ~4/3 the
    # raw size); the decoded check below is the exact one.
    if len(b64) > (_MAX_DECODE_BYTES // 3) * 4 + 4:
        return None
    try:
        raw = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        return None
    if len(raw) > _MAX_DECODE_BYTES:
        return None
    return raw


def _encode_jpeg_data_uri(img) -> str:
    """Encode an RGB image as a `data:image/jpeg;base64,…` string."""
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=_THUMBNAIL_JPEG_QUALITY, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def image_thumbnail(value: str, budget: int = _DEFAULT_FIELD_BUDGET) -> str | None:
    """Re-encode an oversized inline image as the largest JPEG data URI that fits
    ``budget`` bytes (the caller's field size cap).

    Sizes by BYTES, not pixels: it encodes at the source's native size and, while
    that overflows ``budget`` minus the envelope overhead, halves the longest edge
    and re-encodes until it fits — so an already-small image is returned at full
    resolution and a large one is scaled down just enough. Returns a
    `data:image/jpeg;base64,…` string on success, or None when the value contains
    no raster image, Pillow is unavailable, no size fits the budget, or
    anything fails. Never raises.
    """
    raw = _extract_image_bytes(value)
    if raw is None:
        return None
    limit = budget - _ENVELOPE_HEADROOM
    if limit <= len("data:image/jpeg;base64,"):
        return None
    try:
        from PIL import Image  # optional dependency (cmpnd[images])
    except ImportError:
        return None
    try:
        with Image.open(io.BytesIO(raw)) as opened:
            # Image.open is lazy: it reads only the header (enough for .size),
            # not the pixels. Reject on the declared size BEFORE load() so a
            # small compressed payload that claims a huge bitmap never decodes at
            # full resolution. This is our own strict ceiling; we never touch
            # Pillow's Image.MAX_IMAGE_PIXELS global.
            w, h = opened.size
            if w * h > _MAX_IMAGE_PIXELS:
                return None
            opened.load()
            # JPEG has no alpha: flatten transparency / palette onto white so
            # a PNG/GIF with an alpha channel doesn't fail the encode.
            if opened.mode in ("RGBA", "LA", "P"):
                rgba = opened.convert("RGBA")
                background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                base = Image.alpha_composite(background, rgba).convert("RGB")
            elif opened.mode != "RGB":
                base = opened.convert("RGB")
            else:
                base = opened.copy()
        # Encode at native size; while it overflows the budget, halve the
        # longest edge and re-encode. Returns the first (largest) size that
        # fits — native itself when the image is already small enough.
        best: str | None = None
        edge = max(base.size)
        while edge >= 1:
            candidate = base.copy()
            candidate.thumbnail((edge, edge))  # only ever downscales
            uri = _encode_jpeg_data_uri(candidate)
            if len(uri) <= limit:
                best = uri
                break
            edge //= 2
    except Exception:
        # Any decode/resize/encode failure — corrupt bytes or a header that
        # can't be read, an unsupported sub-format — degrades to no thumbnail.
        # Instrumentation must not break the host program.
        return None
    return best
