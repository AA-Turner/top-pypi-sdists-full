# -*- coding: utf-8 -*-
"""English "and" between two numbers, and "point" after a noun (#7257).

"and" joins the parts of one number after a multiplier ("one hundred and
five"), unless that multiplier comes back after it: "one hundred and two
hundred" is two numbers, 100 and 200. Between two numbers that are not one
compound number it stays, and the numbers stay apart: "five and six" is "5 and
6", and so is "one and two", whose "one" opens the pair.

"point" with no number before it is the noun after a determiner, a possessive
or an adjective ("at this point two people"), or written "Point" inside a
sentence ("West Point"): the number after it is read on its own. Anywhere else
"point five" is 0.5. gladia-normalization's gladia-4 reader reads both the same
way (gladiaio/normalization#176).
"""

import pytest

from words2num2 import words2num_sentence

LANG = "en"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("one hundred and two hundred", "100 and 200"),
        ("between one hundred and two hundred", "between 100 and 200"),
        ("one thousand and two thousand", "1000 and 2000"),
        ("five and six", "5 and 6"),
        ("three and four and five", "3 and 4 and 5"),
        ("one and two", "1 and 2"),
        ("between one and two hundred", "between 1 and 200"),
    ],
)
def test_and_between_two_numbers_stays(text, expected):
    assert words2num_sentence(text, LANG) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("one hundred and five", "105"),
        ("I have one hundred and twenty three apples", "I have 123 apples"),
        ("two thousand and five hundred", "2500"),
        ("two hundred and fifty thousand", "250000"),
        ("one thousand and one nights", "1001 nights"),
        ("three hundred and twenty thousand five hundred", "320500"),
        ("one hundred and five thousand two hundred", "105200"),
    ],
)
def test_and_inside_one_number_joins(text, expected):
    assert words2num_sentence(text, LANG) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("this one and two others", "this one and 2 others"),
        ("no one and two friends", "no one and 2 friends"),
        ("one and a half", "one and a half"),
        ("one and only", "one and only"),
    ],
)
def test_pronoun_one_before_and_stays_a_word(text, expected):
    assert words2num_sentence(text, LANG) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("at this point two people left", "at this point 2 people left"),
        ("West Point two years ago", "West Point 2 years ago"),
        ("my point one is this", "my point one is this"),
        ("a good point two", "a good point 2"),
    ],
)
def test_point_after_a_noun_lead_is_the_noun(text, expected):
    assert words2num_sentence(text, LANG) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("point five", "0.5"),
        ("zero point five", "0.5"),
        ("it costs point five dollars", "it costs 0.5 dollars"),
        ("two point five", "2.5"),
        ("Point five percent of people", "0.5 percent of people"),
    ],
)
def test_point_elsewhere_is_a_decimal(text, expected):
    assert words2num_sentence(text, LANG) == expected
