import dataclasses
import warnings
from dataclasses import dataclass, field
from enum import StrEnum
from typing import (
    Any,
    Iterable,
    Sequence,
)

from pydantic import BaseModel
from structlog import get_logger

from mistralai.search.toolkit.common.sync import WorkerPool
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentChunk,
    DocumentChunkMetadata,
    compute_char_locator,
    compute_id,
)
from mistralai.search.toolkit.llm.base import ChatLLMProvider
from mistralai.search.toolkit.llm.chat import ChatMessage, ContentPart, ImageURLPart, TextPart
from mistralai.search.toolkit.llm.errors import LLMException

logger = get_logger(__name__)

_UNSET: Any = object()


class _SummaryChunkMetadata(DocumentChunkMetadata):
    token_usage: int = 0


class SummaryGenerationError(RuntimeError):
    """Raised when summary generation fails."""

    ...


class SummaryResponse(BaseModel):
    summary: str


class OverflowStrategy(StrEnum):
    """How to handle content that exceeds ``max_chars_per_call``.

    - ``TRUNCATE``: truncate the content to ``max_chars_per_call`` chars before a single LLM call.
    - ``MAP_REDUCE``: group chunks into parts within the char budget, summarize each part (map),
      then merge the partial summaries (reduce).
    """

    TRUNCATE = "truncate"
    MAP_REDUCE = "map_reduce"


@dataclass(init=False)
class SummarizeRequestConfig:
    """LLM call settings for document summarization.

    ``max_chars_per_call`` is the char budget per LLM call. When content stays within it, a single
    call is made. When content exceeds it, ``overflow_strategy`` decides what happens:

    - ``OverflowStrategy.TRUNCATE`` (default): content is truncated to ``max_chars_per_call`` chars
      before a single LLM call.
    - ``OverflowStrategy.MAP_REDUCE``: chunks are grouped into parts whose combined char length does
      not exceed ``max_chars_per_call`` (chunks are never split mid-content — a group always contains
      whole chunks). Each part is summarized independently (map), then the partial summaries are
      merged (reduce).

    ``max_chars_per_call=None`` means "no budget": the full content is always sent in a single call
    without truncation, and ``overflow_strategy`` never applies.
    """

    model: str = "mistral-small-latest"
    prompt: str = "Summarize the document in less than 5 lines."
    max_tokens: int = 256
    max_chars_per_call: int | None = 32_768
    temperature: float | None = 0.6
    # how to handle content that exceeds max_chars_per_call
    overflow_strategy: OverflowStrategy = OverflowStrategy.TRUNCATE
    map_prompt: str = "Summarize this section of the document concisely."
    reduce_prompt: str = "Merge these section summaries into one coherent document summary."
    map_concurrency: int = 10  # max concurrent map-phase LLM calls

    def __init__(
        self,
        model: str = "mistral-small-latest",
        prompt: str = "Summarize the document in less than 5 lines.",
        max_tokens: int = 256,
        max_chars_per_call: int | None = 32_768,
        temperature: float | None = 0.6,
        overflow_strategy: OverflowStrategy = OverflowStrategy.TRUNCATE,
        map_prompt: str = "Summarize this section of the document concisely.",
        reduce_prompt: str = "Merge these section summaries into one coherent document summary.",
        map_concurrency: int = 10,
        truncate_at: Any = _UNSET,
    ) -> None:
        if truncate_at is not _UNSET:
            warnings.warn(
                "truncate_at is deprecated, use max_chars_per_call instead",
                DeprecationWarning,
                stacklevel=2,
            )
            max_chars_per_call = truncate_at
        self.model = model
        self.prompt = prompt
        self.max_tokens = max_tokens
        self.max_chars_per_call = max_chars_per_call
        self.temperature = temperature
        self.overflow_strategy = overflow_strategy
        self.map_prompt = map_prompt
        self.reduce_prompt = reduce_prompt
        self.map_concurrency = map_concurrency
        self.__post_init__()

    @property
    def truncate_at(self) -> int | None:
        return self.max_chars_per_call

    @truncate_at.setter
    def truncate_at(self, value: int | None) -> None:
        warnings.warn(
            "truncate_at is deprecated, use max_chars_per_call instead",
            DeprecationWarning,
            stacklevel=2,
        )
        self.max_chars_per_call = value

    def __post_init__(self) -> None:
        if self.map_concurrency < 1:
            raise ValueError("map_concurrency must be at least 1")


@dataclass(slots=True)
class SummaryRequestOptions:
    """Controls what happens with the generated summary."""

    include_summary_chunk: bool = True  # prepend a ChunkType.SUMMARY chunk to the output
    propagate_summary_to_chunks: bool = False  # copy summary to every chunk's metadata["summary"]
    populate_document_metadata: bool = True  # write summary (and summary_chunk_id) to document.metadata
    fail_on_generation_error: bool = False  # raise SummaryGenerationError instead of silently skipping


@dataclass(slots=True)
class SummaryConfig:
    """Top-level configuration for SummaryEnricher."""

    request_config: SummarizeRequestConfig = field(default_factory=SummarizeRequestConfig)
    request_headers: dict[str, str] = field(default_factory=dict)  # extra HTTP headers for LLM calls
    request_options: SummaryRequestOptions = field(default_factory=SummaryRequestOptions)


def text_parts_from_strings(strings: Iterable[str]) -> list[TextPart]:
    """Wrap each string as a TextPart for use in LLM message content."""
    return [TextPart(text=content) for content in strings]


class SummaryEnricher:
    def __init__(
        self,
        llm_provider: ChatLLMProvider,
        *,
        summary_config: SummaryConfig | None = None,
    ) -> None:
        """Summarize a document once and optionally store the result on the document and/or chunks.

        For content within ``max_chars_per_call`` a single LLM call is made. For content that
        exceeds it, set ``request_config.overflow_strategy=OverflowStrategy.MAP_REDUCE`` to split
        content into parts (bounded by ``max_chars_per_call``), summarize each part in parallel,
        then merge the results.

        Args:
            llm_provider: Provider used for all LLM calls.
            summary_config: Configuration for the summary call.

                - ``request_config.model``: which model to use.
                - ``request_config.prompt``: instruction appended to the content for single-call mode.
                - ``request_config.max_chars_per_call``: char budget per call; ``None`` means no budget
                  (single call, no truncation).
                - ``request_config.overflow_strategy``: how to handle content exceeding
                  ``max_chars_per_call`` (``TRUNCATE`` or ``MAP_REDUCE``). Only applies when a budget is
                  set and content exceeds it.
                - ``request_config.map_prompt`` / ``request_config.reduce_prompt``: prompts used in the
                  map and reduce phases respectively.
                - ``request_headers``: extra HTTP headers forwarded on every LLM call.
                - ``request_options.include_summary_chunk``: prepend a ``ChunkType.SUMMARY`` chunk.
                - ``request_options.propagate_summary_to_chunks``: copy summary to each chunk's
                  ``metadata["summary"]``.
                - ``request_options.populate_document_metadata``: write summary (and
                  ``summary_chunk_id``) to ``document.metadata``.
                - ``request_options.fail_on_generation_error``: raise ``SummaryGenerationError``
                  on failure instead of returning the original chunks unchanged.
        """
        cfg = summary_config or SummaryConfig()

        self._llm_provider = llm_provider
        self._request = cfg.request_config
        self._headers = dict(cfg.request_headers)
        self._include_summary_chunk = cfg.request_options.include_summary_chunk
        self._propagate_summary = cfg.request_options.propagate_summary_to_chunks
        self._populate_document_metadata = cfg.request_options.populate_document_metadata
        self._fail_on_generation_error = cfg.request_options.fail_on_generation_error

    async def summarize_content(
        self,
        *,
        content_parts: Sequence[ContentPart],
        request: SummarizeRequestConfig | None = None,
        headers: dict[str, str] | None = None,
        context: IngestContext = IngestContext(),
    ) -> tuple[str, int]:
        """Send ``content_parts`` to the LLM and return ``(summary_text, total_tokens)``.

        ``context`` goes to the LLM provider, which applies the options meant for its client.

        Applies ``request.max_chars_per_call`` truncation to text parts before the call.
        Raises ``SummaryGenerationError`` if the LLM call fails.
        """
        req = request or self._request or SummarizeRequestConfig()

        parts: list[ContentPart] = list(content_parts)
        if req.max_chars_per_call is not None:
            truncated: list[ContentPart] = []
            remaining = req.max_chars_per_call
            for part in parts:
                if isinstance(part, TextPart):
                    truncated_text = part.text[:remaining]
                    truncated.append(TextPart(text=truncated_text))
                    remaining -= len(truncated_text)
                    if remaining <= 0:
                        break
                else:
                    truncated.append(part)
            parts = truncated

        call_headers = dict(self._headers)
        if headers:
            call_headers.update(headers)

        parts_to_send: list[TextPart | ImageURLPart] = []
        for part in parts:
            if isinstance(part, (TextPart, ImageURLPart)):
                parts_to_send.append(part)
            else:
                raise TypeError(f"Unsupported content part: {type(part)!r}")
        parts_to_send.append(TextPart(text=req.prompt))

        try:
            result = await self._llm_provider.parse_chat(
                model=req.model,
                messages=[ChatMessage(role="user", content=parts_to_send)],
                response_format=SummaryResponse,
                temperature=req.temperature,
                max_tokens=req.max_tokens,
                headers=call_headers,
                context=context,
            )
        except LLMException as exc:
            raise SummaryGenerationError("Failed to generate summary") from exc

        summary = result.parsed.summary
        assert isinstance(summary, str), f"Received non string response: {summary!r}"
        return sanitize_text(summary), result.total_tokens

    @staticmethod
    def _group_into_parts(parts: list[TextPart], max_chars: int) -> list[list[TextPart]]:
        """Bin ``parts`` into groups whose combined char length does not exceed ``max_chars``.

        A single part that exceeds ``max_chars`` is placed in its own group rather than split,
        so every part is guaranteed to appear exactly once in the output.
        """
        groups: list[list[TextPart]] = []
        current: list[TextPart] = []
        current_chars = 0
        for part in parts:
            n = len(part.text)
            if current and current_chars + n > max_chars:
                groups.append(current)
                current = []
                current_chars = 0
            current.append(part)
            current_chars += n
        if current:
            groups.append(current)
        return groups

    async def _map_reduce(
        self,
        content_parts: list[TextPart],
        *,
        concurrency: int,
        context: IngestContext,
    ) -> tuple[str, int]:
        """Summarize ``content_parts`` using a map-reduce strategy.

        Parts are grouped by ``request.max_chars_per_call`` chars. Each group is summarized
        concurrently (map), then the partial summaries are merged in a single reduce call.
        When grouping yields only one group the reduce step is skipped. Map and reduce calls
        always use ``max_chars_per_call=None`` — grouping already ensures each part fits.

        Callers (``process``) only invoke this when ``max_chars_per_call`` is set and exceeded.
        """
        req = self._request
        assert req.max_chars_per_call is not None
        map_req = dataclasses.replace(req, prompt=req.map_prompt, max_chars_per_call=None)

        groups = self._group_into_parts(content_parts, req.max_chars_per_call)

        if len(groups) == 1:
            return await self.summarize_content(content_parts=groups[0], request=map_req, context=context)

        pool: WorkerPool[tuple[str, int]] = WorkerPool(size=concurrency)
        for group in groups:
            pool.submit(self.summarize_content(content_parts=group, request=map_req, context=context))
        partial_results = await pool.collect()
        partial_parts = [TextPart(text=summary) for summary, _ in partial_results]
        map_tokens = sum(tokens for _, tokens in partial_results)
        reduce_req = dataclasses.replace(req, prompt=req.reduce_prompt, max_chars_per_call=None)
        reduce_summary, reduce_tokens = await self.summarize_content(
            content_parts=partial_parts, request=reduce_req, context=context
        )
        return reduce_summary, map_tokens + reduce_tokens

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document:
        """Generate a summary for ``document`` and apply it according to ``request_options``.

        Uses map-reduce when ``overflow_strategy=MAP_REDUCE`` and content exceeds
        ``max_chars_per_call``; falls back to a single LLM call otherwise.
        """
        summary_inputs = self._build_summary_inputs(document, list(document.chunks))
        if not summary_inputs:
            logger.warning("No content available for summary generation", document_id=document.id)
            return document

        total_chars = sum(len(p.text) for p in summary_inputs if isinstance(p, TextPart))
        # Map-reduce only applies when a budget is set and the content actually exceeds it;
        # with no budget (None) the full content is summarized in a single call.
        use_map_reduce = (
            self._request.overflow_strategy == OverflowStrategy.MAP_REDUCE
            and self._request.max_chars_per_call is not None
            and total_chars > self._request.max_chars_per_call
        )

        try:
            if use_map_reduce:
                summary, tokens = await self._map_reduce(
                    summary_inputs, concurrency=self._request.map_concurrency, context=context
                )
            else:
                summary, tokens = await self.summarize_content(content_parts=summary_inputs, context=context)
        except SummaryGenerationError as exc:
            if self._fail_on_generation_error:
                raise
            logger.warning("Summary enrichment failed", document_id=document.id, error=str(exc))
            return document

        chunks = list(document.chunks)
        if self._populate_document_metadata:
            document = document.model_copy(
                update={"metadata": document.metadata.model_copy(update={"summary": summary})}
            )

        if self._propagate_summary:
            chunks = [
                chunk.model_copy(update={"metadata": chunk.metadata.model_copy(update={"summary": summary})})
                for chunk in chunks
            ]

        if self._include_summary_chunk:
            summary_chunk = self._build_summary_chunk(document, summary, tokens)
            if self._populate_document_metadata:
                document = document.model_copy(
                    update={"metadata": document.metadata.model_copy(update={"summary_chunk_id": summary_chunk.id})}
                )
            chunks = [summary_chunk, *chunks]

        return document.model_copy(update={"chunks": chunks})

    def _build_summary_inputs(
        self,
        document: Document,
        chunks: Sequence[DocumentChunk],
    ) -> list[TextPart]:
        """Collect text content from the document for summarization.

        Prefers ``ChunkType.CONTENT`` chunks on ``document.chunks``, falls back to
        ``document.content``, then to the provided ``chunks`` list.
        """
        chunk_texts = [
            chunk.content for chunk in document.chunks if chunk.content and chunk.chunk_type == ChunkType.CONTENT
        ]
        if chunk_texts:
            return text_parts_from_strings(chunk_texts)

        # Some extractors produce chunk text without populating `Document.content` (empty string).
        if document.content:
            return text_parts_from_strings([document.content])

        fallback = [chunk.content for chunk in chunks if chunk.content]
        return text_parts_from_strings(fallback) if fallback else []

    def _build_summary_chunk(
        self,
        document: Document,
        summary: str,
        tokens: int,
    ) -> DocumentChunk:
        """Build a synthetic ``ChunkType.SUMMARY`` chunk from the generated summary."""
        return DocumentChunk(
            source_id=document.source_id,
            locator=compute_char_locator(0, len(summary), ChunkType.SUMMARY),
            start_offset=0,
            end_offset=len(summary),
            parent_ref=compute_id(document.source_id),
            chunk_type=ChunkType.SUMMARY,
            content=summary,
            metadata=_SummaryChunkMetadata(token_usage=tokens),
        )
