"""The plan keys a run's category does not use, so its stored plan omits them.

The submitter drops these from the experiment payload, and the Configuration
panel then names no loss, metric or scaler the run does not have.
"""

from __future__ import annotations

from typing import Any, cast

from tracebloc.training.loss_policy import default_loss_for
from tracebloc.utils.constants import (
    CAUSAL_LANGUAGE_MODELING,
    EMBEDDINGS,
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    OBJECT_DETECTION,
    SEMANTIC_SEGMENTATION,
    SEQ2SEQ,
    STANDARD,
    TEXT_REGRESSION,
    TEXT_SEQUENCE_CATEGORIES,
    TOKEN_CLASSIFICATION,
    TYPE,
    VALUE,
)

#: Categories scored on their use case's metric (mAP, Mean IoU, PCK), never on
#: the plan's ``accuracy`` default, and that read no time-series ``scaler``.
_USE_CASE_SCORED = (OBJECT_DETECTION, SEMANTIC_SEGMENTATION, KEYPOINT_DETECTION)

#: Text categories scored on their own metric (perplexity, F1, ROUGE, cosine,
#: error), never on ``accuracy``. The other text categories keep ``accuracy``.
_TEXT_USE_CASE_SCORED = (
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    TEXT_REGRESSION,
    TOKEN_CLASSIFICATION,
)


def unused_plan_keys(category: str | None, framework: str, loss_function: Any) -> frozenset[str]:
    """The payload keys a ``category`` run leaves out.

    A detection model computes its own loss, so its plan sends a loss only when
    the user chose one other than the default. Segmentation trains on its
    cross-entropy, so it keeps ``loss_function``.
    """
    if category in TEXT_SEQUENCE_CATEGORIES:
        # A text run reads no time-series ``scaler``; the metric goes only where
        # the use case is not scored on accuracy (tracebloc-py-package#1750).
        return frozenset({"scaler", "metrics"} if category in _TEXT_USE_CASE_SCORED else {"scaler"})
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
