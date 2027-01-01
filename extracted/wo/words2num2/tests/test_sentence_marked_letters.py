# -*- coding: utf-8 -*-
"""A mark that makes another letter is never folded onto a number word (#12761).

hu "őt" (him, her) is no "öt" (5), "hát" (well) no "hat" (6); vi "sau"
(after) no "sáu" (6); tr "uç" (tip) no "üç" (3); pl "piec" (oven) no "pięć"
(5); cs "sest" no "šest" (6); sk "pat" no "päť" (5); ca "Déu" (God) no "deu"
(10). The numbers written with their marks still read, Turkish typed with no
mark at all still reads, and elsewhere a mark stays optional.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,lang,expected",
    [
        # The call of #12761, replayed on Next: "őt" three times.
        (
            "hogy hiszel Istenben, és őt mindenek fölé helyezted",
            "hu",
            "hogy hiszel Istenben, és őt mindenek fölé helyezted",
        ),
        ("akik őt tisztelik", "hu", "akik őt tisztelik"),
        ("nem szégyelled őt, kérlek", "hu", "nem szégyelled őt, kérlek"),
        ("Hát, nem tudom", "hu", "Hát, nem tudom"),
        ("minden hét", "hu", "minden hét"),
        ("egy hét múlva", "hu", "egy hét múlva"),
        ("sau đó tôi đi", "vi", "sau đó tôi đi"),
        ("bà ấy đến", "vi", "bà ấy đến"),
        ("chim bay cao", "vi", "chim bay cao"),
        ("bồn tắm", "vi", "bồn tắm"),
        ("hai ba sau đó", "vi", "2 3 sau đó"),
        # A number typed without its marks is another word there (but in tr).
        ("ot alma", "hu", "ot alma"),
        ("sau nguoi", "vi", "sau nguoi"),
        ("kanadı uç noktada", "tr", "kanadı uç noktada"),
        ("piec jest gorący", "pl", "piec jest gorący"),
        ("sest si", "cs", "sest si"),
        ("pat v šachu", "sk", "pat v šachu"),
        ("gràcies a Déu", "ca", "gràcies a Déu"),
    ],
)
def test_folded_word_stays(text, lang, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "text,lang,expected",
    [
        ("öt alma", "hu", "5 alma"),
        ("Öt alma", "hu", "5 alma"),
        ("hat ember", "hu", "6 ember"),
        ("huszonöt ember", "hu", "25 ember"),
        ("ezt meg kettő", "hu", "ezt meg 2"),
        ("hét ezer", "hu", "7000"),
        ("három hét", "hu", "3 hét"),
        ("hat, hét ember", "hu", "6, 7 ember"),
        ("sáu người", "vi", "6 người"),
        ("hai mươi mốt người", "vi", "21 người"),
        ("üç elma", "tr", "3 elma"),
        ("KIRK elma", "tr", "40 elma"),
        ("pięć osób", "pl", "5 osób"),
        ("pět lidí", "cs", "5 lidí"),
        ("päť ľudí", "sk", "5 ľudí"),
        ("uc elma", "tr", "3 elma"),
        ("deu persones", "ca", "10 persones"),
        # A mark stays optional where it makes no other letter.
        ("veintidos", "es", "22"),
        ("funf", "de", "5"),
    ],
)
def test_marked_number_reads(text, lang, expected):
    assert words2num_sentence(text, lang=lang) == expected
