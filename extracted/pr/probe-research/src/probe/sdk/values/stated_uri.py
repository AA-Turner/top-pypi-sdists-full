"""A uri as a caller states it: an empty or whitespace-only one (`--uri "$URI"` with it unset) names no location.

One rule for the SDK and the CLI (the API's twin: `StatedUri` in app/files/artifacts/schemas.py)."""

from __future__ import annotations


def get_stated_uri(uri: str | None) -> str | None:
    """The uri, or None for a blank one: never a reference to nothing, and never a path's upload skipped for one."""
    return uri if uri and uri.strip() else None


def is_blank_uri(uri: str | None) -> bool:
    """Was a uri passed that names nothing (`""`, `"  "`)? Distinct from one left out."""
    return uri is not None and get_stated_uri(uri) is None


def make_blank_uri_warning(name: str) -> str:
    """What a write says when a blank uri and no path left it a row with no file; the caller adds its prefix."""
    return f"the uri for {name!r} was empty, so it names no object; recorded the name with no file."
