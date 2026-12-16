# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional

from ....._models import BaseModel

__all__ = ["CompareRollupsResponse", "Group", "GroupScore", "Overall"]


class GroupScore(BaseModel):
    count: int
    """Number of non-null scores."""

    evaluation_version_id: str

    false_percent: Optional[float] = None
    """Percentage of boolean scores that are false, otherwise null."""

    mean: Optional[float] = None
    """Arithmetic mean for numeric scores, otherwise null."""

    scorer_version_id: str

    true_percent: Optional[float] = None
    """Percentage of boolean scores that are true, otherwise null."""


class Group(BaseModel):
    scores: List[GroupScore]

    value: object


class Overall(BaseModel):
    count: int
    """Number of non-null scores."""

    evaluation_version_id: str

    false_percent: Optional[float] = None
    """Percentage of boolean scores that are false, otherwise null."""

    mean: Optional[float] = None
    """Arithmetic mean for numeric scores, otherwise null."""

    scorer_version_id: str

    true_percent: Optional[float] = None
    """Percentage of boolean scores that are true, otherwise null."""


class CompareRollupsResponse(BaseModel):
    groups: List[Group]

    max_rows: int
    """Largest filtered row count that can be summarized."""

    overall: List[Overall]

    total_rows: int
    """Filtered rows before exclusions."""
