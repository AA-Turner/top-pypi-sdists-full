# -*- coding: utf-8 -*-
"""ro "o sută" (one hundred) opens a number like "o mie" (#12604).

The article-one before a scale word is the number ("o mie", "un milion",
#183). "sută" is the singular of "sute" (hundreds); "o sută" is 100, so it
opens a number too, alone or inside a bigger one.
"""

import pytest

from words2num2 import words2num, words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("o sută douăzeci de lei", "120 de lei"),
        ("o sută unu", "101"),
        ("am o sută de lei", "am 100 de lei"),
        ("o sută de mii", "100000"),
        ("două mii o sută", "2100"),
        ("O sută douăzeci", "120"),
        # Controls: the other article-one scales and the plural.
        ("o mie de lei", "1000 de lei"),
        ("un milion de lei", "1000000 de lei"),
        ("două sute de lei", "200 de lei"),
        # "o" alone is the article or the pronoun, and stays.
        ("o casă", "o casă"),
        ("am văzut o pisică", "am văzut o pisică"),
        # Inside a number, the run stops at "o" before a word that is no
        # scale; "mii" with no count stays the idiom.
        ("două mii o casă", "2000 o casă"),
        ("douăzeci o pisică", "20 o pisică"),
        ("mii de oameni", "mii de oameni"),
    ],
)
def test_o_suta_reads_as_a_number(text, expected):
    assert words2num_sentence(text, lang="ro") == expected


@pytest.mark.parametrize(
    "text,expected",
    [("o sută douăzeci", 120), ("o sută", 100), ("două mii o sută", 2100)],
)
def test_word_api_agrees(text, expected):
    assert words2num(text, lang="ro") == expected


@pytest.mark.parametrize(
    "number", [100, 101, 120, 1100, 2100, 3100, 100100, 1000100, 2001000, 2100000]
)
def test_round_trip_of_the_article_one_inside_a_number(number):
    num2words2 = pytest.importorskip("num2words2")
    assert words2num_sentence(num2words2.num2words(number, lang="ro"), lang="ro") == str(number)


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Neighbours whose article-one opens a scale already.
        ("sv", "en miljon kronor", "1000000 kronor"),
        ("es", "un millón de euros", "1000000 de euros"),
        ("fr", "un million d'euros", "1000000 d'euros"),
    ],
)
def test_neighbour_article_scales_unchanged(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
