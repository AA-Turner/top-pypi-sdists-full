# -*- coding: utf-8 -*-
"""A number whose first word is glued behind a mark ("x=two hundred and
five") is no run that starts in its middle (#12608).

The glued head is left as written, so the rest of the number is too: never a
different value ("x=two 105"). Spaced, the number is read whole.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text",
    [
        ("en", "ok,two thousand five"),
        ("en", "x=two hundred and five"),
        ("en", "x=two hundred"),
        ("en", "a/b=twenty one thousand"),
        ("fr", "x=quatre mille neuf cent trente"),
        ("es", "x=cuarenta y nueve"),
        ("de", "x=zwei tausend"),
        # A hyphenated glued head.
        ("en", "x=twenty-one thousand"),
        ("fr", "x=vingt-et-un mille"),
        # Controls, unchanged on main.
        ("en", "~two hundred"),
        ("en", "x=two"),
    ],
)
def test_glued_head_leaves_the_number_as_written(lang, text):
    assert words2num_sentence(text, lang=lang) == text


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Spaced, the number is read whole.
        ("en", "x = two hundred and five", "x = 205"),
        ("en", "ok, two thousand five", "ok, 2005"),
        ("fr", "x = quatre mille neuf cent trente", "x = 4930"),
        # A hyphen, an apostrophe or a point joins one word: no glued head.
        ("en", "twenty-one thousand", "21000"),
        ("fr", "l'un des deux mille", "l'un des 2000"),
        ("en", "at 5 a.m. two hundred people", "at 5 a.m. 200 people"),
        # A mark glued after the scale word: the figure keeps the scale word
        # beside it, the same value ("5 or 6 thousand™" in test_multilang).
        ("en", "two thousand* five", "2 thousand* 5"),
        ("en", "two thousand😀 five", "2 thousand😀 5"),
        # A glued head that is no one number with the run: the run is read.
        ("en", "x=two, five", "x=two, 5"),
        ("en", "x=ten five", "x=ten 5"),
        ("en", "ok,two apples twenty", "ok,two apples 20"),
        # Several marks: the tail after the last one is the glued head.
        ("en", "a=b,two hundred", "a=b,two hundred"),
        ("es", "x=doscientos cinco", "x=doscientos cinco"),
        # A combining mark belongs to the glued word.
        ("fr", "x=deux\u0301 cents", "x=deux\u0301 cents"),
        # A glued word that is no number word leaves the run alone.
        ("en", "two apples* left", "2 apples* left"),
        ("en", "two thousand, five", "2000, 5"),
        # A mark after the run closes it, whatever follows the next word.
        ("en", "two thousand, five!", "2000, 5!"),
        ("en", "rooms twenty, thirty, forty", "rooms 20, 30, 40"),
        ("en", "ages twenty, five, and ten", "ages 20, 5, and 10"),
        ("en", "I counted one hundred, twenty!", "I counted 100, 20!"),
        ("en", "x=y two hundred", "x=y 200"),
        ("en", "ok,so two hundred", "ok,so 200"),
    ],
)
def test_neighbours(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
