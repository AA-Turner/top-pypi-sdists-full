from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .leaderboard_publication_detail import LeaderboardPublicationDetail


class LeaderboardPublicationLookup(BaseModel):
    """LeaderboardPublicationLookup

    :param publication: publication
    :type publication: LeaderboardPublicationDetail
    """

    publication: Optional[LeaderboardPublicationDetail]
