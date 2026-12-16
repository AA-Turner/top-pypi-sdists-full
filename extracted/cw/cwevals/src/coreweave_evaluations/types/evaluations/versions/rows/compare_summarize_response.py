# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["CompareSummarizeResponse", "Score"]


class Score(BaseModel):
    ci_95_lower: Optional[float] = None
    """
    Lower bound of the two-sided 95% Student's t confidence interval for mean_delta,
    or null when paired_count is less than 2.
    """

    ci_95_upper: Optional[float] = None
    """
    Upper bound of the two-sided 95% Student's t confidence interval for mean_delta,
    or null when paired_count is less than 2.
    """

    compared_mean: Optional[float] = None
    """Mean of compared scores over paired rows, or null when paired_count is 0."""

    decreased_count: int
    """Paired rows where the compared score is below the reference score."""

    higher_is_better: Optional[bool] = None

    improved_count: Optional[int] = None
    """
    Paired rows that improved under higher_is_better, or null when direction is
    unset.
    """

    increased_count: int
    """Paired rows where the compared score exceeds the reference score."""

    mean_delta: Optional[float] = None
    """
    Mean of compared minus reference scores over paired rows, or null when
    paired_count is 0.
    """

    name: str

    paired_count: int
    """Matched rows where both versions have a non-null score."""

    reference_mean: Optional[float] = None
    """Mean of reference scores over paired rows, or null when paired_count is 0."""

    regressed_count: Optional[int] = None
    """
    Paired rows that regressed under higher_is_better, or null when direction is
    unset.
    """

    significant: Optional[bool] = None
    """
    True when the two-sided 95% confidence interval excludes zero, or null when
    paired_count is less than 2. When all paired deltas are equal, the interval is
    the single observed delta and significance is true only if that delta is
    nonzero. Computed per score without multiple-testing adjustment, using the same
    t interval on -1, 0, and 1 deltas for boolean scores.
    """

    standard_error: Optional[float] = None
    """
    Standard error of the paired mean delta, or null when paired_count is less
    than 2.
    """

    stddev_delta: Optional[float] = None
    """
    Sample standard deviation of paired deltas, or null when paired_count is less
    than 2.
    """

    unchanged_count: int
    """Paired rows where the compared and reference scores are equal."""

    uncomparable_count: int
    """Kept matched rows missing a row or non-null score in either version."""

    value_type: Literal["boolean", "integer", "number"]


class CompareSummarizeResponse(BaseModel):
    scores: List[Score]

    total_rows: int
    """Kept matched rows across both versions."""
