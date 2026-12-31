"""What the tabular family reads of a fitted estimator's parts: the model inside a
scikit-learn wrapper, and the part whose parameter has no source."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.validation.sklearn_checks import final_estimator


class UnwritableError(Exception):
    """A parameter value the template cannot write as source."""

    #: The innermost estimator that takes the value, and the parameter it is.
    holder: tuple[str, str] | None = None

    def refusal(self, estimator: str) -> ConversionRefusedError:
        """The refusal naming the holder, a step of the model ``estimator`` ends."""
        holder, parameter = self.holder or (estimator, "itself")
        without = "" if holder == estimator else f", or take {holder} out,"
        return ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{holder} holds a {type(self.args[0]).__name__} parameter ({parameter}) "
            f"that cannot be written into the model file; set it to a plain "
            f"value{without} and fit again",
        )


def terminal_of(model: object) -> object:
    """The estimator that predicts, inside every wrapper the upload unwraps."""
    return final_estimator(model) if hasattr(model, "fit") else model


def _is_search(model: object) -> bool:
    """A scikit-learn hyper-parameter search. ``cv_results_`` does not tell one:
    ``RidgeCV`` and ``RFECV`` have it too."""
    return type(model).__module__.startswith("sklearn.model_selection._search")


def chosen_by(model: Any) -> Any:
    """A fitted search as the model it chose, which is what it predicts with."""
    while _is_search(model) and hasattr(model, "cv_results_"):
        if not hasattr(model, "best_estimator_"):
            raise ConversionRefusedError(
                RefusalCause.MISSING_PART,
                f"{type(model).__name__} was fitted with refit=False, so it holds no "
                f"fitted model; fit it with refit=True",
            )
        model = model.best_estimator_
    return model


def multi_output(parts: Iterable[object]) -> str | None:
    """The wrapper among ``parts`` that needs several targets; a task has one."""
    names = (type(p).__name__ for p in parts if type(p).__module__ == "sklearn.multioutput")
    return next(names, None)


def refuse_inner_search(parts: Iterable[object]) -> None:
    """Refuse a search held inside the model: fitted in training, its results are
    arrays the training loader does not admit."""
    name = next((type(part).__name__ for part in parts if _is_search(part)), None)
    if name is None:
        return
    raise ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"the model holds a {name} inside it, which training cannot load; put the "
        f"estimator it chose (its best_estimator_) in its place and fit again",
    )


def prepares_columns(model: Any, parts: Iterable[object]) -> bool:
    """Whether ``model`` runs a ``Pipeline``'s steps on the columns it was fitted on."""
    if terminal_of(model) is model or getattr(model, "feature_names_in_", None) is None:
        return False
    return any(type(part).__name__ == "Pipeline" for part in parts)
