# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Optional

from ..._models import BaseModel

__all__ = ["ProgressGetResponse", "Progress"]


class Progress(BaseModel):
    """Omitted for live datasets or when there are no rows or eligible scorers."""

    scored_cells: int
    """Cells with a published Score, including explicitly logged nulls."""

    total_cells: int
    """
    Dataset rows multiplied by the currently selected scorers that accept the
    evaluation target kind.
    """


class ProgressGetResponse(BaseModel):
    progress: Optional[Progress] = None
    """Omitted for live datasets or when there are no rows or eligible scorers."""
