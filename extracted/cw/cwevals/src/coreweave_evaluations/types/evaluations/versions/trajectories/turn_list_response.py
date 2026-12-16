# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional

from ....._models import BaseModel

__all__ = ["TurnListResponse", "Turn", "TurnScore"]


class TurnScore(BaseModel):
    score_id: str

    scorer_id: str

    scorer_version_id: str

    value: object

    attributes: Optional[Dict[str, object]] = None
    """
    Canonical JSON object of score attributes, present when include_score_attributes
    is true.
    """


class Turn(BaseModel):
    attributes: Dict[str, object]

    case_id: str

    child_trajectory_ids: List[str]
    """
    Direct child trajectories started from this turn case in the frozen dataset
    version, in creation order. Empty when include_children is false or when there
    are none.
    """

    commit_id: int

    example_key: Optional[str] = None

    input: object

    output: object

    scores: List[TurnScore]
    """
    The newest score at the evaluation version's score cutoff for each requested
    case-target scorer version, in request order. A scorer with no score on this
    turn is left out.
    """

    tags: List[str]
    """Tag names on this case, sorted."""

    variant: Optional[str] = None


class TurnListResponse(BaseModel):
    turns: List[Turn]

    next_cursor: Optional[str] = None
