from __future__ import annotations
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from typing import Dict
from .utils.base_model import BaseModel

LeaderboardRankedRowStatus = typing.Union[typing.Literal["display", "hide"], typing.Any]


class LeaderboardRankedRow(BaseModel):
    """LeaderboardRankedRow

    :param id: id
    :type id: str
    :param leaderboard_id: leaderboard_id
    :type leaderboard_id: str
    :param rank: rank
    :type rank: int
    :param metadata: metadata
    :type metadata: Dict[str, Any]
    :param metrics: metrics
    :type metrics: Dict[str, Any]
    :param status: status
    :type status: LeaderboardRankedRowStatus
    :param created_at: created_at
    :type created_at: str
    :param updated_at: updated_at
    :type updated_at: str
    :param n_trials: n_trials
    :type n_trials: int
    :param is_hosted: Whether the row links trials and every linked trial the caller can read comes from a job Harbor Hub launched and ran. A trial whose job the caller cannot read counts as not hosted.
    :type is_hosted: bool
    """

    id: str
    leaderboard_id: str
    rank: Optional[int]
    metadata: Dict[str, Any]
    metrics: Dict[str, Any]
    status: LeaderboardRankedRowStatus
    created_at: str
    updated_at: str
    n_trials: int
    is_hosted: bool = Field(
        description="Whether the row links trials and every linked trial the caller can read comes from a job Harbor Hub launched and ran. A trial whose job the caller cannot read counts as not hosted."
    )
