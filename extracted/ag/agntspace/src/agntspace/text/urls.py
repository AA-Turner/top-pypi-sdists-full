"""URL normalisation shared by every place that asks "is this the same link?".

Two callers, two strengths of sameness:

* :func:`normalize_url` keeps the scheme and host as written (lowercased) and
  drops what never changes the page: the fragment, tracking parameters and a
  trailing slash. Open loops use it as part of an item's identity (moved here
  unchanged from ``memory/open_loops.py`` on 2026-10-03).
* :func:`url_identity` is the key for "is this the same article?". On top of
  the above it ignores the scheme and a leading ``www.``, because a news index
  hands out ``http://`` and ``https://``, with and without ``www.``, for the
  same page. The news watcher uses it to skip articles its knowledge base
  already holds.
"""

from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

_TRACKING_PARAMS = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid")  # arch:deterministic — well-known tracking params


def normalize_url(raw: str) -> str:
    """Canonical form of ONE url: lowercased scheme+host, no fragment, no
    tracking params, no trailing slash — so the same product link pasted twice
    (once bare, once with ``?utm_source=``) is one item, not two."""
    try:
        parts = urlsplit(raw)
    except ValueError:
        return raw.lower()
    query = "&".join(
        q for q in parts.query.split("&")
        if q and not any(q.lower().startswith(t) for t in _TRACKING_PARAMS)
    )
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(),
                       parts.path.rstrip("/"), query, ""))


def url_identity(raw: str) -> str:
    """The key under which two URLs are the same page.

    ``normalize_url`` plus: the scheme is dropped and a leading ``www.`` is
    removed from the host. Empty input gives ``""``, which callers must treat
    as "no identity" rather than as a match.
    """
    raw = (raw or "").strip()
    if not raw:
        return ""
    norm = normalize_url(raw)
    try:
        parts = urlsplit(norm)
    except ValueError:
        return norm
    host = parts.netloc
    if host.startswith("www."):
        host = host[4:]
    if not host:
        return norm
    rest = parts.path + (f"?{parts.query}" if parts.query else "")
    return host + rest
