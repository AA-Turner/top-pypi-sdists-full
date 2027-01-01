# -*- coding: utf-8 -*-
"""A number said as a noun, and a number said in its digit groups (#12460).

es "subió un doce coma cinco por ciento" is "rose by a 12.5 percent": the
article in front of the number is no "one" of its own, so it stays a word and
the value is kept ("un 12,5 %", never "1 12,5 %"). It still counts first in the
text, after a number, before a mark or a scale word, and in a counted run.

en "one eight hundred five five five two two three three" is a toll-free number
said in its groups: the unit after "eight hundred" opens the next group, so the
hundred is 800, never 805.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "El precio subió un doce coma cinco por ciento.", "El precio subió un 12,5 %."),
        ("es", "sacó un diez", "sacó un 10"),
        ("fr", "il a eu un vingt", "il a eu un 20"),
        ("es", "subió un dos por ciento", "subió un 2 %"),
        ("it", "aumentato di un dodici virgola cinque per cento", "aumentato di un 12,5 %"),
        ("fr", "une hausse de un douze virgule cinq pour cent", "une hausse de un 12,5 %"),
        ("pt", "subiu um doze vírgula cinco por cento", "subiu um 12,5 %"),
    ],
)
def test_article_before_a_number_noun_stays(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("fr", "un deux", "1 2"),  # said alone: two digits
        ("fr", "mon code est un deux", "mon code est 1 2"),  # a single digit: dictated
        ("fr", "il dit un deux trois", "il dit 123"),  # a counted run
        ("fr", "il dit un, deux, trois", "il dit 1, 2, 3"),
        ("fr", "appelez le zéro un douze trente-quatre", "appelez le 01 12 34"),
        ("es", "costó un millón", "costó 1000000"),
        ("it", "costa un milione", "costa 1000000"),
        ("fr", "vingt et un", "21"),
        ("fr", "le un janvier", "le 1 janvier"),
        ("de", "um ein Prozent", "um 1 %"),
    ],
)
def test_article_still_counts(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("one eight hundred five five five two two three three", "1 800 5552233"),
        ("call one eight hundred five five five, two two three three", "call 1 800 555, 2233"),
        ("eight hundred five oh one", "800 501"),
    ],
)
def test_hundred_before_a_digit_group(text, expected):
    assert words2num_sentence(text, lang="en", percent=True) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("eight hundred five", "805"),
        ("eight hundred five dollars", "805 dollars"),
        ("two hundred fifty five", "255"),
        ("eight hundred five, five five", "805, 5 5"),
        ("eight hundred five fifty", "805 50"),
    ],
)
def test_hundred_keeps_its_unit(text, expected):
    assert words2num_sentence(text, lang="en", percent=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "two thousand five five five", "2000 555"),
        ("es", "uno ochocientos cinco cinco cinco dos dos tres tres", "1 800 5552233"),
        ("fr", "huit cent cinq cinq cinq", "800 555"),
        ("it", "ottocento cinque cinque cinque", "800 555"),
        ("de", "achthundert fünf fünf fünf", "800 555"),
    ],
)
def test_round_number_before_a_digit_group_every_language(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "ochocientos cinco euros", "805 euros"),
        ("fr", "huit cent cinq", "805"),
        ("es", "dos mil cinco", "2005"),
        ("en", "nineteen hundred five", "1905"),
        ("en", "eight hundred and five five five", "805 5 5"),  # a joiner: one number
        ("pt", "oitocentos e cinco cinco cinco", "805 5 5"),
    ],
)
def test_round_number_keeps_its_unit_every_language(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # es/it "uno" is never the article: a dictated 1 stays a digit
        ("es", "llame al uno ocho", "llame al 1 8"),
        ("es", "la clave es uno cuatro", "la clave es 1 4"),
        ("it", "il codice è uno quattro", "il codice è 1 4"),
        # the stressed spelling is the number
        ("nl", "een stijging van één twaalf procent", "een stijging van 1 12 %"),
        ("nl", "een stijging van een twaalf procent", "een stijging van een 12 %"),
    ],
)
def test_uno_and_stressed_one_count(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # a year or an amount and a count: no digit group
        ("en", "in two thousand nine two companies merged", "in 2009 2 companies merged"),
        ("es", "en dos mil nueve dos empresas se fusionaron", "en 2009 2 empresas se fusionaron"),
        ("en", "by two thousand five three new plants opened", "by 2005 3 new plants opened"),
        ("en", "we paid eight hundred five five hundred", "we paid 805 500"),
        ("en", "eight hundred five six thousand", "805 6000"),
        # a unit that is also the article stays in its number
        ("es", "ciento uno dos", "101 2"),
        ("en", "page one hundred one two", "page 101 2"),
        ("fr", "deux cent un deux", "201 2"),
    ],
)
def test_round_number_keeps_its_unit_before_a_count(lang, text, expected):
    assert words2num_sentence(text, lang=lang, percent=True) == expected
