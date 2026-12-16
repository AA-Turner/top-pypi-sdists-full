# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["CompareSearchResponse", "Row", "RowEvaluation", "RowEvaluationRow", "RowEvaluationRowScore", "RowDelta"]


class RowEvaluationRowScore(BaseModel):
    score_id: str

    scorer_id: str

    scorer_version_id: str

    value: object

    attributes: Optional[Dict[str, object]] = None
    """
    Canonical JSON object of score attributes, present when include_score_attributes
    is true.
    """


class RowEvaluationRow(BaseModel):
    """Absent when this version has no row with the example key."""

    attributes: Dict[str, object]

    case_id: str

    example_key: Optional[str] = None

    input: object

    output: object

    scores: List[RowEvaluationRowScore]

    tags: List[str]
    """Tag names on this case, sorted."""

    variant: Optional[str] = None


class RowEvaluation(BaseModel):
    evaluation_version_id: str

    row: Optional[RowEvaluationRow] = None
    """Absent when this version has no row with the example key."""


class RowDelta(BaseModel):
    """Selected scores and their change.

    Integer scores are JSON numbers. Use a lossless JSON decoder when they may exceed the IEEE 754 safe integer range.
    """

    change: Literal["improved", "regressed", "unchanged", "uncomparable"]
    """Change relative to the reference, interpreted using delta_higher_is_better.

    Missing rows or scores are uncomparable.
    """

    compared_value: object
    """
    The selected score in the compared version, or null when the row or score is
    missing.
    """

    delta: Optional[str] = None
    """
    Decimal string for compared value minus reference value, regardless of
    delta_higher_is_better. May use scientific notation. Boolean scores use false as
    0 and true as 1. Null when either value is missing.
    """

    reference_value: object
    """The selected score in the reference, or null when the row or score is missing."""


class Row(BaseModel):
    id: str
    """
    Identifies the matched row within this comparison: the hash of its example key
    in hex, a colon, and its occurrence within each version, counted from 0.
    Removing a Case leaves the other occurrences' numbers unchanged, so a version's
    numbers can skip a value. A Case logged again for a removed example key takes
    the next number, so comparing with a version cut before the removal shows it and
    the removed Case as two unmatched rows. A row written before the service hashed
    example keys has its Case ID, a colon, and its version's index in evaluations
    instead.
    """

    evaluations: List[RowEvaluation]
    """One entry per compared version, reference first."""

    delta: Optional[RowDelta] = None
    """Selected scores and their change.

    Integer scores are JSON numbers. Use a lossless JSON decoder when they may
    exceed the IEEE 754 safe integer range.
    """


class CompareSearchResponse(BaseModel):
    rows: List[Row]

    total_rows: int
    """Matched rows across every page."""

    next_cursor: Optional[str] = None

    scorer_version_mismatches: Optional[List[str]] = None
    """
    Sorted score column names that use different versions of the same scorer across
    the comparison. Missing columns and columns backed by different scorers do not
    count as mismatches.
    """
