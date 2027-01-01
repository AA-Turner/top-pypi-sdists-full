# -*- coding: utf-8 -*-
"""ru "без двадцати девять" is twenty to nine, 8:40, not 29 (#12582).

The minutes before the hour are read longest first; when the longest reading
leaves no hour after it, a shorter one is tried.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("без двадцати девять", "8:40"),
        ("без двадцати пять", "4:40"),
        ("без двадцати один", "12:40"),
        ("встретимся без двадцати девять", "встретимся 8:40"),
    ],
)
def test_twenty_to_a_unit_hour(text, expected):
    assert words2num_sentence(text, lang="ru") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("без десяти девять", "8:50"),
        ("без двадцати двенадцать", "11:40"),
        ("без двадцати пяти девять", "8:35"),
        ("без четверти шесть", "5:45"),
        ("без пятнадцати шесть", "5:45"),
        ("без четверти час", "12:45"),
        # A genitive number after "без" is an amount, not minutes and an hour.
        ("он остался без двадцати пяти рублей", "он остался без 25 рублей"),
        ("без двадцати пяти процентов", "без 25 процентов"),
        ("без двадцати пяти минут", "без 25 минут"),
        ("без двадцати трёх", "без 23"),
        ("без двадцати девяти", "без 29"),
    ],
)
def test_to_the_hour_reads_as_before(text, expected):
    assert words2num_sentence(text, lang="ru") == expected
