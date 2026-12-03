from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from typing import Dict
from .utils.base_model import BaseModel


class DryRunResponse(BaseModel):
    """DryRunResponse

    :param n_trials: n_trials
    :type n_trials: int
    :param config: config, defaults to None
    :type config: Dict[str, Any], optional
    """

    n_trials: int
    config: Optional[Dict[str, Any]] = Field(default=None)
