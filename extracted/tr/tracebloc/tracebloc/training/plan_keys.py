"""The plan keys a run's category does not use, so its stored plan omits them.

The submitter drops these from the experiment payload, and the Configuration
panel then names no loss, metric or scaler the run does not have.
"""

from __future__ import annotations

from typing import Any, cast

from tracebloc.training.loss_policy import default_loss_for
from tracebloc.utils.constants import OBJECT_DETECTION, SEMANTIC_SEGMENTATION, STANDARD, TYPE, VALUE

#: Categories scored on their use case's metric (mAP, Mean IoU), never on the
#: plan's ``accuracy`` default, and that read no time-series ``scaler``.
_USE_CASE_SCORED = (OBJECT_DETECTION, SEMANTIC_SEGMENTATION)


def unused_plan_keys(category: str | None, framework: str, loss_function: Any) -> frozenset[str]:
    """The payload keys a ``category`` run leaves out.

    A detection model computes its own loss, so its plan sends a loss only when
    the user chose one other than the default. Segmentation trains on its
    cross-entropy, so it keeps ``loss_function``.
    """
    if category not in _USE_CASE_SCORED:
        return frozenset()
    # Detection still names its mAP metric (the submitter sets it), so only
    # segmentation leaves ``metrics`` out.
    keys = {"scaler"} if category == OBJECT_DETECTION else {"metrics", "scaler"}
    if category == OBJECT_DETECTION and _is_default_loss(loss_function, framework, category):
        keys.add("loss_function")
    return frozenset(keys)


def _is_default_loss(loss_function: Any, framework: str, category: str) -> bool:
    """Whether ``loss_function`` is the default, ignoring the case the setter accepts."""
    default = default_loss_for(framework, category)
    if not isinstance(loss_function, dict):
        return False
    chosen = cast("dict[str, Any]", loss_function)
    return chosen.get(TYPE) == STANDARD and str(chosen.get(VALUE)).lower() == default[VALUE]
