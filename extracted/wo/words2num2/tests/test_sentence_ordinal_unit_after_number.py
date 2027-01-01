# -*- coding: utf-8 -*-
"""A fraction word or a time unit after a number is no rank (#12584).

it "dieci secondi" is ten seconds, "due terzi" two thirds, nl "twee derde"
two thirds, es "tres y cuarto" three and a quarter: the word that is also an
ordinal stays a word, never "10 2º" or "due 3º".
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "un kilo y cuarto", "un kilo y cuarto"),
        ("es", "tres y cuarto", "3 y cuarto"),
        ("es", "a las nueve y media y cuarto", "a las 9:30 y cuarto"),
        ("it", "dieci secondi", "10 secondi"),
        ("it", "cinque minuti e dieci secondi", "5 minuti e 10 secondi"),
        ("it", "due primi", "2 primi"),
        ("it", "due terzi", "due terzi"),
        ("it", "tre quarti", "tre quarti"),
        ("nl", "twee derde", "twee derde"),
        ("it", "10 secondi", "10 secondi"),
        ("gl", "tres e cuarto", "3 e cuarto"),
        ("gl", "un quilo e cuarto", "un quilo e cuarto"),
    ],
)
def test_unit_or_fraction_after_a_number_is_no_rank(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("es", "dos segundos", "2 segundos"),
        ("fr", "dix secondes", "10 secondes"),
        ("es", "tres cuartos", "tres cuartos"),
        ("es", "el cuarto piso", "el 4º piso"),
        ("es", "la cuarta vez", "la 4ª vez"),
        ("es", "el tercero y cuarto puesto", "el 3º y 4º puesto"),
        ("es", "la tercera y cuarta temporada", "la 3ª y 4ª temporada"),
        ("it", "il terzo posto", "il 3º posto"),
        ("nl", "de derde keer", "de 3e keer"),
        ("en", "two thirds", "two thirds"),
        ("gl", "o cuarto piso", "o 4º piso"),
        # A figure before a rank is a year or a count, not a fraction.
        ("nl", "Ze eindigde in 2023 derde", "Ze eindigde in 2023 3e"),
        ("it", "nel 2022 terzo", "nel 2022 3º"),
        # A mark ends the number before the rank.
        ("pt", 'x vinte" quarto y', 'x 20" 4º y'),
    ],
)
def test_ranks_read_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
