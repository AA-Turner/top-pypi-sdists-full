# -*- coding: utf-8 -*-
"""en: a figure before a scale word joins it only when the two read as one
number (#12607).

"25 hundred" is 2500 and "999 thousand" 999000: the figure is written in
words so the walk reads the whole quantity. "1001 thousand" ("one thousand
and one thousand") and "101 hundred" are no number, so the figure stays as
written, never rewritten into words.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("we sold 1001 thousand units", "we sold 1001 thousand units"),
        ("101 hundred", "101 hundred"),
        ("in 2001 thousand people came", "in 2001 thousand people came"),
        ("1001 Thousand Oaks", "1001 Thousand Oaks"),
        # Controls: the joins that read as one number.
        ("999 thousand", "999000"),
        ("25 hundred", "2500"),
        ("10 thousand", "10000"),
        ("1 thousand five hundred", "1500"),
        ("20 thirteen", "2013"),
        ("2000 and twelve", "2012"),
        # Pinned: a figure whose rendering holds a comma stays.
        ("1234 thousand", "1234 thousand"),
    ],
)
def test_figure_before_scale(text, expected):
    assert words2num_sentence(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "one thousand one thousand",
        "we sold 1001 thousand units",
        "101 hundred",
        "one hundred and one hundred",
        "25 hundred people",
        "twenty five hundred and one",
        "1001 Thousand Oaks",
    ],
)
def test_walker_is_idempotent_on_its_output(text):
    once = words2num_sentence(text)
    assert words2num_sentence(once) == once


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The other languages join figures through their own pass.
        ("fr", "25 mille", "25000"),
        ("de", "3 Millionen", "3000000"),
    ],
)
def test_other_languages_unchanged(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
