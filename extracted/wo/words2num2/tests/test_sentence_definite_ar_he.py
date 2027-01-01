# -*- coding: utf-8 -*-
"""Arabic and Hebrew definite forms of a number (#5709).

The article glued to a number word is cut before the lookup: ar "العشرين" ->
"20" (the article dropped: Arabic writes the figure without it, a proclitic
before it stays: "بالعشرين" -> "ب20"), he "העשרים" -> "ה-20" (hyphenated, as
the proclitics). An ordinal is a rank in figures with its article (he
"החמישי" -> "ה-5"). The words the article makes something else stay: the
scale words ("המאה" the century), the one, the weekdays, the 1st and 2nd.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("ar", "العشرين", "20"),
        ("ar", "الخامس", "5"),
        ("ar", "القرن العشرين", "القرن 20"),
        ("ar", "الفصل الخامس", "الفصل 5"),
        ("ar", "بالعشرين", "ب20"),
        ("ar", "للعشرين", "ل20"),
        ("he", "העשרים", "ה-20"),
        ("he", "המאה העשרים", "המאה ה-20"),
        ("he", "החמישי", "ה-5"),
        ("he", "הפרק החמישי", "הפרק ה-5"),
        ("he", "והעשרים", "וה-20"),
    ],
)
def test_definite_number_in_figures(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text",
    [
        ("ar", "المئة"),
        ("ar", "الألف"),
        ("ar", "الأحد"),
        ("ar", "الاثنين"),
        ("ar", "الأول"),
        ("ar", "الثانية"),
        ("ar", "المهندس"),
        ("ar", "الست"),
        # A definite compound stays as written, never split into two numbers.
        ("ar", "الخامس والعشرين"),
        ("ar", "القرن الحادي والعشرين"),
        ("ar", "الخمسة والعشرين"),
        ("he", "המאה"),
        ("he", "האלף"),
        ("he", "האחד"),
        ("he", "הבית"),
        ("he", "הראשון"),
        ("he", "השני"),
        ("he", "יום שני"),
        ("he", "ביום חמישי"),
        ("he", "ביום החמישי"),
    ],
)
def test_definite_guards(lang, text):
    assert words2num_sentence(text, lang=lang) == text


def test_ar_ordinal_never_rewritten():
    # num2words2's ar ordinal is a word: it replaced the feminine one spoken.
    assert words2num_sentence("الخامسة", lang="ar") == "5"
    assert words2num_sentence("الساعة الخامسة", lang="ar") != "الساعة الخامس"


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # After a plain word the conjunction is cut as on 0.5.1: only a definite
        # number opens a compound that stays as written.
        # The feminine "ثلاث" counts its noun (#7257).
        ("ar", "ثلاث سنوات وخمسة أشهر", "3 سنوات و5 أشهر"),
        ("ar", "ساعة وعشرين دقيقة", "ساعة 20 دقيقة"),
        ("he", "שעה ועשרים דקות", "שעה ו-20 דקות"),
        # A definite noun is no number either.
        ("he", "הילדים ועשרים מורים", "הילדים ו-20 מורים"),
        ("ar", "الطلاب وخمسة أساتذة", "الطلاب و5 أساتذة"),
        # A definite number before a separate count is no compound either: ar puts
        # the unit before the tens, he the tens before the unit.
        ("ar", "الطابق الخامس وثلاثة طوابق", "الطابق 5 و3 طوابق"),
        ("he", "הפרק החמישי ושלוש הערות", "הפרק ה-5 ו-3 הערות"),
    ],
)
def test_conjunction_number_after_a_plain_word(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
