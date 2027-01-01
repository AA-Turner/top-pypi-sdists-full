# -*- coding: utf-8 -*-
"""A number before a currency word is the next amount, not the cents (#12581).

"five dollars ten dollars" is two amounts; the bare subunit ("two euros
fifty") is read only when no currency word follows. "fifty euro cents" is
the euro's subunit.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "five dollars ten dollars", "$5 $10"),
        ("en", "five dollars ten euros", "$5 €10"),
        ("fr", "cinq euros dix euros", "5 € 10 €"),
        ("de", "fünf euro zehn euro", "5 € 10 €"),
        ("es", "cinco euros diez euros", "5 € 10 €"),
        ("en", "fifty euro cents", "€0.50"),
        ("en", "one euro cent", "€0.01"),
    ],
)
def test_currency_word_after_the_number_opens_an_amount(lang, text, expected):
    assert words2num_sentence(text, lang=lang, currency=True) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "two euros fifty", "€2.50"),
        ("en", "two euros fifty cents", "€2.50"),
        ("en", "five dollars fifty", "$5.50"),
        ("en", "five dollars and ten dollars", "$5 and $10"),
        ("en", "fifty cents", "$0.50"),
        ("en", "fifty pence", "£0.50"),
        ("en", "twenty euros", "€20"),
        ("fr", "vingt euros cinquante", "20,50 €"),
        ("fr", "cinquante centimes", "0,50 €"),
    ],
)
def test_neighbours_read_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang, currency=True) == expected
