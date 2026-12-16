# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from datetime import datetime
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["EvaluationViewRecordUseResponse"]


class EvaluationViewRecordUseResponse(BaseModel):
    evaluation_view_id: str

    last_used_at: datetime

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    scope_ref: str
