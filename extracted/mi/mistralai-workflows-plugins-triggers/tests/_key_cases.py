from collections.abc import Callable
from functools import partial
from typing import Any, NamedTuple

import pytest


class KeyCase(NamedTuple):
    call: partial[Any]
    expected: dict[str, str] | list[dict[str, str]]


class ErrorCase(NamedTuple):
    call: partial[Any]
    error: type[Exception]
    match: str


def same_key(builder: Callable[..., Any], expected: dict[str, str], *events: Any, **values: Any) -> list[KeyCase]:
    """One case per event, plus one for the plain values: all must build ``expected``."""
    cases = [KeyCase(partial(builder, event), expected) for event in events]
    return [*cases, KeyCase(partial(builder, **values), expected)] if values else cases


def case_id(case: KeyCase | ErrorCase) -> str:
    source = [type(arg).__name__ for arg in case.call.args] or sorted(case.call.keywords)
    return f"{case.call.func.__name__}-{'-'.join(source)}"


def check_error(case: ErrorCase) -> None:
    with pytest.raises(case.error, match=case.match) as raised:
        case.call()

    assert type(raised.value) is case.error


def key_tests(cases: list[KeyCase], errors: list[ErrorCase]) -> type:
    class KeyTests:
        @pytest.mark.parametrize("case", cases, ids=case_id)
        def test_key(self, case: KeyCase) -> None:
            assert case.call() == case.expected

        @pytest.mark.parametrize("case", errors, ids=case_id)
        def test_error(self, case: ErrorCase) -> None:
            check_error(case)

    return KeyTests
