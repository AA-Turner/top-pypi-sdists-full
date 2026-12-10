"""httpx logs every request at INFO with its full URL, and a presigned URL's query string is its signature (#15).

A filter on the `httpx` logger hides the query and keeps the line: a user's own level choice (root at INFO, or
`httpx` turned on to debug) still prints every request, never a credential.
"""

from __future__ import annotations

import logging
import re

#: What a URL's query string reads as in httpx's log lines.
QUERY_HIDDEN = "?[query hidden]"
#: A URL inside a line's text, up to the next space (httpx puts one before the quoted status; a path may hold
#: an apostrophe, so not up to a quote).
_URL_IN_TEXT = re.compile(r"https?://\S+")
#: What a URL already hidden reads as up to that space.
_HIDDEN_TOKEN_END = QUERY_HIDDEN.split(" ", 1)[0]
#: The whole line, when hiding failed: a filter that raises breaks the request that logged.
_LINE_HIDDEN = "[httpx line hidden]"


class _QueryHider(logging.Filter):
    """Rewrites a record's URL arguments (httpx's `HTTP Request: %s %s ...`) before any handler formats them.
    A filter that ran first may have written them into the message already (litellm's, on import), so a
    record without args has the queries in its text hidden instead. Never raises."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            if isinstance(record.args, tuple) and record.args:
                record.args = tuple(_hide_query(arg) for arg in record.args)
            elif not record.args and isinstance(record.msg, str) and "://" in record.msg:
                record.msg = _URL_IN_TEXT.sub(_hide_text_query, record.msg)
        except Exception:  # noqa: BLE001 -- the line goes, never the request
            record.msg, record.args = _LINE_HIDDEN, None
        return True


def _hide_text_query(match: re.Match[str]) -> str:
    url = match.group(0)
    head, mark, _ = url.partition("?")
    if not mark or url == head + _HIDDEN_TOKEN_END:
        return url
    return head + QUERY_HIDDEN


def _hide_query(value: object) -> object:
    if not isinstance(value, str) and type(value).__name__ != "URL":  # httpx.URL, without importing httpx
        return value
    text = str(value)
    if "?" not in text or not text.startswith(("http://", "https://")):
        return value
    return text.split("?", 1)[0] + QUERY_HIDDEN


def setup_query_redaction() -> None:
    """Install the filter on the `httpx` logger, once per process."""
    logger = logging.getLogger("httpx")
    if not any(isinstance(existing, _QueryHider) for existing in logger.filters):
        logger.addFilter(_QueryHider())
