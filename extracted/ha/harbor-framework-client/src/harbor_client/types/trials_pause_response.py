from __future__ import annotations
from typing import Union
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Annotated
from pydantic import TypeAdapter
from .utils.base_model import BaseModel
from .trial_response import TrialResponse


class TrialsPauseResponseId(BaseModel):
    """TrialsPauseResponseId

    :param id: id
    :type id: str
    """

    id: str


# Union type for TrialsPauseResponse
# Pydantic will attempt to validate against each type in order
TrialsPauseResponse = Union[TrialResponse, TrialsPauseResponseId]
# TypeAdapter for runtime validation of TrialsPauseResponse
# This allows validation of Union types which are not directly instantiable
from pydantic import TypeAdapter

TrialsPauseResponse_adapter = TypeAdapter(TrialsPauseResponse)
