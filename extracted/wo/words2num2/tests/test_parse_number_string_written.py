# -*- coding: utf-8 -*-
"""``parse_number_string`` returns the number as written (#12590).

A zero keeps the scale it is written with, as any other decimal does
("12.50" is ``Decimal('12.50')``), and explicit separators are checked like
the locale ones: a grouping mark after the decimal separator is refused, and
the thousands separator is never taken out of the decimal one.
"""

from decimal import Decimal

import pytest

from words2num2 import Words2NumError, parse_number_string, words2num


@pytest.mark.parametrize(
    "text,expected",
    [
        ("0.00", "0.00"),
        ("0.0", "0.0"),
        ("0,000", "0.000"),
        ("-0.00", "0.00"),
        # Neighbours: a decimal that is not zero already kept its scale.
        ("0.10", "0.10"),
        ("1.00", "1.00"),
        ("0.000001", "0.000001"),
    ],
)
def test_zero_keeps_its_written_scale(text, expected):
    value = parse_number_string(text)
    assert isinstance(value, Decimal)
    assert str(value) == expected


def test_zero_scale_matches_words2num():
    assert str(parse_number_string("0.00")) == str(words2num("0.00"))


@pytest.mark.parametrize(
    "text,thousands_sep,decimal_sep",
    [
        # The thousands separator after the decimal one.
        ("1.234,5", ",", "."),
        ("1,234.5", ".", ","),
        ("1.5,234", ",", None),
        # A dot left with a non-dot decimal separator groups: not in the decimals.
        ("1,5.3", None, ","),
    ],
)
def test_grouping_mark_in_the_decimals_is_refused(text, thousands_sep, decimal_sep):
    with pytest.raises(Words2NumError):
        parse_number_string(text, thousands_sep=thousands_sep, decimal_sep=decimal_sep)


@pytest.mark.parametrize(
    "text,thousands_sep,decimal_sep,expected",
    [
        # The thousands separator inside the decimal one is not taken out of it.
        ("1.234..5", ".", "..", Decimal("1234.5")),
        # Neighbours that read as before.
        ("1,234.5", ",", ".", Decimal("1234.5")),
        ("1.234,5", ".", ",", Decimal("1234.5")),
        ("1.234,5", None, ",", Decimal("1234.5")),
        ("1.234.567", ".", None, 1234567),
        ("1_234.56", "_", None, Decimal("1234.56")),
        ("12,5", None, ",", Decimal("12.5")),
        ("12,34,567.5", ",", ".", Decimal("1234567.5")),
        ("1x234y5", "x", "y", Decimal("1234.5")),
        ("1 234,5", " ", ",", Decimal("1234.5")),
        ("1\u00a0234,5", " ", ",", Decimal("1234.5")),
        # A space-like thousands separator strips every space, decimals included.
        ("1 234,5 6", " ", ",", Decimal("1234.56")),
        # A thousands separator that contains the decimal one is no split.
        ("1..234.5", "..", None, Decimal("1234.5")),
    ],
)
def test_explicit_separators_read_as_written(text, thousands_sep, decimal_sep, expected):
    value = parse_number_string(text, thousands_sep=thousands_sep, decimal_sep=decimal_sep)
    assert value == expected
    assert type(value) is type(expected)
