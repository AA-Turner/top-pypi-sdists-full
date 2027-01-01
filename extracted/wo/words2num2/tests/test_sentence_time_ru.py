# -*- coding: utf-8 -*-
"""Russian clock times in sentence mode (#5709).

A time is read only with its marker (a preposition and the hour word, the
minute word or a part of the day; "в половине"; "без"), never from two bare
numbers. The negatives keep what 0.5.1 wrote.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("в пять тридцать утра", "в 5:30 утра"),
        ("в пять часов тридцать минут", "в 5:30"),
        ("Встретимся в семь сорок пять вечера.", "Встретимся в 7:45 вечера."),
        ("в половине шестого", "в 5:30"),
        ("без пятнадцати шесть", "5:45"),
        ("без четверти шесть", "5:45"),
        ("в два часа тридцать дня", "в 2:30 дня"),
        # Minutes marked by the hour word alone end the clause.
        ("в два часа тридцать", "в 2:30"),
        ("приходи в два часа тридцать.", "приходи в 2:30."),
        # Before one o'clock the hour wraps to 12, never 0.
        ("в половине первого", "в 12:30"),
        ("без пятнадцати один", "12:45"),
        ("без четверти час", "12:45"),
        ("без пятнадцати час", "12:45"),
    ],
)
def test_ru_clock_time(text, expected):
    assert words2num_sentence(text, lang="ru") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("в половине случаев", "в половине случаев"),
        ("пять часов работы", "5 часов работы"),
        ("в пять тридцать рублей", "в 5 30 рублей"),
        ("в пять тридцать", "в 5 30"),
        ("без пяти минут", "без 5 минут"),
        ("в пять утра", "в 5 утра"),
        # A number before a counted noun is a quantity, not the minutes.
        ("в два часа двадцать человек пришли", "в 2 часа 20 человек пришли"),
        # Russian counts any noun: a word after the minutes is the count's noun.
        ("в два часа пять детей ушли домой", "в 2 часа 5 детей ушли домой"),
        ("в три часа двадцать машин стояли", "в 3 часа 20 машин стояли"),
        ("в пять часов десять студентов пришли", "в 5 часов 10 студентов пришли"),
        # A count of 24-29 is not an hour and its unit (not 20:05).
        ("уложились в двадцать пять минут", "уложились в 25 минут"),
        ("около двадцати пяти минут", "около 25 минут"),
        # The tens of a date are not the minutes.
        ("встреча в три часа двадцать пятого мая", "встреча в 3 часа 25 мая"),
    ],
)
def test_ru_not_a_clock_time(text, expected):
    assert words2num_sentence(text, lang="ru") == expected
