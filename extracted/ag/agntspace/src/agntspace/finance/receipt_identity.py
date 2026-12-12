"""Optical check for the duplicate audit: what a receipt image shows.

Two measurements per document row, stored as evidence beside the row
(``FinanceLedger.set_identity_read``) and compared by
``duplicate_audit.compare_identity``:

- a perceptual fingerprint (64-bit difference hash) of the image — two
  fingerprints a few bits apart are one photo stored twice;
- an identity read by the vision model: the fields printed on a receipt that
  name ONE purchase (barcode digits, card terminal reference, printed date and
  time, register and receipt number). Two photos of one paper share them
  however differently they were taken; two purchases do not.

The extraction that made the row read these fields once, among fifty others,
and a misread there is how one Bauhaus receipt photographed three times got
three different "receipt numbers" (measured 2026-12-11). This read asks only
for identity, with the duplicate question in mind.

What to read and how is strategy: the prompt is the ``optical.read_prompt``
of the transaction-audit skill's ``audit.yaml`` (Rule 12). An unreadable file
or a failed model call raises ``IdentityReadError`` with a specific reason, so
the work queue retries a failure instead of storing an empty read (Rule 10).
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import logging
from dataclasses import dataclass
from pathlib import Path

from .duplicate_audit import strip_control_chars
from .ingest import _IMAGE_EXTS as _RECEIPT_IMAGE_EXTS

log = logging.getLogger(__name__)

# Fields an identity read may return; anything else in the answer is dropped.
IDENTITY_FIELDS = (
    "barcode",
    "card_reference",
    "printed_datetime",
    "register",
    "receipt_number",
    "total",
)

# What a read can look at is what the receipt pipeline's vision step reads:
# one list, so the optical check never claims a format the reader lacks.
_IMAGE_EXTS = _RECEIPT_IMAGE_EXTS
_PDF_EXTS = frozenset({".pdf"})  # arch:deterministic — the PDF renderer's input format


class IdentityReadError(RuntimeError):
    """A read that could not be made. ``reason`` is a stable slug."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True, slots=True)
class IdentityRead:
    identity: dict
    file_hash: str
    fingerprint: str
    model: str


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def image_fingerprint(data: bytes) -> str:
    """64-bit difference hash as 16 hex chars, "" when the bytes are no image.

    Grayscale, 9x8, each bit = "is this pixel brighter than its right-hand
    neighbour". Robust to re-encoding and scaling, not to a new photograph.
    """
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover — Pillow is a hard dependency
        return ""
    # Only the errors an unreadable image raises: a bug here must surface,
    # not read as "no fingerprint" (a deprecated Pillow call once did).
    try:
        with Image.open(io.BytesIO(data)) as img:
            pixels = img.convert("L").resize((9, 8)).tobytes()  # one byte per pixel
    except (OSError, ValueError, Image.DecompressionBombError):
        log.debug("fingerprint: not a readable image", exc_info=True)
        return ""
    bits = 0
    for row in range(8):
        for col in range(8):
            left = pixels[row * 9 + col]
            right = pixels[row * 9 + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def document_images(path: Path) -> list[tuple[bytes, str]]:
    """The images a read looks at: the photo itself (upright when the OCR
    helper can tell), or the first rendered pages of a PDF."""
    ext = path.suffix.lower()
    if ext in _PDF_EXTS:
        from .ingest import ReceiptIngest

        return [(page, "image/png") for page in ReceiptIngest._render_pdf_pages(path)]  # noqa: SLF001
    if ext not in _IMAGE_EXTS:
        return []
    try:
        from agntspace.llm.ocr import normalized_image_bytes

        upright = normalized_image_bytes(path)
    except Exception:
        log.debug("identity read: orientation skipped for %s", path, exc_info=True)
        upright = None
    if upright is not None:
        return [upright]
    media = "image/png" if ext == ".png" else "image/jpeg"
    return [(path.read_bytes(), media)]


def clean_identity(parsed: dict) -> dict:
    """Keep the known fields as plain strings without control characters."""
    out: dict[str, str] = {}
    for field in IDENTITY_FIELDS:
        value = parsed.get(field)
        if value in (None, "") or isinstance(value, (dict, list)):
            continue
        text = strip_control_chars(str(value)).strip()
        if text:
            out[field] = text
    return out


async def read_identity(
    llm,
    path: Path,
    prompt: str,
    *,
    timeout_s: float = 120.0,
    model: str | None = None,
) -> IdentityRead:
    """Fingerprint ``path`` and ask the vision model for its identity fields.

    Raises ``IdentityReadError`` (``missing_file`` / ``unsupported_file`` /
    ``no_prompt`` / ``vision_call_failed`` / ``unparseable_answer``); never
    returns an empty read as if it were a result.
    """
    if not prompt.strip():
        raise IdentityReadError("no_prompt", "optical.read_prompt is empty in audit.yaml")
    if not path.is_file():
        raise IdentityReadError("missing_file", str(path))
    images = await asyncio.to_thread(document_images, path)
    if not images:
        raise IdentityReadError("unsupported_file", path.suffix.lower() or str(path))
    file_hash = await asyncio.to_thread(file_sha256, path)
    fingerprint = ""
    if path.suffix.lower() in _IMAGE_EXTS:
        fingerprint = await asyncio.to_thread(image_fingerprint, path.read_bytes())

    from agntspace.llm.base import ImageContent

    contents = [
        ImageContent(base64_data=base64.b64encode(data).decode("ascii"), media_type=media)
        for data, media in images
    ]
    try:
        resp = await asyncio.wait_for(
            llm.complete_vision(
                prompt=prompt, images=contents, max_tokens=1024, temperature=0.0, model=model,
            ),
            timeout=timeout_s,
        )
    except TimeoutError as exc:
        raise IdentityReadError("vision_call_failed", f"timed out after {timeout_s:.0f}s") from exc
    except Exception as exc:
        raise IdentityReadError("vision_call_failed", f"{type(exc).__name__}: {exc}") from exc

    from .ingest import ExtractionFailure, ReceiptIngest

    parsed = ReceiptIngest._parse_json_response(getattr(resp, "content", "") or "")  # noqa: SLF001
    if isinstance(parsed, ExtractionFailure) or not isinstance(parsed, dict):
        raise IdentityReadError("unparseable_answer", str(getattr(resp, "content", ""))[:200])
    return IdentityRead(
        identity=clean_identity(parsed),
        file_hash=file_hash,
        fingerprint=fingerprint,
        model=str(getattr(resp, "model", "") or model or ""),
    )


class IdentityReader:
    """Reads one transaction's document and stores the result as evidence.

    The work-queue handler and the tests call ``read_transaction``. A read is
    skipped when the stored one was made from the same file bytes, so a group
    re-read on every audit costs nothing after the first time.
    """

    def __init__(self, *, ledger, llm, vault_paths, prompt_loader) -> None:
        self._ledger = ledger
        self._llm = llm
        self._paths = vault_paths
        self._prompt_loader = prompt_loader  # () -> (prompt, timeout_s)

    def _physical(self, source: str) -> Path:
        from agntspace.infra.path_security import PathEscape, confine

        source = (source or "").replace("\\", "/").strip()
        if not (source.startswith("finance/library/") or source.startswith("finance/inbox/")):
            raise IdentityReadError("no_document", source or "no source file")
        try:
            return confine(self._paths.resolve(source), self._paths.resolve("finance"))
        except PathEscape as exc:
            raise IdentityReadError("no_document", "path outside the finance folder") from exc

    async def read_transaction(self, txn_id: str, *, force: bool = False) -> dict:
        txn = await self._ledger.get_transaction(txn_id)
        if txn is None:
            raise IdentityReadError("unknown_transaction", txn_id)
        path = self._physical(txn.source_file or "")
        if not path.is_file():
            raise IdentityReadError("missing_file", txn.source_file or "")
        if not force:
            stored = (await self._ledger.get_txn_evidence([txn_id])).get(txn_id) or {}
            if stored.get("identity_file_hash") and stored.get("identity_file_hash") == await asyncio.to_thread(
                file_sha256, path
            ):
                return {"txn_id": txn_id, "status": "already_read"}
        prompt, timeout_s = self._prompt_loader()
        result = await read_identity(self._llm, path, prompt, timeout_s=timeout_s)
        ok = await self._ledger.set_identity_read(
            txn_id,
            identity=result.identity,
            file_hash=result.file_hash,
            model=result.model,
            fingerprint=result.fingerprint,
        )
        if not ok:
            raise IdentityReadError("store_failed", txn_id)
        return {
            "txn_id": txn_id,
            "status": "read",
            "fields": sorted(result.identity),
        }
