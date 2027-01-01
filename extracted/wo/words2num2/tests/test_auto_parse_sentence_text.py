# -*- coding: utf-8 -*-
"""auto_parse_sentence leaves the text around a quantity as written (#12606).

A scale suffix is a whole token ("$5m", "$4.1bn"), never the first letter of
the next word; digit groups after the first have three digits, a point or a
comma may end on a decimal; a figure with a leading zero is a code; a word
after a figure that adds nothing to it stays; "US$5" is left as written.
"""

import pytest

from words2num2 import auto_parse_sentence


@pytest.mark.parametrize(
    "text,expected",
    [
        ("$5 today", "5 USD today"),
        ("pay $20 then leave", "pay 20 USD then leave"),
        ("$3 beers", "3 USD beers"),
        ("£3 tips", "3 GBP tips"),
        ("rooms 1 2 3", "rooms 1 2 3"),
        ("1 23", "1 23"),
        ("he is 5'10", "he is 5'10"),
        ("agent 007", "agent 007"),
        ("2024-01-05", "2024-01-05"),
        ("take 2 a day", "take 2 a day"),
        ("I got 1 a minute ago", "I got 1 a minute ago"),
        ("US$5", "US$5"),
        ("US$5m", "US$5m"),
        ("CA$3m raised", "CA$3m raised"),
        ("US$5 million", "US$5 million"),
        # Controls, pinned behaviour.
        ("5 € total", "5 EUR total"),
        ("cost $4.1bn total", "cost 4100000000 USD total"),
        ("$5m", "5000000 USD"),
        ("$5bn", "5000000000 USD"),
        ("$5k", "5000 USD"),
        ("5 million people", "5000000 people"),
        ("5 km away", "5 km away"),
        ("$12.50, please", "12.5 USD, please"),
        # A scale suffix is a whole token, after a space too; a spelt scale
        # word goes with the amount, which is then left as written.
        ("$5 k", "5000 USD"),
        ("$5 b", "5000000000 USD"),
        ("$5 bnx", "5 USD bnx"),
        ("$5 tomorrow", "5 USD tomorrow"),
        ("$5 million", "$5 million"),
        # A unit-less figure before a word that adds nothing stays.
        ("meet at 5 a.m.", "meet at 5 a.m."),
        # A signed figure with a leading zero is a code.
        ("code -01", "code -01"),
        # A point or a comma may end on a decimal of any length.
        ("1,5 kg", "1.5 kg"),
        ("12.50 kg", "12.5 kg"),
        # Another separator never takes a group of other than three digits.
        ("5_10 x", "5_10 x"),
    ],
)
def test_text_around_a_quantity(text, expected):
    assert auto_parse_sentence(text) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("1,000 people", "1,000 people"),
        ("1 000 people", "1 000 people"),
        ("1,000,000 people", "1,000,000 people"),
        # Several point or comma groups not in threes are one figure, which
        # `auto_parse` refuses: left as written, never cut into a decimal.
        ("version 1.10.0", "version 1.10.0"),
        ("options 1,2,3", "options 1,2,3"),
        ("on 12.10.2026", "on 12.10.2026"),
    ],
)
def test_grouped_figures_unchanged(text, expected):
    assert auto_parse_sentence(text) == expected


@pytest.mark.parametrize(
    "lang,text,expected",
    [
        # Lakh grouping (#464) is one figure, read by the locale.
        ("en_IN", "about 1,00,000 people", "about 1,00,000 people"),
        ("hi", "12,34,567 लोग", "1234567 लोग"),
        ("en_IN", "costs ₹12,34,567.5 total", "costs 1234567.5 INR total"),
        ("fr", "1,5 kg", "1,5 kg"),
    ],
)
def test_locale_figures(lang, text, expected):
    assert auto_parse_sentence(text, lang=lang) == expected


def _digit_run(sep, groups, n):
    return sep.join(groups[k % len(groups)] for k in range(n))


@pytest.mark.parametrize(
    "sep,groups",
    [
        (" ", "1234567890"),
        (",", "1234567890"),
        (".", "1234567890"),
        (", ", "1234567890"),
        # Two-digit groups, the lakh middle groups' shape.
        (" ", ["10", "20", "30", "40"]),
        (",", ["10", "20", "30", "40"]),
    ],
)
def test_long_digit_runs_stay_linear(sep, groups):
    # A long run of short groups is read in one pass, not rescanned from
    # every figure (64 KB of "1 2 3 ..." took 9.7 s). Eight times the input
    # costs about eight times the time when linear, sixty-four when
    # quadratic: the ratio, not a wall-clock bound, tells them apart.
    import time

    def cost(n):
        text = _digit_run(sep, groups, n)
        best = float("inf")
        for _ in range(3):
            t = time.perf_counter()
            auto_parse_sentence(text)
            best = min(best, time.perf_counter() - t)
        return best

    small, large = cost(2_000), cost(16_000)
    assert large < 24 * max(small, 1e-4)
