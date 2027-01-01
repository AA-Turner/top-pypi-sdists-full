from typing import override

from pydantic import Field

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment
from mistralai.search.toolkit.ingestion.text_splitters.paragraph_token import (
    ParagraphTokenTextSplitter,
    ParagraphTokenTextSplitterConfig,
)


def markdown_header_offsets(text: str, header_prefixes: list[str]) -> list[int]:
    """Return the start offsets of ATX header lines in ``text``, in order.

    A header line is one whose content (after up to 3 leading spaces, per CommonMark) starts with a
    ``header_prefixes`` marker followed by a space (e.g. ``"# "``). Lines inside ``` or ~~~ fenced
    code blocks are ignored, and >=4-space-indented lines are treated as code, not headers — which
    matches what the Notion renderer emits (headings at column 0).
    """
    prefixes = tuple(p + " " for p in header_prefixes)
    if not prefixes:
        return []
    offsets: list[int] = []
    fence: str | None = None
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
        elif fence is None and indent <= 3 and stripped.startswith(prefixes):
            offsets.append(offset)
        offset += len(line)
    return offsets


class MarkdownTokenTextSplitterConfig(ParagraphTokenTextSplitterConfig):
    headers_to_split_on: list[tuple[str, str]] = Field(
        default=[
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
        ],
        description="The headers to split on",
    )
    strip_headers: bool = Field(default=False, description="Whether to strip headers from the chunks")


class MarkdownTokenTextSplitter(TextSplitter):
    """
    Header-aware, token-budgeted splitter.

    Splits markdown at headers first (each header stays at the start of its section), merges adjacent
    small sections up to ``chunk_size`` tokens, then splits each merged group down to the token budget
    with ``ParagraphTokenTextSplitter`` (paragraph boundaries, hard-splitting any single paragraph over
    ``max_chunk_size``). Emitted fragments are verbatim source slices
    (``content == text[start_offset:end_offset]``), so char offsets stay faithful.

    Header detection is a lightweight ATX line walk (see ``markdown_header_offsets``) — no langchain
    dependency. Setext headers (``===``/``---`` underlines) are not recognized.

    Compared with ``ParagraphTokenTextSplitter`` alone: the leading chunk of every section carries
    its header (better retrieval context), at the cost that a section too small to merge, or the
    trailing piece of an oversized section, yields a chunk below the target.

    __Options__ in `MarkdownTokenTextSplitterConfig`:
        - headers_to_split_on: The headers to split on.
        - strip_headers: Whether to strip headers from the chunks.
        - every option from ParagraphTokenTextSplitterConfig.
    """

    def __init__(self, config: MarkdownTokenTextSplitterConfig = MarkdownTokenTextSplitterConfig()):
        self.config = config
        self._paragraph_splitter = ParagraphTokenTextSplitter(config)

    def count_tokens(self, text: str) -> int:
        """Count tokens in ``text`` with the same tokenizer used for budgeting."""
        return self._paragraph_splitter.count_tokens(text)

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """
        Split markdown into header-aligned, token-budgeted fragments.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            if not text.strip():
                return []
            result: list[TextFragment] = []
            for group_start, group_end in self._split_by_headers(text):
                for sub in self._paragraph_splitter.split_text(text[group_start:group_end]):
                    result.append(
                        TextFragment(
                            content=sub.content,
                            start_offset=sub.start_offset + group_start,
                            end_offset=sub.end_offset + group_start,
                        )
                    )
            return result
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Markdown token text splitting failed: {str(e)}") from e

    def _split_by_headers(self, text: str) -> list[tuple[int, int]]:
        """Header sections as ``(start, end)`` spans, merging adjacent small ones up to the token budget.

        Section spans are verbatim source slices located during the header walk (no re-search), so
        ``text[start:end]`` is faithful. Merging sums per-section token counts (a merged slice also
        spans the between-section separators, whose few tokens go uncounted — consistent with the
        paragraph packer's approximation).
        """
        boundaries = markdown_header_offsets(text, [prefix for prefix, _ in self.config.headers_to_split_on])
        edges = boundaries + [len(text)]

        # Raw section spans covering the text: any pre-first-header content, then header -> next header.
        raw: list[tuple[int, int]] = []
        first = boundaries[0] if boundaries else len(text)
        if first > 0:
            raw.append((0, first))
        for i, start in enumerate(boundaries):
            end = edges[i + 1]
            if self.config.strip_headers:
                newline = text.find("\n", start, end)
                start = newline + 1 if newline != -1 else end
            raw.append((start, end))

        groups: list[tuple[int, int]] = []
        group_start: int | None = None
        group_end = 0
        group_tokens = 0
        for start, end in raw:
            if not text[start:end].strip():
                continue
            section_tokens = self.count_tokens(text[start:end])
            if group_start is not None and group_tokens + section_tokens > self.config.chunk_size:
                groups.append((group_start, group_end))
                group_start = None
                group_tokens = 0
            if group_start is None:
                group_start = start
            group_end = end
            group_tokens += section_tokens
        if group_start is not None:
            groups.append((group_start, group_end))
        return groups
