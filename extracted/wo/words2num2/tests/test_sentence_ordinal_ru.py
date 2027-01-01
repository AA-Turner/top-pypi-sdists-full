# -*- coding: utf-8 -*-
"""Russian ordinals in sentence mode (#5709).

A rank is written as the figure, a hyphen and the last letters of its case
ending, as written Russian abbreviates it ("20-м веке", "25-го числа", "5-й
этаж"). The day before its month is written bare ("25 мая"). The 1st and 2nd
stay in words away from a month ("в первый раз"), and so does a fraction's
denominator ("две пятых").
"""

import pytest

from words2num2 import words2num_sentence


def s(text):
    return words2num_sentence(text, lang="ru")


@pytest.mark.parametrize(
    "text,expected",
    [
        # The issue's row.
        ("двадцатом веке", "20-м веке"),
        # Every case of the masculine singular.
        ("пятый этаж", "5-й этаж"),  # nominative
        ("пятого этажа", "5-го этажа"),  # genitive
        ("пятому этажу", "5-му этажу"),  # dative
        ("на пятый этаж", "на 5-й этаж"),  # accusative
        ("пятым этажом", "5-м этажом"),  # instrumental
        ("на пятом этаже", "на 5-м этаже"),  # prepositional
        # The feminine and the neuter.
        ("пятая глава", "5-я глава"),
        ("пятую главу", "5-ю главу"),
        ("пятой главы", "5-й главы"),
        ("пятое место", "5-е место"),
        # The plural.
        ("пятые места", "5-е места"),
        ("пятых мест", "5-х мест"),
        ("пятыми местами", "5-ми местами"),
        # The soft stem третий.
        ("третьего числа", "3-го числа"),
        ("третья глава", "3-я глава"),
        ("третьи места", "3-и места"),
        # After a cardinal head: one compound rank.
        ("двадцать пятого числа", "25-го числа"),
        ("двадцать пятом", "25-м"),
        ("двадцать первая", "21-я"),
        ("сто третьего", "103-го"),
    ],
)
def test_ru_ordinal_in_figures(text, expected):
    assert s(text) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("двадцать пятого мая", "25 мая"),
        ("первого мая", "1 мая"),
        ("до пятого декабря", "до 5 декабря"),
    ],
)
def test_ru_month_day_has_no_suffix(text, expected):
    assert s(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "первый",
        "в первый раз",
        "второй вариант",
        "первого раза",
        "во-первых",
        "в-третьих",
        "две пятых",
        "одна пятая",
    ],
)
def test_ru_ordinal_negatives(text):
    assert s(text) == text
