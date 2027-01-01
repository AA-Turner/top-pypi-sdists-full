# -*- coding: utf-8 -*-
"""Arabic tatweel (kashida, U+0640) inside a number word (#12599).

The tatweel only stretches a letter: "خمـــسة" is "خمسة". It is dropped like
the other invisible format marks, so the number reads whole, and a word that
is not a number keeps it as written.
"""

import pytest

from words2num2 import words2num, words2num_sentence

TATWEEL = "ـ"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("خمـــسة وعشرون", "25"),
        ("ثلاثـة وعشـرون كتابا", "23 كتابا"),
        ("عشـرون", "20"),
        # Controls: the same numbers without the tatweel.
        ("خمسة وعشرون", "25"),
        ("ثلاثة وعشرون كتابا", "23 كتابا"),
    ],
)
def test_tatweel_number_reads_whole(text, expected):
    assert words2num_sentence(text, lang="ar") == expected


@pytest.mark.parametrize(
    "text,expected",
    [("خمـــسة وعشرون", 25), ("عشـرون", 20)],
)
def test_tatweel_word_api(text, expected):
    assert words2num(text, lang="ar") == expected


def test_tatweel_kept_on_a_word_that_is_not_a_number():
    text = "كتـــاب خمسة"
    out = words2num_sentence(text, lang="ar")
    assert out == "كتـــاب 5"
    assert TATWEEL in out


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Neighbours that share the normalisation: Persian and Urdu.
        ("fa", "پنج", "5"),
        ("ur", "پانچ", "5"),
    ],
)
def test_neighbour_scripts_unchanged(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
