# -*- coding: utf-8 -*-
"""ar: "عشر" after the glued "و" and a teen head is the ten of the teen (#12595).

"مائة واثنا عشر" is 112, as words2num reads it and as 0.7.0 wrote it; the
pass that reads a short "عشر" as "a tenth" took the head with its "و" for no
number and respelled the ten, so the walk wrote "100 واثنا 10".
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("مائة واثنا عشر", "112"),
        ("ألف واثنا عشر", "1012"),
        ("عندي مائة واثنا عشر كتابا", "عندي 112 كتابا"),
        ("تسعمائة واثنا عشر", "912"),
        ("ثلاثمائة واثنا عشر", "312"),
        ("ألفان واثنا عشر", "2012"),
        # Without the glued conjunction.
        ("ألف اثنا عشر", "1012"),
        ("مائة اثنا عشر", "112"),
    ],
)
def test_teen_after_and_is_one_number(text, expected):
    assert words2num_sentence(text, lang="ar") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("مائة وأحد عشر", "111"),
        ("مائة وثلاثة عشر", "113"),
        ("اثنا عشر", "12"),
        ("مائة واثنان", "102"),
        ("مئة وخمسة وعشرون", "125"),
        ("ثلاثة وخمسة", "3 و5"),
        # The short ten that is "a tenth" stays a word.
        ("خمس السكان وعشر الدخل", "خمس السكان وعشر الدخل"),
        # The oblique head no table reads yet keeps its ten, never "10".
        ("مائة واثني عشر", "100 واثني عشر"),
    ],
)
def test_neighbours_read_as_before(text, expected):
    assert words2num_sentence(text, lang="ar") == expected
