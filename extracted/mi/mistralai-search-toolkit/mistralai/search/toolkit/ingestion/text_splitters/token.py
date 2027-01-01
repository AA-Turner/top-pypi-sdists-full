import inspect
from typing import Any, override

from mistral_common.tokens.tokenizers.base import SpecialTokenPolicy
from mistral_common.tokens.tokenizers.mistral import MistralTokenizer

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.ingestion.errors import TextSplitterException
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter
from mistralai.search.toolkit.ingestion.text_splitters.models import TextFragment

#: Characters to encode per token of budget when looking ahead from the cursor. Generous: prose runs
#: about four characters per token, and a character the tokenizer byte-encodes runs under one, so
#: this overshoots for everything but unusually long tokens -- where the slice simply doubles.
_LOOKAHEAD_CHARS_PER_TOKEN = 8


class TokenTextSplitter(TextSplitter):
    """
    Split text based on token count using Mistral tokenizer.

    Cuts the source string, tokenizing from the cursor to measure how far ``chunk_size`` tokens
    reach -- the same way the embedder will tokenize the emitted chunk.
    Slicing a ``str`` cannot divide a character, so every boundary is valid -- including inside a
    character the tokenizer has no entry for and stores as its UTF-8 bytes, where decoding a partial
    window yields a replacement character that appears nowhere in the source.

    Like ``ParagraphTokenTextSplitter``, the budget is a target rather than a hard bound: a window
    ending inside a character decodes to a replacement in its place, so the slice keeps the whole
    character and pays its full cost. Size ``chunk_size`` with headroom under the embedder limit
    rather than treating it as exact.

    __Options__:
        - chunk_size: Maximum number of tokens per chunk.
        - chunk_overlap: Number of tokens to overlap between chunks.
        - model_name: Model name for Mistral tokenizer (defaults to "mistral-embed").
        - tokenizer: A ready MistralTokenizer to use instead of resolving one from model_name.
    """

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        model_name: str = "mistral-embed",
        tokenizer: MistralTokenizer | None = None,
    ):
        """Initialize token text splitter."""
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self.tokenizer = tokenizer if tokenizer is not None else MistralTokenizer.from_model(model_name)
        sig = inspect.signature(self.tokenizer.decode)
        self._decode_accepts_special_token_policy = "special_token_policy" in sig.parameters

    @override
    def split_text(self, text: str, context: IngestContext = IngestContext()) -> list[TextFragment]:
        """Split text into token-budgeted fragments with overlap.

        Raises:
            TextSplitterException: If text splitting fails.
        """
        try:
            if not text.strip():
                return []

            decode_kwargs: dict[str, Any] = {}
            if self._decode_accepts_special_token_policy:
                decode_kwargs["special_token_policy"] = SpecialTokenPolicy.IGNORE

            fragments: list[TextFragment] = []
            start = 0
            while start < len(text):
                # Tokenized from the cursor, which is how the embedder will tokenize the chunk. A
                # slice of one whole-document tokenization is a different quantity -- it carries
                # merges across boundaries the chunk will not have -- and its token cursor drifts
                # from the character cursor as well, reaching 3% of a whitespace-heavy document in
                # testing. Both make the budget describe text other than what is being cut.
                tokens = self._lookahead(text, start)
                window = tokens[: self.chunk_size]
                end = self._reach(text, start, window, len(tokens) <= self.chunk_size, decode_kwargs)
                fragments.append(TextFragment(content=text[start:end], start_offset=start, end_offset=end))
                if end >= len(text):
                    break
                # Sliced here, not in the callee: `window[-0:]` is the whole window, not an empty one.
                overlap = window[-self.chunk_overlap :] if self.chunk_overlap > 0 else []
                start = self._next_start(text, start, end, overlap, decode_kwargs)
            return fragments
        except TextSplitterException:
            raise
        except Exception as e:
            raise TextSplitterException(f"Token-based text splitting failed: {str(e)}") from e

    def _reach(self, text: str, start: int, window: list[int], is_last: bool, decode_kwargs: dict[str, Any]) -> int:
        """How far into ``text`` from ``start`` the tokens in ``window`` reach.

        The decoded length is an estimate: ``decode`` need not be length-faithful, since a tokenizer
        may normalise whitespace or add a word-boundary marker. ``max(start + 1, ...)`` keeps the
        loop advancing if it comes back empty.
        """
        if is_last:
            return len(text)
        return min(len(text), max(start + 1, start + len(self.tokenizer.decode(window, **decode_kwargs))))

    def _lookahead(self, text: str, start: int) -> list[int]:
        """Enough tokens from ``start`` to fill the budget, without encoding the whole remainder.

        Only the first ``chunk_size`` decide the span, so encoding the tail of a large document for
        every window would be quadratic. The slice doubles until it holds more than the budget, which
        costs a second pass only on text made of unusually long tokens.
        """
        span = self.chunk_size * _LOOKAHEAD_CHARS_PER_TOKEN
        while True:
            tokens = self._encode(text[start : start + span])
            if len(tokens) > self.chunk_size or start + span >= len(text):
                return tokens
            span *= 2

    def _next_start(self, text: str, start: int, end: int, overlap: list[int], decode_kwargs: dict[str, Any]) -> int:
        """Where the next fragment begins: back over ``overlap``, then past any separator.

        Skipping the whitespace a window stopped on keeps a fragment from opening on it, so the
        whole budget goes to content -- which is also where the previous implementation began each
        chunk, having located it by searching for decoded text that had the separator normalised out.
        """
        back = len(self.tokenizer.decode(overlap, **decode_kwargs)) if overlap else 0
        nxt = max(start + 1, end - back)
        while nxt < len(text) and text[nxt].isspace():
            nxt += 1
        return nxt

    def _encode(self, text: str) -> list[int]:
        # bos/eos off: this counts the text itself, and the caller compares against a token budget.
        return self.tokenizer.instruct_tokenizer.tokenizer.encode(text, bos=False, eos=False)

    def count_tokens(self, text: str) -> int:
        """Count the number of tokens in the given text."""
        return len(self._encode(text))
