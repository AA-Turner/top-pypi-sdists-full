"""Checks an insurance member number with the rule Ovok's server runs."""

from __future__ import annotations

import re
from collections.abc import Callable

SUPPORTED_COUNTRY = "DE"
KVNR = re.compile(r"[A-Z][0-9]{9}")
CHECK_DIGIT_INDEX = 9
LETTER_OFFSET = ord("A") - 1
POLICY_NUMBER_MAX = 30


def check_member_number(*, country: str, kind: str, value: str) -> bool:
    """Whether `value` is a valid member number before it is sent.

    A statutory number is a KVNR whose check digit matches, such as `A123456780`; a private
    policy number has 1 to 30 characters. Only Germany (`DE`) is supported.

    Args:
        country: The insurer's country.
        kind: `statutory` or `private`.
        value: The member number.

    Returns:
        True when the number passes the check.
    """
    rule = MEMBER_NUMBER_RULES.get(kind)
    return country == SUPPORTED_COUNTRY and rule is not None and rule(value)


def _is_kvnr(value: str) -> bool:
    kvnr = re.sub(r"\s+", "", value).upper()
    return KVNR.fullmatch(kvnr) is not None and _kvnr_check_digit(kvnr) == int(kvnr[CHECK_DIGIT_INDEX])


def _kvnr_check_digit(kvnr: str) -> int:
    letter = str(ord(kvnr[0]) - LETTER_OFFSET).zfill(2)
    digits = [int(digit) for digit in f"{letter}{kvnr[1:CHECK_DIGIT_INDEX]}"]
    weighted = (_digit_sum(digit * (1 if index % 2 == 0 else 2)) for index, digit in enumerate(digits))
    return sum(weighted) % 10


def _digit_sum(value: int) -> int:
    return value // 10 + value % 10


def _is_policy_number(value: str) -> bool:
    return 0 < len(value.strip()) <= POLICY_NUMBER_MAX


MEMBER_NUMBER_RULES: dict[str, Callable[[str], bool]] = {
    "statutory": _is_kvnr,
    "private": _is_policy_number,
}
