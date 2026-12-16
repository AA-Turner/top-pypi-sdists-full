# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["MetricBatchListResponse", "Evaluation", "EvaluationMetric"]


class EvaluationMetric(BaseModel):
    commit_id: int

    name: str

    subject: Optional[str] = None

    value: object

    value_type: Literal["boolean", "number", "string", "json"]


class Evaluation(BaseModel):
    evaluation_id: str

    metrics: List[EvaluationMetric]
    """Newest value per subject and name, ordered by subject and then name.

    Values without a subject come first.
    """


class MetricBatchListResponse(BaseModel):
    evaluations: List[Evaluation]
    """
    One entry per requested evaluation, in request order, including evaluations with
    no metrics.
    """

    published_commit_id: int
    """Publication cutoff used for every evaluation in the response."""
