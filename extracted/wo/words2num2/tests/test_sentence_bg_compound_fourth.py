# -*- coding: utf-8 -*-
"""bg compound ordinals that end in the fourth are one number (#12597).

Speech says "двадесет и четвърти" (24th), num2words2 writes "двадесет и
четирити"; both read 24, in every gender and with the article, as "двадесет и
пети" reads 25.
"""

import pytest

from words2num2 import words2num, words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("две хиляди двадесет и четвърта година", "2024-та година"),
        ("двадесет и четвърти", "24-ти"),
        ("сто двадесет и четвърти", "124-ти"),
        ("тридесет и четвърто място", "34-то място"),
        # Controls: the other units, the fourth alone, the renderer's spelling.
        ("двадесет и пети", "25-ти"),
        ("тридесет и първи", "31-ви"),
        ("четвърти", "4-ти"),
        ("двадесет и четирити", "24-ти"),
    ],
)
def test_compound_fourth(text, expected):
    assert words2num_sentence(text, lang="bg") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("двадесет и четвърти", 24),
        ("двадесет и четвъртата", 24),
        ("сто двадесет и четвърти", 124),
        ("четвърти", 4),
    ],
)
def test_word_api(text, expected):
    assert words2num(text, lang="bg", to="ordinal") == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # A neighbour with its own fourth, and the bg teen.
        ("ru", "двадцать четвёртый", "24-й"),
        ("bg", "четиринадесети", "14-ти"),
    ],
)
def test_neighbours(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
