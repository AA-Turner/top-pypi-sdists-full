# -*- coding: utf-8 -*-
"""A number ending in "and <unit>" before "<n> thousand" is no range (#12579).

"cuarenta y dos tres mil" is 42 then 3000: the range reading took the unit
after the connector ("dos") for the first bound and wrote "42000-3000".
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "tenía cuarenta y dos tres mil euros", "tenía 42 3000 euros"),
        ("pt", "tinha quarenta e cinco dez mil pessoas", "tinha 45 10000 pessoas"),
        ("en", "one hundred and five ten thousand", "105 10000"),
        ("fr", "soixante et onze douze mille", "71 12000"),
        ("it", "cento e due tre mila", "102 3000"),
        ("nl", "honderd en twee drie duizend", "102 3000"),
    ],
)
def test_tail_of_a_number_is_no_range(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


def test_tail_of_a_number_is_no_range_with_currency():
    text = "tenía cuarenta y dos tres mil euros"
    assert words2num_sentence(text, lang="es", currency=True, percent=True) == "tenía 42 3.000 €"


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "veinte diez mil", "20 10000"),
        ("fr", "vingt-cinq trente mille euros", "25000-30000 euros"),
        ("en", "two three thousand", "2000-3000"),
        ("en", "twenty five thirty thousand", "25000-30000"),
        ("fr", "quinze vingt millions", "15000000-20000000"),
        ("es", "entre dos y tres mil", "entre 2000 y 3000"),
    ],
)
def test_ranges_read_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
