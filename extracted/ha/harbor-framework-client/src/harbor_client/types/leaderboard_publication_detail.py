from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .leaderboard_publication_status import LeaderboardPublicationStatus


class LeaderboardPublicationDetail(BaseModel):
    """LeaderboardPublicationDetail

    :param status: status
    :type status: LeaderboardPublicationStatus
    :param last_error: last_error
    :type last_error: str
    :param leaderboard_id: leaderboard_id
    :type leaderboard_id: str
    :param name: name
    :type name: str
    :param org: org
    :type org: str
    :param dataset: dataset
    :type dataset: str
    :param revision: revision
    :type revision: int
    """

    status: LeaderboardPublicationStatus
    last_error: Optional[str]
    leaderboard_id: Optional[str]
    name: Optional[str]
    org: str
    dataset: str
    revision: int
