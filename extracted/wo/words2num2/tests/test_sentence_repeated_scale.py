# -*- coding: utf-8 -*-
"""A bare scale word said over and over stays separate numbers (#12603).

bg, eu and ta read a scale word stacked on another past what num2words2
writes today (its older spellings, eu "mila mila milioi"). One bare scale word
repeated is no such stack: "хиляда хиляда хиляда хиляда" is four thousands,
never 10^12, as two or three of them already are.
"""

import pytest

from words2num2 import Words2NumError, words2num, words2num_sentence

CASES = [
    ("bg", "хиляда", 4),
    ("bg", "хиляда", 5),
    ("bg", "хиляда", 6),
    ("eu", "mila", 4),
    ("eu", "mila", 5),
    ("ta", "ஆயிரம்", 5),
    ("ta", "ஆயிரம்", 6),
    ("as", "হাজাৰ", 4),
    ("as", "হাজাৰ", 5),
    ("ba", "мең", 4),
    ("ba", "мең", 5),
    # Just below the stacked range.
    ("ta", "ஆயிரம்", 4),
    ("eu", "mila", 3),
    # Controls: two and three, and a language that never stacks.
    ("bg", "хиляда", 2),
    ("bg", "хиляда", 3),
    ("ru", "тысяча", 4),
]


@pytest.mark.parametrize("lang,word,times", CASES)
def test_repeated_scale_stays_apart(lang, word, times):
    text = " ".join([word] * times)
    assert words2num_sentence(text, lang=lang) == " ".join(["1000"] * times)


@pytest.mark.parametrize("lang,word,times", CASES)
def test_word_api_refuses(lang, word, times):
    with pytest.raises(Words2NumError):
        words2num(" ".join([word] * times), lang=lang)


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # A real stack, two different words, still reads.
        ("bg", "две хиляди", 2000),
        ("eu", "bi mila", 2000),
        # The older renderer's stacks of different or paired words.
        ("eu", "mila mila milioi", 10**12),
        ("hy", "միլիոն միլիոն", 10**12),
        ("bg", "хиляда милиарда", 10**12),
    ],
)
def test_real_numbers_still_read(lang, text, expected):
    assert words2num(text, lang=lang) == expected


@pytest.mark.parametrize("times", [2, 3, 4])
def test_repeated_million_is_no_number(times):
    # A lone scale word from a million up stays a word; repeated, it is still
    # no stack (bg "милион милион" read 10^12).
    text = " ".join(["милион"] * times)
    assert words2num_sentence(text, lang="bg") == text
    with pytest.raises(Words2NumError):
        words2num(text, lang="bg")
