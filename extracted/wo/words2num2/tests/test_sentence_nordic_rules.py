# -*- coding: utf-8 -*-
"""One test per gladia-4 conformance case the Nordic port flipped (#7257, #7483).

Each of the 27 cases conformance_gladia4/{da,no,sv,de}.json stopped xfailing
with the Nordic rules is pinned here by the rule it relies on, so a regression
names the rule it broke. Each rule also gets its negative controls, and the
readings that changed from words2num2 0.7.0 on purpose are pinned too.

No per-language pass-rate floor: the conformance suite runs every xfail as a
strict xfail, so a fixed case that is not flipped and a flipped case that
breaks both fail it already.
"""

import pytest

from words2num2 import words2num_sentence

LANG_DA = "da"
LANG_NO = "no"
LANG_SV = "sv"
LANG_DE = "de"

# The rules, as test ids.
OG_JOIN = "og-och-join"
UNIT_TENS = "da-unit-before-tens"
SAME_SCALE = "same-scale-apart"
LARGER_SCALE = "larger-scale-joins"
ARTICLE = "article-after-thousand"
RANK_MONTH = "rank-next-to-a-month"
RANK_WORDS = "rank-stays-words"
DA_PERIOD = "da-ordinal-period"
DE_PERIOD = "period-not-doubled"


def _case(lang, text, expected, rule):
    return pytest.param(lang, text, expected, id=f"{lang}-{rule}-{text}")


# The 27 flipped conformance cases: da 14, no 7, sv 5, de 1.
FLIPPED = [
    # da (14)
    _case(LANG_DA, "nitten hundrede fem og firs", "1985", UNIT_TENS),
    _case(LANG_DA, "første", "første", RANK_WORDS),
    _case(LANG_DA, "enogtyvende", "21.", DA_PERIOD),
    _case(LANG_DA, "den første maj", "den 1. maj", RANK_MONTH),
    _case(LANG_DA, "for første gang", "for første gang", RANK_WORDS),
    _case(LANG_DA, "på tredje sal", "på 3. sal", DA_PERIOD),
    _case(LANG_DA, "den tyvende maj", "den 20. maj", DA_PERIOD),
    _case(LANG_DA, "den enogtyvende maj", "den 21. maj", DA_PERIOD),
    _case(LANG_DA, "den første maj 2024", "den 1. maj 2024", RANK_MONTH),
    _case(LANG_DA, "en og tyve kroner", "21 kroner", UNIT_TENS),
    _case(LANG_DA, "én og tyve", "21", UNIT_TENS),
    _case(LANG_DA, "tusind og et par", "1000 og et par", ARTICLE),
    _case(LANG_DA, "fem tusind og seks tusind", "5000 og 6000", SAME_SCALE),
    _case(LANG_DA, "den første 2 maj", "den første 2 maj", RANK_WORDS),
    # no (7)
    _case(LANG_NO, "nittenhundre og nitti", "1990", OG_JOIN),
    _case(LANG_NO, "tohundre og femti", "250", OG_JOIN),
    _case(LANG_NO, "for første gang", "for første gang", RANK_WORDS),
    _case(LANG_NO, "de andre barna", "de andre barna", RANK_WORDS),
    _case(LANG_NO, "liksom alle andre", "liksom alle andre", RANK_WORDS),
    _case(LANG_NO, "fem tusen og seks tusen", "5000 og 6000", SAME_SCALE),
    _case(LANG_NO, "to hundre og tre hundre", "200 og 300", SAME_SCALE),
    # sv (5)
    _case(LANG_SV, "två tusen och tjugo", "2020", OG_JOIN),
    _case(LANG_SV, "för första gången", "för första gången", RANK_WORDS),
    _case(LANG_SV, "de andra barnen", "de andra barnen", RANK_WORDS),
    _case(LANG_SV, "hundra och fem", "105", OG_JOIN),
    _case(LANG_SV, "den första 2 maj", "den första 2 maj", RANK_WORDS),
    # de (1)
    _case(LANG_DE, "am dritten.", "am 3.", DE_PERIOD),
]


@pytest.mark.parametrize("lang,text,expected", FLIPPED)
def test_flipped_conformance_case(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


def test_every_flipped_case_is_listed_once():
    per_lang = {}
    for param in FLIPPED:
        lang, text, _ = param.values
        per_lang.setdefault(lang, set()).add(text)
    counts = {lang: len(texts) for lang, texts in per_lang.items()}
    assert counts == {LANG_DA: 14, LANG_NO: 7, LANG_SV: 5, LANG_DE: 1}


# The negative controls of each rule.
CONTROLS = [
    # og/och joins only a smaller group: below a hundred, two numbers.
    _case(LANG_DA, "fem og seks", "5 og 6", OG_JOIN),
    _case(LANG_DA, "ti og fem", "10 og 5", OG_JOIN),
    _case(LANG_SV, "mellan tio och fem", "mellan 10 och 5", OG_JOIN),
    _case(LANG_SV, "fem och sex", "5 och 6", OG_JOIN),
    _case(LANG_NO, "to tusen og så videre", "2000 og så videre", OG_JOIN),
    # Only da says the unit before its tens.
    _case(LANG_NO, "fem og tjue", "5 og 20", UNIT_TENS),
    _case(LANG_DA, "fem og tyve tusind", "25000", UNIT_TENS),
    # Two groups of the same scale stay apart; a smaller one joins.
    _case(LANG_DA, "ti tusind og fem tusind", "10000 og 5000", SAME_SCALE),
    _case(LANG_SV, "två hundra och tre hundra", "200 och 300", SAME_SCALE),
    _case(LANG_SV, "fem tusen och sex tusen", "5000 och 6000", SAME_SCALE),
    _case(LANG_DA, "to tusind og tre hundrede", "2300", SAME_SCALE),
    # A larger scale multiplies a hundreds group only.
    _case(LANG_DA, "tre hundrede og halvtreds tusind", "350000", LARGER_SCALE),
    _case(LANG_NO, "tre hundre og femti tusen", "350000", LARGER_SCALE),
    _case(
        LANG_DA,
        "en million og to hundrede og halvtreds tusind",
        "1250000",
        LARGER_SCALE,
    ),
    _case(LANG_DA, "fem tusind og to millioner", "5000 og 2000000", LARGER_SCALE),
    # The article one needs a thousand before it and a word after it.
    _case(LANG_DA, "tusind og én nat", "1001 nat", ARTICLE),
    _case(LANG_DA, "hundrede og en kroner", "101 kroner", ARTICLE),
    _case(LANG_DA, "i to tusind og en.", "i 2001.", ARTICLE),
    _case(LANG_DA, "to tusind og en", "2001", ARTICLE),
    _case(LANG_NO, "tusen og en natt", "1000 og en natt", ARTICLE),
    # First / other: a rank next to a month only; an article by a month stays.
    _case(LANG_DA, "den anden juni", "den 2. juni", RANK_MONTH),
    _case(LANG_NO, "den andre mai", "den 2. mai", RANK_MONTH),
    _case(LANG_SV, "den andra maj", "den 2:a maj", RANK_MONTH),
    _case(LANG_DA, "noget andet", "noget andet", RANK_WORDS),
    _case(LANG_DA, "i maj en dag", "i maj en dag", RANK_WORDS),
    _case(LANG_NO, "i mai en gang", "i mai en gang", RANK_WORDS),
    _case(LANG_SV, "Gustav den andre Adolf", "Gustav den andre Adolf", RANK_WORDS),
    # A rank that is no everyday word keeps its figure.
    _case(LANG_NO, "i tredje etasje", "i 3. etasje", DA_PERIOD),
    _case(LANG_SV, "på tredje våningen", "på 3:e våningen", DA_PERIOD),
    # Only the period is dropped, never another mark.
    _case(LANG_DE, "am dritten...", "am 3...", DE_PERIOD),
    _case(LANG_DE, "am dritten, dann", "am 3., dann", DE_PERIOD),
    _case(LANG_DE, "Ich habe drei. Dann", "Ich habe 3. Dann", DE_PERIOD),
    _case(LANG_DA, "han bor på tredje.", "han bor på 3.", DE_PERIOD),
]


@pytest.mark.parametrize("lang,text,expected", CONTROLS)
def test_rule_control(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


# Readings that changed from words2num2 0.7.0 on purpose (#7483).
CHANGED_FROM_070 = [
    # 0.7.0: "5002000000"
    _case(LANG_DA, "fem tusind og to millioner", "5000 og 2000000", LARGER_SCALE),
    # 0.7.0: "1001 natt"
    _case(LANG_NO, "tusen og en natt", "1000 og en natt", ARTICLE),
    # 0.7.0 (nn): "for 1. gong"
    _case("nn", "for første gong", "for første gong", RANK_WORDS),
    # 0.7.0: "350 1000"
    _case(LANG_DA, "tre hundrede og halvtreds tusind", "350000", LARGER_SCALE),
    # 0.7.0: "den 2en"
    _case(LANG_DA, "den anden", "den anden", RANK_WORDS),
]


@pytest.mark.parametrize("lang,text,expected", CHANGED_FROM_070)
def test_reading_changed_from_070(lang, text, expected):
    assert words2num_sentence(text, lang) == expected
