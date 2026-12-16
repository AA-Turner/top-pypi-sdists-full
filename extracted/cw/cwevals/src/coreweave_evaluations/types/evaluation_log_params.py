# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable
from typing_extensions import Required, TypedDict

__all__ = ["EvaluationLogParams", "Result"]


class EvaluationLogParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    results: Required[Iterable[Result]]

    variant: Required[str]
    """Model, agent, prompt, or checkpoint shared by these results.

    Leading and trailing whitespace are not allowed.
    """


class Result(TypedDict, total=False):
    example_key: Required[str]
    """Reference to an example in external data.

    The service does not fetch it. The same key and variant reuse one case while it
    belongs to the source dataset. Leading and trailing whitespace are not allowed.
    """

    scores: Required[Dict[str, object]]
    """Scores keyed by scorer name.

    Missing names are inferred and registered. Values must be numbers, booleans, or
    strings and must match an existing scorer's type. Use an empty object when no
    scores are supplied. Earlier scores remain unchanged.
    """
