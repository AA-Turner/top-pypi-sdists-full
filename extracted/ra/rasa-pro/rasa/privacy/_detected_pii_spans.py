"""PII spans that GLiNER masked earlier in the same anonymization call.

A span is the exact text GLiNER flagged as PII, such as "2715500356" or
"John Doe": the value itself, not its label. The label decides the mask that
replaces the span, such as "[BANK ACCOUNT NUMBER]" or "[PERSON]".

GLiNER scores a span using the words around it. A value it masks inside a
sentence can score far below the threshold on its own: "2715500356" is a bank
account number in "my bank account number is 2715500356" and nothing in
particular alone. Slot values, entity values, command values and tool
arguments reach GLiNER without that sentence, so the privacy filter remembers
every span it masked and masks the same span wherever it appears later in the
call.

The spans live in a context variable that `detection_scope` opens for one
`PrivacyFilter.anonymize` call. One filter serves the live anonymization queue
and the tracker-store jobs from different threads, and a thread starts with no
scope, so one conversation never sees the spans of another.

Known limits, each pinned by a strict xfail in
tests/privacy/test_privacy_filter_detected_spans.py:

- Spans apply only to events after the one GLiNER found them in.
- A value rewritten beyond its separators, such as "+447700900123" for
  "07700 900123", does not match.
- Spans shorter than `MIN_DETECTED_SPAN_LENGTH`, such as the blood type "O+",
  are not reused.
"""

import re
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Dict, FrozenSet, Iterator, Optional, Pattern, Set

from rasa.privacy.constants import GLINER_LABELS

# GLiNER sometimes tags the pronoun "I" as a person; a span that short would
# rewrite unrelated words in every later value.
MIN_DETECTED_SPAN_LENGTH = 3

_WORD_PATTERN = re.compile(r"[\w']+")

# A phone, card or account number is often written with spaces in the message
# and without them in the slot the LLM fills ("07700 900123", "07700900123").
# A span made of digits and these separators also matches the same digits with
# any separators between them. Below the digit minimum, such a pattern would
# match too many unrelated numbers.
_DIGIT_SPAN_PATTERN = re.compile(r"[\d\s\-./()]+")
_DIGIT_SEPARATORS = r"[\s\-./()]*"
MIN_DIGIT_VARIANT_DIGITS = 6


def _digits(text: str) -> str:
    return "".join(character for character in text if character.isdigit())


def _digit_variant_key(span: str) -> Optional[str]:
    """Return the digits of a span made of digits and separators, else None."""
    if not _DIGIT_SPAN_PATTERN.fullmatch(span):
        return None
    digits = _digits(span)
    return digits if len(digits) >= MIN_DIGIT_VARIANT_DIGITS else None


def _words(text: str) -> FrozenSet[str]:
    return frozenset(_WORD_PATTERN.findall(text.casefold()))


# GLiNER also tags field names: "email" and "phone number" in "please provide
# your email and phone number". A span made only of words from the label names
# names a field, not a value, and masking it everywhere would rewrite "my email
# is" in the user's reply.
_LABEL_VOCABULARY = frozenset().union(*(_words(label) for label in GLINER_LABELS))


class _DetectedSpans:
    """Masks by span for one scope, with matchers compiled on demand.

    Masks are keyed by the casefolded span, so "Große" and "GROSSE" share one
    mask. The matcher is built from each span as GLiNER found it: the regex
    module's IGNORECASE folds one character at a time, so a pattern built
    from "grosse" would not match "Große" itself.
    """

    def __init__(self) -> None:
        self.masks: Dict[str, str] = {}
        self._digit_masks: Dict[str, str] = {}
        self._surface_forms: Set[str] = set()
        self._pattern: Optional[Pattern[str]] = None
        self._emitted_masks_pattern: Optional[Pattern[str]] = None

    def add(self, span: str, mask: str) -> None:
        key = span.casefold()
        if key not in self.masks:
            self.masks[key] = mask
            self._emitted_masks_pattern = None
        digit_key = _digit_variant_key(span)
        if digit_key is not None and digit_key not in self._digit_masks:
            self._digit_masks[digit_key] = mask
            self._pattern = None
        if span not in self._surface_forms:
            self._surface_forms.add(span)
            self._pattern = None

    def emitted_masks_pattern(self) -> Pattern[str]:
        """Match, as one capture group, a mask this scope handed out.

        Only these exact strings are protected from rewriting. Other
        bracketed text, such as "[2715500356]" typed by a user or the JSON
        string '["2715500356"]', is still searched for spans.
        """
        if self._emitted_masks_pattern is None:
            masks = sorted(set(self.masks.values()), key=len, reverse=True)
            self._emitted_masks_pattern = re.compile(
                "(" + "|".join(re.escape(mask) for mask in masks) + ")"
            )
        return self._emitted_masks_pattern

    def pattern(self) -> Pattern[str]:
        """Match any span as a whole word, longest span first, ignoring case."""
        if self._pattern is None:
            alternatives = [
                (len(span), re.escape(span)) for span in self._surface_forms
            ] + [
                (len(digits), _DIGIT_SEPARATORS.join(digits))
                for digits in self._digit_masks
            ]
            alternatives.sort(key=lambda alternative: alternative[0], reverse=True)
            self._pattern = re.compile(
                r"(?<!\w)(?:"
                + "|".join(regex for _, regex in alternatives)
                + r")(?!\w)",
                re.IGNORECASE,
            )
        return self._pattern

    def mask_for(self, matched_text: str) -> str:
        mask = self.masks.get(matched_text.casefold())
        if mask is not None:
            return mask
        mask = self._digit_masks.get(_digits(matched_text))
        if mask is not None:
            return mask
        # IGNORECASE and casefold() disagree on a few characters; fall back to
        # comparing each span the way the regex did.
        for span in self._surface_forms:
            if re.fullmatch(re.escape(span), matched_text, re.IGNORECASE):
                return self.masks[span.casefold()]
        return matched_text


_detected_spans: ContextVar[Optional[_DetectedSpans]] = ContextVar(
    "rasa_privacy_detected_pii_spans", default=None
)


@contextmanager
def detection_scope() -> Iterator[None]:
    """Collect detected spans for one anonymization call and drop them after.

    A nested scope starts empty and restores the outer one when it exits.
    """
    token = _detected_spans.set(_DetectedSpans())
    try:
        yield
    finally:
        _detected_spans.reset(token)


def remember_detected_span(span: str, mask: str) -> None:
    """Record that GLiNER replaced `span` with `mask` in the current scope.

    Nothing is recorded outside a scope, for spans shorter than
    `MIN_DETECTED_SPAN_LENGTH` after trimming, or for spans made only of words
    from the GLiNER label names, such as "email" or "Phone Number". The first
    mask recorded for a span wins, compared without regard to case.
    """
    spans = _detected_spans.get()
    if spans is None:
        return
    span = span.strip()
    if len(span) < MIN_DETECTED_SPAN_LENGTH:
        return
    if _words(span) <= _LABEL_VOCABULARY:
        return
    spans.add(span, mask)


def mask_detected_spans(text: str) -> str:
    """Replace each span detected earlier in the current scope with its mask.

    Spans match as whole words and without regard to case, so "John Doe" also
    covers "john doe" but not "John Doerr". A span of at least
    `MIN_DIGIT_VARIANT_DIGITS` digits and separators also covers the same
    digits with other separators, so "07700 900123" covers "07700900123".
    The longest span wins where spans overlap. A mask this scope handed out,
    such as "[BANK ACCOUNT NUMBER]", is left alone; any other bracketed text
    is searched like the rest. Outside a scope, the text comes back unchanged.
    """
    spans = _detected_spans.get()
    if spans is None or not spans.masks or not text:
        return text
    pattern = spans.pattern()
    parts = spans.emitted_masks_pattern().split(text)
    # re.split with one capture group puts the masks at odd indices.
    for index in range(0, len(parts), 2):
        parts[index] = pattern.sub(lambda match: spans.mask_for(match[0]), parts[index])
    return "".join(parts)
