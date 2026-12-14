"""Narrower search terms for a product phrase that matched no line item.

The ledger's item search is one substring (``LIKE %term%``) over the line
description and the merchant slug, which is right for the search box and
too strict for a question. Asked "can you see for how much i have bought
vattenreningsanläggning RFA 600?" (2026-12-14), the ledger held three lines
named "Kombinationsfilter RFA600": no line contains the owner's noun, and
"rfa 600" with its space is not a substring of "RFA600". The data was there
and the honest answer would still have been "nothing found".

This module only produces candidate terms, in the order they are tried. It
is mechanics, not strategy: it splits the phrase into words and joins a
word to a following number the way a model code is written either way.
Every term is a narrowing of what the person typed, never a synonym, and
the caller reports which term matched, so an answer that rests on "rfa600"
says so instead of presenting it as the phrase.

Deliberately NOT a fallback to any long word: "where did I buy kajakpaddel
last year" must not answer with a "Plastlåda" line because "last" is a
substring of it. The single-word fallback is the FIRST word only, which is
what the question extractor captured before it kept the whole phrase.
"""

from __future__ import annotations

import re

_WORD = re.compile(r"\w+", re.UNICODE)


def _has_letter(token: str) -> bool:
    return any(ch.isalpha() for ch in token)


def _has_digit(token: str) -> bool:
    return any(ch.isdigit() for ch in token)


def search_fallbacks(phrase: str) -> list[str]:
    """Terms to try, in order, when ``phrase`` itself matched nothing.

    1. A letters-only word joined to the number after it: "rfa 600" ->
       "rfa600". Only that order: model codes are written letters first.
    2. Words that already mix letters and digits ("uvr20"), three
       characters or more.
    3. The first word of a multi-word phrase, when it has a letter (the
       head noun the old first-word extraction used).

    Codes come first because they are the most specific part: in the owner's
    ledger "rfa" alone matched eleven unrelated lines ("Förfallodatum…"),
    "rfa600" exactly the three filters.

    Duplicates and the phrase itself are left out. An empty or one-word
    phrase yields ``[]``.
    """
    text = (phrase or "").strip().lower()
    if not text:
        return []
    words = _WORD.findall(text)
    out: list[str] = []

    def add(term: str) -> None:
        if term and term != text and term not in out:
            out.append(term)

    in_code: set[int] = set()
    for i, (left, right) in enumerate(zip(words, words[1:], strict=False)):
        if _has_letter(left) and not _has_digit(left) and right.isdigit():
            add(left + right)
            in_code.update((i, i + 1))
    for word in words:
        if len(word) >= 3 and _has_letter(word) and _has_digit(word):
            add(word)
    # The head word, unless it is the letters of a code ("rfa" of "rfa 600").
    if len(words) > 1 and _has_letter(words[0]) and 0 not in in_code:
        add(words[0])
    return out
