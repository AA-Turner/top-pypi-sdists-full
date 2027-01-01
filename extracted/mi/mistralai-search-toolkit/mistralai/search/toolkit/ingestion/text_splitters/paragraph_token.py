from typing import override

from mistral_common.tokens.tokenizers.mistral import MistralTokenizer
from pydantic import BaseModel, Field

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment
from mistralai.search.toolkit.ingestion.text_splitters.token import TokenTextSplitter


class ParagraphTokenTextSplitterConfig(BaseModel):
    chunk_size: int = Field(
        default=1024,
        description="Target token budget: paragraphs are packed until adding the next one would exceed this.",
    )
    chunk_max_size: int | None = Field(
        default=None,
        description="Hard token cap: a single paragraph above this is hard-split. If None, defaults to chunk_size.",
    )
    chunk_overlap: int = Field(
        default=0,
        description="Token overlap, applied only when hard-splitting an oversized paragraph.",
    )
    separator: str = Field(default="\n\n", description="Paragraph boundary to split on.")

    @property
    def max_chunk_size(self) -> int:
        return self.chunk_max_size or self.chunk_size


class ParagraphTokenTextSplitter(TextSplitter):
    """
    Split text at paragraph boundaries with a token budget.

    Paragraphs (``separator``-delimited) are greedily packed until the running token count would
    exceed ``chunk_size``; a single paragraph over ``max_chunk_size`` is hard-split into token
    windows via ``TokenTextSplitter``. Emitted fragments are verbatim source slices
    (``content == text[start_offset:end_offset]``), so char offsets stay faithful.

    The budget is a target, not a hard bound: packing sums per-paragraph token counts but the
    emitted slice also spans the inter-paragraph separators, whose tokens go uncounted — so a
    packed chunk can exceed ``chunk_size`` by a few separator tokens. Size ``chunk_size`` /
    ``max_chunk_size`` with headroom under the embedder limit rather than treating them as exact.

    __Options__ in `ParagraphTokenTextSplitterConfig`:
        - chunk_size: Target token budget per chunk.
        - chunk_max_size: Hard token cap; oversized paragraphs are hard-split. Defaults to chunk_size.
        - chunk_overlap: Token overlap for hard-split windows only.
        - separator: Paragraph boundary to split on.
    """

    def __init__(self, config: ParagraphTokenTextSplitterConfig = ParagraphTokenTextSplitterConfig()):
        self.config = config
        # Match the embedder: MistralEmbedder tokenizes every embedding model with the v1 tokenizer,
        # and "mistral-embed" is not a valid MistralTokenizer.from_model name. The token splitter owns
        # this tokenizer, reused both to count tokens (budgeting) and to hard-split oversized paragraphs.
        self._token_splitter = TokenTextSplitter(
            chunk_size=config.max_chunk_size,
            chunk_overlap=config.chunk_overlap,
            tokenizer=MistralTokenizer.v1(),
        )

    def count_tokens(self, text: str) -> int:
        """Count tokens in ``text`` with the same tokenizer used for budgeting."""
        return self._token_splitter.count_tokens(text)

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """
        Split text into paragraph-packed, token-budgeted fragments.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            if not text.strip():
                return []
            units = self._paragraph_units(text)
            return self._pack(units, text)
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Paragraph-token text splitting failed: {str(e)}") from e

    def _paragraph_units(self, text: str) -> list[tuple[int, int, int]]:
        """Locate paragraph spans as ``(start, end, token_count)``, hard-splitting oversized ones.

        Offsets index the original ``text`` (``text[start:end]`` is the verbatim paragraph, separator
        excluded); whitespace-only spans are dropped.
        """
        sep = self.config.separator
        max_tokens = self.config.max_chunk_size
        units: list[tuple[int, int, int]] = []
        pos = 0
        n = len(text)
        while pos < n:
            idx = text.find(sep, pos)
            end = n if idx == -1 else idx
            if text[pos:end].strip():
                toks = self._token_splitter.count_tokens(text[pos:end])
                if toks > max_tokens:
                    units.extend(self._hard_split(text, pos, end))
                else:
                    units.append((pos, end, toks))
            pos = n if idx == -1 else idx + len(sep)
        return units

    def _hard_split(self, text: str, start: int, end: int) -> list[tuple[int, int, int]]:
        """Split one oversized paragraph into token windows, offsets shifted back to ``text``."""
        sub = text[start:end]
        return [
            (start + frag.start_offset, start + frag.end_offset, self._token_splitter.count_tokens(frag.content))
            for frag in self._token_splitter.split_text(sub)
        ]

    def _pack(self, units: list[tuple[int, int, int]], text: str) -> list[TextFragment]:
        """Greedily merge adjacent units into fragments not exceeding ``chunk_size`` tokens."""
        fragments: list[TextFragment] = []
        group_start: int | None = None
        group_end = 0
        group_toks = 0
        for start, end, toks in units:
            if group_start is not None and group_toks + toks > self.config.chunk_size:
                fragments.append(self._fragment(text, group_start, group_end))
                group_start = None
                group_toks = 0
            if group_start is None:
                group_start = start
            group_end = end
            group_toks += toks
        if group_start is not None:
            fragments.append(self._fragment(text, group_start, group_end))
        return fragments

    @staticmethod
    def _fragment(text: str, start: int, end: int) -> TextFragment:
        return TextFragment(content=text[start:end], start_offset=start, end_offset=end)
