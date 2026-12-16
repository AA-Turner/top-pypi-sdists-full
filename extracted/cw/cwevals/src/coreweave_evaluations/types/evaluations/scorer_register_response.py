# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["ScorerRegisterResponse", "Scorer"]


class Scorer(BaseModel):
    higher_is_better: Optional[bool] = None
    """Whether higher scores are better, from the selected scorer version.

    Null when that version does not set it, so its scores have no direction.
    """

    name: str

    scorer_id: str

    scorer_version_id: str

    value_type: Literal["boolean", "integer", "number", "string"]


class ScorerRegisterResponse(BaseModel):
    scorers: List[Scorer]
    """The requested Scorers in request order."""
