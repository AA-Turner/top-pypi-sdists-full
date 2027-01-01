# -*- coding: utf-8 -*-
"""en keeps every digit said in a decimal, as the table languages do (#12585).

The en reader rounded its decimals to 28 significant digits, Python's default
``Decimal`` context: a 29-digit fraction of nines became 1, and "eighty
octillion point five" lost its ".5".
"""

from decimal import Decimal

import pytest

from words2num2 import words2num, words2num_sentence

PI_DIGITS = (
    "one four one five nine two six five three five "
    "eight nine seven nine three two three eight four six "
    "two six four three three eight three two"
)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("zero point " + " ".join(["nine"] * 29), Decimal("0." + "9" * 29)),
        ("eighty octillion point five", Decimal("80000000000000000000000000000.5")),
        (
            "nine hundred ninety nine centillion point one two three",
            Decimal("999" + "0" * 303 + ".123"),
        ),
        # Short decimals read as before.
        ("two point five", Decimal("2.5")),
        ("one point one", Decimal("1.1")),
    ],
)
def test_words2num_keeps_every_digit(text, expected):
    value = words2num(text)
    assert value == expected
    assert str(value) == str(expected)


def test_minus_zero_keeps_its_sign():
    assert str(words2num("minus zero point zero")) == "-0.0"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("eighty octillion point five", "80000000000000000000000000000.5"),
        ("pi is three point " + PI_DIGITS, "pi is 3.1415926535897932384626433832"),
        ("two point five million", "2.5 million"),
    ],
)
def test_sentence_keeps_every_digit(text, expected):
    assert words2num_sentence(text) == expected
