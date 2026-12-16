# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Union
from typing_extensions import Literal, Required, TypeAlias, TypedDict

__all__ = ["EvaluationCreateParams", "Source", "SourceFixedEvaluationSource", "SourceLiveEvaluationSource"]


class EvaluationCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    name: Required[str]

    attributes: Dict[str, object]
    """Metadata object of at most 16384 canonical JSON bytes.

    Every number must fit in a 64-bit float.
    """

    primary_target_kind: Literal["case", "trajectory"]
    """Which rows this evaluation lists.

    A case evaluation supports evaluation rows, row comparisons, and eval tables. A
    trajectory evaluation supports trajectory rows. Saved queries choose their own
    target_kind and run on either.
    """

    source: Source
    """Omit to create an empty live Dataset for this Evaluation."""


class SourceFixedEvaluationSource(TypedDict, total=False):
    dataset_version_id: Required[str]

    kind: Required[Literal["fixed"]]


class SourceLiveEvaluationSource(TypedDict, total=False):
    dataset_id: Required[str]

    kind: Required[Literal["live"]]


Source: TypeAlias = Union[SourceFixedEvaluationSource, SourceLiveEvaluationSource]
