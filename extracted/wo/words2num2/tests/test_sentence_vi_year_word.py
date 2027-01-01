# -*- coding: utf-8 -*-
"""vi "năm" is "year" before a year and in "năm nay" / "năm ngoái" / "năm mới" (#12593).

num2words2 renders a year "năm hai nghìn lẻ hai mươi bốn": the reading wrote
"5 2024". "năm" is five only as a count ("năm người", "năm nghìn").
"""

import pytest

from num2words2 import num2words
from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("trong năm hai nghìn hai mươi bốn", "trong năm 2024"),
        ("năm một nghìn chín trăm chín mươi chín", "năm 1999"),
        ("năm 2024", "năm 2024"),
        ("năm nay tôi đi học", "năm nay tôi đi học"),
        ("năm ngoái", "năm ngoái"),
        ("chúc mừng năm mới", "chúc mừng năm mới"),
        ("Năm nay tôi đi học", "Năm nay tôi đi học"),
    ],
)
def test_year_word_stays(text, expected):
    assert words2num_sentence(text, lang="vi") == expected


@pytest.mark.parametrize("year", [1905, 1999, 2000, 2024])
def test_num2words2_year_round_trips(year):
    assert words2num_sentence(num2words(year, lang="vi", to="year"), lang="vi") == f"năm {year}"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("năm người", "5 người"),
        ("năm nghìn người", "5000 người"),
        ("năm trăm", "500"),
        ("năm mươi", "50"),
        ("năm mười lăm", "55"),
        ("một hai ba bốn năm hai", "123452"),
        # Inside a digit string "năm" stays five, even before a count and
        # "nghìn" (main's reading, unchanged).
        ("một hai ba bốn năm hai nghìn", "123452 1000"),
        ("Tôi đi Việt Nam", "Tôi đi Việt Nam"),
        # A count of hundreds or tens before "nghìn" is an amount, not a year.
        ("anh ấy trả năm trăm nghìn đồng", "anh ấy trả 500000 đồng"),
        ("năm mươi nghìn người", "50000 người"),
        ("năm mười nghìn", "50000"),
        # Only four figures are a year.
        ("năm 20245 người", "5 20245 người"),
        ("năm 123", "5 123"),
    ],
)
def test_five_read_as_before(text, expected):
    assert words2num_sentence(text, lang="vi") == expected
