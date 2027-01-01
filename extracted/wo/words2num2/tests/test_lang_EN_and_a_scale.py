# -*- coding: utf-8 -*-
"""en "five and a hundred" is two numbers, never 500 (#12580).

"a" / "an" stands for "one" at the head of a number ("a hundred") and after
"and" that follows a scale word ("three thousand and a hundred"); after a
unit it opens the next number.
"""

import pytest

from words2num2 import Words2NumError, words2num, words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("between five and a hundred people", "between 5 and 100 people"),
        ("four and a hundred dollars", "4 and 100 dollars"),
        ("I saw five and a million stars", "I saw 5 and 1000000 stars"),
        ("between ten and a hundred thousand", "between 10 and 100000"),
    ],
)
def test_and_a_scale_after_a_unit_is_two_numbers(text, expected):
    assert words2num_sentence(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "five and a hundred",
        "five a hundred",
        "a hundred a thousand",
        # After a scale word too, without "and".
        "three thousand a hundred",
    ],
)
def test_words2num_refuses_an_article_after_a_unit(text):
    with pytest.raises(Words2NumError):
        words2num(text)


def test_five_a_hundred_is_no_500():
    assert "500" not in words2num_sentence("it costs five a hundred")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("five and one hundred", "5 and 100"),
        ("from two to a hundred", "from 2 to 100"),
        ("a hundred", "100"),
        ("a hundred and five", "105"),
        ("three thousand and a hundred", "3100"),
        ("a hundred dollars", "100 dollars"),
        ("a thousand and one nights", "1001 nights"),
        ("one hundred and a half", "100 and a half"),
    ],
)
def test_neighbours_read_as_before(text, expected):
    assert words2num_sentence(text) == expected


@pytest.mark.parametrize(
    "text,expected",
    [("a hundred", 100), ("a hundred and five", 105), ("three thousand and a hundred", 3100)],
)
def test_words2num_still_reads_the_article(text, expected):
    assert words2num(text) == expected
