"""Route a PDF between local PyMuPDF extraction and OCR based on its text layer.

OCR produces high-quality output but is the expensive route: :class:`MistralOCRExtractor`
costs an API call per document (and per split part for large files), and a self-hosted engine
costs CPU. Most Office-exported PDFs already carry a native text layer and do not need it. This
extractor decides, per document, which of the two to use.

The OCR delegate is typed as :class:`DocumentExtractor`, not as :class:`MistralOCRExtractor`,
so a deployment with no reachable Mistral API can supply its own engine. Only ``extract`` is
called on it. See :class:`SmartPDFExtractor` for what that costs a non-Mistral delegate.

The local extraction runs to completion and the *finished* document is judged, rather than a
leading-pages sample. The work wasted on a document that then routes to OCR is one ``get_text``
per page: it walks the display list and never decodes embedded rasters, so on a scan - whose
content stream is a single image draw with no text spans to collect - it is close to the cheapest
thing PyMuPDF can do. That cost scales with page count rather than with the text found, so a very
long scan is the worst case, and it is still small beside the OCR call it precedes.

**Kept vs discarded.** The chosen delegate's document is returned unchanged - its own type,
its own ``extractor_type``, its own metadata. Nothing is merged, rewritten, or re-chunked, so a
caller that receives a :class:`PyMuPDFDocument` gets the richer document metadata PyMuPDF
surfaces, and one that receives the OCR delegate's document does not. The routing decision and
its measurements are emitted to the log, not attached to the document. This is why ``extract``
returns :class:`Document` rather than a two-member union: the OCR branch returns whatever its
delegate returns, and that type is the caller's to choose.

**Known gap.** The verdict measures how *much* text a PDF yields, not whether that text is
legible. A PDF whose text layer is CID-encoded with no ``ToUnicode`` map, or is positioned
glyph-by-glyph with no space characters, clears any character-count threshold and indexes as
silent garbage. Detecting that needs a validated legibility heuristic and is not attempted here.
"""

import inspect
from enum import StrEnum
from pathlib import Path
from typing import Protocol, override, runtime_checkable

import structlog
from pydantic import BaseModel, ConfigDict

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import (
    DocumentExtractorException,
    UnparseableDocumentError,
    UnsupportedContentError,
)
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.mimetypes import PDF_MIMETYPE
from mistralai.search.toolkit.ingestion.extractors.mistral_ocr import BytesLoader
from mistralai.search.toolkit.ingestion.extractors.pymupdf_extractor import (
    PyMuPDFExtractor,
)
from mistralai.search.toolkit.ingestion.extractors.text_layer import (
    TextLayerVerdict,
    assess_text_layer,
)
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY

logger = structlog.get_logger(__name__)


# Mean chars/page at or above which the local text layer is accepted. Not tuned against a real
# corpus. A line of prose is 70-90 chars, so anything much lower accepts stamped scans (Bates
# numbers, "page 3 of 40") as text-bearing; misrouting a scan indexes it empty and silently,
# while misrouting a text document only costs an OCR call, so the default leans conservative.
DEFAULT_MIN_CHARS_PER_PAGE = 200.0


class PdfRoute(StrEnum):
    """Which delegate handled, or must handle, a document."""

    PYMUPDF = "pymupdf"
    OCR = "ocr"


class SmartPDFExtractorRuntimeOptions(BaseModel):
    """Per-request overrides for :class:`SmartPDFExtractor`.

    A single nullable route rather than a pair of booleans, so the contradictory "both true"
    state is unrepresentable.
    """

    model_config = ConfigDict(frozen=True)

    force_route: PdfRoute | None = None
    """Skip the assessment and use this delegate. ``None`` assesses the document."""


@runtime_checkable
class SmartPDFContext(Protocol):
    """Protocol for contexts carrying smart-PDF runtime options.

    Users subclass ``IngestContext`` and add a
    ``smart_pdf_options: SmartPDFExtractorRuntimeOptions`` field.
    """

    smart_pdf_options: SmartPDFExtractorRuntimeOptions


_DEFAULT_SMART_PDF_OPTIONS = SmartPDFExtractorRuntimeOptions()


def get_smart_pdf_options(context: object) -> SmartPDFExtractorRuntimeOptions:
    """Return smart-PDF options from *context*, or defaults if it is not a :class:`SmartPDFContext`."""
    if isinstance(context, SmartPDFContext):
        return context.smart_pdf_options
    return _DEFAULT_SMART_PDF_OPTIONS


def _extension_of(file: File) -> str:
    """The file's lowercase extension without its dot.

    Name first, then path: path is an opaque locator (blob key, signed URL with query params)
    and often has no usable suffix. Matches ``LegacyOfficeExtractor._get_extension``.
    """
    suffix = Path(file.name).suffix or Path(file.path).suffix
    return suffix.lower().lstrip(".")


def is_pdf(file: File) -> bool:
    """Whether *file* is a PDF, by declared mimetype when present and extension otherwise.

    Public because a caller that routes a mixed set of files needs to ask the same question
    :class:`SmartPDFExtractor` asks, and must get the same answer. A second copy of the rule that
    drifted would send a PDF to the wrong extractor, or send a non-PDF here to be rejected.
    """
    mimetype: str | None = file.metadata.get(MIMETYPE_METADATA_KEY)
    if mimetype:
        return mimetype == PDF_MIMETYPE
    return _extension_of(file) == "pdf"


class SmartPDFExtractor(DocumentExtractor):
    """Extracts a PDF locally when it has a usable text layer, and via OCR when it does not.

    PDF only; any other input is rejected. Both delegates are injected, so their own
    configuration (OCR model, splitting limits, PyMuPDF Pro licence) stays with them.

    Args:
        pymupdf_extractor: Local extractor. Construct it with ``content_type="application/pdf"``
            or leave it unset; a delegate configured for another format will fail on first use.
        ocr_extractor: OCR extractor, used for scanned documents and whenever local bytes are
            unavailable. Any :class:`DocumentExtractor` is accepted, so an air-gapped or
            gateway-fronted deployment can pass a self-hosted engine in place of
            :class:`MistralOCRExtractor`. Two obligations come with that, both of which
            ``MistralOCRExtractor`` already meets:

            - It receives the file *as it arrived*, so ``file.raw`` may be empty and the
              delegate must resolve the bytes itself. See ``bytes_loader`` below for why.
            - It is the last resort. When it raises, the document fails, because the branches
              that reach it have already established that no usable local text exists.
        min_chars_per_page: Mean characters per page at or above which the local result is
            accepted. See :data:`DEFAULT_MIN_CHARS_PER_PAGE` for why the default is what it is.
        bytes_loader: Resolves the file's bytes when ``file.raw`` is empty. Required for the
            local route in deployments that pass documents by reference: ``PyMuPDFExtractor``
            reads ``file.raw`` and nothing else, so without a loader every such document routes
            to OCR and the extractor saves nothing.

            The loaded bytes are used for the local attempt only. The OCR delegate always
            receives the file exactly as it arrived, because ``MistralOCRExtractor`` builds an
            inline base64 data URL when ``file.raw`` is populated and only uses its own
            ``url_resolver`` when it is empty - handing it a filled-in ``raw`` would silently
            convert every OCR upload from a signed URL into a full inline request body. That
            asymmetry is preserved for every delegate rather than being made conditional on the
            Mistral one, so the contract does not vary by implementation.
    """

    def __init__(
        self,
        *,
        pymupdf_extractor: PyMuPDFExtractor,
        ocr_extractor: DocumentExtractor,
        min_chars_per_page: float = DEFAULT_MIN_CHARS_PER_PAGE,
        bytes_loader: BytesLoader | None = None,
    ) -> None:
        super().__init__()
        self._pymupdf_extractor = pymupdf_extractor
        self._ocr_extractor = ocr_extractor
        self._min_chars_per_page = min_chars_per_page
        self._bytes_loader = bytes_loader

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> Document:
        """Extract *file*, choosing the delegate from the document's own text layer.

        Returns the chosen delegate's own document. On the local route that is always a
        :class:`PyMuPDFDocument`; on the OCR route it is whatever ``ocr_extractor`` returns,
        which is an :class:`OCRDocument` only when that delegate is the Mistral one.
        """
        self._reject_non_pdf(file)

        force_route = get_smart_pdf_options(context).force_route
        if force_route is PdfRoute.OCR:
            return await self._extract_via_ocr(file, context, reason="forced_by_context")

        local_file = await self._load_local_bytes(file)
        if local_file is None:
            if force_route is PdfRoute.PYMUPDF:
                raise DocumentExtractorException(
                    f"Cannot honour force_route=pymupdf for '{file.name}': local bytes are unavailable "
                    "(file.raw is empty and no bytes_loader is configured, or the loader failed)"
                )
            return await self._extract_via_ocr(file, context, reason="no_local_bytes")

        try:
            document = await self._pymupdf_extractor.extract(local_file, context=context)
        except Exception as exc:
            if force_route is PdfRoute.PYMUPDF:
                raise UnparseableDocumentError(
                    f"force_route=pymupdf was requested for '{file.name}' but local extraction failed: {exc}"
                ) from exc
            # A MuPDF failure is evidence about the file, not about this extractor, and OCR is an
            # independent implementation that often succeeds where the local parser does not.
            logger.warning("Local PDF extraction failed, falling back to OCR", filename=file.name, error=str(exc))
            return await self._extract_via_ocr(file, context, reason="pymupdf_failed")

        verdict = assess_text_layer(document)
        if force_route is PdfRoute.PYMUPDF or verdict.chars_per_page >= self._min_chars_per_page:
            logger.info(
                "Routed PDF to local extraction",
                filename=file.name,
                route=PdfRoute.PYMUPDF.value,
                reason="forced_by_context" if force_route is PdfRoute.PYMUPDF else "text_layer_sufficient",
                chars_per_page=verdict.chars_per_page,
                page_coverage=verdict.page_coverage,
                total_pages=verdict.total_pages,
                pages_with_text=verdict.pages_with_text,
                min_chars_per_page=self._min_chars_per_page,
            )
            return document

        # The measured-inadequate document is never returned. If OCR fails from here the error
        # propagates, because a near-empty document is indistinguishable downstream from a
        # genuinely empty one.
        return await self._extract_via_ocr(file, context, reason="text_layer_insufficient", verdict=verdict)

    async def _extract_via_ocr(
        self,
        file: File,
        context: IngestContext,
        *,
        reason: str,
        verdict: TextLayerVerdict | None = None,
    ) -> Document:
        """Delegate to OCR, passing *file* through untouched so its bytes stay unresolved."""
        logger.info(
            "Routed PDF to OCR",
            filename=file.name,
            route=PdfRoute.OCR.value,
            reason=reason,
            chars_per_page=verdict.chars_per_page if verdict else None,
            page_coverage=verdict.page_coverage if verdict else None,
            total_pages=verdict.total_pages if verdict else None,
            pages_with_text=verdict.pages_with_text if verdict else None,
            min_chars_per_page=self._min_chars_per_page,
        )
        return await self._ocr_extractor.extract(file, context=context)

    async def _load_local_bytes(self, file: File) -> File | None:
        """Return a copy of *file* with ``raw`` populated, or ``None`` if the bytes are unavailable.

        A loader failure returns ``None`` rather than propagating: OCR resolves the file from
        ``file.path`` without ``raw``, so the document is still extracted rather than dropped over
        an infrastructure fault the fallback is immune to.
        """
        if file.raw:
            return file
        if self._bytes_loader is None:
            return None
        try:
            loaded = self._bytes_loader(file)
            raw = await loaded if inspect.isawaitable(loaded) else loaded
        except Exception as exc:
            # Type only, not str(exc): a loader resolves signed URLs, so its exception text can
            # carry the URL and its query-string credentials into the logs. The loader is
            # caller-supplied and can log its own detail.
            logger.warning(
                "PDF bytes_loader failed; local extraction unavailable",
                filename=file.name,
                error_type=type(exc).__name__,
            )
            return None
        if not raw:
            return None
        return file.model_copy(update={"raw": raw})

    @staticmethod
    def _reject_non_pdf(file: File) -> None:
        """Raise unless *file* is a PDF, by declared mimetype when present and extension otherwise."""
        if is_pdf(file):
            return
        mimetype = file.metadata.get(MIMETYPE_METADATA_KEY)
        if mimetype:
            raise UnsupportedContentError(
                f"SmartPDFExtractor only handles {PDF_MIMETYPE}, got '{mimetype}' for '{file.name}'"
            )
        raise UnsupportedContentError(
            f"SmartPDFExtractor only handles PDFs, got extension '{_extension_of(file)}' for '{file.name}'"
        )


__all__ = [
    "DEFAULT_MIN_CHARS_PER_PAGE",
    "PdfRoute",
    "SmartPDFContext",
    "SmartPDFExtractor",
    "SmartPDFExtractorRuntimeOptions",
    "TextLayerVerdict",
    "assess_text_layer",
    "get_smart_pdf_options",
    "is_pdf",
]
