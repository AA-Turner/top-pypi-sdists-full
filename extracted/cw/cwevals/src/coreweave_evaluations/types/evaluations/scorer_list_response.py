# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["ScorerListResponse", "Scorer"]


class Scorer(BaseModel):
    allowed_target_kinds: List[Literal["case", "comparison", "trajectory"]]
    """Kinds of target this scorer version can score."""

    higher_is_better: Optional[bool] = None
    """Whether higher scores are better, from the selected scorer version.

    Null when that version does not set it, so its scores have no direction.
    """

    name: str

    scorer_id: str

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]

    version_id: str


class ScorerListResponse(BaseModel):
    scorers: List[Scorer]
    """The scorer versions the next evaluation version selects, in order."""
