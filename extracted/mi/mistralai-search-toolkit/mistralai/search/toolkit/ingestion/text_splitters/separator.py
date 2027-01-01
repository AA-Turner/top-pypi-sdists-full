from enum import Enum
from typing import Literal, override

from pydantic import BaseModel, Field

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment


class Separators(str, Enum):  # just for readability
    DOT = "."
    COMMA = ", "
    COMMA_NO_SPACE = ","
    LINE_BREAK = "\n"
    DOUBLE_LINE_BREAK = "\n\n"
    SPACE = " "
    TAB = "\t"


class SeparatorTextSplitterConfig(BaseModel):
    chunk_size: int = Field(
        default=2048,
        description="The size of the chunks to split the text into if possible",
    )
    chunk_max_size: int | None = Field(
        default=None,
        description=(
            "The maximum size of the chunks we allow (to avoid cutting inside a word),"
            " if None, it will be set to chunk_size"
        ),
    )
    chunk_overlap: int = Field(default=0, description="The overlap between chunks")
    chunk_separators: list[str] = Field(
        default=[
            Separators.DOUBLE_LINE_BREAK,
            Separators.LINE_BREAK,
            Separators.DOT,
            Separators.COMMA,
            Separators.COMMA_NO_SPACE,
            Separators.SPACE,
            Separators.TAB,
        ],
        description="List of separator used for text splitting, order matter it will progressively try including left to right",  # noqa: E501
    )
    keep_separator: bool | Literal["start", "end"] = Field(
        default="end",
        description="Whether/how to keep separators in chunks. False, True, 'start', or 'end'.",
    )
    strip_whitespace: bool = Field(
        default=False,
        description="Whether to strip leading/trailing whitespace from each chunk.",
    )

    @property
    def max_chunk_size(self) -> int:
        return self.chunk_max_size or self.chunk_size


class SeparatorTextSplitter(TextSplitter):
    """
    Text splitter that splits text based on separators.
    It splits recursively, starting with the first separator, only adding the use of the next separator
    if the previous one did not produce chunks of the target size.


    __Options__ in `SeparatorTextSplitterConfig`:
        - chunk_size: Target size (in characters) of each chunk.
        - chunk_max_size: Maximum size (in characters) of each chunk, if None, it will be set to chunk_size.
        - chunk_overlap: Number of characters to overlap between chunks.
        - chunk_separators: List of separators to use for splitting text,
                order matter it will progressively try including left to right.

    Based on LangChain's RecursiveCharacterTextSplitter, has two additional features:
    - Ensures chunk_max_size is respected even if the chunker fails to split the text with given separators
    - Returns the start and end offsets of each chunk in the original document
    - Merges chunks that are smaller than the target size when possible
    """

    def __init__(self, config: SeparatorTextSplitterConfig = SeparatorTextSplitterConfig()) -> None:
        """
        Initialize separator text splitter.
        Args:
            config: Separator text splitter configuration
        """
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter
        except ImportError:
            raise ImportError(
                "langchain-text-splitters is required for SeparatorTextSplitter. "
                "Install it with: uv add mistralai-search-toolkit[text-splitter-langchain]"
            )
        self.config = config
        self.processor = RecursiveCharacterTextSplitter(
            separators=config.chunk_separators,
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            strip_whitespace=config.strip_whitespace,
            keep_separator=config.keep_separator,
        )

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """
        Split text into fragments.

        Args:
            text: Text to split

        Returns:
            List of text fragments

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            fragments: list[TextFragment] = []
            text_chunks = self.processor.split_text(text)
            current_pos = 0
            for chunk in text_chunks:
                start_offset = text.find(chunk, current_pos)
                if start_offset == -1:
                    # A chunk shorter than chunk_overlap drives current_pos past this chunk's
                    # position (or negative, which str.find reads as an offset from the end), so
                    # the search misses it. Fall back to the earliest occurrence to keep offsets
                    # faithful (content == text[start_offset:end_offset]).
                    start_offset = text.find(chunk)
                fragments.append(
                    TextFragment(
                        content=chunk,
                        start_offset=start_offset,
                        end_offset=start_offset + len(chunk),
                    )
                )
                current_pos = max(0, start_offset + len(chunk) - self.config.chunk_overlap)
            # we need the offset information to merge with proper overlap
            return self._merge_split_fragments(fragments, text)
        except Exception as e:
            raise TextSplitterException(f"Separator-based text splitting failed: {str(e)}") from e

    def _merge_split_fragments(self, fragments: list[TextFragment], text: str) -> list[TextFragment]:
        """
        Merge fragments that are smaller than the target size when possible.
        Further splits fragments if any are larger than the max size (can only happen if "" is not in the separators).

        ``text`` is the original source string, used to fill gaps when
        separators or whitespace were stripped from the fragment contents
        (e.g. ``keep_separator=False``).
        """
        text_fragments: list[TextFragment] = []
        for fragment in fragments:
            len_content = len(fragment.content)
            if len_content > self.config.max_chunk_size:
                # Safeguard: if the fragment is too large, we need to split it again arbitrarily
                for i in range(0, len_content, self.config.max_chunk_size):
                    slice_content = fragment.content[i : i + self.config.max_chunk_size]
                    text_fragments.append(
                        TextFragment(
                            content=slice_content,
                            start_offset=fragment.start_offset + i,
                            end_offset=fragment.start_offset + i + len(slice_content),
                        )
                    )
            elif text_fragments and fragment.end_offset - text_fragments[-1].start_offset < self.config.chunk_size:
                prev = text_fragments[-1]
                offset_diff = prev.end_offset - fragment.start_offset
                if offset_diff >= 0:
                    # Overlap or contiguous: skip already-covered characters
                    merged_content = prev.content + fragment.content[offset_diff:]
                else:
                    # Gap: separators/whitespace were stripped from fragment
                    # contents.  Restore the gap from the source text so
                    # the merged slice stays faithful to the original.
                    gap = text[prev.end_offset : fragment.start_offset]
                    merged_content = prev.content + gap + fragment.content

                # Guard: if the merged content exceeds max_chunk_size after
                # gap restoration, skip the merge to avoid oversized fragments.
                # The gap (stripped separators) is dropped, consistent with
                # the else branch which also appends fragments without gaps.
                if len(merged_content) > self.config.max_chunk_size:
                    text_fragments.append(fragment)
                else:
                    text_fragments[-1] = TextFragment(
                        content=merged_content,
                        start_offset=prev.start_offset,
                        end_offset=fragment.end_offset,
                    )
            else:
                text_fragments.append(fragment)
        return text_fragments
