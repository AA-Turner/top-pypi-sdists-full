# -*- coding: utf-8 -*-
"""de: a number followed by "Uhr" is the next hour, not the minutes (#12583).

"um neun Uhr zehn Uhr" is two times, "um 9 Uhr 10 Uhr", as French reads
"neuf heures dix heures"; minutes stay minutes when no "Uhr" follows them.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("um neun Uhr zehn Uhr", "um 9 Uhr 10 Uhr"),
        ("neun Uhr zehn Uhr elf Uhr", "9 Uhr 10 Uhr 11 Uhr"),
        ("um ein Uhr zwei Uhr", "um 1 Uhr 2 Uhr"),
        ("um neun Uhr zehn Uhr dreißig", "um 9 Uhr 10:30 Uhr"),
        # No cue: "eine Uhr" is a time only with minutes after it.
        ("eine Uhr zehn Uhr", "eine Uhr 10 Uhr"),
        ("Treffen eine Uhr fünf Uhr", "Treffen eine Uhr 5 Uhr"),
    ],
)
def test_number_before_uhr_is_the_next_hour(text, expected):
    assert words2num_sentence(text, lang="de") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("um neun Uhr zehn", "um 9:10 Uhr"),
        ("um neun Uhr", "um 9 Uhr"),
        ("um eine Uhr zehn", "um 1:10 Uhr"),
        ("eine Uhr zehn", "1:10 Uhr"),
        ("ab acht Uhr fünfzehn bis neun Uhr", "ab 8:15 Uhr bis 9 Uhr"),
        # Minutes before a counted noun are a quantity (#933).
        ("um neun Uhr zwanzig Leute", "um 9 Uhr 20 Leute"),
    ],
)
def test_minutes_still_read(text, expected):
    assert words2num_sentence(text, lang="de") == expected


def test_fr_reads_the_next_hour_as_before():
    assert words2num_sentence("à neuf heures neuf heures", lang="fr") == "à 9h neuf heures"
