from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from typing import Dict
from .utils.base_model import BaseModel


class CheckLeaderboardPublicationRequest(BaseModel):
    """CheckLeaderboardPublicationRequest

    :param config: config
    :type config: Dict[str, Any]
    :param dataset_version_id: dataset_version_id, defaults to None
    :type dataset_version_id: str, optional
    """

    config: Dict[str, Any]
    dataset_version_id: Optional[str] = Field(default=None)
