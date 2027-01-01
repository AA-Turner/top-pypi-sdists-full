# -*- coding: utf-8 -*-
"""The stubs and docstrings say what the API does, and both entry points read
the same French tens (#12614).

- `parse_number_string` returns an `int`, or a `Decimal` for a decimal, as its
  stub and REFERENCE.md say.
- The `phone=True` example of `words2num_sentence`'s docstring is a pinned
  reading.
- `words2num` reads the Belgian and Swiss tens in plain fr as
  `words2num_sentence` does, and fr_BE / fr_CH read the standard French tens
  too.
"""

import inspect
from decimal import Decimal

import pytest

import words2num2
from words2num2 import parse_number_string, words2num, words2num_sentence

STUB = inspect.getfile(words2num2).replace("__init__.py", "_rust.pyi")


def test_parse_number_string_types():
    assert type(parse_number_string("3.14")) is Decimal
    assert parse_number_string("3.14") == Decimal("3.14")
    assert type(parse_number_string("3")) is int


def test_stub_does_not_promise_a_float_only():
    with open(STUB, encoding="utf-8") as f:
        stub = f.read()
    head, _, tail = stub.partition("def parse_number_string(")
    assert tail, "stub lost parse_number_string"
    returns = tail.split("...", 1)[0]
    assert "Number" in returns or "Decimal" in returns


def test_docstring_phone_example_holds():
    doc = words2num_sentence.__doc__
    assert '"two one two four five six seven' in doc and '"(212) 456-7890"' in doc
    assert (
        words2num_sentence("two one two four five six seven eight nine oh", phone=True)
        == "(212) 456-7890"
    )


@pytest.mark.parametrize(
    "text,expected",
    [("septante", 70), ("nonante-neuf", 99), ("septante et un", 71), ("huitante-deux", 82)],
)
def test_words2num_reads_the_regional_tens_in_fr(text, expected):
    assert words2num(text, lang="fr") == expected
    assert words2num_sentence(text, lang="fr") == str(expected)


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("fr_BE", "soixante-dix", 70),
        ("fr_BE", "quatre-vingt-dix-neuf", 99),
        ("fr_CH", "quatre-vingts", 80),
        ("fr_CH", "soixante-dix", 70),
        # Controls: their own tens.
        ("fr_BE", "septante", 70),
        ("fr_CH", "huitante", 80),
    ],
)
def test_regional_codes_read_the_standard_tens(lang, text, expected):
    assert words2num(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("fr_BE", "soixante-dix euros", "70 euros"),
        ("fr_CH", "quatre-vingts euros", "80 euros"),
        ("fr_BE", "septante euros", "70 euros"),
        ("fr", "soixante-dix euros", "70 euros"),
    ],
)
def test_regional_codes_in_a_sentence(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize("lang", ["fr_BE", "fr_CH"])
def test_regional_ordinal_reads_the_standard_tens(lang):
    assert words2num("soixante-dixième", lang=lang, to="ordinal") == 70
    assert words2num_sentence("le soixante-dixième", lang=lang) == words2num_sentence(
        "le soixante-dixième", lang="fr"
    )


@pytest.mark.parametrize("lang", ["fr", "fr_BE", "fr_CH"])
def test_a_non_number_still_raises(lang):
    with pytest.raises(words2num2.Words2NumError):
        words2num("blabla", lang=lang)


@pytest.mark.parametrize(
    "lang,text,expected",
    [("fr_CH", "soixante-dix", "70"), ("fr_BE", "quatre-vingt-dix", "90")],
)
def test_regional_standard_tens_alone_in_a_sentence(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "text,expected",
    [("septante", 70), ("mille neuf cent septante", 1970), ("dix-neuf cent septante", 1970)],
)
def test_fr_regional_tens_in_year_mode(text, expected):
    assert words2num(text, lang="fr", to="year") == expected
