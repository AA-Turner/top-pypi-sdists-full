# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["ScorerRegisterParams", "Scorer"]


class ScorerRegisterParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    scorers: Required[Iterable[Scorer]]


class Scorer(TypedDict, total=False):
    name: Required[str]
    """Must not have leading or trailing whitespace."""

    value_type: Required[Literal["boolean", "integer", "number", "string"]]

    higher_is_better: Optional[bool]
    """Whether higher scores are better.

    Only boolean, integer, and number scorers accept it. A scorer already registered
    with a different value, or with none, returns 400. Omit it to accept the
    registered value, or to leave a new scorer without a direction.
    """
