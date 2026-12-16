# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Optional

from .._models import BaseModel

__all__ = ["CaseGetProductionTraceResponse", "ProductionTrace"]


class ProductionTrace(BaseModel):
    """
    Resolved production trace reference when the case records one and the caller can read the target trace.
    """

    entity: str
    """Entity that owns the production trace."""

    project: str
    """Project that owns the production trace."""

    root_call_id: str
    """Root Weave call identifier resolved for the trace."""

    trace_id: str
    """Production trace identifier within the target project."""


class CaseGetProductionTraceResponse(BaseModel):
    production_trace: Optional[ProductionTrace] = None
    """
    Resolved production trace reference when the case records one and the caller can
    read the target trace.
    """
