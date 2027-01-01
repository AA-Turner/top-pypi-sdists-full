"""URL checks shared by the ``integrations.yml`` sections."""

from __future__ import annotations

from urllib.parse import urlparse

_SUPPORTED_URL_SCHEMES = frozenset({"http", "https"})


def validate_http_url(value: str, *, name: str = "URL") -> str:
    """Return *value* stripped if it is an http(s) URL with a host.

    Meant as the body of a Pydantic validator: a scheme-less host
    (``langfuse.example.com``) or another scheme would otherwise only fail
    when the URL is first used.

    Args:
        value: The configured URL.
        name: What the URL is, named in the error message.

    Returns:
        The URL without surrounding whitespace.

    Raises:
        ValueError: If the URL has no http(s) scheme or no host.
    """
    stripped = value.strip()
    parsed = urlparse(stripped)
    scheme = parsed.scheme.lower()
    if scheme not in _SUPPORTED_URL_SCHEMES:
        raise ValueError(
            f"{name} must use http or https, got {scheme or 'no scheme'!r}."
        )
    if not parsed.netloc:
        raise ValueError(f"{name} must include a host.")
    return stripped
