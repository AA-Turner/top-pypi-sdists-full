"""An experiment: the record, and its status worked out from its runs."""

from .experiment import Experiment
from .status import (
    EXPERIMENT_STATUS_DESCRIPTION,
    EXPERIMENT_STATUS_WORDS,
    QUIET_COUNTS_DESCRIPTION,
    ExperimentStatus,
    get_experiment_status,
    get_experiment_status_word,
)
from .vocabulary import ExperimentOutcome, FieldSource, ParentVia

__all__ = [
    "EXPERIMENT_STATUS_DESCRIPTION",
    "EXPERIMENT_STATUS_WORDS",
    "QUIET_COUNTS_DESCRIPTION",
    "Experiment",
    "ExperimentOutcome",
    "ExperimentStatus",
    "FieldSource",
    "ParentVia",
    "get_experiment_status",
    "get_experiment_status_word",
]
