# -*- coding: utf-8 -*-
"""The date pass writes only a day its month has (#12588).

A day said with a month name is a date only when the month has that day, in
the year said (leap years included) or, with no year, in any year: "february
thirtieth" and "april thirty first" stay as the sentence mode writes them, as
the all-numbers path already does ("on two thirty twenty twenty six").
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The rows of #12588.
        ("en", "february thirtieth twenty twenty six", "february 30th 2026"),
        ("en", "april thirty first", "april 31st"),
        ("fr", "le vingt-neuf février deux mille vingt-trois", "le 29 février 2023"),
        ("de", "am dreißigsten februar", "am 30. februar"),
        # 30-day months and February in the other date languages.
        ("en_GB", "the thirty first of june", "the 31st of june"),
        ("fr", "le trente et un avril", "le 31 avril"),
        ("de", "am einunddreißigsten april", "am 31. april"),
        ("es", "el treinta de febrero", "el 30 de febrero"),
        # Day first with a year: the month and year stay as said too.
        ("en_GB", "the thirty first of june twenty twenty six", "the 31st of june 2026"),
        ("de", "am dreißigsten februar zweitausendsechsundzwanzig", "am 30. februar 2026"),
        # 1900 is no leap year (a century not divisible by 400).
        ("en", "on february twenty ninth nineteen hundred", "on february 29th 1900"),
        ("en", "february twenty ninth twenty twenty three", "february 29th 2023"),
    ],
)
def test_impossible_day_stays_unfolded(lang, text, expected):
    assert words2num_sentence(text, lang=lang, date=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "february thirtieth twenty twenty six", "february 30th 2026"),
        ("fr", "le vingt-neuf février deux mille vingt-trois", "le 29 février 2023"),
    ],
)
def test_impossible_day_has_no_iso_date(lang, text, expected):
    assert words2num_sentence(text, lang=lang, date=True, date_format="iso") == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # February 29 with no year, or in a leap year, is a date.
        ("en", "february twenty ninth", "February 29"),
        ("en", "february twenty ninth twenty twenty four", "February 29, 2024"),
        ("fr", "le vingt-neuf février deux mille vingt-quatre", "le 29 février 2024"),
        # The last day of a 30-day month and of February.
        ("en", "april thirtieth", "April 30"),
        ("fr", "le trente avril", "le 30 avril"),
        ("de", "am dreißigsten april", "am 30. April"),
        ("es", "el veintiocho de febrero", "el 28 de febrero"),
        ("en_GB", "the thirtieth of june", "30 June"),
        # The all-numbers path already refused an impossible day.
        ("en", "on two thirty twenty twenty six", "on 2 30 2026"),
    ],
)
def test_real_day_still_folds(lang, text, expected):
    assert words2num_sentence(text, lang=lang, date=True) == expected


def test_real_leap_day_iso():
    text = "february twenty ninth twenty twenty four"
    assert words2num_sentence(text, lang="en", date=True, date_format="iso") == "2024-02-29"


@pytest.mark.parametrize(
    "text,expected",
    [
        # A range keeps its real end and leaves the impossible one as said.
        ("from june first to june thirty first", "from June 1 to june 31st"),
        ("from june thirty first to july fourth", "from june 31st to July 4"),
        (
            "from march third to february thirtieth twenty twenty six",
            "from March 3 to february 30th 2026",
        ),
        ("from the first of june to the thirty first of june", "from June 1 to the 31st of june"),
        # An opener glued to an impossible day is kept, nothing folds.
        ("(february thirtieth", "(february 30th"),
        # A real day after an impossible one still folds.
        ("february thirtieth then march fourth", "february 30th then March 4"),
    ],
)
def test_ranges_openers_and_the_next_date(text, expected):
    assert words2num_sentence(text, date=True) == expected
