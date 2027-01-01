from typing import TYPE_CHECKING, override

from pydantic import Field

if TYPE_CHECKING:
    from langchain_core.documents import Document

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment
from mistralai.search.toolkit.ingestion.text_splitters.separator import (
    SeparatorTextSplitter,
    SeparatorTextSplitterConfig,
)


class MarkdownTextSplitterConfig(SeparatorTextSplitterConfig):
    headers_to_split_on: list[tuple[str, str]] = Field(
        default=[
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
        ],
        description="The headers to split on",
    )
    strip_headers: bool = Field(default=False, description="Whether to strip headers from the chunks")


class MarkdownTextSplitter(TextSplitter):
    """
    Split text based on markdown headers, then based on separators if necessary, uses SeparatorTextSplitter.

    __Options__ in `MarkdownTextSplitterConfig`:
        - headers_to_split_on: The headers to split on.
        - strip_headers: Whether to strip headers from the chunks.
        - every option from SeparatorTextSplitterConfig.
    """

    def __init__(self, config: MarkdownTextSplitterConfig = MarkdownTextSplitterConfig()):
        """
        Initialize the MarkdownTextSplitter.

        Args:
            config: The configuration for the MarkdownTextSplitter.
                headers_to_split_on: The headers to split on.
                strip_headers: Whether to strip headers from the chunks.
                Also inherits the configuration from SeparatorTextSplitterConfig.
        """
        try:
            from langchain_text_splitters import ExperimentalMarkdownSyntaxTextSplitter
        except ImportError:
            raise ImportError(
                "langchain-text-splitters is required for MarkdownTextSplitter. "
                "Install it with: uv add mistralai-search-toolkit[text-splitter-langchain]"
            )
        self.config = config
        # We use the ExperimentalMarkdownSyntaxTextSplitter instead of the MarkdownTextSplitter because it preserves
        # the original whitespace and formatting of the markdown content (useful to find offsets).
        # https://reference.langchain.com/python/langchain_text_splitters/#langchain_text_splitters.ExperimentalMarkdownSyntaxTextSplitter
        # https://github.com/langchain-ai/langchain/issues/22256
        self.markdown_splitter = ExperimentalMarkdownSyntaxTextSplitter(
            headers_to_split_on=self.config.headers_to_split_on,
            strip_headers=self.config.strip_headers,
        )
        self.chunker = SeparatorTextSplitter(self.config)

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """
        Split the content (expected to be markdown) into fragments,
        first by markdown headers, then by separators if necessary.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            markdown_header_splits: list[TextFragment] = self._split_by_headers(text)
            result: list[TextFragment] = []
            for fragment in markdown_header_splits:
                if len(fragment.content) > self.config.max_chunk_size:
                    sub_fragments = self.chunker(fragment.content)
                    result.extend(
                        TextFragment(
                            content=sub.content,
                            start_offset=sub.start_offset + fragment.start_offset,
                            end_offset=sub.end_offset + fragment.start_offset,
                        )
                        for sub in sub_fragments
                    )
                else:
                    result.append(fragment)
            return result
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Markdown text splitting failed: {str(e)}") from e

    def _split_by_headers(self, markdown_content: str) -> list[TextFragment]:
        """
        Split markdown content by headers, merging small sections when possible.

        Raises:
            TextSplitterException: If markdown chunking fails.
        """
        try:
            markdown_header_splits: list[Document] = self.markdown_splitter.split_text(markdown_content)

            # Each individual split's page_content is a verbatim substring of the source, but the
            # backend drops the whitespace/separators *between* splits. So we locate each split on
            # its own, then emit the verbatim source slice spanning a merged group — concatenating
            # page_content would not be a substring and its offsets would not index back in.
            located: list[tuple[int, int]] = []
            search_pos = 0
            for split in markdown_header_splits:
                content = split.page_content
                if not content:
                    continue
                start = markdown_content.find(content, search_pos)
                if start == -1:
                    start = markdown_content.find(content)
                if start == -1:
                    start = search_pos
                end = start + len(content)
                located.append((start, end))
                search_pos = end

            merged_splits: list[TextFragment] = []
            group_start: int | None = None
            group_end = 0
            for start, end in located:
                if group_start is not None and end - group_start > self.config.chunk_size:
                    merged_splits.append(self._fragment(markdown_content, group_start, group_end))
                    group_start = None
                if group_start is None:
                    group_start = start
                group_end = end
            if group_start is not None:
                merged_splits.append(self._fragment(markdown_content, group_start, group_end))
            return merged_splits
        except Exception as e:
            raise TextSplitterException(f"Markdown header chunking failed: {str(e)}") from e

    @staticmethod
    def _fragment(markdown_content: str, start: int, end: int) -> TextFragment:
        return TextFragment(
            content=markdown_content[start:end],
            start_offset=start,
            end_offset=end,
        )
