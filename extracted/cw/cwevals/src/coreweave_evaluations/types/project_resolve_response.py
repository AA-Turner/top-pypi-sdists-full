# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from .._models import BaseModel

__all__ = ["ProjectResolveResponse"]


class ProjectResolveResponse(BaseModel):
    scope_id: str
    """Use this ID as the scope for the resolved W&B project."""
