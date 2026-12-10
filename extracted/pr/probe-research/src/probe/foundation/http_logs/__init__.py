"""http_logs: httpx's request log lines with each URL's query string hidden (presigned URLs carry their signature)."""

from .http_logs import QUERY_HIDDEN, setup_query_redaction

__all__ = ["QUERY_HIDDEN", "setup_query_redaction"]
