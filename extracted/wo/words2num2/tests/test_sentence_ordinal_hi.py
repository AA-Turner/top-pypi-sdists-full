# -*- coding: utf-8 -*-
"""Hindi ordinals in sentence mode (#5709).

An ordinal is written with the Latin figures the cardinals write ("पच्चीस" ->
"25"), followed by its spoken ending, gender and number kept: "बीसवीं" ->
"20वीं", "पाँचवें" -> "5वें", "पहली" -> "1ली".
"""

import pytest

from words2num2 import words2num_sentence

DEVANAGARI_DIGITS = {chr(c) for c in range(0x0966, 0x0970)}


@pytest.mark.parametrize(
    "text,expected",
    [
        ("बीसवीं", "20वीं"),
        ("पाँचवाँ", "5वाँ"),
        ("पांचवां", "5वां"),
        ("पाँचवें दिन", "5वें दिन"),
        ("पच्चीसवाँ साल", "25वाँ साल"),
        ("पहली बार", "1ली बार"),
        ("पहला दिन", "1ला दिन"),
        ("दूसरी बार", "2री बार"),
        ("चौथे दिन", "4थे दिन"),
        ("छठा", "6ठा"),
    ],
)
def test_hi_ordinal_latin_figures_and_ending(text, expected):
    out = words2num_sentence(text, lang="hi")
    assert out == expected
    assert not DEVANAGARI_DIGITS & set(out)


def test_hi_cardinal_unchanged():
    assert words2num_sentence("पच्चीस", lang="hi") == "25"
