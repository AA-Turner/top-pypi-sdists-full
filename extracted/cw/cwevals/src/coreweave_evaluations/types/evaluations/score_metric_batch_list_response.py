# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional

from ..._models import BaseModel

__all__ = ["ScoreMetricBatchListResponse", "Evaluation", "EvaluationMetrics"]


class EvaluationMetrics(BaseModel):
    scored: int
    """The run's targets with a non-null newest Score."""

    total: int
    """The run's targets, scored or not."""

    value: Optional[float] = None
    """
    The mean of the run's targets' newest Scores, with true as 1 and false as 0, or
    null when none is scored.
    """


class Evaluation(BaseModel):
    evaluation_id: str

    metrics: Dict[str, EvaluationMetrics]
    """The evaluation's value and target counts of each of its Score metrics, by name."""


class ScoreMetricBatchListResponse(BaseModel):
    evaluations: List[Evaluation]
    """
    One entry per requested evaluation, in request order, including evaluations with
    no Score metrics.
    """

    published_commit_id: int
    """Publication cutoff used for every evaluation in the response."""
