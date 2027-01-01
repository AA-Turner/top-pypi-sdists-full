# -*- coding: utf-8 -*-
"""``to="ordinal_num"`` reads the whole text, ``to="ordinal"`` no decimal (#12591).

Every other mode refuses text after the number; ``ordinal_num`` took the first
figure and ignored the rest ("1st 2nd" was 1, "5 apples" 5). The words a
language writes apart from its ordinal figure (vi "thứ 21", ko "21 번째", ro
"al 21-lea") are still read.
"""

import pytest

from words2num2 import Words2NumError, words2num


@pytest.mark.parametrize(
    "lang,text",
    [
        ("en", "1st 2nd"),
        ("en", "5 apples"),
        ("en", "3 4"),
        ("en", "1st2nd"),
        ("en", "no 3"),
        ("en", "the 21st"),
        ("en", "21st place"),
        # A second figure outside en.
        ("fr", "1er 2e"),
        # More words apart from the figure than the language writes, or on
        # the wrong side: vi one before, ko one after, ro and id none apart.
        ("vi", "thứ thứ 21"),
        ("vi", "21 thứ"),
        ("ko", "번째 21 번째"),
        ("ko", "21 번째 번째"),
        ("ro", "al al 21-lea"),
        ("id", "ke ke-21"),
    ],
)
def test_ordinal_num_refuses_more_than_the_rank(lang, text):
    with pytest.raises(Words2NumError):
        words2num(text, lang=lang, to="ordinal_num")


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "21st", 21),
        ("en", "1st", 1),
        ("en", "1,000th", 1000),
        ("en", "-3rd", -3),
        ("en", "21", 21),
        ("fr", "1er", 1),
        ("fr", "21e", 21),
        ("de", "21.", 21),
        ("es", "21º", 21),
        ("id", "ke-21", 21),
        ("vi", "thứ 21", 21),
        ("ko", "21 번째", 21),
        ("ro", "al 21-lea", 21),
        ("la", "XXI", 21),
    ],
)
def test_ordinal_num_still_reads_the_rank(lang, text, expected):
    assert words2num(text, lang=lang, to="ordinal_num") == expected


@pytest.mark.parametrize("text", ["one point fifth", "two point fifth", "point third"])
def test_ordinal_refuses_a_decimal(text):
    with pytest.raises(Words2NumError):
        words2num(text, to="ordinal")


@pytest.mark.parametrize(
    "text,expected",
    [("fifth", 5), ("twenty first", 21), ("one hundredth", 100)],
)
def test_ordinal_still_reads(text, expected):
    assert words2num(text, to="ordinal") == expected


def test_cardinal_decimal_unchanged():
    assert str(words2num("one point five")) == "1.5"
