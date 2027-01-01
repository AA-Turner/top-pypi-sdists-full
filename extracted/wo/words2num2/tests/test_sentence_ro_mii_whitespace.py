# -*- coding: utf-8 -*-
"""ro "N mii" keeps its count across any whitespace and in NFD text (#12605).

"mii" with no count before it is the idiom "thousands" ("mii de oameni") and
stays a word; with a count before it, it is the scale word. The count is
found across a tab, a line break or a no-break space as across a space, and
a count written with a decomposed breve ("două" in NFD) is still a count.
"""

import unicodedata

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("x\ttrei mii", "x\t3000"),
        ("x\ntrei mii de lei", "x\n3000 de lei"),
        ("unu trei mii", "1 3000"),
        ("x\ttrei\tmii", "x\t3000"),
        ("x\u00a0trei mii", "x\u00a03000"),
        ("x trei\u00a0mii", "x 3000"),
        # Controls: the space, and the idiom with no count before it.
        ("x trei mii", "x 3000"),
        ("Au venit\tmii de oameni.", "Au venit\tmii de oameni."),
        ("x\nmii de oameni", "x\nmii de oameni"),
    ],
)
def test_count_across_whitespace(text, expected):
    assert words2num_sentence(text, lang="ro") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("două mii patru sute douăzeci", "2420"),
        ("două mii de lei", "2000 de lei"),
        ("douăzeci de mii de lei", "20000 de lei"),
    ],
)
def test_count_in_nfd_text(text, expected):
    nfd = unicodedata.normalize("NFD", text)
    assert unicodedata.normalize("NFC", words2num_sentence(nfd, lang="ro")) == expected
    assert words2num_sentence(text, lang="ro") == expected


def test_count_in_nfd_text_after_a_tab():
    nfd = unicodedata.normalize("NFD", "x\tdouă mii de lei")
    assert words2num_sentence(nfd, lang="ro") == "x\t2000 de lei"


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The other idioms of the same pass, across a tab.
        ("es", "pagué cien\tuna vez", "pagué 100\tuna vez"),
        ("ar", "جاء\tواحد من الطلاب", "جاء\tواحد من الطلاب"),
        ("vi", "Tôi đi\tViệt Nam", "Tôi đi\tViệt Nam"),
    ],
)
def test_other_idioms_across_whitespace(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
