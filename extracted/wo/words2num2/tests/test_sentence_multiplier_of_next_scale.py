# -*- coding: utf-8 -*-
"""The unit before a scale word opens the next number when the run cannot take it (#12578).

"two thousand three thousand" read the longest prefix, "two thousand three"
(2003), and left "thousand" alone: "2003 thousand". The "three" is the
multiplier of that "thousand": 2000 and 3000.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "two thousand three thousand", "2000 3000"),
        (
            "en",
            "we sold one hundred two hundred or three hundred units",
            "we sold 100 200 or 300 units",
        ),
        ("en", "one hundred two hundred three hundred four", "100 200 304"),
        ("ru", "две тысячи три тысячи", "2000 3000"),
        ("ru", "одна тысяча девятьсот девяносто две тысячи десять", "1990 2010"),
        (
            "el",
            "χίλια εννιακόσια ογδόντα πέντε χίλια εννιακόσια ενενήντα δύο χιλιάδες δέκα",
            "1985 1990 2010",
        ),
        ("fr", "trois mille trois mille", "3000 3000"),
        ("ro", "două mii și nouă mii opt sute șaptesprezece", "2000 și 9817"),
    ],
)
def test_unit_opens_the_next_number(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("en", "twenty two thousand", "22000"),
        ("en", "one hundred twenty three thousand", "123000"),
        ("en", "two thousand three hundred", "2300"),
        ("en", "five hundred thousand", "500000"),
        ("en", "one hundred and two hundred", "100 and 200"),
        ("ru", "двадцать две тысячи", "22000"),
        ("fr", "vingt-deux mille", "22000"),
        ("es", "tres mil cuatro mil personas", "3000 4000 personas"),
    ],
)
def test_one_number_reads_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
