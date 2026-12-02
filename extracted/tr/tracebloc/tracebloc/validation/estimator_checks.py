"""Shared state for the non-torch framework checks mixins (sklearn,
lifelines, scikit-survival); each mixin keeps its own support rules."""

from typing import Any

#: The user's estimator, as their model file builds it.
UserEstimator = Any


class EstimatorChecks:
    """The attributes every estimator checks mixin reads; the signature is the
    one ``StatisticalModelerBase`` calls through ``_checks_class``."""

    def __init__(
        self,
        model: UserEstimator,
        category: str,
        message: str,
        classes: Any,
        model_type: str,
        progress_bar: Any,
    ) -> None:
        self.message = message
        self.model = model
        self.category = category
        self.progress_bar = progress_bar
        self.utilisation_category = "low"
        self.classes = classes
        self.model_type = model_type
