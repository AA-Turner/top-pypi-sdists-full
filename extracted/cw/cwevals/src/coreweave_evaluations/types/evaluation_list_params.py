# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Union, Optional
from datetime import datetime
from typing_extensions import Annotated, TypedDict

from .._types import SequenceNotStr
from .._utils import PropertyInfo

__all__ = ["EvaluationListParams"]


class EvaluationListParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    created_after: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """
    Return evaluations created strictly after this RFC 3339 timestamp, whose UTC
    year must be between 1000 and 9999.
    """

    created_before: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """
    Return evaluations created strictly before this RFC 3339 timestamp, whose UTC
    year must be between 1000 and 9999.
    """

    created_within: str
    """
    Return evaluations created within this ISO 8601 day duration before the first
    page's request time, from P1D to P366D, such as P7D.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    dataset_id: str
    """
    Return evaluations sourced from this Dataset, including live sources and fixed
    versions of the Dataset.
    """

    dataset_ids: Optional[SequenceNotStr[str]]
    """Comma-separated Dataset IDs.

    Return evaluations sourced from any of these Datasets, including live sources
    and fixed versions. An ID that names no Dataset in the scope returns 404, and a
    repeated dataset_ids parameter returns 422.
    """

    filter: str
    """
    Attribute filter over a.<key> columns, with attributes.<key> as an alias and
    JSON-quoted keys such as a."prompt version". Each comparison takes a JSON
    string, number, boolean, or null. = keeps evaluations whose attribute is exactly
    the value, and != keeps the rest, including evaluations without that value. A
    list never equals a single value, so = skips an evaluation whose attribute is a
    list and != keeps it. a.<key> = null keeps evaluations whose attribute is
    missing or null, or holds a value the index does not hold, which counts as no
    value: an object, a string longer than 1,024 characters, an empty list, a list
    of more than 1,000 elements, or a list without a string, number, or boolean
    element. != null keeps the rest. <, <=, >, and >= compare numbers or strings of
    the same type and skip lists. Numbers compare as 64-bit floats, so integers
    above 2^53 that round to the same float compare equal. : keeps evaluations whose
    attribute equals the value or holds it as a list element. In a string compared
    with = or !=, _ matches any run of characters, and \\** and \\ match a literal _
    and \\.. Join comparisons with AND or OR, using parentheses to mix them, and
    negate one with NOT or -. A filter has at most 100 comparisons and 64 KiB of
    JSON values.
    """

    limit: int
    """Maximum number of results to return in one page."""

    name: str
    """Return only evaluations with exactly this name, including evaluation tables."""

    name_contains: str
    """Return only evaluations whose name contains this text, ignoring case."""

    own_only: bool
    """Return only evaluations created by the authenticated user.

    Evaluations without recorded creator attribution do not match. Requires the
    creator metadata schema.
    """

    tags: Optional[SequenceNotStr[str]]
    """Comma-separated tags in one parameter.

    Return only evaluations whose tags attribute equals or contains at least one of
    them. Each tag is 1 to 256 characters of valid UTF-8. A tag that contains a
    comma cannot be filtered on, and a repeated tags parameter returns 422. While
    attribute index reads are on, an evaluation whose tags attribute is a list of
    more than 1,000 elements matches no tag.
    """
