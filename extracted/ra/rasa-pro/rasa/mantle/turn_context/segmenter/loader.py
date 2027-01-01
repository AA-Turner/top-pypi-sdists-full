"""Load the sentence segmenter for one agent language.

:func:`load_sentence_segmenter` returns a splitter to reuse. Importing this
module does not segment text and does not download anything.
"""

from __future__ import annotations

from typing import Any, Callable, cast

from rasa.engine.language import CUSTOM_LANGUAGE_CODE_PREFIX
from rasa.shared.exceptions import RasaException

_SENTENCEX_PACKAGE = "sentencex"
_RELDI_PACKAGE = "reldi-tokeniser"
# Bulgarian is in reldi-tokeniser too. sentencex has a Bulgarian module, so
# Bulgarian is passed to sentencex with every code not listed here.
_RELDI_LANGUAGES = frozenset({"hr", "mk", "sl", "sr"})


class SentenceSegmenterError(RasaException):
    """The sentence segmenter for the agent's language could not be imported."""


def load_sentence_segmenter(language: str) -> Callable[[str], list[str]]:
    """Return a splitter for the agent's primary language subtag.

    ``fr-FR`` and ``pt-BR`` yield ``fr`` and ``pt``. ``sr-Latn`` yields
    ``sr``. A custom tag ``x-<base>-<label>``, such as ``x-en-formal`` or
    ``x-en-US-formal``, drops the label and is reduced the same way. The
    tag is not validated here. Project validation already did that.

    ``hr``, ``mk``, ``sl``, and ``sr`` use reldi-tokeniser. sentencex has
    no module for those codes and would use English. Every other code is
    passed through to sentencex, which applies its own module, a related
    language when it has one (``gl`` uses Portuguese), or English.

    sentencex keeps the space after a sentence on that sentence
    (``Hello world. `` then ``This is a test.``). The reldi path matches
    that, so joining the pieces rebuilds the text.

    Args:
        language: A BCP 47 tag (``en``, ``fr-FR``, ``sr-Latn``) or a Mantle
            custom tag ``x-<base>-<label>``.

    Returns:
        A function from text to sentence pieces. Reuse it.

    Raises:
        SentenceSegmenterError: sentencex or reldi-tokeniser cannot be imported.
    """
    subtag = _primary_subtag(language)
    if subtag in _RELDI_LANGUAGES:
        return _reldi_segmenter(subtag)
    return _sentencex_segmenter(subtag)


def _primary_subtag(language: str) -> str:
    """Return the ISO 639 subtag of ``language``.

    A region or script is dropped, and so is the label of an
    ``x-<base>-<label>`` tag. The tag is not validated.
    """
    tag = language
    if language.startswith(CUSTOM_LANGUAGE_CODE_PREFIX):
        without_prefix = language[len(CUSTOM_LANGUAGE_CODE_PREFIX) :]
        if "-" in without_prefix:
            tag, _label = without_prefix.rsplit("-", 1)
    return tag.split("-", 1)[0].lower()


def _sentencex_segmenter(language: str) -> Callable[[str], list[str]]:
    try:
        import sentencex
    except ImportError as exc:
        raise SentenceSegmenterError(
            f"The {_SENTENCEX_PACKAGE} package could not be imported."
        ) from exc
    segment = cast(Callable[[str, str], list[str]], sentencex.segment)

    def split_with_sentencex(text: str) -> list[str]:
        return segment(language, text)

    return split_with_sentencex


def _reldi_segmenter(language: str) -> Callable[[str], list[str]]:
    try:
        from reldi_tokeniser import tokeniser
    except ImportError as exc:
        raise SentenceSegmenterError(
            f"The {_RELDI_PACKAGE} package could not be imported."
        ) from exc
    generate_tokenizer = cast(Callable[[str], Any], tokeniser.generate_tokenizer)
    tokenize = cast(
        Callable[[Any, str], list[tuple[str, int, int]]], tokeniser.tokenize
    )
    sentence_split = cast(
        Callable[[list[tuple[str, int, int]], str], list[list[tuple[str, int, int]]]],
        tokeniser.sentence_split,
    )
    compiled = generate_tokenizer(language)

    def split_with_reldi(text: str) -> list[str]:
        return _sentences_from_reldi_spans(
            text, compiled, tokenize, sentence_split, language
        )

    return split_with_reldi


def _sentences_from_reldi_spans(
    text: str,
    tokenizer: Any,
    tokenize: Callable[[Any, str], list[tuple[str, int, int]]],
    sentence_split: Callable[
        [list[tuple[str, int, int]], str], list[list[tuple[str, int, int]]]
    ],
    language: str,
) -> list[str]:
    """Slice ``text`` on reldi's sentence groups.

    ``tokenize`` matches a stripped copy, and the next sentence's first token
    is the space after the period. Offsets are shifted by that stripped
    prefix, and each piece runs up to the next sentence's first word, so
    the space stays on the finished piece, as sentencex does.
    """
    if text == "":
        return []
    groups = sentence_split(tokenize(tokenizer, text), language)
    content_starts = _content_starts(text, groups)
    if len(content_starts) <= 1:
        return [text]
    bounds = [0, *content_starts[1:], len(text)]
    return [text[bounds[index] : bounds[index + 1]] for index in range(len(bounds) - 1)]


def _content_starts(text: str, groups: list[list[tuple[str, int, int]]]) -> list[int]:
    prefix = len(text) - len(text.lstrip())
    starts: list[int] = []
    for group in groups:
        if not group:
            continue
        token_start = group[0][1]
        for token, start, _end in group:
            if not token.isspace():
                token_start = start
                break
        starts.append(prefix + token_start)
    return starts
