"""Image-thumbnail path for oversized image inputs/outputs.

Covers the imaging helper directly and its integration into truncate_field: an
oversized inline image becomes a `_type:"image"` envelope carrying a small
complete thumbnail in `_preview`, while non-images and the Pillow-absent case
fall back to today's `_type:"string"` truncation.
"""

import base64
import io
import json
import os

import pytest

from cmpnd import imaging
from cmpnd.models import _MAX_FIELD_JSON_SIZE, truncate_field

PIL_Image = pytest.importorskip("PIL.Image")


def _data_uri(img, fmt="PNG") -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    mime = "jpeg" if fmt.upper() == "JPEG" else fmt.lower()
    return f"data:image/{mime};base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _noise_image(px: int):
    # Random pixels barely compress, so the encoded data URI reliably clears the
    # 64 KB field cap (a flat image would compress under it).
    return PIL_Image.frombytes("RGB", (px, px), os.urandom(px * px * 3))


def _oversized_png_uri() -> str:
    uri = _data_uri(_noise_image(256))
    assert len(uri) > _MAX_FIELD_JSON_SIZE, "fixture must exceed the field cap"
    return uri


def _decoded_edge(data_uri: str) -> int:
    with PIL_Image.open(io.BytesIO(base64.b64decode(data_uri.split(",", 1)[1]))) as im:
        assert im.format == "JPEG"
        return max(im.size)


def test_thumbnail_is_valid_jpeg_within_budget():
    uri = _oversized_png_uri()
    thumb = imaging.image_thumbnail(uri)
    assert thumb is not None
    assert thumb.startswith("data:image/jpeg;base64,")
    assert len(thumb) <= 65536  # fits the default field budget
    assert len(thumb) < len(uri)  # smaller than the original data URI
    _decoded_edge(thumb)  # decodes to a real JPEG


def test_thumbnail_sizes_to_byte_budget():
    # A smooth gradient compresses predictably yet grows with pixel size, so a
    # bigger byte budget yields a physically larger thumbnail.
    gradient = PIL_Image.linear_gradient("L").convert("RGB").resize((1024, 1024))
    uri = _data_uri(gradient)
    small = imaging.image_thumbnail(uri, budget=8000)
    large = imaging.image_thumbnail(uri, budget=64000)
    assert small is not None and large is not None
    assert len(small) <= 8000
    assert len(large) <= 64000
    # Sizing is byte-driven, not a fixed pixel cap: more budget -> more pixels.
    assert _decoded_edge(large) > _decoded_edge(small)


def test_thumbnail_keeps_native_size_when_it_fits():
    # An image whose JPEG already fits the budget is returned at full resolution,
    # not resized — the scale-down-from-native path handles this for free.
    img = PIL_Image.linear_gradient("L").convert("RGB").resize((96, 96))
    thumb = imaging.image_thumbnail(_data_uri(img), budget=64000)
    assert thumb is not None
    assert _decoded_edge(thumb) == 96


def test_thumbnail_flattens_alpha_png():
    # An RGBA source must not fail the JPEG encode (JPEG has no alpha).
    rgba = PIL_Image.frombytes("RGBA", (256, 256), os.urandom(256 * 256 * 4))
    thumb = imaging.image_thumbnail(_data_uri(rgba))
    assert thumb is not None and thumb.startswith("data:image/jpeg;base64,")


@pytest.mark.parametrize(
    "value",
    [
        "not a data uri at all",
        "data:text/plain;base64,aGVsbG8=",
        "data:image/svg+xml;base64,PHN2Zy8+",  # vector, refused
        "data:image/png,notbase64",  # not a base64 data URI
        "data:image/png;base64,@@@not-base64@@@",
    ],
)
def test_thumbnail_returns_none_for_non_raster_or_garbage(value):
    assert imaging.image_thumbnail(value) is None


def test_thumbnail_refuses_oversized_source(monkeypatch):
    monkeypatch.setattr(imaging, "_MAX_DECODE_BYTES", 1024)
    assert imaging.image_thumbnail(_oversized_png_uri()) is None


def test_thumbnail_pixel_ceiling_rejects_before_decode(monkeypatch):
    # A tiny pixel ceiling must reject a normal 256x256 (65536 px) image: the
    # size is read from the header and checked before any pixel decode.
    monkeypatch.setattr(imaging, "_MAX_IMAGE_PIXELS", 100)
    assert imaging.image_thumbnail(_oversized_png_uri()) is None


def test_thumbnail_never_mutates_pillow_global():
    # The helper enforces its own ceiling and must never touch Pillow's
    # process-global MAX_IMAGE_PIXELS — neither on the success path nor on the
    # reject path — so it can't race concurrent captures.
    before = PIL_Image.MAX_IMAGE_PIXELS
    assert imaging.image_thumbnail(_oversized_png_uri()) is not None
    assert PIL_Image.MAX_IMAGE_PIXELS == before

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(imaging, "_MAX_IMAGE_PIXELS", 100)
        assert imaging.image_thumbnail(_oversized_png_uri()) is None
    assert PIL_Image.MAX_IMAGE_PIXELS == before


def test_thumbnail_none_without_pillow(monkeypatch):
    # Simulate Pillow not installed: make the in-function `from PIL import Image`
    # raise ImportError, so the helper returns None (today's behavior).
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "PIL" or name.startswith("PIL."):
            raise ImportError("simulated: no pillow")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert imaging.image_thumbnail(_oversized_png_uri()) is None


def test_truncate_field_emits_image_envelope():
    uri = _oversized_png_uri()
    result = truncate_field(uri)
    assert result["_truncated"] is True
    assert result["_type"] == "image"
    assert result["_size_chars"] == len(uri)
    assert result["_preview"].startswith("data:image/jpeg;base64,")
    # The whole envelope still fits the field cap (thumbnail is a few KB).
    import json

    assert len(json.dumps(result)) <= _MAX_FIELD_JSON_SIZE


def test_truncate_field_falls_back_to_string_without_thumbnail(monkeypatch):
    # No thumbnail (no Pillow / failure) => today's string truncation, byte-identical.
    monkeypatch.setattr("cmpnd.models.imaging.image_thumbnail", lambda *a, **k: None)
    uri = _oversized_png_uri()
    result = truncate_field(uri)
    assert result["_type"] == "string"
    assert result["_preview"] == uri[:1000]


def test_truncate_field_non_image_string_unchanged():
    result = truncate_field("x" * (_MAX_FIELD_JSON_SIZE + 10))
    assert result["_type"] == "string"
    assert result["_preview"] == "x" * 1000


def _dspy_image_wrapper(data_uri: str) -> str:
    # Mirrors how DSPy serializes a dspy.Image (adapters/types/base_type.py): the
    # data URI is nested inside a JSON image_url block wrapped in custom-type
    # markers, so the captured leaf is NOT a bare data URI.
    import json

    body = json.dumps([{"type": "image_url", "image_url": {"url": data_uri}}])
    return f"<<CUSTOM-TYPE-START-IDENTIFIER>>{body}<<CUSTOM-TYPE-END-IDENTIFIER>>"


def test_thumbnail_extracts_from_dspy_wrapper():
    wrapped = _dspy_image_wrapper(_oversized_png_uri())
    thumb = imaging.image_thumbnail(wrapped)
    assert thumb is not None
    assert thumb.startswith("data:image/jpeg;base64,")


def test_truncate_field_image_envelope_from_dspy_wrapper():
    wrapped = _dspy_image_wrapper(_oversized_png_uri())
    assert len(wrapped) > _MAX_FIELD_JSON_SIZE
    result = truncate_field(wrapped)
    assert result["_type"] == "image"
    assert result["_preview"].startswith("data:image/jpeg;base64,")
    assert result["_size_chars"] == len(wrapped)


def _dspy35_image_block(media_type: str, **source) -> str:
    # Mirrors how DSPy 3.5 serializes a dspy.Image: an lm15 image part with the
    # media type and the base64 body in separate fields, so the captured leaf
    # holds no data URI.
    body = json.dumps([{"type": "image", "media_type": media_type, **source}])
    return f"<<CUSTOM-TYPE-START-IDENTIFIER>>{body}<<CUSTOM-TYPE-END-IDENTIFIER>>"


def _dspy35_image_wrapper(data_uri: str) -> str:
    header, b64 = data_uri.split(",", 1)
    return _dspy35_image_block(header[len("data:") : -len(";base64")], data=b64)


def test_thumbnail_extracts_from_dspy35_image_part():
    wrapped = _dspy35_image_wrapper(_oversized_png_uri())
    thumb = imaging.image_thumbnail(wrapped)
    assert thumb is not None
    assert thumb.startswith("data:image/jpeg;base64,")


def test_truncate_field_image_envelope_from_dspy35_image_part():
    wrapped = _dspy35_image_wrapper(_oversized_png_uri())
    assert len(wrapped) > _MAX_FIELD_JSON_SIZE
    result = truncate_field(wrapped)
    assert result["_type"] == "image"
    assert result["_preview"].startswith("data:image/jpeg;base64,")
    assert result["_size_chars"] == len(wrapped)


@pytest.mark.parametrize(
    "value",
    [
        _dspy35_image_block("image/png", url="https://example.com/a.png"),
        _dspy35_image_block("image/svg+xml", data=base64.b64encode(b"<svg/>" * 20).decode()),
        _dspy35_image_block("image/png", data="!!!not-base64!!!"),
    ],
)
def test_thumbnail_returns_none_for_dspy35_part_without_raster_bytes(value):
    assert imaging.image_thumbnail(value) is None


def test_image_envelope_truncated_again_stays_one_layer():
    # A second pass over an image envelope re-thumbnails its _preview in
    # place and keeps the original _size_chars, instead of wrapping the envelope.
    uri = _data_uri(_noise_image(400))
    first = truncate_field(uri)
    assert first["_type"] == "image"
    budget = len(first["_preview"]) // 2
    second = truncate_field(first, budget)
    assert second.keys() == first.keys()
    assert second["_type"] == "image"
    assert second["_size_chars"] == len(uri)
    assert second["_preview"].startswith("data:image/jpeg;base64,")
    assert _decoded_edge(second["_preview"]) < _decoded_edge(first["_preview"])
    assert len(json.dumps(second)) <= budget
