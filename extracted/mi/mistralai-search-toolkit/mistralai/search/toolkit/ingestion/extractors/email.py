import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, override

from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    Document,
    DocumentChunk,
    DocumentFileMetadata,
    ExtractorType,
    compute_char_locator,
    compute_id,
)
from mistralai.search.toolkit.ingestion import MIMETYPE_METADATA_KEY, File
from mistralai.search.toolkit.ingestion.errors import (
    MissingDependencyError,
    UnparseableDocumentError,
    UnsupportedContentError,
)
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.html_converter import (
    HtmlToMarkdownConverter,
    get_default_converter,
)

try:
    import eml_parser as _eml_parser

    EML_PARSER_AVAILABLE = True
except ImportError:
    EML_PARSER_AVAILABLE = False
    _eml_parser = None  # type: ignore[assignment,unused-ignore]

try:
    import extract_msg as _extract_msg

    EXTRACT_MSG_AVAILABLE = True
except ImportError:
    EXTRACT_MSG_AVAILABLE = False
    _extract_msg = None  # type: ignore[assignment,unused-ignore]


class EmailDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "email"
    subject: str = ""
    sender: str = ""
    recipients: list[str] = []


class EmailDocument(Document):
    metadata: EmailDocumentMetadata


@dataclass(frozen=True, slots=True)
class _EmailFields:
    subject: str
    sender: str
    recipients: list[str]
    cc: list[str]
    date: str
    body: str
    body_is_html: bool


def resolve_email_extension(file: File) -> str:
    """Resolve the email container extension (``eml``/``msg``) for a file.

    Reads the extension from ``file.name``; when the name has no recognizable email
    extension (e.g. connector-sourced emails that carry a display title), falls back to
    the mimetype the routing layer stamped onto ``file.metadata``
    (``message/rfc822`` -> ``eml``, ``application/vnd.ms-outlook`` -> ``msg``).
    """
    ext = file.name.rsplit(".", 1)[-1].lower() if "." in file.name else ""
    if ext in ("eml", "msg"):
        return ext
    mimetype = (file.metadata.get(MIMETYPE_METADATA_KEY) or "").lower()
    if mimetype == "application/vnd.ms-outlook":
        return "msg"
    if mimetype == "message/rfc822":
        return "eml"
    return ext


class EmailExtractor(DocumentExtractor):
    """Extractor for email files (.eml and .msg), producing markdown-backed pages."""

    def __init__(self, *, html_converter: HtmlToMarkdownConverter | None = None) -> None:
        super().__init__()
        self._html_converter = html_converter if html_converter is not None else get_default_converter()

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> EmailDocument:
        source_id = file.source_id
        ext = resolve_email_extension(file)

        if ext == "eml":
            fields = self._extract_eml(file.raw)
        elif ext == "msg":
            fields = self._extract_msg(file.raw)
        else:
            raise UnsupportedContentError(f"Unsupported email extension: .{ext}")

        body = self._convert_html_to_markdown(fields.body) if fields.body_is_html else fields.body

        markdown = sanitize_text(
            self._build_markdown(
                fields.subject,
                fields.sender,
                fields.recipients,
                fields.cc,
                fields.date,
                body,
            )
        )

        chunk = DocumentChunk(
            source_id=source_id,
            locator=compute_char_locator(0, len(markdown)),
            start_offset=0,
            end_offset=len(markdown),
            parent_ref=compute_id(source_id),
            content=markdown,
        )
        return EmailDocument(
            source_id=source_id,
            content=markdown,
            chunks=[chunk],
            metadata=EmailDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                subject=fields.subject,
                sender=fields.sender,
                recipients=fields.recipients,
            ),
        )

    def _extract_eml(self, raw: bytes) -> _EmailFields:
        if not EML_PARSER_AVAILABLE:
            raise MissingDependencyError(
                "eml-parser is required for .eml extraction."
                " Install with: uv add mistralai-search-toolkit[extractor-email]"
            )
        try:
            parser = _eml_parser.EmlParser(include_raw_body=True)
            parsed = parser.decode_email_bytes(raw)

            header = parsed.get("header", {})
            subject = header.get("subject", "")
            date_raw = header.get("date")
            date = date_raw.strftime("%Y-%m-%d") if date_raw else ""
            from_field = header.get("from", "")
            to_field = header.get("to", [])
            cc_field = header.get("cc", [])

            body = parsed.get("body", [])
            body_text_plain = None
            body_text_html = None
            for entry in body:
                if not isinstance(entry, dict):
                    continue
                content = entry.get("content", "")
                content_type = str(entry.get("content_type") or entry.get("content-type") or "").lower()
                if "text/plain" in content_type and body_text_plain is None:
                    body_text_plain = content
                if "text/html" in content_type and body_text_html is None:
                    body_text_html = content

            if body_text_plain:
                return _EmailFields(
                    subject=subject,
                    sender=from_field,
                    recipients=to_field,
                    cc=cc_field,
                    date=date,
                    body=body_text_plain,
                    body_is_html=False,
                )
            if body_text_html:
                return _EmailFields(
                    subject=subject,
                    sender=from_field,
                    recipients=to_field,
                    cc=cc_field,
                    date=date,
                    body=body_text_html,
                    body_is_html=True,
                )

            body_text = ""
            if body:
                first = body[0]
                if isinstance(first, dict):
                    body_text = str(first.get("content", "") or "")
                elif isinstance(first, str):
                    body_text = first
                else:
                    body_text = str(first)

            return _EmailFields(
                subject=subject,
                sender=from_field,
                recipients=to_field,
                cc=cc_field,
                date=date,
                body=body_text,
                body_is_html=False,
            )
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to parse .eml file: {e}") from e

    def _extract_msg(self, raw: bytes) -> _EmailFields:
        if not EXTRACT_MSG_AVAILABLE:
            raise MissingDependencyError(
                "extract-msg is required for .msg extraction."
                " Install with: uv add mistralai-search-toolkit[extractor-email]"
            )
        try:
            # `extract_msg.openMsg` is path-based. Avoid NamedTemporaryFile here since it
            # can fail on Windows due to file locking semantics when reopening by name.
            with tempfile.TemporaryDirectory() as tmpdir:
                msg_path = Path(tmpdir) / "message.msg"
                msg_path.write_bytes(raw)
                msg: Any = _extract_msg.openMsg(str(msg_path))
                with msg:
                    subject = msg.subject or ""
                    sender = msg.sender or ""
                    to_field = [r.strip() for r in (msg.to or "").split(";")] if msg.to else []
                    cc_field = [r.strip() for r in (msg.cc or "").split(";")] if msg.cc else []
                    date = msg.date.strftime("%Y-%m-%d") if msg.date else ""
                    body_plain = msg.body or ""
                    body_html = getattr(msg, "htmlBody", None)

            if body_plain.strip():
                return _EmailFields(
                    subject=subject,
                    sender=sender,
                    recipients=to_field,
                    cc=cc_field,
                    date=date,
                    body=body_plain,
                    body_is_html=False,
                )

            body_html_text = self._decode_maybe_bytes(body_html) if body_html else ""
            if body_html_text.strip():
                return _EmailFields(
                    subject=subject,
                    sender=sender,
                    recipients=to_field,
                    cc=cc_field,
                    date=date,
                    body=body_html_text,
                    body_is_html=True,
                )

            return _EmailFields(
                subject=subject,
                sender=sender,
                recipients=to_field,
                cc=cc_field,
                date=date,
                body=body_plain,
                body_is_html=False,
            )

        except Exception as e:
            raise UnparseableDocumentError(f"Failed to parse .msg file: {e}") from e

    @staticmethod
    def _decode_maybe_bytes(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, bytes):
            return value.decode("utf-8", errors="ignore")
        return str(value)

    def _convert_html_to_markdown(self, html_text: str) -> str:
        try:
            return self._html_converter.convert(html_text)
        except Exception:
            return html_text

    @staticmethod
    def _build_markdown(
        subject: str,
        sender: str,
        recipients: list[str],
        cc: list[str],
        date: str,
        body: str,
    ) -> str:
        lines = [f"# {subject}", ""]
        lines.append(f"**From:** {sender}")
        lines.append(f"**To:** {', '.join(recipients)}")
        if cc:
            lines.append(f"**CC:** {', '.join(cc)}")
        if date:
            lines.append(f"**Date:** {date}")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(body)
        return "\n".join(lines)


__all__ = ["EmailExtractor"]
