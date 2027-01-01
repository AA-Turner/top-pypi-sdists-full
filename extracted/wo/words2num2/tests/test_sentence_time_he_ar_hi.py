# -*- coding: utf-8 -*-
"""Hebrew, Arabic and Hindi clock times in sentence mode (#5709).

A time needs its marker: he "בשעה", ar "الساعة", hi "बजे" / "बजकर". Without
it the same words are a duration or a quantity ("שעה וחצי", "ساعة ونصف",
"साढ़े पाँच किलो"), and keep what 0.5.1 wrote.
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("he", "בשעה חמש וחצי", "בשעה 5:30"),
        ("he", "בשעה חמש ורבע", "בשעה 5:15"),
        ("he", "בשעה חמש ועשרים דקות", "בשעה 5:20"),
        ("he", "בשעה רבע לשש", "בשעה 5:45"),
        ("he", "בשעה רבע לשתים עשרה", "בשעה 11:45"),
        ("he", "בשעה אחת עשרה וחצי", "בשעה 11:30"),
        ("he", "בשעה עשרים ושלוש וחצי", "בשעה 23:30"),
        ("he", "בשעה עשרים ושלוש דקות", "בשעה 20:03"),
        # Two-word minutes: he tens + ו unit, ar unit + و tens.
        ("he", "בשעה שמונה ועשרים וחמש דקות", "בשעה 8:25"),
        ("ar", "الساعة الثامنة وخمس وعشرون دقيقة", "الساعة 8:25"),
        # 11..19 are the unit, then the ten: never the unit alone (8:05).
        ("he", "בשעה שמונה וחמש עשרה דקות", "בשעה 8:15"),
        ("he", "בשעה שמונה וחמש עשרה", "בשעה 8:15"),
        ("he", "בשעה שמונה ואחת עשרה", "בשעה 8:11"),
        ("he", "בשעה שמונה ושתים עשרה דקות", "בשעה 8:12"),
        ("ar", "الساعة الثامنة وخمس عشرة دقيقة", "الساعة 8:15"),
        ("ar", "الساعة الثامنة وخمس عشرة", "الساعة 8:15"),
        ("ar", "الساعة الثامنة وإحدى عشرة دقيقة", "الساعة 8:11"),
        ("ar", "الساعة الثامنة واثنتا عشرة دقيقة", "الساعة 8:12"),
        ("ar", "الساعة الثامنة وخمس", "الساعة 8:05"),
        # Before one o'clock the hour wraps to 12, never 0.
        ("he", "בשעה רבע לאחת", "בשעה 12:45"),
        ("ar", "الساعة الواحدة إلا ربعا", "الساعة 12:45"),
        ("ar", "الساعة الواحدة", "الساعة 1"),
        ("ar", "الساعة الخامسة", "الساعة 5"),
        ("ar", "الساعة الخامسة والنصف", "الساعة 5:30"),
        ("ar", "الساعة الخامسة والربع", "الساعة 5:15"),
        ("ar", "الساعة السادسة إلا ربعا", "الساعة 5:45"),
        ("ar", "الساعة الخامسة وعشر دقائق", "الساعة 5:10"),
        # 11 and 12 o'clock are two words, never read as their first one.
        ("ar", "الساعة الثانية عشرة", "الساعة 12"),
        ("ar", "الساعة الحادية عشرة والنصف", "الساعة 11:30"),
        ("hi", "साढ़े पाँच बजे", "5:30 बजे"),
        ("hi", "सवा पाँच बजे", "5:15 बजे"),
        ("hi", "पौने छह बजे", "5:45 बजे"),
        ("hi", "डेढ़ बजे", "1:30 बजे"),
        ("hi", "ढाई बजे", "2:30 बजे"),
        ("hi", "पाँच बजकर तीस मिनट", "5:30"),
    ],
)
def test_he_ar_hi_clock_time(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        ("he", "בשעה חמש", "בשעה 5"),
        # 23 o'clock alone is the hour, left to the walk (not 20:03).
        ("he", "בשעה עשרים ושלוש", "בשעה 23"),
        ("he", "שעה וחצי", "שעה וחצי"),
        ("he", "חמש וחצי קילו", "5 וחצי קילו"),
        # A quarter to an hour off the dial is no time (not 7:45).
        ("he", "בשעה רבע לעשרים ושלוש", "בשעה רבע ל-23"),
        ("he", "בשעה רבע לעשרים בערב", "בשעה רבע ל-20 בערב"),
        ("ar", "ساعة ونصف", "ساعة ونصف"),
        # "the first hour" is no one o'clock ("الواحدة").
        ("ar", "في الساعة الأولى من الاجتماع", "في الساعة الأولى من الاجتماع"),
        ("ar", "الساعة الجديدة", "الساعة الجديدة"),
        ("hi", "पाँच बजे", "5 बजे"),
        ("hi", "साढ़े पाँच किलो", "साढ़े 5 किलो"),
        ("hi", "डेढ़ घंटा", "डेढ़ घंटा"),
        # Without a minute word, a word after the minutes is the count's noun:
        # the walk reads the count, as on 0.5.1.
        ("he", "בשעה שמונה ועשרים אנשים הגיעו", "בשעה 8 ועשרים אנשים הגיעו"),
        ("ar", "الساعة الثامنة وعشرون طالبا", "الساعة 8 و20 طالبا"),
    ],
)
def test_he_ar_hi_not_a_clock_time(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Minutes that end the clause, or a part of the day after them.
        ("he", "בשעה שמונה ועשרים", "בשעה 8:20"),
        ("he", "נפגשנו בשעה שמונה ועשרים בערב", "נפגשנו בשעה 8:20 בערב"),
        ("ar", "الساعة الثامنة وعشرون", "الساعة 8:20"),
        ("ar", "الساعة الثامنة وعشرون مساءً", "الساعة 8:20 مساءً"),
        # Arabic marks and the danda end the time as Latin ones do.
        ("ar", "هل نلتقي الساعة الثامنة والنصف؟", "هل نلتقي الساعة 8:30؟"),
        ("ar", "الساعة الثامنة وعشرون، ثم", "الساعة 8:20، ثم"),
        ("ar", "الساعة الخامسة إلا ربعا، ثم", "الساعة 4:45، ثم"),
        ("ar", "الساعة الثامنة والربع؛ ثم", "الساعة 8:15؛ ثم"),
        ("hi", "साढ़े पाँच बजे।", "5:30 बजे।"),
    ],
)
def test_he_ar_minutes_end_the_clause(lang, text, expected):
    assert words2num_sentence(text, lang=lang) == expected
