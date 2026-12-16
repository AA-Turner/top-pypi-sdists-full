# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["ScoringPassListResponse", "Result", "ResultProgress"]


class ResultProgress(BaseModel):
    errored: int

    pending: int

    publishing: int

    scored: int

    skipped: int


class Result(BaseModel):
    created_at: datetime

    created_by: str

    created_commit_id: int

    dataset_commit_id: int

    dataset_id: str

    dataset_version_id: str

    executor: Dict[str, object]

    item_count: int

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    progress: ResultProgress

    required_context: List[Optional[List[str]]]

    scope_ref: str

    scorer_id: str

    scorer_version_id: str

    scoring_pass_id: str

    source_evaluation_version_id: str

    source_score_commit_id: int

    status: Literal["open", "sealed", "canceled"]

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]

    closed_at: Optional[datetime] = None

    closed_commit_id: Optional[int] = None

    sealed_commit_id: Optional[int] = None


class ScoringPassListResponse(BaseModel):
    results: List[Result]

    next_cursor: Optional[str] = None
