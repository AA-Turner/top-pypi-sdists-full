"""Optional OCR text extraction from images.

Uses pytesseract (Apache 2.0) + Pillow (HPND/MIT-compatible).
Gracefully returns empty string if Tesseract is not installed.
"""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)

# §9.20 — PIL decompression-bomb ceiling for UNTRUSTED images (ingested files,
# channel media). PIL raises DecompressionBombError above 2x this, and every
# Image.open here is inside a try/except that degrades gracefully — so a bomb
# image fails the OCR probe rather than allocating gigabytes. 64 MP is generous
# for a real photo/scan (a 8000x8000 image is 64 MP) while bounding the worst
# case. PIL imports are lazy (Pillow is optional), so the cap is set at each
# import site via _harden_pil rather than once at module load.
_MAX_IMAGE_PIXELS = 64_000_000


def _harden_pil(image_module: object) -> None:
    """Set PIL's decompression-bomb ceiling on the given ``PIL.Image`` module."""
    try:
        image_module.MAX_IMAGE_PIXELS = _MAX_IMAGE_PIXELS  # type: ignore[attr-defined]
    except Exception:
        pass


def _harden_pytesseract_windows() -> None:
    """Force CREATE_NO_WINDOW on every tesseract.exe pytesseract spawns.

    pytesseract hides the window for ``image_to_string`` (via ``subprocess_args``
    → SW_HIDE) but NOT for ``get_tesseract_version`` / ``get_languages`` (plain
    ``subprocess.check_output`` / ``subprocess.run``). And SW_HIDE alone still
    flashes a console on some Windows builds when the parent is ``pythonw.exe``
    (no inherited console) — the headless daemon case. Wrapping pytesseract's
    module-level ``subprocess`` reference so every run/check_output/Popen gets
    ``CREATE_NO_WINDOW`` eliminates the per-OCR console flash. No-op on POSIX,
    if pytesseract is absent, or if already patched. Idempotent + never raises.
    """
    import sys
    if sys.platform != "win32":
        return
    try:
        import subprocess as _sp

        import pytesseract.pytesseract as _pt

        from agntspace.infra.process_flags import no_window_kwargs

        flag = no_window_kwargs().get("creationflags", 0)
        if not flag or getattr(getattr(_pt, "subprocess", None), "_agnt_no_window", False):
            return

        class _NoWindowSubprocess:
            """Delegates to the real subprocess module but ORs CREATE_NO_WINDOW
            into creationflags for the three spawn entry points pytesseract uses."""

            _agnt_no_window = True

            def __getattr__(self, name):  # STDOUT / DEVNULL / PIPE / STARTUPINFO / …
                return getattr(_sp, name)

            @staticmethod
            def _mix(kw: dict) -> dict:
                kw["creationflags"] = kw.get("creationflags", 0) | flag
                return kw

            def run(self, *a, **k):
                return _sp.run(*a, **self._mix(k))

            def check_output(self, *a, **k):
                return _sp.check_output(*a, **self._mix(k))

            def Popen(self, *a, **k):
                return _sp.Popen(*a, **self._mix(k))

        _pt.subprocess = _NoWindowSubprocess()
    except Exception:
        log.debug("could not harden pytesseract subprocess flags", exc_info=True)


_harden_pytesseract_windows()

_TESSERACT_AVAILABLE: bool | None = None


def _check_tesseract() -> bool:
    """Check once whether Tesseract is installed and reachable."""
    global _TESSERACT_AVAILABLE
    if _TESSERACT_AVAILABLE is not None:
        return _TESSERACT_AVAILABLE

    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        _TESSERACT_AVAILABLE = True
        log.info("Tesseract OCR available: %s", pytesseract.get_tesseract_version())
    except Exception:
        _TESSERACT_AVAILABLE = False
        log.debug("Tesseract OCR not available — OCR will be skipped")
    return _TESSERACT_AVAILABLE


def available_langs() -> list[str]:
    """Installed Tesseract language packs (e.g. ``["eng", "swe", "osd"]``).

    Empty list when Tesseract is unavailable or the query fails. Lets callers
    request a language only when its traineddata is actually present —
    degrading to the default model (eng) instead of triggering a
    missing-language error. Never raises.
    """
    if not _check_tesseract():
        return []
    try:
        import pytesseract

        return list(pytesseract.get_languages(config=""))
    except Exception:
        log.debug("Could not enumerate Tesseract languages", exc_info=True)
        return []


def _ocr_text_score(img, lang: str | None) -> int:
    """Sum of word confidences (>= 50) Tesseract finds in ``img`` — a proxy for
    "how much legible text is here". Higher = more readable. 0 on any failure.
    """
    try:
        import pytesseract

        data = (
            pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
            if lang
            else pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        )
    except Exception:
        try:
            import pytesseract

            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        except Exception:
            return 0
    total = 0
    for word, conf in zip(data.get("text", []), data.get("conf", []), strict=False):
        if not str(word).strip():
            continue
        c = str(conf).lstrip("-")
        if c.isdigit() and int(conf) >= 50:
            total += int(conf)
    return total


def detect_rotation_by_ocr(
    image_or_path, *, min_gain: float = 1.5, downscale: int = 1000, lang: str | None = None,
) -> int:
    """Best upright rotation in ``{0, 90, 180, 270}`` (degrees CLOCKWISE), found
    by OCR-scoring each rotation and picking the most legible.

    Returns a non-zero angle ONLY when rotating clearly beats leaving the image
    as-is (``best_score >= rot0_score * min_gain``), so an already-upright
    receipt is never rotated. Returns ``0`` when Tesseract is unavailable or no
    rotation wins. Probes on a downscaled copy for speed. Never raises.

    More robust than Tesseract's OSD, which fails on a small receipt inside a
    larger photo (returns rotate=0 even when the receipt is clearly sideways) —
    OCR-scoring the 4 cardinal rotations is unambiguous in that case.
    """
    if not _check_tesseract():
        return 0
    try:
        from PIL import Image

        _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
        img = image_or_path
        if not hasattr(img, "size"):
            img = Image.open(image_or_path)
        if lang is None:
            installed = set(available_langs())
            lang = "+".join(lg for lg in ("eng",) if lg in installed) or None
        probe = img
        if downscale and max(img.size) > downscale:
            r = downscale / max(img.size)
            probe = img.resize((max(1, round(img.size[0] * r)), max(1, round(img.size[1] * r))))
        scores = {
            ang: _ocr_text_score(probe.rotate(-ang, expand=True) if ang else probe, lang)
            for ang in (0, 90, 180, 270)
        }
    except Exception:
        log.debug("OCR rotation probe failed", exc_info=True)
        return 0
    best = max(scores, key=lambda a: scores[a])
    base = scores.get(0, 0)
    if best != 0 and scores[best] > 0 and scores[best] >= max(1, base) * min_gain:
        log.info("orientation: rotate %d (scores %s)", best, scores)
        return best
    return 0


def normalized_image_bytes(
    image_path: Path, *, enabled: bool = True, min_gain: float = 1.5, lang: str | None = None,
) -> tuple[bytes, str] | None:
    """Return ``(jpeg_bytes, "image/jpeg")`` for the image rotated UPRIGHT, or
    ``None`` when no correction was made or possible.

    Two corrections, in order: (1) EXIF orientation (a phone photo saved with a
    rotation tag), (2) content rotation via OCR-scoring (a receipt simply laid
    sideways for the photo — no EXIF tag). Best-effort: missing Pillow /
    Tesseract, an unreadable image, or an already-upright image all return
    ``None`` so the caller keeps the original bytes. Never raises — orientation
    correction must never break extraction.
    """
    if not enabled:
        return None
    try:
        import io

        from PIL import Image, ImageOps
    except Exception:
        return None
    _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
    try:
        img = Image.open(image_path)
        img.load()
    except Exception:
        log.debug("orientation: cannot open %s", image_path, exc_info=True)
        return None

    changed = False
    # 1. EXIF orientation — corrects phone photos saved with a rotation tag.
    try:
        before = img.size
        img = ImageOps.exif_transpose(img)
        if img.size != before:
            changed = True
    except Exception:
        log.debug("orientation: exif_transpose failed", exc_info=True)

    # 2. Content-based rotation — a receipt photographed sideways has no EXIF
    # tag; OCR-score the 4 cardinal rotations and rotate to the most legible.
    angle = detect_rotation_by_ocr(img, min_gain=min_gain, lang=lang)
    if angle:
        try:
            # `angle` is the CLOCKWISE correction; PIL rotates CCW for a
            # positive angle, so negate. expand=True keeps the whole image.
            img = img.rotate(-angle, expand=True)
            changed = True
        except Exception:
            log.debug("orientation: rotate failed", exc_info=True)

    if not changed:
        return None
    try:
        out = img if img.mode in ("RGB", "L") else img.convert("RGB")
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=92)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        log.debug("orientation: re-encode failed", exc_info=True)
        return None


def multi_zoom_lines(
    image_path: Path,
    *,
    zooms: tuple[int, ...] = (1, 2),
    lang: str | None = None,
) -> list[str]:
    """OCR lines at several zoom factors, flattened to uppercase alphanumerics.

    Used to build the pool of strings that were ACTUALLY read off the paper, so
    an identifier the model emitted can be checked against evidence rather than
    trusted on confidence alone.

    Multiple zooms because no single one wins: measured on a real invoice, the
    first article code came out exact only at 2x and the second only at 1x —
    each zoom trades character separation against noise differently. Flattening
    (dropping spaces and punctuation) matters just as much: Tesseract renders
    one printed code as ``CMP3855411 ANOD``, and any tokenizer that splits on
    whitespace loses the very string it was looking for.

    Returns lines of length >= 8 only (shorter ones are noise for identifier
    matching). Never raises — an unavailable Tesseract yields ``[]``.
    """
    if not _check_tesseract():
        return []
    out: list[str] = []
    try:
        import re

        import pytesseract
        from PIL import Image

        _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
        base = Image.open(image_path)
        if base.mode not in ("RGB", "L"):
            base = base.convert("RGB")
        for z in zooms:
            try:
                factor = max(1, int(z))
                img = (
                    base if factor == 1
                    else base.resize(
                        (base.width * factor, base.height * factor), Image.LANCZOS,
                    )
                )
                text = (
                    pytesseract.image_to_string(img, lang=lang)
                    if lang
                    else pytesseract.image_to_string(img)
                )
            except Exception:
                log.debug("multi_zoom_lines: zoom %s failed", z, exc_info=True)
                continue
            for line in text.splitlines():
                flat = re.sub(r"[^0-9A-Z]", "", line.upper())
                if len(flat) >= 8:
                    out.append(flat)
    except Exception:
        log.debug("multi_zoom_lines failed for %s", image_path, exc_info=True)
    return out


def upscaled_image_bytes(
    image_bytes: bytes, *, below_px: int, max_upscale: int = 2, quality: int = 92,
) -> tuple[bytes, str] | None:
    """Return ``(jpeg_bytes, "image/jpeg")`` upscaled for a VISION model, or
    ``None`` when the image is already big enough (or anything fails).

    Same principle as ``_upscale_for_ocr`` and the same measured motivation, one
    consumer along: a vision model tiles an image into fixed-size patches, so
    fine print on a small-format capture falls below the patch resolution and
    the model reads whatever IS legible — typically the large stylized logo —
    then reports it with full confidence. Giving the model the same pixels at a
    larger size does not add information; it makes the information already
    there resolvable.

    Separate knob from the OCR path on purpose: upscaling the vision payload
    costs image tokens on every call, so the default factor is deliberately
    smaller than OCR's. Never raises — a failure returns ``None`` and the
    caller keeps the original bytes.
    """
    if below_px <= 0 or max_upscale <= 1:
        return None
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        long_side = max(img.size)
        if long_side <= 0 or long_side >= below_px:
            return None
        factor = min(int(max_upscale), -(-below_px // long_side))
        if factor <= 1:
            return None
        w, h = img.size
        out = img.resize((w * factor, h * factor), Image.LANCZOS)
        if out.mode not in ("RGB", "L"):
            out = out.convert("RGB")
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=quality)
        log.info(
            "vision upscale %dx (%dx%d -> %dx%d) — long side below %d px",
            factor, w, h, w * factor, h * factor, below_px,
        )
        return buf.getvalue(), "image/jpeg"
    except Exception:
        log.debug("vision upscale failed — sending original bytes", exc_info=True)
        return None


def image_size(image_bytes: bytes) -> tuple[int, int] | None:
    """``(width, height)`` of the image, or ``None`` when Pillow is
    unavailable or the bytes don't decode. Pure probe — never raises, never
    loads the full pixel data (PIL reads dimensions from the header).
    """
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            w, h = img.size
        if w <= 0 or h <= 0:
            return None
        return w, h
    except Exception:
        log.debug("image_size probe failed", exc_info=True)
        return None


def confident_word_boxes(
    image_bytes: bytes, *, lang: str | None = None, min_conf: float = 60.0,
    upscale_below_px: int = 1600, max_upscale: int = 4,
) -> list[tuple[int, int, int, int]] | None:
    """Bounding boxes of every word Tesseract read with confidence ≥
    ``min_conf``, in ORIGINAL pixel coordinates.

    Returns ``None`` when OCR could not run at all (no Tesseract, no Pillow,
    undecodable bytes) — deliberately distinct from ``[]``, which means OCR ran
    and found no confident text. Callers treat the two differently: ``None`` is
    "no evidence either way", ``[]`` is "evidence of absence". Never raises.

    Upscales small captures before reading, on the same measured grounds as
    ``extract_text``: below ~1600px fine print does not get MISREAD, it is
    simply absent from the transcript. That matters more here than it does for
    grounding, because these boxes decide a CROP — and the invariant protecting
    the crop ("never exclude a word that was read") cannot protect a word that
    was never resolved. Reading at 1x on a small photo is how the fine print at
    a receipt's margin gets cropped away by a box that looks perfectly sane.

    Boxes are mapped back to ORIGINAL coordinates, rounding outward so the
    round-trip can only ever grow a box, never shave one.
    """
    if not _check_tesseract():
        return None
    try:
        import io

        import pytesseract
        from PIL import Image

        _harden_pil(Image)
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        probe = img.convert("L")
        w0 = probe.size[0]
        probe = _upscale_for_ocr(
            probe, Image, upscale_below_px=upscale_below_px,
            max_upscale=max_upscale,
        )
        factor = max(1, probe.size[0] // w0) if w0 else 1
        data = (
            pytesseract.image_to_data(
                probe, lang=lang, output_type=pytesseract.Output.DICT,
            )
            if lang
            else pytesseract.image_to_data(
                probe, output_type=pytesseract.Output.DICT,
            )
        )
    except Exception:
        log.debug("word-box OCR failed", exc_info=True)
        return None
    boxes: list[tuple[int, int, int, int]] = []
    try:
        texts = data.get("text") or []
        for i, raw in enumerate(texts):
            if not str(raw or "").strip():
                continue
            try:
                conf = float(data["conf"][i])
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            if conf < min_conf:
                continue
            try:
                x, y = int(data["left"][i]), int(data["top"][i])
                w, h = int(data["width"][i]), int(data["height"][i])
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            if w <= 0 or h <= 0:
                continue
            if factor > 1:
                # Floor the near edges, ceil the far ones: the round-trip may
                # only grow a box. A box that shrank here would silently
                # un-protect the very pixels the upscale existed to resolve.
                boxes.append((
                    x // factor, y // factor,
                    -(-(x + w) // factor), -(-(y + h) // factor),
                ))
            else:
                boxes.append((x, y, x + w, y + h))
    except Exception:
        log.debug("word-box parse failed", exc_info=True)
        return None
    return boxes


def words_with_boxes(
    image_bytes: bytes, *, lang: str | None = None, min_conf: float = 50.0,
    upscale_below_px: int = 1600, max_upscale: int = 3,
) -> list[dict[str, object]] | None:
    """Every word Tesseract read with confidence at least ``min_conf``, with
    its text, confidence, line key and box in ORIGINAL pixel coordinates
    (``x0, y0, x1, y1``), in reading order.

    ``None`` when OCR could not run (no Tesseract, no Pillow, undecodable
    bytes), distinct from ``[]`` (OCR ran and read nothing), as in
    :func:`confident_word_boxes`. The line key (block, paragraph, line) lets a
    caller rebuild lines, so a pattern spanning several words (a phone number
    with spaces) can be matched. Never raises. Used by the video privacy
    review (VID1-16), which needs WHAT was read as well as where.
    """
    if not _check_tesseract():
        return None
    try:
        import io

        import pytesseract
        from PIL import Image

        _harden_pil(Image)
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        probe = img.convert("L")
        w0 = probe.size[0]
        probe = _upscale_for_ocr(probe, Image, upscale_below_px=upscale_below_px, max_upscale=max_upscale)
        factor = max(1, probe.size[0] // w0) if w0 else 1
        kwargs = {"output_type": pytesseract.Output.DICT}
        if lang:
            kwargs["lang"] = lang
        data = pytesseract.image_to_data(probe, **kwargs)
    except Exception:
        log.debug("word OCR failed", exc_info=True)
        return None
    words: list[dict[str, object]] = []
    try:
        for i, raw in enumerate(data.get("text") or []):
            text = str(raw or "").strip()
            if not text:
                continue
            try:
                conf = float(data["conf"][i])
                x, y = int(data["left"][i]), int(data["top"][i])
                w, h = int(data["width"][i]), int(data["height"][i])
                line = (int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i]))
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            if conf < min_conf or w <= 0 or h <= 0:
                continue
            words.append({"text": text, "conf": conf, "line": line,
                          "box": (x // factor, y // factor, -(-(x + w) // factor), -(-(y + h) // factor))})
    except Exception:
        log.debug("word OCR parse failed", exc_info=True)
        return None
    return words


def detect_document_region(
    image_bytes: bytes, *, probe_px: int = 400, margin_ratio: float = 0.03,
    min_area_ratio: float = 0.10, max_area_ratio: float = 0.88,
    text_lang: str | None = None, text_min_conf: float = 60.0,
    text_min_words: int = 12,
) -> tuple[int, int, int, int] | None:
    """Bounding box ``(left, top, right, bottom)`` of the document in a photo,
    in ORIGINAL pixel coordinates — or ``None`` when there is nothing confident
    to crop to.

    A receipt photographed on a desk wastes most of the frame on background.
    Measured on the real 2026-08-04 Stora Coop capture: the image is 720x1280
    (aspect 1.78, below any sane "this is a long receipt" threshold) while the
    RECEIPT inside it is roughly 240x1200 — aspect 5:1, with two thirds of the
    frame spent on desk, cables and a keyboard. Sending that whole frame to a
    vision model spends most of the patch grid on background, and banding it
    bands the desk.

    **Primary signal: where the TEXT is** (2026-08-05). The box is the union of
    every word Tesseract reads at confidence ≥ ``text_min_conf``, which is a
    direct measurement of the thing we must not cut. It replaced a
    brightness-profile heuristic that inverted on a light background and
    silently destroyed receipts — see the fallback's docstring below for the
    measured failure. The union is deliberately over-inclusive (a newspaper
    lying beside the receipt joins the box): erring wide degrades toward "don't
    crop", which costs nothing, while erring narrow destroys data.

    **Fallback: the brightness profile**, used only when OCR cannot run at all
    (no Tesseract) or reads fewer than ``text_min_words`` words. Grayscale,
    downscale to a probe, threshold midway between the darkest and brightest
    rows/columns, take the LONGEST CONTIGUOUS bright run of columns and of
    rows. It carries a hard invariant it did not have before: **it may never
    exclude a word Tesseract actually read.** When it does, this returns
    ``None`` rather than a box that cuts through text.

    Why the brightness profile could not stay primary: mean brightness selects
    for BLANK, and a document is by definition the part with ink on it. A
    receipt's own printed rows LOWER the mean of every column crossing them, so
    on a light background (the real 2026-08-05 Erlandsons Brygga capture — a
    receipt on a white textured rug) the "brightest contiguous run" locks onto
    the rug and rejects the receipt. It returned ``(0, 0, 280, 921)`` on a
    720x1280 frame whose receipt spans x≈158-479: a 28% region — inside the
    area guards, so nothing caught it — that sliced the receipt lengthwise,
    discarding the entire amount column and cutting every description mid-word.
    The vision model then read the mutilated crop faithfully and produced
    ``HANG`` / ``12MM`` / ``LASK`` with no amounts at all. The area guards
    cannot catch this class: a plausibly-sized box in the wrong PLACE passes
    every ratio test. Only the text itself knows where the text is.

    Returns ``None`` (crop nothing) whenever the result is not clearly a win:
    no Pillow, undecodable bytes, a region larger than ``max_area_ratio``
    (nothing meaningful to remove) or smaller than ``min_area_ratio`` (almost
    certainly a misdetection — cropping there would DESTROY the receipt, which
    is far worse than not cropping). Never raises.

    The ``min_area_ratio`` floor is MEASURED, not guessed: the real Coop
    receipt's strip is 32% of its frame, while a phone screenshot of a website
    (the other file quarantined the same day) yields a spurious 5% patch off
    in one corner. 10% keeps the former and rejects the latter. The asymmetry
    is deliberate — declining to crop costs nothing, so every uncertain case
    must decline.
    """
    if not 0 <= margin_ratio < 0.25 or probe_px < 32:
        return None
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)

    # ── Primary: the union of confidently-read words ──────────────────────
    words = confident_word_boxes(
        image_bytes, lang=text_lang, min_conf=text_min_conf,
    )
    try:
        probe_img = Image.open(io.BytesIO(image_bytes))
        probe_img.load()
        fw, fh = probe_img.size
    except Exception:
        return None
    if fw <= 0 or fh <= 0:
        return None

    def _finalize(
        left: int, top: int, right: int, bottom: int,
    ) -> tuple[int, int, int, int] | None:
        mw, mh = int(fw * margin_ratio), int(fh * margin_ratio)
        left = max(0, left - mw)
        top = max(0, top - mh)
        right = min(fw, right + mw)
        bottom = min(fh, bottom + mh)
        if right - left < 8 or bottom - top < 8:
            return None
        ratio = ((right - left) * (bottom - top)) / float(fw * fh)
        if ratio > max_area_ratio or ratio < min_area_ratio:
            return None
        return left, top, right, bottom

    if words is not None and len(words) >= text_min_words:
        left = min(b[0] for b in words)
        top = min(b[1] for b in words)
        right = max(b[2] for b in words)
        bottom = max(b[3] for b in words)
        box = _finalize(left, top, right, bottom)
        if box is not None:
            log.info(
                "document region (text) %dx%d at (%d,%d) in %dx%d frame "
                "(%d words >= conf %.0f)",
                box[2] - box[0], box[3] - box[1], box[0], box[1], fw, fh,
                len(words), text_min_conf,
            )
        return box

    # ── Fallback: brightness profile, never allowed to cut through text ───
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        w0, h0 = img.size
        if w0 <= 0 or h0 <= 0:
            return None
        probe = img.convert("L")
        scale = max(w0, h0) / float(probe_px)
        if scale > 1:
            probe = probe.resize(
                (max(1, int(w0 / scale)), max(1, int(h0 / scale))),
                Image.BILINEAR,
            )
        pw, ph = probe.size
        if pw < 8 or ph < 8:
            return None
        # ``tobytes()`` on an "L" image is exactly one byte per pixel in
        # row-major order — NOT ``getdata()``, which Pillow deprecated (removal
        # in 14) and which therefore raises under this repo's
        # warnings-as-errors test config, where the broad except below would
        # have turned it into a silent "no crop found".
        px = probe.tobytes()
        rows = [
            sum(px[y * pw:(y + 1) * pw]) / pw
            for y in range(ph)
        ]
        cols = [
            sum(px[y * pw + x] for y in range(ph)) / ph
            for x in range(pw)
        ]

        def _longest_bright_run(values: list[float]) -> tuple[int, int] | None:
            lo, hi = min(values), max(values)
            if hi - lo < 25:  # flat — no document/background separation
                return None
            cut = (lo + hi) / 2.0
            best = cur_start = None
            best_len = 0
            for i, v in enumerate(values):
                if v >= cut:
                    if cur_start is None:
                        cur_start = i
                    if i - cur_start + 1 > best_len:
                        best_len = i - cur_start + 1
                        best = (cur_start, i)
                else:
                    cur_start = None
            return best

        col_run = _longest_bright_run(cols)
        row_run = _longest_bright_run(rows)
        if col_run is None or row_run is None:
            return None
        left = int(col_run[0] * scale) if scale > 1 else col_run[0]
        right = int((col_run[1] + 1) * scale) if scale > 1 else col_run[1] + 1
        top = int(row_run[0] * scale) if scale > 1 else row_run[0]
        bottom = int((row_run[1] + 1) * scale) if scale > 1 else row_run[1] + 1
        box = _finalize(left, top, right, bottom)
        if box is None:
            return None
        # The invariant that makes the brightness heuristic safe to keep: a
        # box that excludes text Tesseract actually READ is a box cutting
        # through the document. Decline instead — not cropping costs nothing,
        # and this is precisely the failure that shipped a receipt with its
        # amount column sliced off. Only enforced when OCR ran at all (`words
        # is not None`); with no evidence there is nothing to contradict.
        if words:
            escaped = [
                b for b in words
                if b[0] < box[0] or b[1] < box[1]
                or b[2] > box[2] or b[3] > box[3]
            ]
            if escaped:
                log.info(
                    "declining brightness crop %s — it would cut off %d of %d "
                    "OCR-attested words",
                    box, len(escaped), len(words),
                )
                return None
        log.info(
            "document region (brightness) %dx%d at (%d,%d) in %dx%d frame",
            box[2] - box[0], box[3] - box[1], box[0], box[1], w0, h0,
        )
        return box
    except Exception:
        log.debug("document-region detection failed", exc_info=True)
        return None


def oriented_document_bytes(
    image_bytes: bytes, *, min_gain: float = 1.5, quality: int = 92,
) -> tuple[bytes, str] | None:
    """Re-orient an ALREADY-CROPPED document upright, or ``None`` when it is
    already upright (or anything fails). Never raises.

    Distinct from ``normalized_image_bytes``, which orients the whole PHOTO.
    That runs before cropping and scores a frame that is mostly background at
    a 1000px probe, so a receipt whose text is sideways inside a large,
    bright, low-contrast scene can score ~0 in EVERY rotation and be left
    alone. Measured on the real 2026-08-05 landscape capture: the frame-level
    pass returned "unchanged" while the receipt's text ran sideways, and the
    per-band reads then returned discount rows only.

    Scoring the CROP instead is a far better signal — it is nearly all
    document — so this runs after ``detect_document_region`` and rotates the
    receipt upright before it is banded. Text direction is what a vision model
    is most sensitive to, and each band inherits the corrected orientation.
    """
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        angle = detect_rotation_by_ocr(img, min_gain=min_gain)
        if not angle:
            return None
        out = img.rotate(-angle, expand=True)
        if out.mode not in ("RGB", "L"):
            out = out.convert("RGB")
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=quality)
        log.info(
            "document re-oriented %d deg after crop (%dx%d -> %dx%d)",
            angle, img.width, img.height, out.width, out.height,
        )
        return buf.getvalue(), "image/jpeg"
    except Exception:
        log.debug("document re-orientation skipped", exc_info=True)
        return None


def cropped_image_bytes(
    image_bytes: bytes, box: tuple[int, int, int, int], *, quality: int = 92,
) -> tuple[bytes, str] | None:
    """Crop to ``box`` and return ``(jpeg_bytes, "image/jpeg")``, or ``None``
    on any failure (caller keeps the original bytes). Never raises."""
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        out = img.crop(box)
        if out.mode not in ("RGB", "L"):
            out = out.convert("RGB")
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=quality)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        log.debug("crop failed — keeping original bytes", exc_info=True)
        return None


def band_image_bytes(
    image_bytes: bytes,
    *,
    band_aspect: float = 1.35,
    overlap_ratio: float = 0.14,
    max_bands: int = 6,
    quality: int = 92,
) -> list[tuple[bytes, str]] | None:
    """Slice a TALL receipt image into overlapping horizontal bands, top to
    bottom. Returns ``[(jpeg_bytes, "image/jpeg"), ...]`` or ``None`` when
    Pillow is unavailable, the bytes don't decode, or the image doesn't need
    banding (fewer than 2 bands at the target geometry).

    Why bands: a vision model tiles the payload into fixed-size patches, so a
    long receipt sent whole gives every text line a sliver of patch
    resolution — the model reads the logo and refuses (or hallucinates) the
    items. Cropping restores per-line resolution using pixels that already
    exist; each band can then also clear the vision-upscale threshold that a
    full tall image never would.

    Geometry: each band's height ≈ ``width × band_aspect`` (roughly square-ish
    payloads, which vision patch grids handle best), consecutive bands share
    ``overlap_ratio`` of a band's height so a row cut at one band's bottom
    edge appears whole at the next band's top. Band count is capped at
    ``max_bands`` by growing the band height — coverage is never sacrificed.
    Never raises; any failure returns ``None`` and the caller falls back to
    the single-shot path.

    **Cuts along whichever axis is LONGER.** A receipt is a strip regardless
    of how it ended up lying in the frame, and it routinely ends up sideways:
    the auto-orientation step rotated the real 2026-08-04 Stora Coop capture
    90°, turning its vertical strip into a 1116x262 horizontal one. A
    height-only implementation silently does nothing there — which is exactly
    the receipt this function exists for. Bands are returned in reading order
    along that axis (top→bottom, or left→right when the strip is horizontal).
    """
    if band_aspect <= 0 or max_bands < 2 or not 0 <= overlap_ratio < 0.5:
        return None
    try:
        import io

        from PIL import Image
    except Exception:
        return None
    _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        w, h = img.size
        if w <= 0 or h <= 0:
            return None
        # Cut along the LONGER axis — a receipt strip is a strip whichever way
        # it lies (see the note above about the rotated Stora Coop capture).
        vertical = h >= w
        long_dim, short_dim = (h, w) if vertical else (w, h)
        target_band_len = short_dim * band_aspect
        # Already coverable by ONE band at the target geometry → no banding.
        # This is the primitive's own guard against a square/normal-photo
        # input; the CALLER's elongation + OCR-line thresholds decide whether
        # a receipt is long enough to be worth the extra calls.
        if long_dim <= target_band_len:
            return None
        # Smallest n (2..max_bands) whose exact-coverage band length fits the
        # target: n bands covering long_dim with pairwise overlap f·band_len
        # satisfy n·band_len − (n−1)·f·band_len = long_dim.
        n = 0
        band_len = 0.0
        for cand in range(2, max_bands + 1):
            cand_len = long_dim / (cand - (cand - 1) * overlap_ratio)
            if cand_len <= target_band_len or cand == max_bands:
                n, band_len = cand, cand_len
                break
        if n < 2:
            return None
        if band_len >= long_dim:
            return None  # degenerate — the "bands" would each be the image
        step = band_len * (1 - overlap_ratio)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        out: list[tuple[bytes, str]] = []
        for i in range(n):
            start = int(round(i * step))
            end = (
                long_dim if i == n - 1
                else min(long_dim, int(round(i * step + band_len)))
            )
            if end - start < 8:  # unusably thin sliver — geometry went wrong
                return None
            box = (0, start, w, end) if vertical else (start, 0, end, h)
            band = img.crop(box)
            buf = io.BytesIO()
            band.save(buf, format="JPEG", quality=quality)
            out.append((buf.getvalue(), "image/jpeg"))
        log.info(
            "banded %dx%d receipt into %d %s bands of ~%dpx (overlap %.0f%%)",
            w, h, n, "vertical" if vertical else "horizontal",
            int(band_len), overlap_ratio * 100,
        )
        return out
    except Exception:
        log.debug("band_image_bytes failed — single-shot fallback", exc_info=True)
        return None


def _upscale_for_ocr(
    img: object, image_module: object, *, upscale_below_px: int, max_upscale: int,
) -> object:
    """LANCZOS-upscale a small image so fine print clears Tesseract's floor.

    Integer factors only (the resample is sharper on whole multiples), capped
    by ``max_upscale`` and skipped entirely for images already at or above
    ``upscale_below_px``. Pure sizing decision — never raises; on any failure
    the original image is returned so OCR still runs at native scale.
    """
    try:
        if upscale_below_px <= 0 or max_upscale <= 1:
            return img
        long_side = max(img.size)  # type: ignore[attr-defined]
        if long_side <= 0 or long_side >= upscale_below_px:
            return img
        factor = min(int(max_upscale), -(-upscale_below_px // long_side))
        if factor <= 1:
            return img
        w, h = img.size  # type: ignore[attr-defined]
        resized = img.resize(  # type: ignore[attr-defined]
            (w * factor, h * factor), image_module.LANCZOS,  # type: ignore[attr-defined]
        )
        log.info(
            "OCR upscale %dx (%dx%d -> %dx%d) — long side below %d px",
            factor, w, h, w * factor, h * factor, upscale_below_px,
        )
        return resized
    except Exception:
        log.debug("OCR upscale failed — using native resolution", exc_info=True)
        return img


def extract_text(
    image_path: Path,
    *,
    lang: str | None = None,
    upscale_below_px: int = 0,
    max_upscale: int = 4,
) -> str:
    """Extract text from an image file using Tesseract OCR.

    ``lang`` — optional Tesseract language spec (e.g. ``"swe"`` or
    ``"swe+eng"``). When the requested pack isn't installed Tesseract raises;
    we retry ONCE with the default model so a missing ``swe`` pack degrades to
    ``eng`` rather than returning nothing. ``None`` → Tesseract's default.

    ``upscale_below_px`` — when > 0 and the image's long side is smaller than
    this, LANCZOS-upscale before OCR (integer factor, capped by
    ``max_upscale``). Small-format captures — a messaging app's compressed
    photo, a downscaled scan — put fine print BELOW Tesseract's resolution
    floor, and it is silently dropped rather than misread. Measured on a real
    720x1280 invoice: at 1x the transcript contained neither the vendor's legal
    name, its web domain, nor a single correct article code; at 2x all three
    appeared. Upscaling adds no information — it makes the information already
    in the pixels resolvable. 0 (default) = never upscale.

    Returns extracted text, or empty string if OCR is unavailable or fails.
    """
    if not _check_tesseract():
        return ""

    try:
        import pytesseract
        from PIL import Image

        _harden_pil(Image)  # §9.20: decompression-bomb cap on untrusted images
        img = Image.open(image_path)

        # Convert to RGB if needed (RGBA, palette, etc.)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        img = _upscale_for_ocr(
            img, Image, upscale_below_px=upscale_below_px, max_upscale=max_upscale,
        )

        try:
            text = (
                pytesseract.image_to_string(img, lang=lang)
                if lang
                else pytesseract.image_to_string(img)
            ).strip()
        except Exception as lang_exc:
            # Most common cause: the requested language pack isn't installed.
            # Retry with the default model so the caller still gets usable
            # text. Only retry when a lang was specified — otherwise re-raise
            # to the outer handler (a default-model failure is a real error).
            if not lang:
                raise
            log.info(
                "OCR lang %r unavailable for %s (%s) — retrying with default model",
                lang, image_path.name, lang_exc,
            )
            text = pytesseract.image_to_string(img).strip()

        if text:
            log.info("OCR extracted %d chars from %s", len(text), image_path.name)
        return text
    except Exception as e:
        log.warning("OCR failed for %s: %s", image_path.name, e)
        return ""
