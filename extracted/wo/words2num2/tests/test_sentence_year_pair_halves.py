# -*- coding: utf-8 -*-
"""Two numbers said side by side are a year only as a year is said (#12577).

de/nl/da/sv say a year as two groups ("neunzehn neunundneunzig", 1999); a
year below 1100 or ending in 00-09 is said otherwise, so "zehn zwanzig",
"fünfzig fünf" and "zwölf drei" are two numbers, no 1020 / 5005 / 1203.
"""

import pytest

from words2num2 import Words2NumError, words2num, words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("de", "in zehn zwanzig Minuten", "in 10 20 Minuten"),
        ("de", "es steht zwölf drei", "es steht 12 3"),
        ("de", "fünfzig fünf", "50 5"),
        ("de", "zehn null", "10 0"),
        ("nl", "om tien twintig minuten", "om 10 20 minuten"),
        ("sv", "tio femton personer", "10 15 personer"),
        ("da", "ti femten minutter", "10 15 minutter"),
    ],
)
def test_two_numbers_are_no_year(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


def test_words2num_refuses_a_one_digit_second_group():
    with pytest.raises(Words2NumError):
        words2num("einundzwanzig eins", lang="de")


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("de", "neunzehn neunundneunzig", "1999"),
        ("de", "im Jahr neunzehn neunundneunzig", "im Jahr 1999"),
        ("de", "zwanzig zwanzig", "2020"),
        ("nl", "negentien negenennegentig", "1999"),
        ("sv", "nitton nittionio", "1999"),
    ],
)
def test_years_read_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


def test_words2num_still_reads_the_year():
    assert words2num("neunzehn neunundneunzig", lang="de") == 1999
