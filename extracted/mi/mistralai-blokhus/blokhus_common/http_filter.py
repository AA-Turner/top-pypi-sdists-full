from typing import Annotated, Literal, Self

from pydantic import AfterValidator, ConfigDict, Field, model_validator

from blokhus_common.wire import WireModel

MAX_HTTP_FILTER_BYTES = 1024 * 1024
MAX_HTTP_FILTER_NODES = 16_384
MAX_HTTP_FILTER_DEPTH = 32


class HttpRequestFilter(WireModel):
    """A case-insensitive HTTP predicate; exactly one field must be set.

    Host predicates match the validated hostname. URL predicates match the full
    HTTP URL. A matching top-level block filter rejects the request with HTTP 404.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    host_regex: str | None = Field(default=None, min_length=1)
    url_regex: str | None = Field(default=None, min_length=1)
    all_of: list["HttpRequestFilter"] | None = Field(default=None, min_length=1)
    any_of: list["HttpRequestFilter"] | None = Field(default=None, min_length=1)
    negate: "HttpRequestFilter | None" = None
    all_requests: Literal[True] | None = None

    @model_validator(mode="after")
    def validate_predicate(self) -> Self:
        if (
            sum(
                value is not None
                for value in (
                    self.host_regex,
                    self.url_regex,
                    self.all_of,
                    self.any_of,
                    self.negate,
                    self.all_requests,
                )
            )
            != 1
        ):
            raise ValueError("HTTP filters require exactly one predicate")
        return self


def _within_budget(root: HttpRequestFilter) -> HttpRequestFilter:
    """Bound the filter the node compiles: node count, depth, and pattern bytes."""
    pending = [(root, 1)]
    nodes = pattern_bytes = 0
    while pending:
        predicate, depth = pending.pop()
        nodes += 1
        if nodes > MAX_HTTP_FILTER_NODES or depth > MAX_HTTP_FILTER_DEPTH:
            raise ValueError("HTTP filter exceeds its node or depth limit")
        for pattern in (predicate.host_regex, predicate.url_regex):
            pattern_bytes += len((pattern or "").encode())
        if pattern_bytes > MAX_HTTP_FILTER_BYTES:
            raise ValueError("HTTP filter exceeds its pattern byte limit")
        for child in (*(predicate.all_of or ()), *(predicate.any_of or ())):
            pending.append((child, depth + 1))
        if predicate.negate is not None:
            pending.append((predicate.negate, depth + 1))
    return root


type BoundedHttpRequestFilter = Annotated[
    HttpRequestFilter, AfterValidator(_within_budget)
]
