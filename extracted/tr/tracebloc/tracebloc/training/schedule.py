"""The cycles and epochs a new training plan starts with.

One row per task, read by :class:`~tracebloc.training.plan.TrainingPlan` and by
the settings cell :func:`tracebloc.notebook.render` returns, so a model starts
with the same schedule from a notebook and from the web app.
"""

from __future__ import annotations

from typing import NamedTuple

from tracebloc.utils.constants import (
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    SKLEARN_FRAMEWORK,
    TaskCategory,
)

#: Frameworks whose model trains in one fit: one cycle of one epoch, always.
SINGLE_PASS_FRAMEWORKS = (
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
)


class Schedule(NamedTuple):
    """``cycles`` rounds of averaging, each after ``epochs`` local epochs."""

    cycles: int
    epochs: int


_SINGLE_PASS = Schedule(cycles=1, epochs=1)

#: One local epoch per cycle everywhere: plain averaging (``fedavg``) suits it.
_BY_CATEGORY: dict[str, Schedule] = {
    TaskCategory.IMAGE_CLASSIFICATION: Schedule(20, 1),
    TaskCategory.OBJECT_DETECTION: Schedule(20, 1),
    TaskCategory.SEMANTIC_SEGMENTATION: Schedule(20, 1),
    TaskCategory.KEYPOINT_DETECTION: Schedule(20, 1),
    TaskCategory.TEXT_CLASSIFICATION: Schedule(8, 1),
    TaskCategory.SENTENCE_PAIR_CLASSIFICATION: Schedule(8, 1),
    TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION: Schedule(8, 1),
    TaskCategory.TEXT_REGRESSION: Schedule(8, 1),
    TaskCategory.TOKEN_CLASSIFICATION: Schedule(8, 1),
    TaskCategory.EMBEDDINGS: Schedule(8, 1),
    TaskCategory.CAUSAL_LANGUAGE_MODELING: Schedule(5, 1),
    TaskCategory.SEQ2SEQ: Schedule(5, 1),
    TaskCategory.MASKED_LANGUAGE_MODELING: Schedule(5, 1),
    TaskCategory.TABULAR_CLASSIFICATION: Schedule(15, 1),
    TaskCategory.TABULAR_REGRESSION: Schedule(15, 1),
    TaskCategory.TIME_SERIES_CLASSIFICATION: Schedule(15, 1),
    TaskCategory.TIME_SERIES_FORECASTING: Schedule(15, 1),
    TaskCategory.TIME_TO_EVENT_PREDICTION: Schedule(1, 1),
}


def default_schedule(framework: str, category: str | None) -> Schedule:
    """The schedule a new ``(framework, category)`` plan starts with.

    A plan built without a category, which no link does, gets the single pass.
    """
    if framework in SINGLE_PASS_FRAMEWORKS or category is None:
        return _SINGLE_PASS
    return _BY_CATEGORY[category]
