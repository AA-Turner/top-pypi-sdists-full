# -*- coding: utf-8 -*-
"""Finnish compound cardinals inflected in every part (#5709).

"kahdessakymmenessä" (20, inessive) -> "20:ssä": the figures, a colon and the
case ending, as Finnish writes an inflected number. A one-word form was read
already ("kolmessa" -> "3:ssa"), and an ordinal keeps its figure + period.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("kahdessakymmenessä", "20:ssä"),  # inessive
        ("kahdenkymmenen", "20:n"),  # genitive
        ("kahtakymmentä", "20:tä"),  # partitive
        ("kahdestakymmenestä", "20:stä"),  # elative
        ("kahdellakymmenellä", "20:llä"),  # adessive
        ("kahteenkymmeneen", "20:een"),  # illative
        ("viidessätoista", "15:ssä"),  # a teen
        ("kahdessakymmenessäviidessä talossa.", "25:ssä talossa."),
        ("kahdessatuhannessa", "2000:ssa"),
    ],
)
def test_fi_compound_in_every_part(text, expected):
    assert words2num_sentence(text, lang="fi") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("kolmessa", "3:ssa"),
        ("viidennessä kerroksessa", "5. kerroksessa"),
        # Nominative teens whose unit's genitive is spelled as its nominative.
        ("kahdeksantoista vuotta", "18 vuotta"),
        ("seitsemäntoista", "17"),
        ("yhdeksäntoista", "19"),
        # kuusi is also the spruce: its forms are not the number's.
        ("kuusessa", "kuusessa"),
    ],
)
def test_fi_one_word_forms_unchanged(text, expected):
    assert words2num_sentence(text, lang="fi") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        # A compound spoken in several words is one number, with its last part's
        # ending, never one figure per word (#5836 review).
        ("kahdenkymmenen viiden euron", "25:n euron"),
        ("kahdessakymmenessä kolmessa maassa", "23:ssa maassa"),
        ("kahtakymmentä kolmea", "23:a"),
        ("sadassa kahdessakymmenessä", "120:ssä"),
        ("tuhannessa kolmessasadassa kahdessakymmenessä viidessä", "1325:ssä"),
        ("kahdessatuhannessa viidessäsadassa", "2500:ssa"),
    ],
)
def test_fi_compound_spoken_in_several_words(text, expected):
    assert words2num_sentence(text, lang="fi") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        # A mark ends the compound: two numbers.
        ("kahdessakymmenessä, kolmessa maassa", "20:ssä, 3:ssa maassa"),
        # A unit is no place for another unit: two numbers, as on 0.5.1.
        ("kolmessa viidessä", "3:ssa 5:ssä"),
        # Two tens side by side (a range): two numbers, each in figures.
        ("kahdenkymmenen kolmenkymmenen euron", "20:n 30:n euron"),
        ("kahdessakymmenessä kahdessakymmenessä", "20:ssä 20:ssä"),
        ("sadassa kahdessakymmenessä kahdessakymmenessä", "120:ssä 20:ssä"),
        # Nominative parts are the walk's (genitive spelled as the nominative).
        ("kymmenen kahdeksan", "10 8"),
        # "sataa" alone is the verb "it rains": it never opens a compound.
        ("sataa viittä päivää", "sataa viittä päivää"),
    ],
)
def test_fi_words_that_are_not_one_compound(text, expected):
    assert words2num_sentence(text, lang="fi") == expected


def test_fi_rain_verb_never_opens_a_compound():
    # "sataa yhtä paljon" (it rains as much) is no 101; the walk reads the rest as
    # on 0.5.1.
    out = words2num_sentence("Huomenna sataa yhtä paljon kuin tänään", lang="fi")
    assert "sataa" in out
    assert "101" not in out
