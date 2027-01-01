# -*- coding: utf-8 -*-
"""da / no / sv number reading of gladia-normalization's gladia-4 preset (#7257).

- "og" / "och" joins the groups of one number ("nitten hundrede fem og firs" ->
  1985, "två tusen och tjugo" -> 2020), and the da/no unit before its tens ("en
  og tyve" -> 21); two groups that each carry a scale stay two numbers ("fem
  tusind og seks tusind" -> "5000 og 6000"), and so does the article one after
  a thousand ("tusind og et par").
- The 1st and 2nd that are also everyday words ("for første gang", "de andre
  barna") are a rank only next to a month.
- A da ordinal is written with a period ("på 3. sal"), and a sentence period
  after a figure that ends in one is not written twice (de "am 3.").
"""

import pytest

from words2num2 import words2num_sentence

LANG_DA = "da"
LANG_NO = "no"
LANG_SV = "sv"
LANG_DE = "de"


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # One number across "og" / "och".
        (LANG_DA, "nitten hundrede fem og firs", "1985"),
        (
            LANG_DA,
            "i nitten hundrede fem og firs blev han født",
            "i 1985 blev han født",
        ),
        (LANG_DA, "to tusind og tre hundrede kroner", "2300 kroner"),
        (LANG_DA, "en og tyve kroner", "21 kroner"),
        (LANG_DA, "én og tyve", "21"),
        (LANG_DA, "fem og tyve tusind", "25000"),
        (LANG_NO, "nittenhundre og nitti", "1990"),
        (LANG_NO, "tohundre og femti", "250"),
        (LANG_DA, "tre hundrede og halvtreds tusind", "350000"),
        (LANG_DA, "to hundrede og tyve millioner", "220000000"),
        (LANG_DA, "en million og to hundrede og halvtreds tusind", "1250000"),
        (LANG_NO, "tre hundre og femti tusen", "350000"),
        (LANG_NO, "ett hundre og tjue tusen kroner", "120000 kroner"),
        (LANG_SV, "två tusen och tjugo", "2020"),
        (LANG_SV, "hundra och fem", "105"),
        (LANG_SV, "tvåhundra och femtio kronor", "250 kronor"),
    ],
)
def test_and_joins_the_groups_of_one_number(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        (LANG_DA, "fem tusind og seks tusind", "5000 og 6000"),
        (LANG_DA, "tusind og et par", "1000 og et par"),
        (LANG_DA, "fem og seks", "5 og 6"),
        (LANG_DA, "tre og fire", "3 og 4"),
        (LANG_NO, "to hundre og tre hundre", "200 og 300"),
        (LANG_NO, "fem tusen og seks tusen", "5000 og 6000"),
        (LANG_NO, "fem og seks", "5 og 6"),
        # no says the tens first: "fem og tjue" is two numbers, as gladia-4 reads it.
        (LANG_NO, "fem og tjue", "5 og 20"),
        (LANG_NO, "tusen og en natt", "1000 og en natt"),
        (LANG_DA, "ti tusind og fem tusind", "10000 og 5000"),
        (LANG_DA, "fem tusind og to millioner", "5000 og 2000000"),
        (LANG_SV, "mellan tio och fem", "mellan 10 och 5"),
        (LANG_DA, "ti og fem", "10 og 5"),
        (LANG_SV, "två hundra och tre hundra", "200 och 300"),
        (LANG_SV, "fem och sex", "5 och 6"),
        (LANG_SV, "fem tusen och sex tusen", "5000 och 6000"),
    ],
)
def test_and_keeps_two_numbers_apart(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        # "én" is the number, never the article.
        ("tusind og én nat", "1001 nat"),
        # After the hundred, the one is the unit.
        ("hundrede og en kroner", "101 kroner"),
        # The article needs a word after it: at the end, the one is the unit.
        ("Han blev født i to tusind og en.", "Han blev født i 2001."),
        ("to tusind og en", "2001"),
    ],
)
def test_one_after_og_is_the_number_unless_it_is_the_article(text, expected):
    assert words2num_sentence(text, LANG_DA) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        (LANG_DA, "for første gang", "for første gang"),
        (LANG_DA, "noget andet", "noget andet"),
        (LANG_DA, "den anden dag", "den anden dag"),
        (LANG_DA, "den første maj", "den 1. maj"),
        (LANG_DA, "den anden juni", "den 2. juni"),
        (LANG_NO, "de andre barna", "de andre barna"),
        (LANG_NO, "liksom alle andre", "liksom alle andre"),
        (LANG_NO, "den andre mai", "den 2. mai"),
        (LANG_SV, "för första gången", "för första gången"),
        (LANG_SV, "de andra barnen", "de andra barnen"),
        (LANG_SV, "den andra maj", "den 2:a maj"),
    ],
)
def test_first_and_other_are_a_rank_next_to_a_month(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The month names serve the ranks only: an article next to one stays.
        (LANG_DA, "i maj en dag", "i maj en dag"),
        (LANG_DA, "en august aften", "en august aften"),
        (LANG_NO, "i mai en gang", "i mai en gang"),
        (LANG_SV, "i maj en dag", "i maj en dag"),
    ],
)
def test_an_article_next_to_a_month_stays(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        (LANG_DA, "på tredje sal", "på 3. sal"),
        (LANG_DA, "enogtyvende", "21."),
        (LANG_DA, "den tyvende maj", "den 20. maj"),
        (LANG_DA, "han bor på tredje.", "han bor på 3."),
        (LANG_DE, "am dritten.", "am 3."),
        (LANG_DE, "am dritten...", "am 3..."),
        (LANG_DE, "am dritten, dann", "am 3., dann"),
        (LANG_NO, "i tredje.", "i 3."),
    ],
)
def test_ordinal_period(lang, text, expected):
    assert words2num_sentence(text, lang) == expected
