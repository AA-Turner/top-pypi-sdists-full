"""Identifier normalization shared by Runtime capability materialization."""

import re

_SOURCE_IDENTIFIER_SEPARATORS = re.compile(r"[^a-zA-Z0-9_]+")


def normalize_source_identifier(value: str) -> str:
    """Return the lowercase snake_case form of a capability source name.

    Hosts use the same form for source namespaces, so a source keeps one spelling in
    its namespace, its direct tool names, and source-keyed policy.
    """

    normalized = _SOURCE_IDENTIFIER_SEPARATORS.sub("_", value).strip("_").lower()
    return normalized or "source"


def normalize_core_tool_identifier(value: str) -> str:
    normalized = "".join(
        character
        if (
            "a" <= character <= "z"
            or "A" <= character <= "Z"
            or "0" <= character <= "9"
            or character in "_$"
        )
        else "_"
        for character in value
    )
    if not normalized:
        return "_"
    first = normalized[0]
    if "a" <= first <= "z" or "A" <= first <= "Z" or first in "_$":
        return normalized
    return f"_{normalized}"


def direct_tool_name(source_name: str, remote_tool_name: str) -> str:
    """The name the model calls a source's direct tool by, before any suffix that tells apart two
    of the source's tools whose names meet."""
    return normalize_core_tool_identifier(
        f"{normalize_source_identifier(source_name)}_{remote_tool_name}"
    )


__all__ = ["direct_tool_name", "normalize_core_tool_identifier", "normalize_source_identifier"]
