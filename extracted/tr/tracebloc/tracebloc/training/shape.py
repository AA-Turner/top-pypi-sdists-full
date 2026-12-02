"""DataShapeConfig — category-specific input-shape state + validators.

Part of SDK.3 (god-class decomposition). Replaces the dynamic
``__getattr__`` dispatch that used to provide 5 category-gated
methods on :class:`LinkModelDataset`. Those methods are now
statically defined on this class with explicit ``_category`` guards,
making them IDE-visible, type-checkable, and easier to reason about.

Methods and their category gating:

- ``data_shape(value)`` — image categories
  (IMAGE_CLASSIFICATION, OBJECT_DETECTION, KEYPOINT_DETECTION,
  SEMANTIC_SEGMENTATION).
- ``feature_points(value)`` — TABULAR_CLASSIFICATION,
  TIME_TO_EVENT_PREDICTION.
- ``sequence_length(value)`` — TEXT_CLASSIFICATION,
  TIME_SERIES_FORECASTING, TIME_SERIES_CLASSIFICATION.
- ``forecast_horizon(value)`` — TIME_SERIES_FORECASTING only.
- ``scaler(value)`` — TIME_SERIES_FORECASTING and
  TIME_SERIES_CLASSIFICATION.

Multi-role ``_data_shape`` quirk preserved: ``data_shape()``,
``feature_points()``, and ``sequence_length()`` (in
TEXT_CLASSIFICATION mode) all write to the same ``_data_shape``
attribute. The name comes from the original "image size" role and
was never renamed when the field was repurposed for tabular
feature-count and text sequence-length. Documented, not fixed.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from tracebloc.utils.constants import (
    IMAGE_CLASSIFICATION,
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    OBJECT_DETECTION,
    SEMANTIC_SEGMENTATION,
    TABULAR_CLASSIFICATION,
    TEXT_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    TEXT_SEQUENCE_CATEGORIES,
)

_IMAGE_CATEGORIES = (
    IMAGE_CLASSIFICATION,
    OBJECT_DETECTION,
    KEYPOINT_DETECTION,
    SEMANTIC_SEGMENTATION,
)
_TABULAR_CATEGORIES = (TABULAR_CLASSIFICATION, TIME_TO_EVENT_PREDICTION)
_SEQUENCE_CATEGORIES = (
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)
_TEXT_SEQUENCE_CATEGORIES = TEXT_SEQUENCE_CATEGORIES

# QuantileTransformer is deliberately excluded platform-wide: its fitted object
# memorizes raw per-feature training values (quantile boundaries) that would be
# persisted into the off-node preprocessing artifact — a data-stays-on-premise
# leak. It is refused on every scaler path: tabular / time-to-event
# (PreprocessingConfig) and time-series (in the engine). This
# shared list is the single source of truth, so keeping it out here refuses it
# for the time-series shape-config path too, matching the engine.
_SUPPORTED_SCALERS = [
    "MinMaxScaler",
    "StandardScaler",
    "RobustScaler",
    "MaxAbsScaler",
    "Normalizer",
    "PowerTransformer",
]


class DataShapeConfig:
    """Category-specific input-shape state + validators."""

    def __init__(
        self,
        *,
        category: str,
        data_shape: Any,
        sequence_length: Optional[int] = None,
        forecast_horizon: Optional[int] = None,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
        on_unsupported: Callable[[str, str], None] | None = None,
    ) -> None:
        self._category = category
        self._on_valid = on_valid
        self._on_invalid = on_invalid
        # Calling a shape setter that doesn't apply to the model's category
        # is a no-op user mistake, not invalid plan state, so it must warn
        # without poisoning eligibility (which would permanently block
        # start(), as the offending key can never be cleared — there is no
        # valid call of that method for this category). If a caller doesn't
        # wire this, fall back to ``on_invalid`` (pre-fix behavior).
        self._on_unsupported = on_unsupported or on_invalid

        self._data_shape: Any = data_shape
        self._time_series_sequence_length: Optional[int] = sequence_length
        self._forecast_horizon: Optional[int] = forecast_horizon
        self._scaler: str = "MinMaxScaler"

    def reset(
        self,
        *,
        data_shape: Any,
        sequence_length: Optional[int] = None,
        forecast_horizon: Optional[int] = None,
        scaler: str = "MinMaxScaler",
    ) -> None:
        """Reset state. Facade passes the link-time values (from
        ``self.default_dict``), so the config doesn't need to know
        about the facade's kwargs storage.

        ``sequence_length``/``forecast_horizon`` default to ``None`` —
        matching ``__init__`` — so an undeclared time-series width stays
        unset and the backend-canonical default applies. This config
        never invents 24/12; doing so used to make a reset-then-retry
        train on a different window than a first-try run.
        """
        self._data_shape = data_shape
        self._time_series_sequence_length = sequence_length
        self._forecast_horizon = forecast_horizon
        self._scaler = scaler

    # --- Category dispatch -------------------------------------------

    def get_available_methods(self) -> list[str]:
        if self._category in _IMAGE_CATEGORIES:
            # No settable shape knob for image models: image size is fixed per
            # model for pytorch, so data_shape() refuses. Don't
            # advertise a method that only poisons eligibility when called.
            return []
        elif self._category in _TABULAR_CATEGORIES:
            return ["feature_points"]
        elif self._category in _TEXT_SEQUENCE_CATEGORIES:
            return ["sequence_length"]
        elif self._category == TIME_SERIES_FORECASTING:
            return ["sequence_length", "forecast_horizon", "scaler"]
        elif self._category == TIME_SERIES_CLASSIFICATION:
            # No forecast_horizon — classification predicts a label per
            # sequence, not future timesteps.
            return ["sequence_length", "scaler"]
        return []

    # --- Validators / setters (names mirror the facade's public methods) ---

    def data_shape(self, value: int) -> None:
        if self._category not in _IMAGE_CATEGORIES:
            self._on_unsupported("data_shape", 
                f"data_shape: not supported for category '{self._category}'\n"
            )
            return
        # PyTorch: image size is fixed per model and is NOT user-settable, so a
        # caller-chosen value cannot be honoured. Refuse through the accumulator
        # rather than accepting-and-dropping: the old path printed a red line and
        # then called on_valid, so start() ran on the model's own fixed size
        # while the plan reported the value as set.
        self._on_invalid("data_shape", 
            "data_shape:image size is fixed per model for pytorch and is not "
            "user-settable; remove the call before start()\n"
        )

    def feature_points(self, value: int) -> None:
        if self._category not in _TABULAR_CATEGORIES:
            self._on_unsupported("feature_points", 
                f"feature_points: not supported for category '{self._category}'\n"
            )
            return
        if type(value) is int and value > 0:
            self._data_shape = value
            self._on_valid("feature_points")
        else:
            self._on_invalid("feature_points", 
                "feature_points:Invalid type or value must be positive integer"
            )

    def sequence_length(self, value: int) -> None:
        if self._category not in _SEQUENCE_CATEGORIES:
            self._on_unsupported("sequence_length", 
                f"sequence_length: not supported for category '{self._category}'\n"
            )
            return
        if type(value) is int and value > 0:
            if self._category in _TEXT_SEQUENCE_CATEGORIES:
                self._data_shape = value
            else:  # TIME_SERIES_FORECASTING / TIME_SERIES_CLASSIFICATION
                self._time_series_sequence_length = value
            self._on_valid("sequence_length")
        else:
            self._on_invalid("sequence_length", 
                "sequence_length:Invalid type or value must be positive integer"
            )

    def forecast_horizon(self, value: int) -> None:
        if self._category != TIME_SERIES_FORECASTING:
            self._on_unsupported("forecast_horizon", 
                f"forecast_horizon: not supported for category '{self._category}'\n"
            )
            return
        if type(value) is int and value > 0:
            self._forecast_horizon = value
            self._on_valid("forecast_horizon")
        else:
            self._on_invalid("forecast_horizon", 
                "forecast_horizon:Invalid type or value must be positive integer"
            )

    def scaler(self, value: object) -> None:
        if self._category not in (
            TIME_SERIES_FORECASTING,
            TIME_SERIES_CLASSIFICATION,
        ):
            self._on_unsupported("scaler", 
                f"scaler: not supported for category '{self._category}'\n"
            )
            return
        if value is None:
            self._scaler = "MinMaxScaler"
            self._on_valid("scaler")
        elif type(value) is str and value.strip():
            if value in _SUPPORTED_SCALERS:
                self._scaler = value
                self._on_valid("scaler")
            else:
                self._on_invalid("scaler", 
                    f"scaler:Invalid scaler type. Supported scalers are: {_SUPPORTED_SCALERS}\n"
                )
        else:
            self._on_invalid("scaler", 
                f"scaler:Invalid type or value must be a non-empty string. Supported scalers: {_SUPPORTED_SCALERS}\n"
            )
