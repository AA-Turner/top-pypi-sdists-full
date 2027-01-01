from typing import override

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment


class CharacterTextSplitter(TextSplitter):
    """
    Split text based only on character count.
    Takes a chunk_size parameter and splits every chunk_size characters.
    """

    def __init__(self, chunk_size: int = 1000):
        """Initialize character text splitter.

        Args:
            chunk_size: Maximum size of each chunk in characters
        """
        self.chunk_size = chunk_size

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """Split text into chunks of specified character size.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            fragments: list[TextFragment] = []

            for i in range(0, len(text), self.chunk_size):
                chunk_content = text[i : i + self.chunk_size]

                fragments.append(
                    TextFragment(
                        content=chunk_content,
                        start_offset=i,
                        end_offset=i + len(chunk_content),
                    )
                )

            return fragments
        except Exception as e:
            raise TextSplitterException(f"Character-based text splitting failed: {str(e)}") from e
