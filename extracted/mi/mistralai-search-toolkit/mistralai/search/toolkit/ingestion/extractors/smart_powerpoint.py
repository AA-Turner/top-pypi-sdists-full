"""Route a PowerPoint between local XML extraction, PyMuPDF, and OCR based on its text layer.

Mirrors :class:`~mistralai.search.toolkit.ingestion.extractors.smart_pdf.SmartPDFExtractor` but
for PowerPoint formats (``.pptx`` and ``.ppt``). The local path is
:class:`PptxXmlExtractor`, which parses the OOXML ZIP directly — no external rendering engine
or commercial licence is required. ``.ppt`` is a legacy binary format (not OOXML), so the local
XML extractor cannot open it. When a ``pymupdf_extractor`` is provided, ``.ppt`` routes to it;
when ``None`` (default), ``.ppt`` cannot go through the default :class:`MistralOCRExtractor`
(the OCR API rejects binary PowerPoint) and raises :class:`UnsupportedContentError` — provide
a ``pymupdf_extractor`` (PyMuPDF Pro) or a custom OCR delegate that supports the format. This
mirrors :class:`SmartPDFExtractor`'s delegate-injection pattern: the presence of the delegate,
not a boolean toggle, determines the route.

OCR produces high-quality output but is the expensive route: :class:`MistralOCRExtractor` costs
an API call per document. Most ``.pptx`` files already carry a native text layer and do not
need it. This extractor decides, per document, which of the two to use.

The OCR delegate is typed as :class:`DocumentExtractor`, not as :class:`MistralOCRExtractor`,
so a deployment with no reachable Mistral API can supply its own engine. Only ``extract`` is
called on it.

The local extraction runs to completion and the *finished* document is judged, rather than a
leading-slides sample. The work wasted on a document that then routes to OCR is an OOXML ZIP
parse: on the XML path it walks the slide XML and does not decode embedded rasters unless image
bytes were requested, so on a scan - whose content stream is a single image draw with no text
spans to collect - it is close to the cheapest thing the XML parser can do.

**Kept vs discarded.** The chosen delegate's document is returned unchanged - its own type,
its own ``extractor_type``, its own metadata. Nothing is merged, rewritten, or re-chunked, so a
caller that receives a :class:`PptxXmlDocument` gets the slide-structured document the XML
parser produces, and one that receives the OCR delegate's document does not. The routing
decision and its measurements are emitted to the log, not attached to the document.

**Known gap.** The verdict measures how *much* text a PowerPoint yields, not whether that text
is legible. The same caveat as :class:`SmartPDFExtractor` applies: a CID-encoded text layer
clears any character-count threshold and indexes as silent garbage. Detecting that needs a
validated legibility heuristic and is not attempted here.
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
from mistralai.search.toolkit.ingestion.extractors.mimetypes import PPT_MIMETYPE, PPTX_MIMETYPE
from mistralai.search.toolkit.ingestion.extractors.mistral_ocr import BytesLoader, MistralOCRExtractor
from mistralai.search.toolkit.ingestion.extractors.pptx_xml import _ZIP_MAGIC, PptxXmlExtractor
from mistralai.search.toolkit.ingestion.extractors.text_layer import (
    TextLayerVerdict,
    assess_text_layer,
)
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY

logger = structlog.get_logger(__name__)


# Mean chars/page at or above which the local text layer is accepted. Same rationale as
# SmartPDFExtractor.DEFAULT_MIN_CHARS_PER_PAGE: a line of prose is 70-90 chars, so anything much
# lower accepts stamped slides (page numbers, footer text) as text-bearing.
DEFAULT_MIN_CHARS_PER_PAGE = 200.0

# PowerPoint mimetypes this extractor accepts. The two short forms are non-standard
# aliases seen in the wild (not IANA-registered); accepted at the gate only.
_POWERPOINT_MIMETYPES: frozenset[str] = frozenset({PPTX_MIMETYPE, PPT_MIMETYPE, "application/pptx", "application/ppt"})

# Legacy binary .ppt mimetypes: the registered type plus its non-standard alias.
_LEGACY_PPT_MIMETYPES: frozenset[str] = frozenset({PPT_MIMETYPE, "application/ppt"})

# A legacy binary .ppt is an OLE2 compound file: every such file starts with this
# 8-byte signature, and an OOXML .pptx never does (it is a ZIP). Sniffing these
# bytes lets us detect the real format when the mimetype is missing or wrong
# (e.g. an OOXML .pptx served as application/vnd.ms-powerpoint, or a binary
# .ppt renamed to .pptx).
_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

# PowerPoint extensions this extractor accepts (lowercase, without the dot).
_POWERPOINT_EXTENSIONS: frozenset[str] = frozenset({"pptx", "ppt"})


class PowerPointRoute(StrEnum):
    """Which delegate handled, or must handle, a document."""

    XML = "xml"
    PYMUPDF = "pymupdf"
    OCR = "ocr"


class SmartPowerPointExtractorRuntimeOptions(BaseModel):
    """Per-request overrides for :class:`SmartPowerPointExtractor`.

    A single nullable route rather than a pair of booleans, so the contradictory "both true"
    state is unrepresentable.
    """

    model_config = ConfigDict(frozen=True)

    force_route: PowerPointRoute | None = None
    """Skip the assessment and use this delegate. ``None`` assesses the document."""


@runtime_checkable
class SmartPowerPointContext(Protocol):
    """Protocol for contexts carrying smart-PowerPoint runtime options.

    Users subclass ``IngestContext`` and add a
    ``smart_powerpoint_options: SmartPowerPointExtractorRuntimeOptions`` field.
    """

    smart_powerpoint_options: SmartPowerPointExtractorRuntimeOptions


_DEFAULT_SMART_POWERPOINT_OPTIONS = SmartPowerPointExtractorRuntimeOptions()


def get_smart_powerpoint_options(context: object) -> SmartPowerPointExtractorRuntimeOptions:
    """Return smart-PowerPoint options from *context*, or defaults if it is not a SmartPowerPointContext."""
    if isinstance(context, SmartPowerPointContext):
        return context.smart_powerpoint_options
    return _DEFAULT_SMART_POWERPOINT_OPTIONS


def _extension_of(file: File) -> str:
    """The file's lowercase extension without its dot.

    Name first, then path: path is an opaque locator (blob key, signed URL with query params)
    and often has no usable suffix. Matches ``LegacyOfficeExtractor._get_extension``.
    """
    suffix = Path(file.name).suffix or Path(file.path).suffix
    return suffix.lower().lstrip(".")


def _is_legacy_ppt(file: File) -> bool:
    """Whether *file* is a legacy binary ``.ppt``.

    The bytes decide when they are available — an OLE2 compound file is legacy, a
    ZIP (OOXML) is not — so a mislabelled file is classified by content rather than
    by its declared mimetype or extension. Without bytes (or with unrecognised
    bytes), the declared mimetype decides when present and the extension otherwise.
    """
    raw = file.raw
    if raw.startswith(_OLE2_MAGIC):
        return True
    if raw.startswith(_ZIP_MAGIC):
        return False
    mimetype: str | None = file.metadata.get(MIMETYPE_METADATA_KEY)
    if mimetype:
        return mimetype in _LEGACY_PPT_MIMETYPES
    return _extension_of(file) == "ppt"


def is_powerpoint(file: File) -> bool:
    """Whether *file* is a PowerPoint, by declared mimetype when present and extension otherwise.

    Public because a caller that routes a mixed set of files needs to ask the same question
    :class:`SmartPowerPointExtractor` asks, and must get the same answer.
    """
    mimetype: str | None = file.metadata.get(MIMETYPE_METADATA_KEY)
    if mimetype:
        return mimetype in _POWERPOINT_MIMETYPES
    return _extension_of(file) in _POWERPOINT_EXTENSIONS


class SmartPowerPointExtractor(DocumentExtractor):
    """Extracts a PowerPoint locally when it has a usable text layer, and via OCR when it does not.

    PowerPoint only (``.pptx`` and ``.ppt``); any other input is rejected. Both delegates are
    injected, so their own configuration (OCR model, image limits) stays with them.

    Args:
        xml_extractor: Local extractor for ``.pptx`` files. Parses the OOXML directly,
            preserving slide boundaries and title/body structure as markdown. When
            ``None``, a :class:`PptxXmlExtractor` is constructed from
            ``include_image_annotation`` and ``include_image_base64``.
        ocr_extractor: OCR extractor, used whenever local extraction fails or the text
            layer is too thin — and for ``.ppt`` (binary, not OOXML) when no
            ``pymupdf_extractor`` is provided. Any
            :class:`DocumentExtractor` is accepted, so an air-gapped or gateway-fronted
            deployment can pass a self-hosted engine in place of
            :class:`MistralOCRExtractor`. Two obligations come with that, both of which
            ``MistralOCRExtractor`` already meets:

            - It receives the file *as it arrived*, so ``file.raw`` may be empty and the
              delegate must resolve the bytes itself. See ``bytes_loader`` below for why.
            - It is the last resort. When it raises, the document fails, because the branches
              that reach it have already established that no usable local text exists.

            The Mistral OCR API rejects binary ``.ppt``, so with the default
            :class:`MistralOCRExtractor` a ``.ppt`` file fails fast with
            :class:`UnsupportedContentError` instead of reaching the API.
        include_image_annotation: When ``True`` and ``xml_extractor`` is ``None``, the
            internally constructed :class:`PptxXmlExtractor` emits a separate
            :class:`ChunkType.IMAGE_ANNOTATION` chunk for each detected image. Ignored when
            ``xml_extractor`` is provided — configure the delegate directly instead. Does not
            affect the OCR delegate: :class:`MistralOCRExtractor` has its own
            ``include_image_annotation`` parameter that controls the same behaviour on the OCR
            path. Configure it on the ``ocr_extractor`` instance directly, as
            :class:`SmartPDFExtractor` does.
        include_image_base64: When ``True`` (requires ``include_image_annotation``) and
            ``xml_extractor`` is ``None``, the base64-encoded image bytes are stored in the
            annotation chunk's metadata. Ignored when ``xml_extractor`` is provided. Does not
            affect the OCR delegate: configure ``include_image_base64`` on the
            ``ocr_extractor`` instance directly.
        min_chars_per_page: Mean characters per page at or above which the local result is
            accepted. See :data:`DEFAULT_MIN_CHARS_PER_PAGE` for why the default is what it is.
        pymupdf_extractor: Local extractor for ``.ppt`` files (binary, not OOXML) that the XML
            parser cannot open. When provided, ``.ppt`` files fall back to this delegate
            instead of OCR — avoiding the API cost at the expense of a PyMuPDF Pro licence.
            When ``None`` (default), ``.ppt`` is only reachable through a custom
            ``ocr_extractor``: the Mistral OCR API rejects binary PowerPoint, so the default
            delegate path raises :class:`UnsupportedContentError`. For per-request control, set
            ``force_route`` in :class:`SmartPowerPointExtractorRuntimeOptions` to
            :attr:`PowerPointRoute.PYMUPDF`.
        bytes_loader: Resolves the file's bytes when ``file.raw`` is empty. Required for the
            local route in deployments that pass documents by reference: ``PptxXmlExtractor``
            reads ``file.raw`` and nothing else, so without a loader every such document routes
            to OCR and the extractor saves nothing.

            The loaded bytes are used for the local attempt only. The OCR delegate always
            receives the file exactly as it arrived, because ``MistralOCRExtractor`` builds an
            inline base64 data URL when ``file.raw`` is populated and only uses its own
            ``url_resolver`` when it is empty - handing it a filled-in ``raw`` would silently
            convert every OCR upload from a signed URL into a full inline request body. That
            asymmetry is preserved for every delegate rather than being made conditional on the
            Mistral one, so the contract does not vary by implementation.

    Recommended splitter: :class:`~mistralai.search.toolkit.ingestion.text_splitters.markdown.MarkdownTextSplitter`.
    Both the XML and OCR paths produce markdown (``#`` headings per slide), so the same
    splitter applies regardless of which delegate handled the document. The markdown splitter
    groups small slides up to ``chunk_size``, keeping the number of embeddings low while
    preserving the title/body structure. A page-based splitter would yield one chunk per slide
    (one embedding per slide), which is wasteful for decks with many short slides.
    """

    def __init__(
        self,
        *,
        xml_extractor: PptxXmlExtractor | None = None,
        ocr_extractor: DocumentExtractor,
        include_image_annotation: bool = False,
        include_image_base64: bool = False,
        min_chars_per_page: float = DEFAULT_MIN_CHARS_PER_PAGE,
        pymupdf_extractor: DocumentExtractor | None = None,
        bytes_loader: BytesLoader | None = None,
    ) -> None:
        super().__init__()
        if xml_extractor is not None:
            self._xml_extractor = xml_extractor
        else:
            self._xml_extractor = PptxXmlExtractor(
                include_image_annotation=include_image_annotation,
                include_image_base64=include_image_base64,
            )
        self._ocr_extractor = ocr_extractor
        self._min_chars_per_page = min_chars_per_page
        self._pymupdf_extractor = pymupdf_extractor
        self._bytes_loader = bytes_loader

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> Document:
        """Extract *file*, choosing the delegate from the document's own text layer.

        Returns the chosen delegate's own document. On the local route that is always a
        :class:`PptxXmlDocument`; on the OCR route it is whatever ``ocr_extractor`` returns,
        which is an :class:`OCRDocument` only when that delegate is the Mistral one.
        """
        self._reject_non_powerpoint(file)

        force_route = get_smart_powerpoint_options(context).force_route
        if force_route is PowerPointRoute.OCR:
            return await self._extract_via_ocr(file, context, reason="forced_by_context")

        if force_route is PowerPointRoute.PYMUPDF:
            if self._pymupdf_extractor is None:
                raise DocumentExtractorException(
                    f"Cannot honour force_route=pymupdf for '{file.name}': no pymupdf_extractor was provided"
                )
            local_file = await self._load_local_bytes(file)
            if local_file is None:
                raise DocumentExtractorException(
                    f"Cannot honour force_route=pymupdf for '{file.name}': local bytes are unavailable "
                    "(file.raw is empty and no bytes_loader is configured, or the loader failed)"
                )
            logger.info(
                "Routing PowerPoint to PyMuPDF (forced by context)",
                filename=file.name,
                route=PowerPointRoute.PYMUPDF.value,
                reason="forced_by_context",
            )
            try:
                return await self._pymupdf_extractor.extract(local_file, context=context)
            except Exception as exc:
                raise UnparseableDocumentError(
                    f"force_route=pymupdf was requested for '{file.name}' but local extraction failed: {exc}"
                ) from exc

        local_file = await self._load_local_bytes(file)
        if local_file is None:
            if force_route is PowerPointRoute.XML:
                raise DocumentExtractorException(
                    f"Cannot honour force_route=xml for '{file.name}': local bytes are unavailable "
                    "(file.raw is empty and no bytes_loader is configured, or the loader failed)"
                )
            return await self._extract_via_ocr(file, context, reason="no_local_bytes")

        # .ppt is binary, not OOXML — PptxXmlExtractor cannot open it. Route directly
        # to PyMuPDF (if provided) or OCR without attempting the XML parse.
        is_ppt = _is_legacy_ppt(local_file)
        if is_ppt and force_route is not PowerPointRoute.XML:
            if self._pymupdf_extractor is not None:
                try:
                    document = await self._pymupdf_extractor.extract(local_file, context=context)
                except Exception as pymupdf_exc:
                    logger.warning(
                        "PyMuPDF extraction failed for .ppt, falling back to OCR",
                        filename=file.name,
                        error=str(pymupdf_exc),
                    )
                    return await self._extract_via_ocr(file, context, reason="pymupdf_failed")

                verdict = assess_text_layer(document)
                if verdict.chars_per_page >= self._min_chars_per_page:
                    logger.info(
                        "Routed .ppt to PyMuPDF (text layer sufficient)",
                        filename=file.name,
                        route=PowerPointRoute.PYMUPDF.value,
                        reason="text_layer_sufficient",
                        chars_per_page=verdict.chars_per_page,
                        page_coverage=verdict.page_coverage,
                        total_pages=verdict.total_pages,
                        pages_with_text=verdict.pages_with_text,
                        min_chars_per_page=self._min_chars_per_page,
                    )
                    return document

                return await self._extract_via_ocr(file, context, reason="ppt_text_layer_insufficient", verdict=verdict)
            return await self._extract_via_ocr(file, context, reason="ppt_binary")

        try:
            document = await self._xml_extractor.extract(local_file, context=context)
        except Exception as exc:
            if force_route is PowerPointRoute.XML:
                raise UnparseableDocumentError(
                    f"force_route=xml was requested for '{file.name}' but local extraction failed: {exc}"
                ) from exc
            logger.warning(
                "Local PowerPoint extraction failed, falling back to OCR",
                filename=file.name,
                error=str(exc),
            )
            return await self._extract_via_ocr(file, context, reason="xml_failed")

        verdict = assess_text_layer(document)
        if force_route is PowerPointRoute.XML or verdict.chars_per_page >= self._min_chars_per_page:
            logger.info(
                "Routed PowerPoint to local extraction",
                filename=file.name,
                route=PowerPointRoute.XML.value,
                reason="forced_by_context" if force_route is PowerPointRoute.XML else "text_layer_sufficient",
                chars_per_page=verdict.chars_per_page,
                page_coverage=verdict.page_coverage,
                total_pages=verdict.total_pages,
                pages_with_text=verdict.pages_with_text,
                min_chars_per_page=self._min_chars_per_page,
            )
            return document

        return await self._extract_via_ocr(file, context, reason="text_layer_insufficient", verdict=verdict)

    async def _extract_via_ocr(
        self,
        file: File,
        context: IngestContext,
        *,
        reason: str,
        verdict: TextLayerVerdict | None = None,
    ) -> Document:
        """Delegate to OCR, passing *file* through untouched so its bytes stay unresolved.

        Raises :class:`UnsupportedContentError` for legacy ``.ppt`` when the delegate is the
        default :class:`MistralOCRExtractor`: the OCR API rejects binary PowerPoint, so the
        call would fail there. Custom delegates are passed through untouched.
        """
        if _is_legacy_ppt(file) and isinstance(self._ocr_extractor, MistralOCRExtractor):
            raise UnsupportedContentError(
                f"Cannot extract legacy .ppt file '{file.name}': the Mistral OCR API does not "
                "support binary PowerPoint. Provide a pymupdf_extractor (PyMuPDF Pro) to handle "
                ".ppt locally, or pass a custom ocr_extractor that supports the format."
            )
        logger.info(
            "Routed PowerPoint to OCR",
            filename=file.name,
            route=PowerPointRoute.OCR.value,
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
            logger.warning(
                "PowerPoint bytes_loader failed; local extraction unavailable",
                filename=file.name,
                error_type=type(exc).__name__,
            )
            return None
        if not raw:
            return None
        return file.model_copy(update={"raw": raw})

    @staticmethod
    def _reject_non_powerpoint(file: File) -> None:
        """Raise unless *file* is a PowerPoint, by declared mimetype when present and extension otherwise."""
        if is_powerpoint(file):
            return
        mimetype = file.metadata.get(MIMETYPE_METADATA_KEY)
        if mimetype:
            raise UnsupportedContentError(
                f"SmartPowerPointExtractor only handles PowerPoint formats"
                f" ({', '.join(sorted(_POWERPOINT_MIMETYPES))}), "
                f"got '{mimetype}' for '{file.name}'"
            )
        raise UnsupportedContentError(
            f"SmartPowerPointExtractor only handles PowerPoint formats"
            f" ({', '.join(sorted(_POWERPOINT_EXTENSIONS))}), "
            f"got extension '{_extension_of(file)}' for '{file.name}'"
        )


__all__ = [
    "DEFAULT_MIN_CHARS_PER_PAGE",
    "PowerPointRoute",
    "SmartPowerPointContext",
    "SmartPowerPointExtractor",
    "SmartPowerPointExtractorRuntimeOptions",
    "get_smart_powerpoint_options",
    "is_powerpoint",
]
