"""The SSE listener's trailing slash goes on the path, so query values reach the controller unchanged."""

from urllib.parse import parse_qs, urlsplit

import pytest

from xpander_sdk.modules.events.events_module import _with_trailing_slash


@pytest.mark.parametrize(
    "url, expected",
    [
        (
            "https://h/org/events/a?environment=xpander&supports_llm_gateway=true",
            "https://h/org/events/a/?environment=xpander&supports_llm_gateway=true",
        ),
        ("https://h/org/events/a", "https://h/org/events/a/"),
        ("https://h/org/events/a/", "https://h/org/events/a/"),
        ("https://h/org/events/a/?x=1", "https://h/org/events/a/?x=1"),
    ],
)
def test_slash_lands_on_the_path(url, expected):
    assert _with_trailing_slash(url) == expected


def test_boolean_query_value_survives():
    """The controller parses supports_llm_gateway as a bool; a slash after it made the value `true/`."""
    query = parse_qs(
        urlsplit(
            _with_trailing_slash("https://h/o/events/a?supports_llm_gateway=true")
        ).query
    )
    assert query["supports_llm_gateway"] == ["true"]
