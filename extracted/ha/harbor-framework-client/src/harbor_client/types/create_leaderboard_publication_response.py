from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel
from .leaderboard_publication_status import LeaderboardPublicationStatus


class CreateLeaderboardPublicationResponse(BaseModel):
    """CreateLeaderboardPublicationResponse

    :param status: status
    :type status: LeaderboardPublicationStatus
    """

    status: LeaderboardPublicationStatus
