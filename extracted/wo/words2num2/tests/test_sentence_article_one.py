# -*- coding: utf-8 -*-
"""The indefinite article that is also the word for one.

In most languages the indefinite article and the number one are the same word:
da "et minut", de "eine Minute", es "un año" are "a minute", "a year". On its
own, even before a time, unit or currency word, it is the article and stays a
word. It is the number next to another number word ("tyve og en", "un
million"), when the amount goes on with a number ("un euro cinquante"), before
a percent, after a label ("Seite eins"), and in its stressed spelling (da/no
"én"/"ét", nl "één"). English is apart: its article is "a", so "one" is always
the number ("one minute" is "1 minute").
"""

import pytest

from words2num2 import words2num_sentence


@pytest.mark.parametrize(
    "lang,text",
    [
        # A time word.
        ("da", "Omkring et minut senere"),
        ("da", "Det tog en time"),
        ("da", "en uge senere"),
        ("no", "Omtrent et minutt senere"),
        ("no", "ei uke"),
        ("sv", "Ungefär en minut senare"),
        ("sv", "en timme"),
        ("de", "Etwa eine Minute später"),
        ("de", "Ein Jahr danach"),
        ("de", "eine Stunde"),
        ("nl", "Een jaar later"),
        ("nl", "een uur"),
        ("es", "Un año después"),
        ("es", "una hora"),
        ("it", "Circa un minuto dopo"),
        ("it", "una settimana"),
        ("pt", "Cerca de um minuto depois"),
        ("pt", "uma hora"),
        ("fr", "Environ une minute plus tard"),
        ("fr", "il y a un an"),
        ("fr", "une heure"),
        ("ca", "un minut després"),
        ("ca", "una hora"),
        ("gl", "un minuto despois"),
        ("ro", "un minut mai târziu"),
        ("ro", "o oră"),
        ("ro", "un an"),
        ("hu", "egy perc múlva"),
        ("hu", "egy év"),
        ("el", "ένα λεπτό αργότερα"),
        ("el", "ένα χρόνο"),
        ("tr", "bir dakika sonra"),
        ("tr", "bir yıl"),
        # A currency word.
        ("da", "Det koster en krone"),
        ("no", "Det koster en krone"),
        ("sv", "en krona"),
        ("de", "ein Euro"),
        ("nl", "een euro"),
        ("es", "un euro"),
        ("es", "un dólar"),
        ("it", "un euro"),
        ("pt", "um real"),
        ("fr", "un euro"),
        ("fr", "il y a un euro"),
        ("ca", "un euro"),
        ("gl", "un euro"),
        ("ro", "un leu"),
        ("hu", "egy forint"),
        ("el", "ένα ευρώ"),
        ("tr", "bir lira"),
        # A unit word.
        ("da", "en kilometer væk"),
        ("de", "einen Kilometer"),
        ("es", "un kilo"),
        # An ordinary noun, as before.
        ("da", "Han købte et hus"),
        ("de", "Er kaufte ein Haus"),
        ("sv", "Det tog ett år"),
        ("es", "una casa"),
        ("fr", "une maison"),
        ("tr", "bir ev"),
        # An article said twice is a hesitation.
        ("fr", "donner un un processus"),
        ("de", "ein ein Haus"),
        ("da", "et et minut"),
    ],
)
def test_article_before_a_noun_stays_a_word(lang, text):
    assert words2num_sentence(text, lang) == text


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The stressed spelling is the number.
        ("da", "ét minut", "1 minut"),
        ("da", "én krone", "1 krone"),
        ("no", "én time", "1 time"),
        ("nl", "één jaar", "1 jaar"),
        # Next to another number word.
        ("da", "et hundrede kroner", "100 kroner"),
        ("da", "en million", "1000000"),
        ("da", "tyve og en", "21"),
        ("de", "eins", "1"),
        ("de", "einundzwanzig", "21"),
        ("es", "veintiuno", "21"),
        ("nl", "eenentwintig", "21"),
        ("fr", "un million", "1000000"),
        ("fr", "vingt et un", "21"),
        # The amount goes on with a number: the article opens it.
        ("da", "en krone og halvtreds øre", "1 krone og 50 øre"),
        ("de", "ein Euro fünfzig", "1 Euro 50"),
        ("es", "un euro cincuenta", "1 euro 50"),
        ("fr", "un euro cinquante", "1 euro 50"),
        ("sv", "en krona och femtio öre", "1 krona och 50 öre"),
        # The second unit of an amount said before it.
        ("it", "due euro e un centesimo", "2 euro e 1 centesimo"),
        ("fr", "douze euros et un centime", "12 euros et 1 centime"),
        # A percent has no article reading.
        ("da", "en procent", "1 procent"),
        ("de", "ein Prozent", "1 Prozent"),
        ("nl", "een procent", "1 procent"),
        ("es", "un por ciento", "1 por ciento"),
        ("no", "en prosent", "1 prosent"),
        ("hu", "egy százalék", "1 százalék"),
        ("el", "ένα τοις εκατό", "1 τοις εκατό"),
        ("fr", "un pour cent", "1 pour cent"),
        # After a label.
        ("de", "Seite eins", "Seite 1"),
        ("fr", "numéro un", "numéro 1"),
        # English "one" is never the article.
        ("en", "one minute", "1 minute"),
        ("af", "een minuut", "1 minuut"),
        ("en", "one dollar and fifty cents", "1 dollar and 50 cents"),
    ],
)
def test_one_as_a_number_still_converts(lang, text, expected):
    assert words2num_sentence(text, lang) == expected


@pytest.mark.parametrize(
    "text",
    ["About a minute later", "an hour later", "a dollar"],
)
def test_en_article_stays(text):
    assert words2num_sentence(text, "en") == text


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # The article stays a word before a currency name, as en "a" does.
        ("fr", "ça coûte un euro", "ça coûte un euro"),
        ("de", "ein Euro", "ein Euro"),
        ("es", "un dólar", "un dólar"),
        ("en", "a dollar", "a dollar"),
        # A subunit or a second number makes it money.
        ("fr", "il reste un euro et vingt centimes", "il reste 1,20 €"),
        ("fr", "un euro et un centime", "1,01 €"),
        ("it", "due euro e un centesimo", "2,01 €"),
        ("en", "a dollar and fifty cents", "$1.50"),
        # en "one" is the amount.
        ("en", "one yen", "¥1"),
        # af "een" is the number ("'n" is the article).
        ("af", "een rand", "1 rand"),
        ("af", "'n rand", "'n rand"),
    ],
)
def test_currency_fold_reads_the_article_the_same_way(lang, text, expected):
    assert words2num_sentence(text, lang, currency=True) == expected
