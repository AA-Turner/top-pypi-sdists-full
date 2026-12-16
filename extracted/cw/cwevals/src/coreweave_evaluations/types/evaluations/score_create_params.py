# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable
from typing_extensions import Literal, Required, TypedDict

__all__ = ["ScoreCreateParams", "Score", "ScoreTarget"]


class ScoreCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    scores: Required[Iterable[Score]]
    """At most 256 distinct Scorer names per request."""


class ScoreTarget(TypedDict, total=False):
    id: Required[str]
    """ID of the published case, comparison, or trajectory selected by kind."""

    kind: Required[Literal["case", "comparison", "trajectory"]]
    """Kind of resource being scored."""


class Score(TypedDict, total=False):
    name: Required[str]
    """The Evaluation's Scorer name, without leading or trailing whitespace."""

    target: Required[ScoreTarget]

    value: Required[object]
    """A boolean, number, or string.

    New numeric Scorers use number. Existing declared types are enforced.
    """

    attributes: Dict[str, object]
