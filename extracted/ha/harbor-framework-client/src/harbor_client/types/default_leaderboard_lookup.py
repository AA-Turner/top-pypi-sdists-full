from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .default_leaderboard_summary import DefaultLeaderboardSummary


class DefaultLeaderboardLookup(BaseModel):
    """DefaultLeaderboardLookup

    :param leaderboard: leaderboard
    :type leaderboard: DefaultLeaderboardSummary
    """

    leaderboard: Optional[DefaultLeaderboardSummary]
