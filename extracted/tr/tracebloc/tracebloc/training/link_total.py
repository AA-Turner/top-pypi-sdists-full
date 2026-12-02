"""When a link may size a dataset from its label counts."""

from __future__ import annotations

from typing import Any

from tracebloc.validation.header_rules import SINGLE_OUTPUT

from .subdataset import any_held


def label_sum_allowed(total_images: Any, class_names: Any, category: Any) -> bool:
    """True when an unreadable record count may fall back to the label sum.

    ``class_names`` counts tags / boxes, several per record, so the sum is only
    a fallback: never for a SINGLE_OUTPUT category (no labels to sum), never when a
    count is held (``is_held``), which must stay ``None``.
    """
    return category not in SINGLE_OUTPUT and not any_held(total_images, class_names)
