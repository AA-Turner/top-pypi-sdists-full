from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class RemovedMember(BaseModel):
    """RemovedMember

    :param user_id: user_id
    :type user_id: str
    """

    user_id: str
