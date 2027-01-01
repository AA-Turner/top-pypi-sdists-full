from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, override

from structlog import get_logger

from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    DocumentChunk,
    compute_char_locator,
    compute_id,
)
from mistralai.search.toolkit.ingestion import MIMETYPE_METADATA_KEY, File
from mistralai.search.toolkit.ingestion.errors import UnsupportedContentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.email import (
    EmailDocument,
    EmailExtractor,
    resolve_email_extension,
)
from mistralai.search.toolkit.ingestion.extractors.email_attachments import (
    EmailAttachment,
    extract_email_attachments,
)
from mistralai.search.toolkit.ingestion.extractors.mimetypes import (
    DEFAULT_MIME_REGISTRY,
    MimeRegistry,
    MimeType,
    ProtocolKey,
)

if TYPE_CHECKING:
    # Annotation-only: avoids a runtime extractors↔pipelines import cycle. ``Pipeline`` is never
    # instantiated here — dispatch calls ``.extractor.extract()`` on whatever the caller passed.
    from mistralai.search.toolkit.ingestion.pipelines import Pipeline

logger = get_logger(__name__)

_ATTACHMENT_SEPARATOR = "\n\n## Attachments\n\n"


def _replace_extension(filename: str, extension: str) -> str:
    """Return ``filename`` with its suffix replaced by ``.extension`` (path-style)."""
    return str(Path(filename).with_suffix(f".{extension}"))


class _UnsupportedAttachmentError(Exception):
    """Raised when no pipeline is wired for an attachment's protocol."""


class _AttachmentBudget:
    """Shared counter bounding total attachments rendered across the nesting tree.

    Without a shared budget, each nested ``.eml`` would get a fresh ``max_attachment_count`` and
    fan-out would be exponential (cap × cap × … per level). One instance is created per top-level
    ``extract()`` call and threaded through recursion; nested emails draw from the same pool.
    """

    def __init__(self, remaining: int) -> None:
        self.remaining = remaining


class EmailWithAttachmentsExtractor(DocumentExtractor):
    """Email extractor that folds attachment text into the parent document.

    Delegates body extraction to an :class:`EmailExtractor`, lists attachments via
    :func:`extract_email_attachments`, routes each to a pipeline from ``attachment_pipelines``
    by ``ProtocolKey``, and appends the extracted text under a ``## Attachments`` section.

    Per-attachment failure isolation: one bad attachment never blocks the parent.
    Nested ``.eml``/``.msg`` attachments recurse, depth-limited via ``max_recursion_depth``;
    attachments render sequentially and total work across the nesting tree is bounded by
    ``max_attachment_count`` (a shared budget, not a per-level cap).
    """

    def __init__(
        self,
        *,
        base_email_extractor: EmailExtractor,
        attachment_pipelines: Mapping[ProtocolKey, Pipeline],
        mime_registry: MimeRegistry = DEFAULT_MIME_REGISTRY,
        max_attachment_bytes: int = 20_000_000,
        max_recursion_depth: int = 2,
        max_attachment_count: int = 100,
    ) -> None:
        super().__init__()
        self._email_extractor = base_email_extractor
        self._attachment_pipelines: dict[ProtocolKey, Pipeline] = dict(attachment_pipelines)
        self._mime_registry = mime_registry
        self._max_attachment_bytes = max_attachment_bytes
        self._max_recursion_depth = max_recursion_depth
        self._max_attachment_count = max_attachment_count

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> EmailDocument:
        return await self._extract_recursive(
            file, context, recursion_depth=0, budget=_AttachmentBudget(self._max_attachment_count)
        )

    async def _extract_recursive(
        self,
        file: File,
        context: IngestContext,
        *,
        recursion_depth: int,
        budget: _AttachmentBudget,
    ) -> EmailDocument:
        email_doc = await self._email_extractor.extract(file, context=context)

        # Depth guard: past the limit, fold in the nested body only
        # and stop recursing into its attachments.
        if recursion_depth > self._max_recursion_depth:
            return email_doc

        ext = resolve_email_extension(file)
        try:
            attachments = extract_email_attachments(
                file.raw, extension=ext, max_attachment_bytes=self._max_attachment_bytes
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Email attachment listing failed",
                filename=file.name,
                extension=ext,
                error=str(exc),
            )
            return email_doc

        if not attachments:
            return email_doc

        # Reserve a slice of the shared budget. This bounds total attachments across the
        # nesting tree — nested emails draw from what remains, instead of each level getting a
        # fresh max_attachment_count (which would fan out exponentially). Attachments render
        # sequentially, so the budget is updated by one coroutine at a time.
        processable = min(len(attachments), budget.remaining)
        budget.remaining -= processable
        truncated = len(attachments) > processable

        selected = attachments[:processable]
        rendered: list[str] = []
        for idx, attachment in enumerate(selected, start=1):
            rendered.append(await self._render_attachment(idx, attachment, context, recursion_depth, budget))
        if truncated:
            skipped = len(attachments) - processable
            rendered.append(f"> Skipped {skipped} attachment(s) over count cap ({self._max_attachment_count}).\n")

        composed = email_doc.content.rstrip("\n") + _ATTACHMENT_SEPARATOR + "\n".join(rendered)
        composed = sanitize_text(composed.rstrip("\n") + "\n")

        chunk = DocumentChunk(
            source_id=file.source_id,
            locator=compute_char_locator(0, len(composed)),
            start_offset=0,
            end_offset=len(composed),
            parent_ref=compute_id(file.source_id),
            content=composed,
        )
        return EmailDocument(
            source_id=file.source_id,
            content=composed,
            chunks=[chunk],
            metadata=email_doc.metadata,
        )

    async def _render_attachment(
        self,
        idx: int,
        attachment: EmailAttachment,
        context: IngestContext,
        recursion_depth: int,
        budget: _AttachmentBudget,
    ) -> str:
        header = self._attachment_header(idx, attachment)

        try:
            mimetype, ext_hint = self._mime_registry.resolve(
                mimetype=attachment.content_type,
                extension=attachment.extension,
            )
            protocol = self._mime_registry.protocol_for(mimetype)
        except UnsupportedContentError:
            return header + self._unsupported_marker(attachment, mimetype=None, ext_hint=None)

        try:
            content = await self._dispatch_attachment(attachment, protocol, mimetype, context, recursion_depth, budget)
            wrapped = self._wrap_attachment_content(protocol, content)
            return header + wrapped
        except _UnsupportedAttachmentError:
            return header + self._unsupported_marker(attachment, mimetype=mimetype, ext_hint=ext_hint)
        except Exception:  # noqa: BLE001
            logger.exception(
                "Attachment processing failed",
                filename=attachment.filename,
                mimetype=mimetype,
                extension=attachment.extension,
            )
            return header + "> Failed to extract attachment.\n"

    async def _dispatch_attachment(
        self,
        attachment: EmailAttachment,
        protocol: ProtocolKey,
        mimetype: MimeType,
        context: IngestContext,
        recursion_depth: int,
        budget: _AttachmentBudget,
    ) -> str:
        # Nested email: recurse into self, depth-limited. This bypasses the pipeline dict
        # because the email protocol's pipeline IS this extractor — a lookup would recurse
        # infinitely. Past the limit the recursive call returns body-only, so nested
        # attachments stop folding in. The shared budget is passed so nested attachments draw
        # from the same pool as the parent (no per-level refresh).
        if protocol == "email":
            return await self._extract_nested_email(attachment, mimetype, context, recursion_depth, budget)

        att_file = File(
            path=attachment.filename,
            name=attachment.filename,
            raw=attachment.data,
            metadata={MIMETYPE_METADATA_KEY: mimetype} if mimetype else {},
        )

        pipeline = self._attachment_pipelines.get(protocol)
        if pipeline is None:
            # No pipeline wired for this protocol (unwired, or a skip-marker protocol
            # like image/ocr/legacy_office/audio not yet implemented).
            raise _UnsupportedAttachmentError

        return (await pipeline.extractor.extract(att_file, context=context)).content

    async def _extract_nested_email(
        self,
        attachment: EmailAttachment,
        mimetype: MimeType,
        context: IngestContext,
        recursion_depth: int,
        budget: _AttachmentBudget,
    ) -> str:
        # ``resolve_email_extension`` (used by EmailExtractor) prefers the filename's
        # ``.eml``/``.msg`` suffix over the stamped mimetype, so when Content-Type and filename
        # disagree (e.g. Outlook ``.msg`` bytes named ``.eml``) the wrong parser runs and the
        # nested message is dropped. Rewrite the nested name to the mimetype's extension first;
        # if that parse fails, fall back to the filename's own extension (covers mislabeled
        # Content-Types where the filename was correct).
        candidates: list[str] = []
        mime_ext = self._mime_registry.canonical_extension.get(mimetype)
        if mime_ext:
            candidates.append(mime_ext)
        if attachment.extension in ("eml", "msg") and attachment.extension not in candidates:
            candidates.append(attachment.extension)
        if not candidates:
            candidates.append("eml")

        metadata = {MIMETYPE_METADATA_KEY: mimetype} if mimetype else {}
        last_exc: Exception | None = None
        for ext in candidates:
            nested_name = _replace_extension(attachment.filename, ext)
            nested_file = File(path=nested_name, name=nested_name, raw=attachment.data, metadata=metadata)
            try:
                nested = await self._extract_recursive(
                    nested_file, context, recursion_depth=recursion_depth + 1, budget=budget
                )
                return nested.content
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                continue
        # candidates is non-empty (see the fallback above), so the loop ran at least once;
        # use an explicit guard rather than ``assert`` which is stripped under ``python -O``.
        if last_exc is None:  # pragma: no cover - candidates is guaranteed non-empty
            raise RuntimeError("no candidate extension for nested email")
        raise last_exc

    @staticmethod
    def _attachment_header(idx: int, attachment: EmailAttachment) -> str:
        mimetype = attachment.content_type
        label = f"### {idx}. {attachment.filename}" + (f" ({mimetype})" if mimetype else "")
        # Em dash (U+2014), not an ASCII hyphen: the downstream markdown splitter
        # (ExperimentalMarkdownSyntaxTextSplitter) splits on syntax, not dashes, so the
        # non-ASCII char is safe and the header stays visually distinct from the ASCII
        # separators the body uses.
        return f"{label} — {len(attachment.data)} bytes\n\n"

    @staticmethod
    def _wrap_attachment_content(protocol: ProtocolKey, content: str) -> str:
        if protocol in ("xlsx", "numbers"):
            return "\n".join(["```csv", content.rstrip("\n"), "```", ""])
        if protocol == "plain_text":
            return "\n".join(["```text", content.rstrip("\n"), "```", ""])
        # html (and any markdown-yielding extractor): no fence.
        return content.rstrip("\n") + "\n"

    @staticmethod
    def _unsupported_marker(
        attachment: EmailAttachment,
        *,
        mimetype: MimeType | None,
        ext_hint: str | None,
    ) -> str:
        label = mimetype or ext_hint or attachment.extension or "unknown"
        return f"> Skipped unsupported attachment type: {label}\n"


__all__ = ["EmailWithAttachmentsExtractor"]
