# -*- coding: utf-8 -*-
"""he: a hundreds word carries the number on to the "ו" after it (#12594).

"מאות" (hundreds) is no number alone, so the "ו" glued to the next word was
cut as a proclitic and "שלוש מאות ואחת" (301) came out "300 ו-1".
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("שלוש מאות ואחת", "301"),
        ("תשע מאות ותשעים", "990"),
        ("חמש מאות ושלושים אלף", "530000"),
        # 1905 as num2words2 writes the year.
        ("אלף תשע מאות וחמש", "1905"),
        (
            "מיליארד מאתיים שלושים וארבעה מיליון חמש מאות שישים ושבעה אלף שמונה מאות ותשעים",
            "1234567890",
        ),
    ],
)
def test_hundreds_and_unit_is_one_number(text, expected):
    assert words2num_sentence(text, lang="he") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("מאה ואחת", "101"),
        ("מאתיים ואחת", "201"),
        ("שלוש מאות ושתים עשרה", "312"),
        ("יש לי שלוש מאות ושני ספרים", "יש לי 302 ספרים"),
        # A word after the "ו" that is no number stays as said.
        ("שלוש מאות ובית", "300 ובית"),
        ("שלוש מאות וגם ארבע", "300 וגם 4"),
        # Two hundreds groups are two numbers.
        ("קניתי חמש מאות ושלוש מאות שקל", "קניתי 500 ו-300 שקל"),
        ("שלוש מאות וחמש מאות", "300 ו-500"),
        ("שלוש מאות ושלוש מאות", "300 ו-300"),
        ("מאתיים ושלוש מאות", "200 ו-300"),
        ("אלף ושלוש מאות", "1300"),
        # A bare "מאות" carries nothing on.
        ("מאות ואחת", "מאות ו-1"),
        ("מאות ואלף", "מאות ו-1000"),
        # Nor on to a plural scale word, which alone is no number (#12596).
        ("מאות ואלפים", "מאות ואלפים"),
        # Not past a mark, nor after a number part alone.
        ("שלוש מאות, ואחת", "300, ו-1"),
        ("שלוש מאות. ואחת", "300. ו-1"),
        ("יום שני ושלוש", "יום שני ו-3"),
        ("שני וחמש", "שני ו-5"),
        ("שתי מאות ושלוש", "שתי מאות ו-3"),
    ],
)
def test_neighbours(text, expected):
    assert words2num_sentence(text, lang="he") == expected
