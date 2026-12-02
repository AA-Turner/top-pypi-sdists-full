from typing import Any

import numpy as np

from tracebloc.upload.survival_base import AveragingSpec, SurvivalTimeToEventBase
from tracebloc.validation.scikit_survival_checks import (
    ScikitSurvivalChecks,
)


class ScikitSurvivalTimeToEvent(SurvivalTimeToEventBase, ScikitSurvivalChecks):
    """scikit-survival time-to-event upload handler: structured-array smoke
    fit; averages ``coef_`` (+ optional ``intercept_``) or
    ``feature_importances_`` — tree ensembles keep the first model as-is."""

    _checks_class = ScikitSurvivalChecks

    def _fit_smoke(self, features: Any, duration: Any, event: Any) -> None:
        # Scikit_survival expects structured array for y with 'event' and 'time' fields
        # Create structured array for survival data
        y = np.array(
            list(zip(event.astype(bool), duration, strict=True)),
            dtype=[("event", bool), ("time", float)],
        )

        # Features (X) are just the feature matrix
        X = features

        # Fit the scikit_survival model
        # Standard API: model.fit(X, y) where y is structured array
        try:
            self.model.fit(X, y)
        except TypeError:
            # Some models might have different API, try alternative formats
            try:
                # Try with separate event and time arrays
                self.model.fit(X, y["event"], y["time"])
            except Exception:  # noqa: BLE001 - fits the user's model; the next form is the answer
                # Fallback: try with just X and y
                self.model.fit(X, y)

    def _averageable_params(self) -> tuple[AveragingSpec, ...]:
        return (
            {"require": ("coef_",), "optional": ("intercept_",)},
            # Ensemble survival models (RandomSurvivalForest /
            # ExtraSurvivalTrees and GradientBoostingSurvivalAnalysis) are
            # not parameter-averaged here — keep the first fitted model
            # as-is (the averaging service unions trees / builds a
            # prediction ensemble, #171). Checked BEFORE
            # feature_importances_ on purpose: that property is read-only on
            # GBS (no setter) and raises NotImplementedError on RSF, so
            # touching it crashes the self-check for exactly these ensembles.
            {"keep_first_when": "estimators_"},
            {"require": ("feature_importances_",)},
        )
