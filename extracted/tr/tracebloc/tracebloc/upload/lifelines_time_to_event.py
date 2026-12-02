from typing import Any

import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

from tracebloc.upload.survival_base import AveragingSpec, SurvivalTimeToEventBase
from tracebloc.validation.lifelines_checks import LifelinesChecks


class LifelinesTimeToEvent(SurvivalTimeToEventBase, LifelinesChecks):
    """lifelines time-to-event upload handler: DataFrame-based smoke fit,
    Cox-style (``params_``) / Weibull-style (``lambda_``/``rho_``) averaging,
    and a post-fit prediction-method check (lifelines gates some methods
    behind ``fit()``)."""

    _checks_class = LifelinesChecks

    def _fit_smoke(self, features: Any, duration: Any, event: Any) -> None:
        # Convert to DataFrame for lifelines (lifelines expects DataFrame)
        # Create feature column names
        feature_cols = [f"feature_{i}" for i in range(self.num_feature_points)]
        # pandas annotates ``columns`` narrower than the list it takes at run time.
        df = pd.DataFrame(features, columns=feature_cols)  # pyright: ignore[reportArgumentType]

        # Add duration and event columns
        df["duration"] = duration
        df["event"] = event.astype(int)  # Ensure event is integer

        # Fit the lifelines model
        # Lifelines models typically use: model.fit(df, duration_col='duration', event_col='event')
        try:
            # Try standard lifelines API
            if hasattr(self.model, "fit"):
                # Most lifelines models use: fit(df, duration_col='duration', event_col='event')
                self.model.fit(
                    df,
                    duration_col="duration",
                    event_col="event",
                )
        except TypeError:
            # Some models might have different API, try without explicit column names
            try:
                self.model.fit(df, duration_col="duration", event_col="event")
            except Exception:  # noqa: BLE001 - fits the user's model; the next form is the answer
                # Fallback: try with just the dataframe and let model infer
                self.model.fit(df)

    def _post_training_checks(self) -> None:
        # Verify the (now fitted) model exposes a risk-producing method the
        # engine's _predict_risk consumes. Checked post-fit because lifelines
        # gates some methods behind fit() — CoxPHFitter's
        # predict_partial_hazard only exists once fitted. Keep in sync with
        # core/domains/time_to_event/lifelines_strategy.py::_predict_risk.
        prediction_methods = (
            "predict_partial_hazard",
            "predict_expectation",
            "predict",
        )
        if not any(hasattr(self.model, m) for m in prediction_methods):
            self.message = (
                "\nModel file not provided as per docs: lifelines model must "
                "have at least one prediction method the client can use "
                "(predict_partial_hazard / predict_expectation / predict)"
            )
            raise Exception("lifelines prediction methods not found")

    def _averageable_params(self) -> tuple[AveragingSpec, ...]:
        # For lifelines models, average parameters based on model type.
        # Align with backend: average params_, optional variance_matrix_
        # only if all present (None-filtered, exception-swallowing);
        # Weibull-style fitters average lambda_/rho_ instead.
        return (
            {"require": ("params_",), "optional_guarded": ("variance_matrix_",)},
            {"require": ("lambda_", "rho_")},
        )
