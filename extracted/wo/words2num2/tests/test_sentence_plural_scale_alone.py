# -*- coding: utf-8 -*-
"""A plural scale word alone is no number; a native-script figure joins its scale (#12596).

"тысячи людей" is "thousands of people": the renderer writes "тысячи" only
after a multiplier ("две тысячи"), so alone it says no count and stays a
word. A figure in any script before a scale word joins it, as an ASCII one
does: "٣ آلاف" is 3000.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text",
    [
        ("ru", "тысячи людей"),
        ("ru", "несколько тысяч человек"),
        ("ru", "десятки тысяч"),
        ("uk", "тисячі людей"),
        ("bg", "хиляди хора"),
        ("el", "χιλιάδες κόσμου"),
        ("ar", "آلاف الناس"),
        ("pl", "tysiące ludzi"),
        ("cs", "tisíce lidí"),
    ],
)
def test_plural_scale_alone_stays_a_word(lang, text):
    assert words2num_sentence(text, lang=lang) == text


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("ar", "٣ آلاف", "3000"),
        ("hi", "३ हज़ार", "3000"),
        ("fa", "۳ هزار", "3000"),
        ("bn", "৩ হাজার", "3000"),
        ("ar", "3 آلاف", "3000"),
        # A leading zero is a code, in any script.
        ("ar", "٠٣ آلاف", "٠٣ آلاف"),
    ],
)
def test_native_figure_joins_its_scale(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("ru", "тысяча человек", "1000 человек"),
        ("ru", "тысячу рублей", "1000 рублей"),
        ("ru", "две тысячи", "2000"),
        ("ru", "пять тысяч человек", "5000 человек"),
        ("bg", "хиляда души", "1000 души"),
        ("el", "χίλια ευρώ", "1000 ευρώ"),
        ("el", "τρεις χιλιάδες", "3000"),
        ("ar", "ثلاثة آلاف", "3000"),
        ("ar", "ألف كتاب", "1000 كتاب"),
        ("pl", "dwa tysiące", "2000"),
        ("fr", "mille personnes", "1000 personnes"),
        ("de", "tausend Leute", "1000 Leute"),
        ("es", "mil personas", "1000 personas"),
        ("en", "thousands of people", "thousands of people"),
        ("en", "5 thousand", "5000"),
    ],
)
def test_neighbours_read_as_before(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
