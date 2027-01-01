from abc import ABC, abstractmethod

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentChunk,
    compute_id,
    replace_char_locator,
)
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.processor import DocumentProcessor
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment


class TextSplitter(DocumentProcessor, ABC):
    """
    Abstract base class for splitting text into chunks.

    Subclasses must implement the `split_text` method. `process` is the ``DocumentProcessor``
    entry point; it delegates to the internal `_split_document`/`_split_chunk` helpers, which
    subclasses can override for document-level splitting strategies.
    """

    @abstractmethod
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """Split text into fragments."""
        pass

    def __call__(self, content: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """Call the text splitter."""
        return self.split_text(text=content, context=context)

    def _split_chunk(
        self,
        chunk: DocumentChunk,
        context: IngestContext = IngestContext(),
    ) -> list[DocumentChunk]:
        """Split a single chunk into sub-chunks with metadata.

        Sub-chunks copy the parent's metadata unchanged, including values computed over the
        parent's whole text such as OCR confidence scores.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            text = chunk.content
            if not text.strip():
                return []

            sub_chunks: list[DocumentChunk] = []

            for fragment in self.split_text(text, context=context):
                # Fragment offsets are relative to the parent chunk's content; shift them by the
                # parent's start_offset so sub-chunk offsets stay relative to the document.
                start_offset = chunk.start_offset + fragment.start_offset
                end_offset = chunk.start_offset + fragment.end_offset
                # Keep the original locator prefix (chunk type, page) and only swap the char range.
                locator = replace_char_locator(chunk.locator, start_offset, end_offset)
                sub_chunks.append(
                    chunk.model_copy(
                        update={
                            "id": compute_id(chunk.source_id, locator),
                            "locator": locator,
                            "start_offset": start_offset,
                            "end_offset": end_offset,
                            "content": fragment.content,
                        }
                    )
                )

            return sub_chunks
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Splitting chunk failed: {str(e)}") from e

    def _split_document(self, document: Document, context: IngestContext = IngestContext()) -> list[DocumentChunk]:
        """Split entire document into chunks.

        Default implementation processes each chunk separately using ``_split_chunk``.
        Subclasses can override this for document-level splitting strategies.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            all_chunks: list[DocumentChunk] = []
            for chunk in document.chunks:
                if self._is_passthrough(chunk):
                    all_chunks.append(chunk)
                else:
                    sub_chunks = self._split_chunk(chunk, context=context)
                    all_chunks.extend(sub_chunks)

            return all_chunks
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Splitting document failed: {str(e)}") from e

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document:
        """Split the document and return it with the resulting chunks (DocumentProcessor)."""
        return document.model_copy(update={"chunks": self._split_document(document, context=context)})

    @staticmethod
    def _is_passthrough(chunk: DocumentChunk) -> bool:
        """Return True for chunks that should not be split (e.g. image annotations)."""
        return chunk.chunk_type != ChunkType.CONTENT
