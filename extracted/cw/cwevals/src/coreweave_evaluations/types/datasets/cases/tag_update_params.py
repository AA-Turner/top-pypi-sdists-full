# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable
from typing_extensions import Required, TypedDict

from ...._types import SequenceNotStr

__all__ = ["TagUpdateParams", "Case"]


class TagUpdateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    cases: Required[Iterable[Case]]
    """Tag edits to apply. Each case ID must be unique."""


class Case(TypedDict, total=False):
    case_id: Required[str]

    add: SequenceNotStr[str]
    """Tag names to add to this case.

    The service trims each name, drops repeats, and matches names case-sensitively.
    """

    remove: SequenceNotStr[str]
    """Tag names to remove from this case.

    The service trims each name, drops repeats, and matches names case-sensitively.
    """
