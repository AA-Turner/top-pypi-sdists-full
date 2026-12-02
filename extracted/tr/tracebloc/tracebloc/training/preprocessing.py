"""PreprocessingConfig — per-experiment in-training preprocessing knobs.

A dedicated config namespace for the engine's preprocessing pipeline levers —
imputation, encoding, normalization — kept separate from the input-shape config
(:class:`DataShapeConfig`). Preprocessing is not shape, this keeps the SDK API
legible, and it is where the Layer-4 user hook will land.

These apply to the categories whose engine preprocessor runs the
``select -> impute -> encode -> scale`` pipeline: tabular (classification /
regression), time-to-event, and time-series classification. Time-series
forecasting gets the **imputation pair only** (``handle_missing_values`` /
``imputation_strategy``) — its engine path imputes since RFC 0003 L3a
(engine#507) but has no encoding/normalization steps to configure.

Defaults reproduce the engine's historical behaviour (median imputation, label
encoding, z-score normalization, imputer on), so a plan that never touches these
setters ships an unchanged payload.

Setter names mirror the facade's public methods, and each passes its name to the
shared error accumulator as the key through the on_valid/on_invalid callbacks
(see :class:`LinkModelDataset`).
"""

from __future__ import annotations

from typing import Callable

from tracebloc.training.shape import _SUPPORTED_SCALERS  # pyright: ignore[reportPrivateUsage] - the shared allow-list
from tracebloc.utils.constants import (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
)

_PREPROCESSING_CATEGORIES = (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    TIME_SERIES_CLASSIFICATION,
)

# L3a (engine#507): the forecasting path imputes too — but reads ONLY the
# imputation pair; it has no encoding/normalization steps to configure.
_IMPUTATION_CATEGORIES = _PREPROCESSING_CATEGORIES + (TIME_SERIES_FORECASTING,)

# L3b (D6, engine#472): missingness-indicator channels are a TSC-only
# capability — only the time-series-classification engine path emits them.
_INDICATOR_CATEGORIES = (TIME_SERIES_CLASSIFICATION,)

# Layer 1b: the tabular feature scaler applies to the tabular preprocessor paths
# (tabular classification/regression + time-to-event). Time-series classification's
# scaler is handled by DataShapeConfig (the TS `scaler` key), not here.
_TABULAR_SCALER_CATEGORIES = (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
)
# D2: tabular default is z-score, NOT the payload's blanket MinMaxScaler default.
DEFAULT_TABULAR_SCALER = "StandardScaler"

# The tabular / time-to-event scaler allow-list. QuantileTransformer is already
# excluded at the source (`_SUPPORTED_SCALERS`) because it is refused platform-wide
# on privacy grounds — see the comment there — so this is just the shared safe set.
_TABULAR_SCALERS = tuple(_SUPPORTED_SCALERS)

# knn is intentionally excluded: scikit-learn's KNNImputer retains the raw numeric
# training matrix, which the engine uploads off-node in the preprocessing artifact —
# a data-stays-on-premise violation. iterative (MICE) persists only learned
# coefficients + aggregate statistics, so it is safe. Mirror of the engine's enum.
_SUPPORTED_IMPUTATION_STRATEGIES = (
    "median",
    "mean",
    "most_frequent",
    "constant",
    "iterative",
    "none",
)
_SUPPORTED_ENCODINGS = ("label", "onehot")

DEFAULT_IMPUTATION_STRATEGY = "median"
DEFAULT_ENCODING_STRATEGY = "label"


class PreprocessingConfig:
    """Category-gated in-training preprocessing state + validators."""

    def __init__(
        self,
        *,
        category: str,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
        on_unsupported: Callable[[str, str], None] | None = None,
    ) -> None:
        self._category = category
        self._on_valid = on_valid
        self._on_invalid = on_invalid
        # A knob called for a category whose engine path doesn't read it is a
        # no-op user mistake, not invalid plan state — warn without poisoning
        # eligibility (which would permanently block start()). Mirrors
        # DataShapeConfig. The facade's on_unsupported files no error key, so
        # routing it through the _supported() helper is safe.
        self._on_unsupported = on_unsupported or on_invalid

        self._handle_missing_values: bool = True
        self._imputation_strategy: str = DEFAULT_IMPUTATION_STRATEGY
        self._encoding_strategy: str = DEFAULT_ENCODING_STRATEGY
        self._normalize_features: bool = True
        self._scaler: str = DEFAULT_TABULAR_SCALER
        self._missingness_indicators: bool = False

    def reset(self) -> None:
        self._handle_missing_values = True
        self._imputation_strategy = DEFAULT_IMPUTATION_STRATEGY
        self._encoding_strategy = DEFAULT_ENCODING_STRATEGY
        self._normalize_features = True
        self._scaler = DEFAULT_TABULAR_SCALER
        self._missingness_indicators = False

    def get_available_methods(self) -> list[str]:
        methods: list[str] = []
        if self._category in _PREPROCESSING_CATEGORIES:
            methods += [
                "handle_missing_values",
                "imputation_strategy",
                "encoding_strategy",
                "normalize_features",
            ]
        elif self._category in _IMPUTATION_CATEGORIES:
            # Forecasting: the imputation pair only (L3a).
            methods += ["handle_missing_values", "imputation_strategy"]
        if self._category in _TABULAR_SCALER_CATEGORIES:
            methods.append("scaler")
        if self._category in _INDICATOR_CATEGORIES:
            methods.append("missingness_indicators")
        return methods

    def _supported(
        self, method: str, categories: tuple[str, ...] = _PREPROCESSING_CATEGORIES
    ) -> bool:
        if self._category not in categories:
            self._on_unsupported("_supported", 
                f"{method}: not supported for category '{self._category}'\n"
            )
            return False
        return True

    # --- Validators / setters (names mirror the facade's public methods) ---

    def handle_missing_values(self, value: object) -> None:
        if not self._supported(
            "handle_missing_values", categories=_IMPUTATION_CATEGORIES
        ):
            return
        if isinstance(value, bool):
            self._handle_missing_values = value
            self._on_valid("handle_missing_values")
        else:
            self._on_invalid("handle_missing_values", "handle_missing_values:Invalid type, must be a boolean\n")

    def imputation_strategy(self, value: object) -> None:
        if not self._supported(
            "imputation_strategy", categories=_IMPUTATION_CATEGORIES
        ):
            return
        if isinstance(value, str) and value.lower() in _SUPPORTED_IMPUTATION_STRATEGIES:
            self._imputation_strategy = value.lower()
            self._on_valid("imputation_strategy")
        else:
            self._on_invalid("imputation_strategy", 
                "imputation_strategy:Invalid value. Supported strategies are: "
                f"{list(_SUPPORTED_IMPUTATION_STRATEGIES)}\n"
            )

    def encoding_strategy(self, value: object) -> None:
        if not self._supported("encoding_strategy"):
            return
        if isinstance(value, str) and value.lower() in _SUPPORTED_ENCODINGS:
            self._encoding_strategy = value.lower()
            self._on_valid("encoding_strategy")
        else:
            self._on_invalid("encoding_strategy", 
                "encoding_strategy:Invalid value. Supported encodings are: "
                f"{list(_SUPPORTED_ENCODINGS)}\n"
            )

    def normalize_features(self, value: object) -> None:
        if not self._supported("normalize_features"):
            return
        if isinstance(value, bool):
            self._normalize_features = value
            self._on_valid("normalize_features")
        else:
            self._on_invalid("normalize_features", "normalize_features:Invalid type, must be a boolean\n")

    def missingness_indicators(self, value: object) -> None:
        # Narrower gate: only the TSC engine path emits indicator channels
        # (RFC 0003 L3b, engine#472). Default False — the channels grow the
        # model's data-derived input width, so they are strictly opt-in.
        if self._category not in _INDICATOR_CATEGORIES:
            self._on_unsupported("missingness_indicators", 
                f"missingness_indicators: not supported for category "
                f"'{self._category}'\n"
            )
            return
        if isinstance(value, bool):
            self._missingness_indicators = value
            self._on_valid("missingness_indicators")
        else:
            self._on_invalid("missingness_indicators", "missingness_indicators:Invalid type, must be a boolean\n")

    def scaler(self, value: object) -> None:
        # Narrower gate than the other knobs: TSC's scaler lives on DataShapeConfig.
        if self._category not in _TABULAR_SCALER_CATEGORIES:
            self._on_unsupported("scaler", 
                f"scaler: not supported for category '{self._category}'\n"
            )
            return
        # None resets to the tabular default (mirrors DataShapeConfig.scaler) — a
        # valid no-op, NOT an error, so it never poisons start() eligibility.
        if value is None:
            self._scaler = DEFAULT_TABULAR_SCALER
            self._on_valid("scaler")
            return
        # Scaler names are case-sensitive sklearn class names (e.g. StandardScaler).
        if isinstance(value, str) and value in _TABULAR_SCALERS:
            self._scaler = value
            self._on_valid("scaler")
        else:
            self._on_invalid("scaler", 
                f"scaler:Invalid scaler. Supported scalers are: {list(_TABULAR_SCALERS)}\n"
            )
