# -*- coding: utf-8 -*-
"""en: a spoken zero is a number said, never the "one" a bare scale word
implies, and a tens word takes no zero after it (#12586).

"zero hundred" is no 100 and "twenty zero" no 20: both are refused as one
number, as fr/de/es read "zéro mille" as nothing more than zero.
"""

import pytest

from words2num2 import Words2NumError, words2num, words2num_sentence


@pytest.mark.parametrize(
    "text",
    [
        "zero hundred",
        "zero thousand",
        "zero million five",
        "twenty zero",
        "ninety oh",
        "zero hundred thousand",
        "two thousand zero hundred",
        "one million zero thousand",
    ],
)
def test_zero_is_no_multiplier(text):
    with pytest.raises(Words2NumError):
        words2num(text)


@pytest.mark.parametrize(
    "text,expected",
    [
        # Neighbours: a bare scale word is still one of it, and zero alone or
        # as a digit still reads.
        ("hundred", 100),
        ("thousand", 1000),
        ("a hundred", 100),
        ("zero", 0),
        ("oh", 0),
        ("one hundred", 100),
        ("thousand million", 1000000000),
        ("two thousand", 2000),
        ("twenty one", 21),
        ("two hundred thousand", 200000),
    ],
)
def test_neighbours_still_read(text, expected):
    assert words2num(text) == expected


def test_year_with_oh_still_reads():
    assert words2num("nineteen oh five", to="year") == 1905
    assert words2num_sentence("nineteen oh five") == "1905"
    assert words2num_sentence("the year twenty oh five") == "the year 2005"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("twenty zero", "20 0"),
        ("the score was twenty zero", "the score was 20 0"),
        ("room twenty zero two", "room 20 02"),
        # The scale word after a spoken zero stays as said.
        ("zero thousand five hundred", "0 thousand five hundred"),
        ("zero hundred", "0 hundred"),
        ("zero million", "0 million"),
        ("zero thousand people", "0 thousand people"),
        # Neighbours: a zero in a digit string, after a scale word, or apart
        # from the scale word by a mark reads as before.
        ("call me at two zero one", "call me at 201"),
        ("the code is nine zero two one zero", "the code is 90210"),
        ("zero zero seven", "007"),
        ("three thousand zero", "3000"),
        ("a hundred people", "100 people"),
        ("zero point five", "0.5"),
        # A mark between the zero and the scale word: the scale opens a number.
        ("zero, thousand five hundred", "0, 1500"),
        ("zero. Thousand five hundred people", "0. 1500 people"),
        # "oh" alone is the interjection, no zero.
        ("oh thousand five hundred dollars", "oh 1500 dollars"),
    ],
)
def test_sentence_zero_and_scale(text, expected):
    assert words2num_sentence(text) == expected
