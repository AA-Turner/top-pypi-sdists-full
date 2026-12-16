# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from .._models import BaseModel

__all__ = ["ScoringPassCancelResponse"]


class ScoringPassCancelResponse(BaseModel):
    commit_id: int

    scoring_pass_id: str
