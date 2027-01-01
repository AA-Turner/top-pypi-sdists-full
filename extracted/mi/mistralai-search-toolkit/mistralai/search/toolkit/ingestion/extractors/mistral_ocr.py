import asyncio
import base64
import hashlib
import inspect
import mimetypes
import re
from collections.abc import Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from types import UnionType
from typing import Any, Literal, Mapping, Never, Protocol, override, runtime_checkable

from mistralai.client import Mistral
from mistralai.client.models import (
    Block,
    DocumentURLChunk,
    ImageURLChunk,
    OCRCaptionBlock,
    OCRCodeBlock,
    OCREquationBlock,
    OCRFooterBlock,
    OCRHeaderBlock,
    OCRImageBlock,
    OCRListBlock,
    OCRPageObject,
    OCRReferencesBlock,
    OCRResponse,
    OCRSignatureBlock,
    OCRTableBlock,
    OCRTextBlock,
    OCRTitleBlock,
    UnknownBlock,
)
from mistralai.client.models.ocrasidetextblock import OCRAsideTextBlock
from mistralai.client.types.basemodel import Unset
from mistralai.extra import response_format_from_pydantic_model
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.errors import PyPdfError
from pypdf.generic import DictionaryObject, NameObject, StreamObject
from structlog import get_logger

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.common.config import settings
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext, resolve_mistral_http_headers
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentFileMetadata,
    ExtractorType,
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    SourceId,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import (
    OcrProviderException,
    UnparseableDocumentError,
    UnsplittablePdfError,
    UnsupportedContentError,
)
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.extractors.mimetypes import (
    DEFAULT_MIME_REGISTRY,
    IMAGE_EXTENSIONS,
    IMAGE_MIMETYPES,
    PDF_MIMETYPE,
)

logger = get_logger(__name__)

MISTRAL_OCR_MODEL_V3 = "mistral-ocr-2512"
MISTRAL_OCR_MODEL_V4_0 = "mistral-ocr-4-0"
MISTRAL_OCR_MODEL_V4 = "mistral-ocr-4"
MISTRAL_OCR_MODEL_LATEST = "mistral-ocr-latest"

MistralOCRModel = Literal[
    "mistral-ocr-2512",
    "mistral-ocr-4-0",
    "mistral-ocr-4",
    "mistral-ocr-latest",
]


def supports_bounding_blocks(model: MistralOCRModel | str) -> bool:
    """
    Whether a model supports the 'use_bound_blocks' runtime option.

    See `MistralOCRExtractorRuntimeOptions`
    """
    match model:
        case "mistral-ocr-2512":
            return False
        case "mistral-ocr-4":
            return True
        case "mistral-ocr-4-0":
            return True
        case "mistral-ocr-latest":
            return True
        case v:
            logger.warning("Using 'bounding blocks' feature with an unknown ocr model version", version=v)
            return True


def assert_all_covered(arg: Never, type: UnionType) -> Never:
    raise AssertionError(f"{arg} not covered in match statement for {type}")


class OCRDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType | None = "ocr"
    total_pages: int


class OCRDocument(Document):
    metadata: OCRDocumentMetadata
    chunks: Sequence[PagedDocumentChunk]


class _OcrChunkMetadata(PagedDocumentChunkMetadata):
    """Confidence scores aggregated over the page or block the chunk was extracted from.

    Text splitters copy them as-is to every sub-chunk, so they describe the source page or
    block, not the sub-chunk's own text.
    """

    average_confidence_score: float | None = None
    minimum_confidence_score: float | None = None


class _BoundingBlockDocumentChunkMetadata(_OcrChunkMetadata):
    """
    Chunk metadata for bounding-block extracted sources.

    The OCR 4 API returns types for the data it contains, refer to the online
    documentation for a full list of types.

    The bounding block x,y coordinates can be used in conjunction with a page
    number to navigate directly to a source in a document.
    """

    bounding_block_type: str
    top_left_x: int
    top_left_y: int
    bottom_right_x: int
    bottom_right_y: int


class _ImageAnnotationChunkMetadata(PagedDocumentChunkMetadata):
    image_ref_id: str
    image_base64: str | None = None


class _ImageBboxAnnotation(BaseModel):
    model_config = ConfigDict(frozen=True)

    description: str = Field(description=settings["image_bbox_annotation"]["description"])


@dataclass(frozen=True)
class _EffectiveMistralOcrOptions:
    include_image_base64: bool
    include_image_annotation: bool
    image_limit: int | None
    pages: Sequence[int] | None
    use_bounding_blocks: bool


class MistralOCRExtractorRuntimeOptions(BaseModel):
    """Per-request overrides for :class:`MistralOCRExtractor`.

    When a field is *not* ``None`` it takes precedence over the
    corresponding init-time value on the extractor.
    """

    model_config = ConfigDict(frozen=True)

    include_image_base64: bool | None = None
    include_image_annotation: bool | None = None
    image_limit: int | None = None
    pages: Sequence[int] | None = None
    use_bounding_blocks: bool | None = None


@runtime_checkable
class MistralOCRContext(Protocol):
    """Protocol for contexts carrying Mistral OCR runtime options.

    Users subclass ``IngestContext`` and add a
    ``mistral_ocr_options: MistralOCRExtractorRuntimeOptions`` field.
    """

    mistral_ocr_options: MistralOCRExtractorRuntimeOptions


_DEFAULT_OCR_OPTIONS = MistralOCRExtractorRuntimeOptions()


def get_mistral_ocr_options(
    context: object,
) -> MistralOCRExtractorRuntimeOptions:
    """Return OCR runtime options from *context*, or defaults (all ``None``) if not a :class:`MistralOCRContext`."""
    if isinstance(context, MistralOCRContext):
        return context.mistral_ocr_options
    return _DEFAULT_OCR_OPTIONS


@dataclass(frozen=True)
class _OcrFilePrep:
    extension: str
    is_pdf: bool
    is_image: bool
    pdf_bytes: bytes | None = None
    file_size_bytes: int | None = None
    total_pages: int | None = None


# Blocks within one page are joined with this separator.
_BLOCK_SEPARATOR = "\n"

UrlResolver = Callable[[File], str | Awaitable[str]]
BytesLoader = Callable[[File], bytes | Awaitable[bytes]]
UsageCallback = Callable[[int, Mapping[str, Any]], None | Awaitable[None]]
CleanupCallback = Callable[[], None | Awaitable[None]]


def _usage_file_key(file: File) -> str:
    """Identifies the file in usage callbacks, the same on every retry and different per email attachment."""
    return hashlib.sha256(f"{file.path}\0{file.name}\0".encode() + file.raw).hexdigest()[:16]


@dataclass(frozen=True)
class OcrSource:
    url: str
    cleanup: CleanupCallback | None = None
    is_image: bool = False


PartUploader = Callable[[File, bytes, int], OcrSource | Awaitable[OcrSource]]


@dataclass(frozen=True)
class _OcrSourcePlan:
    sources: list[tuple[OcrSource, int | None]]
    cleanup_tasks: list[CleanupCallback]


@dataclass
class _OCRProcessingResult:
    pages: list[PagedDocumentChunk]
    markdown_pages: list[str]
    offset: int
    image_count: int


class _MissingImageAnnotation:
    """
    Tag class used to relay that an expected image annotation is missing.
    """


class UnknownBlockError(RuntimeError):
    def __init__(self, data: Any):
        super().__init__("unknown block")
        self.data = data


EndOffset = int
Annotation = str
Base64 = str
ImageMapping = dict[str, tuple[Annotation, Base64]]


@dataclass
class _DocumentChunkOutput:
    chunk: PagedDocumentChunk
    image: bool = False
    image_annotation: PagedDocumentChunk | _MissingImageAnnotation | None = None


def _aggregate_confidence(
    page: OCRPageObject,
    start_index: int,
    end_index: int,
) -> tuple[float, float] | None:
    """Return (average, minimum) confidence for words whose start_index falls in [start, end).

    Applies the same average/minimum methodology as the page-level scores, but scoped
    to the character range of a specific chunk so each chunk gets its own score.
    Returns None when no word scores fall within the range.
    """
    scores_obj = getattr(page, "confidence_scores", None)
    word_scores = getattr(scores_obj, "word_confidence_scores", None) or []
    values = [w.confidence for w in word_scores if start_index <= w.start_index < end_index]
    if not values:
        if len(page.markdown[start_index:end_index]) > 0:
            logger.warning(
                "No word scores found for chunk, but chunk is not empty",
                start_index=start_index,
                end_index=end_index,
            )
        return None
    return sum(values) / len(values), min(values)


@runtime_checkable
class _NormalBlock(Protocol):
    content: str
    top_left_x: int
    top_left_y: int
    bottom_right_x: int
    bottom_right_y: int

    @property
    def type(self) -> str: ...


def _build_bounding_block_chunk_metadata(
    block: _NormalBlock,
    page: OCRPageObject,
    page_number: int,
    confidence_start_index: int,
    confidence_end_index: int,
    compute_confidence_scores: bool,
) -> PagedDocumentChunkMetadata:
    if compute_confidence_scores:
        confidence = _aggregate_confidence(page, confidence_start_index, confidence_end_index)
        if confidence is not None:
            avg, minimum = confidence
            return _BoundingBlockDocumentChunkMetadata(
                page_number=page_number,
                bounding_block_type=block.type,
                top_left_x=block.top_left_x,
                top_left_y=block.top_left_y,
                bottom_right_x=block.bottom_right_x,
                bottom_right_y=block.bottom_right_y,
                average_confidence_score=avg,
                minimum_confidence_score=minimum,
            )
    return _BoundingBlockDocumentChunkMetadata(
        page_number=page_number,
        bounding_block_type=block.type,
        top_left_x=block.top_left_x,
        top_left_y=block.top_left_y,
        bottom_right_x=block.bottom_right_x,
        bottom_right_y=block.bottom_right_y,
        average_confidence_score=None,
        minimum_confidence_score=None,
    )


def _block_to_document_chunk(
    block: Block,
    page: OCRPageObject,
    images: ImageMapping,
    image_offset: int,
    include_image_annotations: bool,
    include_image_base64: bool,
    start_offset: int,
    source_id: SourceId,
    page_number: int,
    page_start_offset: int,
    compute_confidence_scores: bool,
) -> _DocumentChunkOutput:
    """
    Turn a block into a document chunk.
    Raises `UnknownBlockError` if a block cannot be processed.

    Whenever new types are added in the Mistral SDK it will produce a linting
    error in this function.
    """

    def normal(block: _NormalBlock) -> _DocumentChunkOutput:
        content = sanitize_text(block.content)
        end_offset = start_offset + len(content)
        confidence_start_index = start_offset - page_start_offset
        return _DocumentChunkOutput(
            chunk=PagedDocumentChunk(
                source_id=source_id,
                locator=compute_page_locator(page_number, start_offset, end_offset),
                start_offset=start_offset,
                end_offset=end_offset,
                parent_ref=compute_id(source_id),
                content=content,
                metadata=_build_bounding_block_chunk_metadata(
                    block=block,
                    page=page,
                    confidence_start_index=confidence_start_index,
                    confidence_end_index=confidence_start_index + len(content),
                    compute_confidence_scores=compute_confidence_scores,
                    page_number=page_number,
                ),
            )
        )

    def image(block: OCRImageBlock) -> _DocumentChunkOutput:
        # OCR extracts image IDs sequentially (0, 1, 2, 3), but if we run a huge
        # pdf (for instance) split into pieces, OCR will start over at 0 on each
        # set of pages, which would leave us with repeated image IDs.
        #
        # This uses a counter we keep track of over the whole document, whether or not it's split,
        # mirroring how pages and content are tracked.
        image_id = f"img-{image_offset}.jpeg"

        if not include_image_annotations:
            content = f"![{image_id}]({image_id})"
            end_offset = start_offset + len(content)
            confidence_start_index = start_offset - page_start_offset
            return _DocumentChunkOutput(
                chunk=PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(page_number, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=content,
                    metadata=_build_bounding_block_chunk_metadata(
                        block=block,
                        page=page,
                        confidence_start_index=confidence_start_index,
                        confidence_end_index=confidence_start_index + len(content),
                        compute_confidence_scores=compute_confidence_scores,
                        page_number=page_number,
                    ),
                ),
                image=True,
                image_annotation=None,
            )

        if include_image_annotations and block.image_id not in images:
            content = f"![{image_id}]({image_id})"
            end_offset = start_offset + len(content)
            confidence_start_index = start_offset - page_start_offset
            return _DocumentChunkOutput(
                chunk=PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(page_number, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=content,
                    metadata=_build_bounding_block_chunk_metadata(
                        block=block,
                        page=page,
                        confidence_start_index=confidence_start_index,
                        confidence_end_index=confidence_start_index + len(content),
                        compute_confidence_scores=compute_confidence_scores,
                        page_number=page_number,
                    ),
                ),
                image=True,
                image_annotation=_MissingImageAnnotation(),
            )
        description, base64 = images[block.image_id]
        description = sanitize_text(description)

        content = f"![{description}]({image_id})"
        end_offset = start_offset + len(content)
        confidence_start_index = start_offset - page_start_offset
        return _DocumentChunkOutput(
            chunk=PagedDocumentChunk(
                source_id=source_id,
                locator=compute_page_locator(page_number, start_offset, end_offset),
                start_offset=start_offset,
                end_offset=end_offset,
                parent_ref=compute_id(source_id),
                content=content,
                metadata=_build_bounding_block_chunk_metadata(
                    block=block,
                    page=page,
                    confidence_start_index=confidence_start_index,
                    confidence_end_index=confidence_start_index + len(content),
                    compute_confidence_scores=compute_confidence_scores,
                    page_number=page_number,
                ),
            ),
            image=True,
            image_annotation=PagedDocumentChunk(
                source_id=source_id,
                locator=compute_page_locator(page_number, start_offset, end_offset, ChunkType.IMAGE_ANNOTATION),
                start_offset=start_offset,
                end_offset=end_offset,
                parent_ref=compute_id(source_id),
                chunk_type=ChunkType.IMAGE_ANNOTATION,
                content=description,
                metadata=_ImageAnnotationChunkMetadata(
                    page_number=page_number,
                    image_ref_id=image_id,
                    image_base64=base64 if include_image_base64 else None,
                ),
            ),
        )

    match block:
        case OCRAsideTextBlock():
            return normal(block)
        case OCRCaptionBlock():
            return normal(block)
        case OCRCodeBlock():
            return normal(block)
        case OCREquationBlock():
            return normal(block)
        case OCRFooterBlock():
            return normal(block)
        case OCRHeaderBlock():
            return normal(block)
        case OCRImageBlock():
            return image(block)
        case OCRListBlock():
            return normal(block)
        case OCRReferencesBlock():
            return normal(block)
        case OCRSignatureBlock():
            return normal(block)
        case OCRTableBlock():
            return normal(block)
        case OCRTextBlock():
            return normal(block)
        case OCRTitleBlock():
            return normal(block)
        case UnknownBlock():
            if isinstance(block.raw, _NormalBlock):
                return normal(block.raw)
            raise UnknownBlockError(data=block.raw)


def _create_image_mapping(page: OCRPageObject) -> ImageMapping:
    image_info: ImageMapping = {}
    for image in page.images:
        if not image.image_annotation:
            continue
        try:
            description = _ImageBboxAnnotation.model_validate_json(image.image_annotation).description
        except Exception:
            logger.warning(
                "Failed to parse image annotation, using raw annotation string",
            )
            description = image.image_annotation
        image_info[image.id] = (description, image.image_base64 or "")
    return image_info


# A name: "/" then every character up to a PDF whitespace or delimiter (ISO 32000-1, 7.2.2 and 7.3.5).
_PDF_NAME = re.compile(rb"/([^\x00\t\n\x0c\r /%()<>\[\]{}]*)")


def _names_in(content: bytes) -> set[str]:
    """Every name written in ``content``, decoded as pypdf decodes the keys of a dictionary.

    A byte scan, much faster than parsing the operators. It also finds names in strings, comments or
    inline image data: their resources are kept for nothing, never dropped while drawn.
    """
    names: set[str] = set()
    for raw in set(_PDF_NAME.findall(content)):
        name = NameObject.unnumber(raw)
        for charset in NameObject.CHARSETS:
            try:
                names.add(f"/{name.decode(charset)}")
                break
            except UnicodeDecodeError:
                continue
        else:
            names.add(f"/{name.decode('charmap')}")
    return names


def _resourceless_appearances(page: DictionaryObject) -> Iterator[StreamObject]:
    """The appearance streams of the annotations on ``page`` without /Resources of their own.

    Such a stream, a stamp's or a form field's for instance, draws with the page's resources.
    """
    annotations = page.get("/Annots")
    for annotation in annotations.get_object() if annotations is not None else []:
        appearances = annotation.get_object().get("/AP", DictionaryObject()).get_object()
        # /N, /R and /D are each a stream, or a dictionary of one stream per state.
        for appearance in appearances.values():
            appearance = appearance.get_object()
            states = [appearance] if isinstance(appearance, StreamObject) else appearance.values()
            for state in states:
                stream = state.get_object()
                if isinstance(stream, StreamObject) and "/Resources" not in stream:
                    yield stream


def _prune_resources(holder: DictionaryObject, pruned: set[int]) -> None:
    """Keep in the /Resources of ``holder`` (a page or form XObject) only the entries its content uses.

    A page otherwise carries every object of a /Resources dictionary shared by, or inherited from
    /Pages by, all pages, so a one-page part can be as large as the whole file. Shared dictionaries
    stay intact: ``holder`` gets a new one. If the content cannot be decoded, its resources stay whole.
    """
    if id(holder) in pruned:
        return
    pruned.add(id(holder))
    resources = holder.get("/Resources")
    resources = resources.get_object() if resources is not None else None
    if not isinstance(resources, DictionaryObject):
        return
    try:
        xobjects = resources.get("/XObject", DictionaryObject()).get_object()
        # get_contents() joins the streams of a /Contents array.
        content = holder.get_contents() if isinstance(holder, PageObject) else holder
        used = _names_in(content.get_data() if isinstance(content, StreamObject) else b"")
        if isinstance(holder, PageObject):
            for appearance in _resourceless_appearances(holder):
                used |= _names_in(appearance.get_data())
        # A form XObject without /Resources of its own draws with those of its caller.
        borrowers = [name for name in used if name in xobjects]
        while borrowers:
            form = xobjects[borrowers.pop()].get_object()
            if form.get("/Subtype") == "/Form" and "/Resources" not in form:
                new_names = _names_in(form.get_data()) - used
                used |= new_names
                borrowers.extend(name for name in new_names if name in xobjects)
    except Exception:
        logger.debug("Could not read PDF content, keeping its resources whole", exc_info=True)
        return

    kept = DictionaryObject()
    for category, entries in resources.items():
        entries_dict = entries.get_object()
        if isinstance(entries_dict, DictionaryObject):
            kept[category] = DictionaryObject({name: ref for name, ref in entries_dict.items() if name in used})
        else:
            kept[category] = entries
    holder[NameObject("/Resources")] = kept
    for ref in kept.get("/XObject", DictionaryObject()).values():
        xobject = ref.get_object()
        if isinstance(xobject, StreamObject) and xobject.get("/Subtype") == "/Form":
            _prune_resources(xobject, pruned)


class MistralOCRExtractor(DocumentExtractor):
    """OCR-based extractor that produces a Document with extractor_type='ocr'.

    Supports two input modes:
    - raw bytes: builds a `data:` URL from `file.raw` (default, backwards compatible)
    - remote URL: uses `file.path` directly when `file.raw` is empty (useful for signed URLs)
    """

    def __init__(
        self,
        client: Mistral | None = None,
        timeout_seconds: int = 900,
        model_name: MistralOCRModel | str = MISTRAL_OCR_MODEL_LATEST,
        strip_page_markdown: bool = True,
        populate_content: bool = True,
        max_file_size_bytes: int | None = None,
        pages_split_size: int | None = None,
        pages_group_size: int | None = None,
        url_resolver: UrlResolver | None = None,
        bytes_loader: BytesLoader | None = None,
        part_uploader: PartUploader | None = None,
        on_usage: UsageCallback | None = None,
        embed_tables: bool | None = None,
        include_image_base64: bool = False,
        include_image_annotation: bool = False,
        http_headers: Mapping[str, str] | None = None,
        image_limit: int | None = None,
        pages: Sequence[int] | None = None,
        use_bounding_blocks: bool = False,
        compute_confidence_score_per_chunk: bool = False,
    ):
        """
        :param client: Mistral client instance
        :param timeout_seconds: Timeout for API requests in seconds
        :param model_name: Mistral OCR model name
        :param strip_page_markdown: Whether to strip page markdown
        :param populate_content: If ``True``, set ``document.content`` to all page
            markdown joined with ``\\n\\n``. If ``False``, leave ``document.content``
            empty; per-page text is still available on ``document.chunks``.
        :param max_file_size_bytes: Maximum file size in bytes for PDF splitting
        :param pages_split_size: Maximum number of pages for PDF splitting
        :param pages_group_size: Maximum number of pages for request batching
        :param url_resolver: Function to resolve URLs for remote files
        :param bytes_loader: Function to load bytes from local files
        :param part_uploader: Function to upload PDF parts
        :param on_usage: Callback for usage statistics. Its context carries ``file_key``, stable per file across
            retries.
        :param embed_tables: Replace table reference placeholders (e.g. ``[tbl-0.md](tbl-0.md)``)
            with the actual markdown table content inline in the page chunk.
            Defaults to false unless using bounding blocks, in which case tables are always included.
        :param include_image_base64: Whether to include image base64 in OCR response
        :param include_image_annotation: Whether to include image annotation in OCR response
        :param http_headers: Additional HTTP headers for API requests
        :param image_limit: Maximum number of images to extract
        :param pages: Specific pages to process
        :param use_bounding_blocks: Use the bounding blocks feature introduced in Mistral OCR 4 to
            extract typed blocks from pages, and return navigation information out of the extractor.
        :param compute_confidence_score_per_chunk: Request word-level confidence scores from the API
            and aggregate them into ``average_confidence_score`` and ``minimum_confidence_score``
            on each chunk's metadata. Scores cover the whole page, or the whole block with
            ``use_bounding_blocks``. A text splitter run afterwards copies them unchanged to every
            sub-chunk; they are not recomputed for the sub-chunk's text.
        """
        super().__init__()
        self.client = client or build_mistral_client()
        self.model_name: MistralOCRModel | str = model_name
        self.timeout_seconds: int = timeout_seconds
        self.strip_page_markdown: bool = strip_page_markdown
        self.populate_content: bool = populate_content
        self.max_file_size_bytes: int | None = max_file_size_bytes
        self.pages_split_size: int | None = pages_split_size
        self.pages_group_size: int | None = pages_group_size
        self.url_resolver = url_resolver
        self.bytes_loader = bytes_loader
        self.part_uploader = part_uploader
        self.on_usage = on_usage
        self.use_bounding_blocks = use_bounding_blocks
        if embed_tables is None:
            if use_bounding_blocks:
                self.embed_tables = True
            else:
                self.embed_tables = False
        else:
            self.embed_tables = embed_tables
        self.include_image_base64 = include_image_base64
        self.include_image_annotation = include_image_annotation
        self.http_headers = http_headers
        self.image_limit = image_limit
        self.pages = pages
        self.compute_confidence_score_per_chunk: bool = compute_confidence_score_per_chunk

        if self.use_bounding_blocks and not supports_bounding_blocks(self.model_name):
            logger.error(
                "Cannot require `use_bounding_blocks` with a model that does not support it", model=self.model_name
            )
            raise ValueError("model does not support using bounding blocks")
        if self.use_bounding_blocks and not self.embed_tables:
            raise ValueError("tables are always embedded with bounding blocks")

    def _resolve_options(self, runtime_options: MistralOCRExtractorRuntimeOptions) -> _EffectiveMistralOcrOptions:
        """Merge per-request overrides with the extractor's init-time defaults."""
        return _EffectiveMistralOcrOptions(
            include_image_base64=runtime_options.include_image_base64
            if runtime_options.include_image_base64 is not None
            else self.include_image_base64,
            include_image_annotation=runtime_options.include_image_annotation
            if runtime_options.include_image_annotation is not None
            else self.include_image_annotation,
            image_limit=runtime_options.image_limit if runtime_options.image_limit is not None else self.image_limit,
            pages=runtime_options.pages if runtime_options.pages is not None else self.pages,
            use_bounding_blocks=runtime_options.use_bounding_blocks
            if runtime_options.use_bounding_blocks is not None
            else self.use_bounding_blocks,
        )

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> OCRDocument:
        document, _ = await self._extract_with_stats(file, context=context)
        return document

    async def _extract_with_stats(
        self,
        file: File,
        *,
        context: IngestContext = IngestContext(),
    ) -> tuple[OCRDocument, int]:
        all_chunks: list[PagedDocumentChunk] = []
        markdown_parts: list[str] = []
        total_page_count = 0
        char_offset = 0
        source_id = file.source_id

        options = self._resolve_options(get_mistral_ocr_options(context))
        prep: _OcrFilePrep = await self._prepare_file(file)
        plan: _OcrSourcePlan = await self._build_ocr_sources(file, prep=prep, options=options)

        try:
            request_count = self._count_requests(plan.sources, pages=options.pages)
            request_index = 0
            pages_processed_total = 0

            image_offset = 0
            for source, page_count in plan.sources:
                for response in await self._perform_requests_for_source(
                    source=source,
                    page_count=page_count,
                    pages=options.pages,
                    context=context,
                ):
                    request_index += 1
                    pages_processed = self._get_pages_processed(response)
                    pages_processed_total += pages_processed

                    if self.on_usage is not None:
                        await self._maybe_await(
                            self.on_usage(
                                pages_processed,
                                {
                                    "request_index": request_index,
                                    "request_count": request_count,
                                    "pages_processed_total": pages_processed_total,
                                    "is_final": request_index == request_count,
                                    "file_key": _usage_file_key(file),
                                },
                            )
                        )

                    processing_result = (
                        self._process_ocr_pages(
                            response,
                            page_number_offset=total_page_count,
                            char_offset=char_offset,
                            include_image_annotation=options.include_image_annotation,
                            include_image_base64=options.include_image_base64,
                            source_id=source_id,
                        )
                        if not options.use_bounding_blocks
                        else self._process_ocr_pages_blocks(
                            response,
                            page_number_offset=total_page_count,
                            image_offset=image_offset,
                            char_offset=char_offset,
                            include_image_annotation=options.include_image_annotation,
                            include_image_base64=options.include_image_base64,
                            source_id=source_id,
                        )
                    )
                    total_page_count += len(response.pages)
                    char_offset = processing_result.offset
                    if options.use_bounding_blocks and len(processing_result.markdown_pages) > 0:
                        char_offset = next_page_start(char_offset)
                    all_chunks.extend(processing_result.pages)
                    markdown_parts.extend(processing_result.markdown_pages)
                    image_offset += processing_result.image_count

            content = join_pages(markdown_parts) if self.populate_content else ""

            return (
                OCRDocument(
                    source_id=source_id,
                    content=content,
                    metadata=OCRDocumentMetadata(
                        filename=file.name,
                        filepath=file.path,
                        total_pages=total_page_count,
                    ),
                    chunks=all_chunks,
                ),
                pages_processed_total,
            )
        finally:
            await self._execute_cleanup_tasks(plan.cleanup_tasks)

    async def _execute_cleanup_tasks(self, cleanup_tasks: list[CleanupCallback]) -> None:
        if not cleanup_tasks:
            return
        try:
            results = await asyncio.gather(
                *(self._maybe_await(task()) for task in cleanup_tasks),
                return_exceptions=True,
            )
        except asyncio.CancelledError:
            raise
        for exc in results:
            if isinstance(exc, BaseException):
                logger.warning("OCR cleanup failed", error=str(exc))

    def _should_split_pdf(
        self,
        *,
        file_size_bytes: int | None,
        total_pages: int | None,
    ) -> bool:
        if self.max_file_size_bytes is None or self.pages_split_size is None:
            return False
        if file_size_bytes is None or total_pages is None:
            return False
        return not (total_pages < self.pages_split_size and file_size_bytes < self.max_file_size_bytes)

    @staticmethod
    def _classify_file(file: File) -> tuple[str, bool, bool]:
        extension = Path(file.path or file.name).suffix.lower().lstrip(".")
        mimetype = file.metadata.get("mimetype")
        if mimetype:
            is_pdf = mimetype == PDF_MIMETYPE
            is_image = mimetype in IMAGE_MIMETYPES
        else:
            is_pdf = extension == "pdf"
            is_image = extension in IMAGE_EXTENSIONS
        return extension, is_pdf, is_image

    async def _prepare_file(self, file: File) -> _OcrFilePrep:
        extension, is_pdf, is_image = self._classify_file(file)
        pdf_bytes: bytes | None = None
        file_size_bytes: int | None = None
        total_pages: int | None = None

        needs_pdf_bytes = is_pdf and any(
            value is not None
            for value in (
                self.max_file_size_bytes,
                self.pages_split_size,
                self.pages_group_size,
            )
        )
        if needs_pdf_bytes:
            pdf_bytes = await self._load_bytes(file)
            file_size_bytes = len(pdf_bytes)
            total_pages = self._get_pdf_page_count(pdf_bytes)

        if not is_pdf and self.max_file_size_bytes is not None:
            raw_bytes = file.raw or b""
            if not raw_bytes and self.bytes_loader is not None:
                raw_bytes = await self._load_bytes(file)
            if raw_bytes and len(raw_bytes) >= self.max_file_size_bytes:
                raise NotImplementedError(
                    f"File is larger than {self.max_file_size_bytes} and OCR splitting"
                    f" is not supported for extension '{extension}'"
                )

        return _OcrFilePrep(
            extension=extension,
            is_pdf=is_pdf,
            is_image=is_image,
            pdf_bytes=pdf_bytes,
            file_size_bytes=file_size_bytes,
            total_pages=total_pages,
        )

    async def _build_ocr_sources(
        self,
        file: File,
        *,
        prep: _OcrFilePrep,
        options: _EffectiveMistralOcrOptions,
    ) -> _OcrSourcePlan:
        """Plan document URLs to OCR (source-level splitting).

        Decides how many ``OcrSource`` URLs are needed before any API calls:
        one URL when ``options.pages`` pins a page subset, multiple URLs when a
        large PDF must be split by ``max_file_size_bytes`` / ``pages_split_size``,
        otherwise a single URL for the whole file.
        """
        sources: list[tuple[OcrSource, int | None]] = []
        cleanup_tasks: list[CleanupCallback] = []

        if options.pages is not None:
            source = OcrSource(url=await self._resolve_url(file), is_image=prep.is_image)
            sources = [(source, None)]
        elif prep.is_pdf and self._should_split_pdf(
            file_size_bytes=prep.file_size_bytes,
            total_pages=prep.total_pages,
        ):
            pdf_bytes = prep.pdf_bytes
            if pdf_bytes is None:
                pdf_bytes = await self._load_bytes(file)

            for part_index, (part_bytes, part_pages) in enumerate(self._split_pdf_bytes(pdf_bytes)):
                if self.part_uploader is not None:
                    part_source = await self._maybe_await(self.part_uploader(file, part_bytes, part_index))
                    sources.append((part_source, part_pages))
                    if part_source.cleanup is not None:
                        cleanup_tasks.append(part_source.cleanup)
                else:
                    sources.append(
                        (
                            OcrSource(url=self._build_data_url(part_bytes, "application/pdf")),
                            part_pages,
                        )
                    )
        else:
            source = OcrSource(url=await self._resolve_url(file), is_image=prep.is_image)
            sources = [(source, prep.total_pages)]

        return _OcrSourcePlan(sources=sources, cleanup_tasks=cleanup_tasks)

    async def _load_bytes(self, file: File) -> bytes:
        if file.raw:
            return file.raw
        if self.bytes_loader is None:
            raise ValueError("bytes_loader is required when file.raw is empty")
        result: bytes = await self._maybe_await(self.bytes_loader(file))
        return result

    async def _resolve_url(self, file: File) -> str:
        if file.raw:
            mimetype = self._resolve_mimetype(file)
            return self._build_data_url(file.raw, mimetype)
        if self.url_resolver is not None:
            return str(await self._maybe_await(self.url_resolver(file)))
        url = (file.path or "").strip()
        if not url:
            raise ValueError("MistralOCRExtractor requires either non-empty file.raw or a URL in file.path")
        return url

    def _resolve_mimetype(self, file: File) -> str:
        mimetype = "application/octet-stream"
        suffix = Path(file.path or file.name).suffix
        if suffix:
            try:
                mimetype, _ = DEFAULT_MIME_REGISTRY.resolve(
                    mimetype=None,
                    extension=suffix,
                )
            except UnsupportedContentError:
                guessed, _ = mimetypes.guess_type(file.path or file.name)
                if guessed:
                    return guessed
                logger.warning(
                    "Could not resolve mimetype for '%s', falling back to 'application/octet-stream'",
                    file.name,
                )
        return mimetype

    @staticmethod
    def _build_data_url(data: bytes, mimetype: str) -> str:
        base64_data = base64.b64encode(data).decode("utf-8")
        return f"data:{mimetype};base64,{base64_data}"

    @staticmethod
    def _get_pdf_page_count(pdf_bytes: bytes) -> int:
        try:
            reader = PdfReader(BytesIO(pdf_bytes))
            return len(reader.pages)
        except PyPdfError as exc:
            raise UnparseableDocumentError("Failed to read PDF: the file is truncated or corrupt") from exc

    def _split_pdf_bytes(self, pdf_bytes: bytes) -> list[tuple[bytes, int]]:
        if self.max_file_size_bytes is None or self.pages_split_size is None:
            raise ValueError("max_file_size_bytes and pages_split_size must be set to split PDFs")

        max_file_size_bytes = int(self.max_file_size_bytes)
        pages_split_size = int(self.pages_split_size)
        pages_group_size = int(self.pages_group_size or 0)

        if max_file_size_bytes <= 0 or pages_split_size <= 0:
            raise ValueError("max_file_size_bytes and pages_split_size must be set to split PDFs")

        try:
            return self._split_pdf_pages(pdf_bytes, max_file_size_bytes, pages_split_size, pages_group_size)
        except PyPdfError as exc:
            raise UnparseableDocumentError("Failed to split PDF: the file is truncated or corrupt") from exc

    @staticmethod
    def _split_pdf_pages(
        pdf_bytes: bytes,
        max_file_size_bytes: int,
        pages_split_size: int,
        pages_group_size: int,
    ) -> list[tuple[bytes, int]]:
        reader = PdfReader(BytesIO(pdf_bytes))
        num_pages = len(reader.pages)
        file_size = len(pdf_bytes)

        limit_nb_page = pages_split_size
        if pages_group_size > 0:
            limit_nb_page = min(limit_nb_page, pages_group_size)

        parts: list[tuple[bytes, int]] = []
        pruned: set[int] = set()
        previous_start_page: int | None = None
        start_page = 0
        while start_page < num_pages:
            if previous_start_page == start_page:
                raise RuntimeError("Infinite loop detected while splitting PDF")
            previous_start_page = start_page

            # How many pages of the file's average size fit. Parts keep only the resources their pages
            # draw, so they can be much smaller: below one page, one page is tried anyway.
            estimate = num_pages * max_file_size_bytes // file_size
            batch_size = max(min(estimate, limit_nb_page), 1)

            valid_chunk = False
            current_num_pages: int | None = None

            while not valid_chunk and batch_size > 0:
                end_page = min(start_page + batch_size, num_pages)
                writer = PdfWriter()
                for page_num in range(start_page, end_page):
                    page = reader.pages[page_num]
                    _prune_resources(page, pruned)
                    writer.add_page(page)
                chunk_buffer = BytesIO()
                writer.write(chunk_buffer)
                chunk_bytes = chunk_buffer.getvalue()

                if len(chunk_bytes) <= max_file_size_bytes and (end_page - start_page) <= limit_nb_page:
                    valid_chunk = True
                    current_num_pages = end_page - start_page
                elif batch_size == 1:
                    # Document Library matches on both messages (COE-682). The second is kept for files
                    # whose average page is over the limit too.
                    error = UnsplittablePdfError(
                        "PDF contains a page too large to OCR within max_file_size_bytes"
                        if estimate
                        else "PDF is too large to be split within the configured limits"
                    )
                    error.add_note(f"page_index={start_page} chunk_bytes={len(chunk_bytes)} num_pages={num_pages}")
                    raise error
                else:
                    batch_size = max(batch_size // 2, 1)

            if valid_chunk and current_num_pages is not None:
                parts.append((chunk_bytes, current_num_pages))
                start_page = start_page + current_num_pages
            else:
                raise RuntimeError("Unable to split PDF into valid parts")

        return parts

    @staticmethod
    def _get_pages_processed(response: OCRResponse) -> int:
        pages_processed = len(getattr(response, "pages", []) or [])
        usage_info = getattr(response, "usage_info", None)
        if usage_info is not None:
            pages_processed = int(getattr(usage_info, "pages_processed", pages_processed))
        return pages_processed

    def _count_requests(
        self,
        sources: list[tuple[OcrSource, int | None]],
        *,
        pages: Sequence[int] | None,
    ) -> int:
        if pages is not None:
            return 1
        if self.pages_group_size is None or self.pages_group_size <= 0:
            return len(sources)
        total = 0
        for _, page_count in sources:
            if page_count is None:
                total += 1
            else:
                total += (page_count + self.pages_group_size - 1) // self.pages_group_size
        return total

    async def _execute_ocr_request(
        self,
        url: str,
        pages: Sequence[int] | None,
        is_image: bool = False,
        context: IngestContext = IngestContext(),
    ) -> OCRResponse:
        return await asyncio.wait_for(
            self._perform_ocr(
                url=url,
                pages=pages,
                is_image=is_image,
                context=context,
            ),
            timeout=self.timeout_seconds,
        )

    async def _perform_requests_for_source(
        self,
        *,
        source: OcrSource,
        page_count: int | None,
        pages: Sequence[int] | None = None,
        context: IngestContext = IngestContext(),
    ) -> list[OCRResponse]:
        """Run OCR API calls for one source (request-level page batching).

        Called once per ``OcrSource`` from :meth:`_build_ocr_sources`. When
        ``pages`` is set, sends that page list in a single request. Otherwise
        batches pages within the source according to ``pages_group_size`` (one
        request for the whole source when batching is disabled or unnecessary).
        """
        if pages is not None:
            response = await self._execute_ocr_request(
                source.url,
                pages,
                is_image=source.is_image,
                context=context,
            )
            return [response]

        if (
            self.pages_group_size is None
            or self.pages_group_size <= 0
            or page_count is None
            or page_count <= self.pages_group_size
        ):
            response = await self._execute_ocr_request(
                source.url,
                None,
                is_image=source.is_image,
                context=context,
            )
            return [response]

        responses: list[OCRResponse] = []
        for start in range(0, page_count, self.pages_group_size):
            end = min(start + self.pages_group_size - 1, page_count - 1)
            page_range = list(range(start, end + 1))
            response = await self._execute_ocr_request(
                source.url,
                page_range,
                is_image=source.is_image,
                context=context,
            )
            responses.append(response)
        return responses

    # Matches Markdown image syntax: ![alt text](url "optional title")
    # Group 1: alt text, Group 2: image URL
    _IMAGE_PATTERN = re.compile(r'!\[([^\]]*)\]\(([^)]+)(?:\s+"[^"]*")?\)')

    def _build_image_annotation_chunks(
        self,
        page: OCRPageObject,
        page_markdown: str,
        page_number: int,
        *,
        page_offset: int,
        include_image_base64: bool,
        source_id: SourceId,
    ) -> list[PagedDocumentChunk]:
        if not page.images:
            return []

        image_info = _create_image_mapping(page)

        chunks: list[PagedDocumentChunk] = []
        for match in self._IMAGE_PATTERN.finditer(page_markdown):
            ref_id = match.group(2)
            info = image_info.get(ref_id)
            if info:
                annotation, base64_data = info
                annotation = sanitize_text(annotation)
                start_offset = page_offset + match.start()
                end_offset = page_offset + match.end()
                chunks.append(
                    PagedDocumentChunk(
                        source_id=source_id,
                        locator=compute_page_locator(page_number, start_offset, end_offset, ChunkType.IMAGE_ANNOTATION),
                        start_offset=start_offset,
                        end_offset=end_offset,
                        parent_ref=compute_id(source_id),
                        chunk_type=ChunkType.IMAGE_ANNOTATION,
                        content=annotation,
                        metadata=_ImageAnnotationChunkMetadata(
                            page_number=page_number,
                            image_ref_id=ref_id,
                            image_base64=base64_data if include_image_base64 else None,
                        ),
                    )
                )
        return chunks

    @staticmethod
    def _embed_tables_in_markdown(page_markdown: str, tables: list | None) -> str:
        if not tables:
            return page_markdown
        for table in tables:
            page_markdown = page_markdown.replace(f"[{table.id}]({table.id})", table.content)
        return page_markdown

    def _build_chunk_metadata(
        self,
        page: OCRPageObject,
        page_number: int,
        confidence_start_index: int,
        confidence_end_index: int,
    ) -> PagedDocumentChunkMetadata:
        """Build chunk metadata, attaching confidence scores when enabled."""
        if self.compute_confidence_score_per_chunk:
            confidence = _aggregate_confidence(page, confidence_start_index, confidence_end_index)
            if confidence is not None:
                avg, minimum = confidence
                return _OcrChunkMetadata(
                    page_number=page_number,
                    average_confidence_score=avg,
                    minimum_confidence_score=minimum,
                )
        return PagedDocumentChunkMetadata(page_number=page_number)

    def _process_ocr_pages_blocks(
        self,
        response: OCRResponse,
        *,
        page_number_offset: int,
        char_offset: int,
        image_offset: int,
        include_image_annotation: bool,
        include_image_base64: bool,
        source_id: SourceId,
    ) -> _OCRProcessingResult:
        """
        Use the bounding blocks feature of OCR 4 to extract sections of the
        document and sort them appropriately into typed blocks.

        Does not yet use:
            - bounding box coordinates for anything (i.e. nesting chunks, for instance)
            - specific types of any of the chunks except images (titles, normal text, etc. etc.)
        The bounding box coordinates are returned in the document metadata, however.
        """

        chunks: list[PagedDocumentChunk] = []
        markdown_pages: list[str] = []
        offset = char_offset
        start_image_offset = image_offset

        have_document_content = False
        for page_idx, page in enumerate(response.pages):
            if have_document_content:
                offset = next_page_start(offset)
            page_start_offset = offset
            page_number = page_number_offset + page_idx + 1
            current_page = ""
            if isinstance(page.blocks, Unset) or page.blocks is None:
                if page.markdown == "":
                    # no content, just continue
                    continue
                raise RuntimeError("unexpectedly missing blocks")

            image_mapping = _create_image_mapping(page)

            have_content = False
            for block in page.blocks:
                try:
                    block_data = _block_to_document_chunk(
                        block,
                        page,
                        images=image_mapping,
                        image_offset=image_offset,
                        include_image_annotations=include_image_annotation,
                        include_image_base64=include_image_base64,
                        start_offset=offset + len(_BLOCK_SEPARATOR) if have_content else offset,
                        source_id=source_id,
                        page_number=page_number,
                        page_start_offset=page_start_offset,
                        compute_confidence_scores=self.compute_confidence_score_per_chunk,
                    )
                    # Adding the block separator must be after the above call, because the above call
                    # may throw an exception. In that case we don't want to add the separator.
                    if have_content:
                        current_page += _BLOCK_SEPARATOR
                        offset += len(_BLOCK_SEPARATOR)
                    if block.type == "image":
                        image_offset += 1
                    have_content = True
                    current_page += block_data.chunk.content
                    offset += len(block_data.chunk.content)
                    chunks.append(block_data.chunk)
                    match block_data.image_annotation:
                        case None:
                            pass
                        case _MissingImageAnnotation():
                            pass
                        case PagedDocumentChunk():
                            chunks.append(block_data.image_annotation)
                        case _:
                            assert_all_covered(block_data.image_annotation)
                except UnknownBlockError as e:
                    logger.warning("Unknown block", data_type=type(e.data).__name__)
                    continue

            if have_content:
                have_document_content = True
                markdown_pages.append(current_page)

        return _OCRProcessingResult(
            pages=chunks, markdown_pages=markdown_pages, offset=offset, image_count=image_offset - start_image_offset
        )

    def _process_ocr_pages(
        self,
        response: OCRResponse,
        *,
        page_number_offset: int,
        char_offset: int,
        include_image_annotation: bool,
        include_image_base64: bool,
        source_id: SourceId,
    ) -> _OCRProcessingResult:
        chunks: list[PagedDocumentChunk] = []
        markdown_parts: list[str] = []
        offset = char_offset

        image_count = 0
        for page_idx, page in enumerate(response.pages):
            page_number = page_number_offset + page_idx + 1

            page_markdown = page.markdown or ""
            # Capture length before stripping or table embedding: word_confidence_scores indices
            # refer to positions in the original page.markdown, not the stripped/expanded text.
            confidence_end_index = len(page_markdown)
            if self.strip_page_markdown:
                page_markdown = page_markdown.strip()
            if self.embed_tables:
                page_markdown = self._embed_tables_in_markdown(page_markdown, getattr(page, "tables", None))
            page_markdown = sanitize_text(page_markdown)
            if page_markdown:
                markdown_parts.append(page_markdown)

            start_offset = offset
            end_offset = offset + len(page_markdown)
            metadata = self._build_chunk_metadata(page, page_number, 0, confidence_end_index)
            chunks.append(
                PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(page_number, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=page_markdown,
                    metadata=metadata,
                )
            )

            if include_image_annotation:
                image_annotations = self._build_image_annotation_chunks(
                    page,
                    page_markdown,
                    page_number,
                    page_offset=start_offset,
                    include_image_base64=include_image_base64,
                    source_id=source_id,
                )
                image_count += len(image_annotations)
                chunks.extend(image_annotations)

            # Empty pages are dropped from the joined content, so they neither consume
            # the separator nor advance the cursor.
            if page_markdown:
                offset = next_page_start(end_offset)

        return _OCRProcessingResult(
            pages=chunks,
            markdown_pages=markdown_parts,
            offset=offset,
            image_count=image_count,
        )

    @staticmethod
    async def _maybe_await(value: Any) -> Any:
        if inspect.isawaitable(value):
            return await value
        return value

    async def _perform_ocr(
        self,
        *,
        url: str,
        pages: Sequence[int] | None,
        is_image: bool = False,
        context: IngestContext = IngestContext(),
    ) -> OCRResponse | Any:
        """Perform async OCR request."""
        options = self._resolve_options(get_mistral_ocr_options(context))

        if options.use_bounding_blocks and not supports_bounding_blocks(self.model_name):
            logger.error(
                "Cannot require `use_bounding_blocks` with a model that does not support it", model=self.model_name
            )
            raise UnsupportedContentError("model does not support using bounding blocks")

        bbox_annotation_format = None
        if options.include_image_annotation:
            logger.info("Including image annotations in OCR response")
            bbox_annotation_format = response_format_from_pydantic_model(_ImageBboxAnnotation)
        document: ImageURLChunk | DocumentURLChunk
        if is_image:
            document = ImageURLChunk(image_url=url)
        else:
            document = DocumentURLChunk(document_url=url)

        logger.info(
            "OCR options",
            include_image_base64=options.include_image_base64,
            include_image_annotations=options.include_image_annotation,
            image_limit=options.image_limit,
            use_bounding_blocks=options.use_bounding_blocks,
        )
        merged = await resolve_mistral_http_headers(dict(self.http_headers) if self.http_headers else {}, context)
        try:
            response = await self.client.ocr.process_async(
                model=self.model_name,
                document=document,
                pages=list(pages) if pages is not None else None,
                bbox_annotation_format=bbox_annotation_format,
                include_image_base64=options.include_image_base64,
                timeout_ms=self.timeout_seconds * 1000,
                http_headers=merged or None,
                image_limit=options.image_limit,
                table_format="markdown" if self.embed_tables else None,
                include_blocks=options.use_bounding_blocks,
                confidence_scores_granularity="word" if self.compute_confidence_score_per_chunk else None,
            )
        except Exception as exc:
            raise OcrProviderException(f"OCR provider call failed: {exc}") from exc
        return response
