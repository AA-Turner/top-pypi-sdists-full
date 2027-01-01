# -*- coding: utf-8 -*-
"""Conformance with the number reading of gladia-normalization's gladia-4 preset (#7257).

The cases are the number rows of gladia-normalization's gladia-4 e2e tables
(gladiaio/normalization, tests/e2e/files/gladia-4/*.csv), one data file per
language in conformance_gladia4/. Each one holds the text a transcript gets
from words2num2: the number as the language writes it (fr "1er" / "1re",
de "1.", sv "1:a", es "1º" / "1ª"), not gladia-4's WER canonical form. A
Roman numeral stays as written, and so does a regnal number said in words
("Henry the Fifth"): a transcript never writes either in Arabic digits.

A case words2num2 does not read yet carries "xfail": true and runs as a strict
xfail; the pull request that ports its rule flips the flag, so the suite
fails on both a regression and an unflipped fix.
"""

import json
from pathlib import Path

import pytest

from words2num2 import words2num_sentence

DATA_DIR = Path(__file__).parent / "conformance_gladia4"
DATA_GLOB = "*.json"

# The keys of a case in a data file.
KEY_FAMILY = "family"
KEY_TEXT = "text"
KEY_EXPECTED = "expected"
KEY_XFAIL = "xfail"
CASE_KEYS = frozenset({KEY_FAMILY, KEY_TEXT, KEY_EXPECTED, KEY_XFAIL})

# The rule families of #7257, one per kind of number reading gladia-4 fixed.
# A cardinal and its compounds ("vingt trois", "en og tyve").
FAMILY_CARDINAL = "cardinal"
# A year said in pairs or with hundreds ("neunzehn vierundachtzig").
FAMILY_YEAR = "year"
# A scale word, after words, digits or a decimal ("2 millones", "2,5 millions").
FAMILY_SCALE = "scale"
FAMILY_ORDINAL = "ordinal"  # a spelled ordinal, with the language's written suffix
FAMILY_ROMAN = "roman"  # Roman numerals and regnal numbers, which stay as written
FAMILY_CONJUNCTION = "conjunction"  # and / og / och / și between two numbers
FAMILY_SIGN = "sign"  # minus / plus / positive / point before a number
FAMILY_ADJACENT = "adjacent"  # two numbers said one after the other stay two
FAMILY_ELISION = "elision"  # it elided numerals ("vent'anni", "l'otto")
FAMILY_ARTICLE = "article"  # the indefinite article that is also "one" (#7064)
FAMILIES = frozenset(
    {
        FAMILY_CARDINAL,
        FAMILY_YEAR,
        FAMILY_SCALE,
        FAMILY_ORDINAL,
        FAMILY_ROMAN,
        FAMILY_CONJUNCTION,
        FAMILY_SIGN,
        FAMILY_ADJACENT,
        FAMILY_ELISION,
        FAMILY_ARTICLE,
    }
)

XFAIL_REASON = "gladia-4 rule not ported to words2num2 yet (#7257)"


def _load_cases():
    """Every case of every language file: (lang, case), the language from the file name."""
    cases = []
    for path in sorted(DATA_DIR.glob(DATA_GLOB)):
        for case in json.loads(path.read_text(encoding="utf-8")):
            cases.append((path.stem, case))
    return cases


CASES = _load_cases()


def _params():
    params = []
    for index, (lang, case) in enumerate(CASES):
        marks = []
        if case.get(KEY_XFAIL):
            marks.append(pytest.mark.xfail(strict=True, reason=XFAIL_REASON))
        case_id = f"{lang}-{case.get(KEY_FAMILY)}-{index}"
        params.append(pytest.param(lang, case, id=case_id, marks=marks))
    return params


def test_every_case_is_well_formed():
    assert CASES, f"no case under {DATA_DIR}"
    for lang, case in CASES:
        assert set(case) == CASE_KEYS, (lang, case)
        assert case[KEY_FAMILY] in FAMILIES, (lang, case)
        assert isinstance(case[KEY_XFAIL], bool), (lang, case)


def test_no_case_is_listed_twice():
    seen = set()
    for lang, case in CASES:
        key = (lang, case[KEY_TEXT])
        assert key not in seen, key
        seen.add(key)


@pytest.mark.parametrize("lang,case", _params())
def test_gladia4_number_reading(lang, case):
    assert words2num_sentence(case[KEY_TEXT], lang) == case[KEY_EXPECTED]
