"""How an MCP source's auth header values are read from the environment.

One rule for every place that reads them: the Host that sends the header, and the SDK's check
before a Session starts. Two checks of the same credential that disagree turn a clear early error
into a source the Host later drops behind a notice only the model sees.
"""

import os
import re
from collections.abc import Mapping
from enum import Enum

# Visible latin-1 plus tab, which is what a header value may carry over the wire.
_LEGAL_HEADER_VALUE = re.compile(r"[\t\x20-\x7e\x80-\xff]*")
# RFC 9110 field-name token and printable ASCII+tab value (HTTPX rejects non-ASCII str headers).
_LEGAL_HEADER_NAME = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")
_LEGAL_ASCII_HEADER_VALUE = re.compile(r"[\t\x20-\x7e]+")


class HeaderCredentialProblem(Enum):
    """Why an environment variable cannot be sent as an MCP auth header value."""

    UNSET = "unset"
    """Unset, empty, or whitespace only."""
    ILLEGAL = "illegal"
    """Holds a character a header value cannot carry, such as a newline inside it."""


def validate_http_headers(headers: Mapping[str, str]) -> dict[str, str] | None:
    seen: set[str] = set()
    for name, value in headers.items():
        if not (
            isinstance(name, str)
            and isinstance(value, str)
            and _LEGAL_HEADER_NAME.fullmatch(name)
            and value == value.strip(" \t")
            and _LEGAL_ASCII_HEADER_VALUE.fullmatch(value)
            and (lowered := name.lower()) not in seen
        ):
            return None
        seen.add(lowered)
    return dict(headers)


def read_header_credential(variable: str) -> str | HeaderCredentialProblem:
    """Read ``variable`` as an MCP auth header value, or say why it cannot be one.

    Stripped because a variable set from a file or a heredoc keeps its trailing newline, which is
    the common way a working credential arrives unusable.
    """

    value = (os.environ.get(variable) or "").strip()
    if not value:
        return HeaderCredentialProblem.UNSET
    if not _LEGAL_HEADER_VALUE.fullmatch(value):
        return HeaderCredentialProblem.ILLEGAL
    return value


__all__ = ["HeaderCredentialProblem", "read_header_credential", "validate_http_headers"]
