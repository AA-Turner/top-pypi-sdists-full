# -*- coding: utf-8 -*-
"""Norwegian and Finnish clock times in sentence mode (#5709).

no / nb "halv tre" is half before three (2:30, as de "halb drei"), "kvart på
tre" 2:45; fi "puoli kolme" is 2:30, "varttia vaille kolme" 2:45. These words
are everyday words too: the hour after them is 1..12 and no counted noun
follows. The negatives keep what 0.5.1 wrote.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("no", "halv tre", "2:30"),
        ("nb", "halv tre", "2:30"),
        ("nb", "kvart på tre", "2:45"),
        ("nb", "kvart over tre", "3:15"),
        ("nb", "ti over tre", "3:10"),
        ("nb", "fem på halv tre", "2:25"),
        ("nb", "fem over halv tre", "2:35"),
        ("nb", "klokka fjorten tretti", "klokka 14:30"),
        ("nb", "kl. fjorten tretti", "kl. 14:30"),
        ("nb", "klokka halv tre", "klokka 2:30"),
        # Before one o'clock the hour wraps to 12, never 0.
        ("nb", "halv ett", "12:30"),
        ("nb", "kvart på ett", "12:45"),
        ("fi", "puoli kolme", "2:30"),
        ("fi", "varttia vaille kolme", "2:45"),
        ("fi", "varttia yli kolme", "3:15"),
        ("fi", "viittä yli kolme", "3:05"),
        ("fi", "kymmentä vaille kolme", "2:50"),
        ("fi", "kello viisi kolmekymmentä", "kello 5:30"),
        ("fi", "kello puoli kolme", "kello 2:30"),
        ("fi", "puoli yksi", "12:30"),
        ("fi", "varttia vaille yksi", "12:45"),
    ],
)
def test_nb_fi_clock_time(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("nb", "halv pris", "halv pris"),
        ("nb", "en halv time", "en halv time"),
        ("nb", "fem over tre meter", "5 over 3 meter"),
        ("nb", "tre over to", "3 over 2"),
        ("nb", "klokka tre", "klokka 3"),
        ("fi", "puoli kiloa", "puoli kiloa"),
        ("fi", "puoli tuntia", "puoli tuntia"),
        ("fi", "puoli kolme kiloa", "puoli 3 kiloa"),
        ("fi", "kello viisi", "kello 5"),
    ],
)
def test_nb_fi_not_a_clock_time(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
