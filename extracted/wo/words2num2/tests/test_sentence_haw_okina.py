# -*- coding: utf-8 -*-
"""haw: the ʻokina typed as the ASCII apostrophe belongs to the number word
(#12600).

num2words2 writes Hawaiian with the ASCII apostrophe for the ʻokina ("'ekahi",
one). It opens the word, it is no quote: the number is written in digits
with nothing left of the apostrophe, as with the ʻokina itself (U+02BB).
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("'ekahi", "1"),
        ("he 'elua", "he 2"),
        ("ʻekahi", "1"),
        ("he ʻelua", "he 2"),
        # The closing apostrophe is still a quote, cut from the number.
        ("'ekahi'", "1'"),
        # Punctuation after the word stays after the number.
        ("'ekahi,", "1,"),
        ("he 'elua!", "he 2!"),
        # An apostrophe before a space or a digit is no ʻokina.
        ("' 'ekahi", "' 1"),
        ("'5", "'5"),
    ],
)
def test_okina_is_part_of_the_word(text, expected):
    assert words2num_sentence(text, lang="haw") == expected


@pytest.mark.parametrize("lang", ["haw-US", "haw_US", "HAW"])
def test_okina_with_a_region_tag(lang):
    assert words2num_sentence("'ekahi", lang=lang) == "1"


@pytest.mark.parametrize("number", [1, 2, 3, 7, 10, 11, 21, 99, 100, 123, 1000, 1026])
def test_round_trip(number):
    num2words2 = pytest.importorskip("num2words2")
    text = num2words2.num2words(number, lang="haw")
    assert words2num_sentence(text, lang="haw") == str(number)


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Elsewhere the apostrophe before a word is still a quote.
        ("en", "'five'", "'5'"),
        ("fr", "l'un des deux", "l'un des 2"),
        ("uk", "п'ять", "5"),
    ],
)
def test_other_languages_unchanged(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
