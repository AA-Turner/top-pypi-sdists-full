# -*- coding: utf-8 -*-
"""pt reads the Brazilian spellings too (#12611).

The engine has one Portuguese code, "pt", whose table holds the European
spellings ("dezasseis", "dezanove", "mil milhões", "um bilião"). Brazilian
speech says "dezesseis", "dezenove", "um bilhão": pt reads both, as pt_BR
already reads its own. The two never spell one word for two values
("bilhão" is 10^9 in Brazil, "bilião" 10^12 in Portugal).
"""

import pytest

from words2num2 import Words2NumError, words2num, words2num_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("são mil e dezesseis reais", "são 1016 reais"),
        ("mil novecentos e dezenove", "1919"),
        ("custa dezenove reais", "custa 19 reais"),
        ("tenho dezessete anos", "tenho 17 anos"),
        ("um bilhão de dólares", "1000000000 de dólares"),
        ("dois bilhões de reais", "2000000000 de reais"),
        # Controls: the European spellings keep their values.
        ("tenho dezassete anos", "tenho 17 anos"),
        ("mil novecentos e dezanove", "1919"),
        ("um bilião", "1000000000000"),
    ],
)
def test_pt_reads_both_spellings(text, expected):
    assert words2num_sentence(text, lang="pt") == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("dezesseis", 16),
        ("mil e dezesseis", 1016),
        ("um bilhão", 10**9),
        ("dezasseis", 16),
        ("um bilião", 10**12),
    ],
)
def test_word_api(text, expected):
    assert words2num(text, lang="pt") == expected


@pytest.mark.parametrize(
    "text",
    [
        "banana",
        # A Brazilian word with one neither table reads: pt's own error.
        "dezesseis banana",
        # Mixed spellings are no one number in either table.
        "um bilhão e dezasseis",
        "um bilião e dezesseis",
    ],
)
def test_word_api_keeps_the_error(text):
    with pytest.raises(Words2NumError, match="cannot parse"):
        words2num(text, lang="pt")


@pytest.mark.parametrize(
    "text,to,expected",
    [
        ("mil novecentos e dezenove", "year", 1919),
        ("mil novecentos e dezanove", "year", 1919),
        # pt and pt_BR spell the ordinals alike: the fallback leaves them as
        # pt reads them.
        ("décimo sexto", "ordinal", 16),
    ],
)
def test_word_api_modes(text, to, expected):
    assert words2num(text, lang="pt", to=to) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("é o décimo sexto", "é o 16º"),
        # A Brazilian number word alone at the end of the text.
        ("custa dezesseis", "custa 16"),
        # A word only shaped like a scale is no number.
        ("um bilhete", "um bilhete"),
    ],
)
def test_sentence_ordinal_and_gate(text, expected):
    assert words2num_sentence(text, lang="pt") == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("pt_BR", "dezesseis reais", "16 reais"),
        ("es", "dieciséis euros", "16 euros"),
    ],
)
def test_neighbours(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
