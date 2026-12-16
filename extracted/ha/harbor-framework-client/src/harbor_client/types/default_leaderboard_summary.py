from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class DefaultLeaderboardSummary(BaseModel):
    """DefaultLeaderboardSummary

    :param id: id
    :type id: str
    :param name: name
    :type name: str
    """

    id: str
    name: str
