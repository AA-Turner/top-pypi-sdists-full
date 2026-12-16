# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from .._models import BaseModel

__all__ = ["CaseBatchListProductionTracesResponse", "ProductionTrace", "ProductionTraceProductionTrace"]


class ProductionTraceProductionTrace(BaseModel):
    entity: str
    """Entity that owns the production trace."""

    project: str
    """Project that owns the production trace."""

    root_call_id: str
    """Root Weave call identifier resolved for the trace."""

    trace_id: str
    """Production trace identifier within the target project."""


class ProductionTrace(BaseModel):
    case_id: str

    production_trace: ProductionTraceProductionTrace


class CaseBatchListProductionTracesResponse(BaseModel):
    production_traces: List[ProductionTrace]
    """
    Resolved production traces in request order for cases with a readable trace and
    unique root call. Missing, untraced, ambiguous, and inaccessible cases are
    omitted.
    """
