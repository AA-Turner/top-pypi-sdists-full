"""The (category, framework) pairs the engine runs in raw mode."""

from __future__ import annotations

from ..utils.constants import (
    LIFELINES_FRAMEWORK,
    PYTORCH_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    SKLEARN_FRAMEWORK,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
)


#: The (category, framework) pairs the engine runs in raw mode
#: (tracebloc-engine#1639 sklearn tabular, #1758 PyTorch tabular, #1756 time
#: series, #1755 time-to-event; backend ``experiments/services/raw_mode.py``).
SKLEARN_TABULAR = frozenset(
    {
        (TABULAR_CLASSIFICATION, SKLEARN_FRAMEWORK),
        (TABULAR_REGRESSION, SKLEARN_FRAMEWORK),
    }
)


TORCH_TABULAR = frozenset(
    {
        (TABULAR_CLASSIFICATION, PYTORCH_FRAMEWORK),
        (TABULAR_REGRESSION, PYTORCH_FRAMEWORK),
    }
)


TORCH_SERIES = frozenset(
    {
        (TIME_SERIES_CLASSIFICATION, PYTORCH_FRAMEWORK),
        (TIME_SERIES_FORECASTING, PYTORCH_FRAMEWORK),
    }
)


SURVIVAL = frozenset(
    {
        (TIME_TO_EVENT_PREDICTION, LIFELINES_FRAMEWORK),
        (TIME_TO_EVENT_PREDICTION, SCIKIT_SURVIVAL_FRAMEWORK),
    }
)


RAW_MODE_CHECKED = SKLEARN_TABULAR | TORCH_TABULAR | TORCH_SERIES | SURVIVAL

