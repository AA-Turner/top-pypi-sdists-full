# -*- coding: utf-8 -*-
"""he definite teens are one number with their article (#12598).

"האחד עשר" (the eleventh) is "ה-11", as "השמונה עשר" is "ה-18" and "העשרים"
"ה-20" (#5709). The unit with the article ("האחד", "החמישה") is no number on
its own, or the one, which stays a word; before the ten of a teen it is cut
like any other definite number.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("האחד עשר", "ה-11"),
        ("השנים עשר", "ה-12"),
        ("הילד האחד עשר", "הילד ה-11"),
        ("החמישה עשר", "ה-15"),
        ("הפרק החמישה עשר", "הפרק ה-15"),
        ("האחת עשרה", "ה-11"),
        ("השתים עשרה", "ה-12"),
        # Controls: already read, and the one alone stays a word.
        ("השמונה עשר", "ה-18"),
        ("העשרים", "ה-20"),
        ("האחד", "האחד"),
        ("הילד האחד", "הילד האחד"),
        ("אחד עשר", "11"),
        # A proclitic before the article.
        ("והחמישה עשר", "וה-15"),
        ("בהחמישה עשר", "בה-15"),
        # A definite unit before a word that is no ten stays a word.
        ("החמישה ספרים", "החמישה ספרים"),
        # A scale word before a ten is no teen: it keeps its article.
        ("בסוף המאה עשר שנים אחר כך", "בסוף המאה 10 שנים אחר כך"),
        ("המאה עשר", "המאה 10"),
        ("האלף עשר", "האלף 10"),
        ("האלפים עשר", "האלפים 10"),
        # No look-ahead past a mark: the collision words keep their article.
        ("בסוף המאה. עשר שנים אחר כך", "בסוף המאה. 10 שנים אחר כך"),
        ("הוא היה האחד, עשר שנים", "הוא היה האחד, 10 שנים"),
    ],
)
def test_definite_teen(text, expected):
    assert words2num_sentence(text, lang="he") == expected


@pytest.mark.parametrize("number", list(range(11, 20)))
def test_round_trip_of_the_ordinal_teens(number):
    num2words2 = pytest.importorskip("num2words2")
    text = num2words2.num2words(number, lang="he", to="ordinal")
    assert words2num_sentence(text, lang="he") == f"ה-{number}"


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # ar definite numbers take their own path.
        ("ar", "الفصل الخامس", "الفصل 5"),
        ("ar", "العشرين", "20"),
    ],
)
def test_ar_unchanged(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
