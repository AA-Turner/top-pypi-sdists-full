# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable
from typing_extensions import Required, TypedDict

__all__ = ["ScorerAddParams", "Scorer"]


class ScorerAddParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    scorers: Required[Iterable[Scorer]]
    """Scorer versions to add.

    Each scorer ID must be unique. An already registered scorer changes to the
    supplied version, which must keep its registered name and value type.
    """


class Scorer(TypedDict, total=False):
    scorer_id: Required[str]

    version_id: Required[str]
