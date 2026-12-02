"""Immutable, vault-contained files for durable outbound delivery jobs."""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from uuid import uuid4

from agntspace.channels.telegram import MAX_DOCUMENT_BYTES
from agntspace.vault.paths import VaultPaths


def _store(root: Path) -> Path:
    base = root.resolve() / "agntspace" / "cache" / "deliverable-files"
    if not base.resolve().is_relative_to(root.resolve()):
        raise ValueError("Attachment cache is outside the vault")
    return base


def _source(root: Path, source: str) -> Path:
    path = Path(source)
    if not path.is_absolute():
        path = VaultPaths(root).resolve(source) if source.replace("\\", "/").startswith("projects/") else root / source
    path = path.resolve()
    if not path.is_relative_to(root.resolve()) or path.suffix.lower() not in {".docx", ".pptx"}:
        raise ValueError("Attachment must be a generated Word or PowerPoint file inside the vault")
    return path


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_DOCUMENT_BYTES + 1)
    if not data or len(data) > MAX_DOCUMENT_BYTES:
        raise ValueError("Attachment is empty or exceeds Telegram's document size limit")
    return data


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def prepare_attachment(root: Path, source: str) -> dict:
    """Capture this version now; a failed cache write can retry from matching bytes."""
    path = _source(root, source)
    data = _read(path)
    target = _store(root) / uuid4().hex / path.name
    descriptor = {
        "path": str(target.relative_to(root)), "source": str(path.relative_to(root)),
        "filename": path.name, "sha256": hashlib.sha256(data).hexdigest(),
    }
    try:
        _write(target, data)
    except OSError:
        # Persist the digest with the delivery job. It can safely reconstruct
        # the snapshot later only if the source still contains the same bytes.
        pass
    return descriptor


def read_attachment(root: Path, descriptor: dict) -> tuple[str, bytes]:
    """Read only a verified snapshot; never upload a changed source on retry."""
    if descriptor.get("snapshot_error"):
        raise ValueError(f"Attachment snapshot unavailable: {descriptor['snapshot_error']}")
    path = (root / str(descriptor.get("path") or "")).resolve()
    filename = str(descriptor.get("filename") or "")
    digest = str(descriptor.get("sha256") or "")
    if (not path.is_relative_to(_store(root).resolve()) or path.name != filename
            or path.suffix.lower() not in {".docx", ".pptx"} or len(digest) != 64):
        raise ValueError("Invalid attachment snapshot reference")
    if path.is_file():
        data = _read(path)
    else:
        data = _read(_source(root, str(descriptor.get("source") or "")))
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Attachment changed after generation; refusing to send a different version")
    if not path.is_file():
        _write(path, data)
    return filename, data
