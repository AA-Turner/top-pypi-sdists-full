# -*- coding: utf-8 -*-
"""A figure said before a scale word is one number with it (#7257).

A transcript often holds the count in figures and the scale in words: it "25
mila", es "2 millones", de "83 Millionen". They read as one number, as English
"10 thousand" and the spelled forms ("venticinque mila") already do. Only a
whole figure joins: a decimal keeps its scale word ("2,5 millones", "1.2
billion dollars"), and so does a figure inside a group of figures ("1 500
millions").
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("it", "costa 25 mila euro", "costa 25000 euro"),
        ("it", "150 mila", "150000"),
        ("it", "2 miliardi", "2000000000"),
        ("it", "3 milioni e duecento mila", "3200000"),
        ("es", "2 millones", "2000000"),
        ("es", "1 millón de habitantes", "1000000 de habitantes"),
        ("pt", "25 mil euros", "25000 euros"),
        ("fr", "12 millions", "12000000"),
        ("fr", "3 milliards d euros", "3000000000 d euros"),
        ("de", "83 Millionen", "83000000"),
        ("nl", "17 miljoen", "17000000"),
        ("da", "3 millioner", "3000000"),
        ("sv", "5 miljoner", "5000000"),
        ("no", "5 millioner", "5000000"),
        ("fi", "5 miljoonaa", "5000000"),
        ("en", "10 thousand", "10000"),
    ],
)
def test_figure_before_scale_word_is_one_number(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text",
    [
        # A decimal keeps its scale word, spoken or in figures.
        ("es", "2,5 millones"),
        ("fr", "1,5 millions"),
        ("de", "2.5 Millionen"),
        ("en", "1.2 billion dollars"),
        # A figure inside a group of figures.
        ("fr", "1 500 millions"),
        # A figure before a word that is no scale.
        ("it", "nel 2024 persone"),
        ("it", "25 euro"),
    ],
)
def test_figure_keeps_its_words(lang, text):
    assert words2num_sentence(text, lang=lang) == text


def test_spoken_decimal_keeps_its_scale_word():
    assert words2num_sentence("dos coma cinco millones", lang="es") == "2,5 millones"


# Safety (#7267): only a figure directly followed by a scale WORD multiplies. Two figures never do,
# whatever their values, and nothing multiplies across punctuation or a word in between.
SAFETY_LANGS = ["fr", "it", "es", "de", "en", "da"]


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("fr", "72 mille", "72000"),
        ("it", "25 mila", "25000"),
        ("es", "25 mil", "25000"),
        ("de", "72 Tausend", "72000"),
        ("en", "72 thousand", "72000"),
        ("da", "72 tusind", "72000"),
    ],
)
def test_a_figure_multiplies_only_the_scale_word_right_after_it(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize("lang", SAFETY_LANGS)
@pytest.mark.parametrize("text", ["72 500", "72 1000", "70 72", "2 1000000", "100 1000"])
def test_two_figures_never_multiply(lang, text):
    assert words2num_sentence(text, lang=lang) == text


def test_two_numbers_said_one_after_the_other_stay_apart():
    assert words2num_sentence("deux numéros 70 72", lang="fr") == "2 numéros 70 72"


@pytest.mark.parametrize(
    "lang,text",
    [("fr", "72, mille"), ("fr", "72 et mille"), ("it", "72 e mila"), ("en", "72, thousand")],
)
def test_punctuation_or_a_word_between_never_multiplies(lang, text):
    assert not words2num_sentence(text, lang=lang).startswith("72000")


def test_a_spoken_number_with_its_scale_word_reads_as_before():
    assert words2num_sentence("soixante-douze mille cinq cents", lang="fr") == "72500"
