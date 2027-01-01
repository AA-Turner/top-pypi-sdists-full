"""Maps REST/SDK failures onto the toolkit's search.errors hierarchy.

No new base classes; everything inherits from the existing toolkit errors. The distinction
is which toolkit error, not whether to raise. 404 on delete of a missing id is handled by the
store (from the response body), not here.
"""

from typing import Any, Literal

from mistralai.search.toolkit.mistral_search_index.models import (
    AcceptedDocumentResponse,
    RejectedDocumentResponse,
)
from mistralai.search.toolkit.search.errors import (
    ChunkNotFoundError,
    IndexException,
    IndexingError,
    SearchError,
    SourceNotFoundError,
)

_Operation = Literal["ingest", "delete", "search", "lifecycle", "navigation"]


class IndexNotFoundError(IndexException):
    """Raised when a Mistral Search Index lifecycle request returns HTTP 404."""


class DocumentRejectedError(IndexingError):
    """
    Raised when the server rejects a document at ingest time for a determinstic
    (not retryable) reason.
    """

    is_retryable = False


def _message(status_code: int, path: str, body: dict[str, Any] | None) -> str:
    detail = body.get("detail") if body else None
    base = f"Mistral Search Index request to {path} failed (HTTP {status_code})"
    if status_code == 400:
        prefix = f"Mistral Search Index validation error at {path}"
        return f"{prefix}: {detail}" if detail else prefix
    if detail:
        return f"{base}: {detail}"
    if status_code == 404:
        return f"Mistral Search Index resource at {path} not found"
    if status_code == 409:
        return f"Mistral Search Index resource at {path} is not ready"
    if status_code == 422:
        return f"Mistral Search Index schema update at {path} was rejected as unsafe"
    if body:
        return f"{base}: {body}"
    return base


def raise_for_status(
    status_code: int,
    body: dict[str, Any] | None,
    path: str,
    *,
    operation: _Operation,
) -> None:
    """Raise the appropriate toolkit error for a non 2xx HTTP status from the REST API."""
    if 200 <= status_code < 300:
        return
    if operation == "navigation":
        _raise_for_navigation(status_code, body, path)
        return
    message = _message(status_code, path, body)
    if operation == "search":
        raise SearchError(message)
    if operation in ("ingest", "delete"):
        raise IndexingError(message)
    if status_code == 404:
        raise IndexNotFoundError(message)
    raise IndexException(message)


def _raise_for_navigation(status_code: int, body: dict[str, Any] | None, path: str) -> None:
    """Map a navigation 404 to the protocol-correct error; other statuses to SearchError."""
    if status_code == 404 and body and "type" in body:
        kind = body.get("type")
        if kind == "source_not_found":
            raise SourceNotFoundError(body.get("source_id", ""))
        if kind == "chunk_not_found":
            raise ChunkNotFoundError(body.get("chunk_id", ""))
    raise SearchError(_message(status_code, path, body))


def raise_if_rejected(result: AcceptedDocumentResponse | RejectedDocumentResponse) -> None:
    """Raise ``DocumentRejectedError`` when a single document ingest was rejected by the server."""
    match result:
        case RejectedDocumentResponse():
            lines = [f"{e.message} at {'.'.join(map(str, e.location))}" for e in result.errors]
            raise DocumentRejectedError(f"document at position {result.position} was rejected: {'; '.join(lines)}")
