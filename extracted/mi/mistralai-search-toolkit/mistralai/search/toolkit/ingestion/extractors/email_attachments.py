import tempfile
from dataclasses import dataclass
from email import policy
from email.message import Message
from email.parser import BytesParser
from pathlib import Path
from typing import Any

from structlog import get_logger

from mistralai.search.toolkit.ingestion.errors import UnsupportedContentError

logger = get_logger(__name__)

_MAX_FILENAME_LEN = 200
_INVALID_FILENAME_CHARS = set(r'\/:*?"<>|' + "\x00")


@dataclass(frozen=True, slots=True)
class EmailAttachment:
    filename: str
    content_type: str | None
    data: bytes
    disposition: str | None = None

    @property
    def extension(self) -> str | None:
        suffix = Path(self.filename).suffix.lower().lstrip(".")
        return suffix or None


def _sanitize_filename(name: str | None, *, fallback: str) -> str:
    candidate = (name or "").strip()
    if not candidate:
        return fallback
    candidate = candidate.split("/")[-1].split("\\")[-1]
    candidate = "".join(ch for ch in candidate if ch.isprintable() and ch not in _INVALID_FILENAME_CHARS).strip()
    if len(candidate) > _MAX_FILENAME_LEN:
        candidate = candidate[:_MAX_FILENAME_LEN].rstrip()
    return candidate or fallback


def _message_from_eml_bytes(raw: bytes) -> Message:
    return BytesParser(policy=policy.default).parsebytes(raw)


def _log_oversized_attachment(*, filename: str, content_type: str | None, size: int, cap: int) -> None:
    logger.bind(
        filename=filename,
        content_type=content_type,
        size=size,
        max_attachment_bytes=cap,
    ).warning("Skipping oversized email attachment")


def extract_eml_attachments(
    raw: bytes,
    *,
    max_attachment_bytes: int | None = None,
) -> list[EmailAttachment]:
    msg = _message_from_eml_bytes(raw)
    attachments: list[EmailAttachment] = []

    for idx, part in enumerate(msg.walk()):
        # Multipart parts are containers; attachments are stored on leaf parts.
        if part.is_multipart():
            continue

        disposition = part.get_content_disposition()
        filename_hint = part.get_filename()
        # Some email senders omit a correct Content-Disposition, but still provide a
        # filename for the attachment. Treat "has a filename" as an attachment signal.
        is_attachment_like = disposition == "attachment" or bool(filename_hint)
        if not is_attachment_like:
            continue

        payload = part.get_payload(decode=True)
        if not isinstance(payload, (bytes, bytearray)) or not payload:
            continue

        filename = _sanitize_filename(filename_hint, fallback=f"attachment-{idx + 1}")
        content_type = part.get_content_type()
        data = bytes(payload)
        if max_attachment_bytes is not None and len(data) > max_attachment_bytes:
            _log_oversized_attachment(
                filename=filename, content_type=content_type, size=len(data), cap=max_attachment_bytes
            )
            continue
        attachments.append(
            EmailAttachment(
                filename=filename,
                content_type=content_type,
                data=data,
                disposition=disposition,
            )
        )

    return attachments


def _msg_attachment_filename_hint(attachment: Any) -> str | None:
    # `extract_msg` attachment objects expose these attributes; they're not MSG spec
    # fields we parse ourselves.
    return (
        getattr(attachment, "longFilename", None)
        or getattr(attachment, "shortFilename", None)
        or getattr(attachment, "filename", None)
        or getattr(attachment, "name", None)
    )


def _extract_msg_attachment_bytes(attachment: Any) -> bytes:
    value = getattr(attachment, "data", None)
    if isinstance(value, (bytes, bytearray)) and value:
        return bytes(value)

    # Fallback: some extract-msg attachment objects only support saving to disk.
    save = getattr(attachment, "save", None)
    if callable(save):
        raw_name = _msg_attachment_filename_hint(attachment)
        safe_name = _sanitize_filename(str(raw_name) if raw_name else None, fallback="attachment")
        if not safe_name:
            safe_name = "attachment"

        with tempfile.TemporaryDirectory() as tmpdir:
            result = save(customPath=tmpdir, customFilename=safe_name)
            if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], str) and result[1]:
                saved_path = Path(result[1])
                tmp_path = Path(tmpdir).resolve()
                try:
                    resolved_saved_path = saved_path.resolve()
                except FileNotFoundError:
                    resolved_saved_path = saved_path
                if resolved_saved_path.is_file() and resolved_saved_path.is_relative_to(tmp_path):
                    return resolved_saved_path.read_bytes()

            created = [p for p in Path(tmpdir).rglob("*") if p.is_file()]
            if created:
                return created[0].read_bytes()

    raise UnsupportedContentError("Unsupported attachment object; could not access bytes")


def extract_msg_attachments(
    raw: bytes,
    *,
    max_attachment_bytes: int | None = None,
) -> list[EmailAttachment]:
    try:
        import extract_msg
    except ImportError as exc:
        raise RuntimeError(
            "extract-msg is required for .msg attachment extraction."
            " Install with: uv add mistralai-search-toolkit[extractor-email]"
        ) from exc

    attachments: list[EmailAttachment] = []
    # `extract_msg.openMsg` expects a path, not raw bytes. Avoid NamedTemporaryFile here
    # since it can fail on Windows due to file locking semantics when reopening by name.
    with tempfile.TemporaryDirectory() as tmpdir:
        msg_path = Path(tmpdir) / "message.msg"
        msg_path.write_bytes(raw)
        msg: Any = extract_msg.openMsg(str(msg_path))
        with msg:
            raw_attachments = getattr(msg, "attachments", None) or []
            for idx, attachment in enumerate(raw_attachments):
                filename = _sanitize_filename(
                    _msg_attachment_filename_hint(attachment),
                    fallback=f"attachment-{idx + 1}",
                )
                content_type = getattr(attachment, "mimetype", None) or getattr(attachment, "mimeType", None)
                resolved_content_type = content_type if isinstance(content_type, str) else None
                try:
                    data = _extract_msg_attachment_bytes(attachment)
                except Exception as exc:  # noqa: BLE001
                    logger.bind(
                        filename=filename,
                        content_type=resolved_content_type,
                        error=str(exc),
                    ).warning("Skipping .msg attachment; failed to extract bytes")
                    continue
                if max_attachment_bytes is not None and len(data) > max_attachment_bytes:
                    _log_oversized_attachment(
                        filename=filename,
                        content_type=resolved_content_type,
                        size=len(data),
                        cap=max_attachment_bytes,
                    )
                    continue
                attachments.append(
                    EmailAttachment(
                        filename=filename,
                        content_type=resolved_content_type,
                        data=data,
                        disposition="attachment",
                    )
                )

    return attachments


def extract_email_attachments(
    raw: bytes,
    *,
    extension: str,
    max_attachment_bytes: int | None = None,
) -> list[EmailAttachment]:
    ext = (extension or "").lower().lstrip(".")
    if ext == "eml":
        return extract_eml_attachments(raw, max_attachment_bytes=max_attachment_bytes)
    if ext == "msg":
        return extract_msg_attachments(raw, max_attachment_bytes=max_attachment_bytes)
    raise UnsupportedContentError(f"Unsupported email extension: {extension}")


__all__ = [
    "EmailAttachment",
    "extract_email_attachments",
    "extract_eml_attachments",
    "extract_msg_attachments",
]
