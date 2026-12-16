# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["VersionListResponse", "Result", "ResultScorer"]


class ResultScorer(BaseModel):
    higher_is_better: Optional[bool] = None
    """Whether higher scores are better, from the selected scorer version.

    Null when that version does not set it, so its scores have no direction.
    """

    name: str

    scorer_id: str

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]

    version_id: str


class Result(BaseModel):
    dataset_id: str

    dataset_version_id: str

    evaluation_id: str

    evaluation_version_id: str

    last_commit_id: int
    """Last published write visible to this snapshot.

    Scores and reported metrics published later are excluded.
    """

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    primary_target_kind: Literal["case", "trajectory"]

    scope_ref: str

    scorers: List[ResultScorer]
    """
    Scorer versions selected for this snapshot, in the order used by result
    responses.
    """


class VersionListResponse(BaseModel):
    results: List[Result]

    next_cursor: Optional[str] = None
