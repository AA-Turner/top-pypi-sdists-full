"""Whether a pickled weights file holds the declared model, fitted.

scikit-learn, lifelines and scikit-survival weights are the whole fitted
estimator, so unpickling proves nothing about it: a dict, an unfitted model or
another estimator loads just as well. ``weights_mismatch`` compares what was
unpickled with the model ``MyModel()`` builds. Raw-mode models are not checked
here: the link judges their fitted weights against the dataset (``raw_mode``).
"""

import sys
from typing import Any, cast

from tracebloc.convert.families.tabular import FRAMEWORK_OF_ROOT
from tracebloc.utils.constants import LIFELINES_FRAMEWORK, SCIKIT_SURVIVAL_FRAMEWORK
from tracebloc.validation.sklearn_checks import final_estimator


def _root(cls: type) -> str:
    return cls.__module__.split(".", 1)[0]


def _from_library(cls: type) -> bool:
    return _root(cls) in FRAMEWORK_OF_ROOT


def _library_class(estimator: object) -> type | None:
    """The estimator's own class, or for a class the user wrote the nearest
    library class it extends: the check builds the model from a renamed copy of
    the user's file, so their own class is never the one the pickle names. A
    class that extends none is its ``_model``, the fitter a survival wrapper's
    weights are saved as."""
    for held in (estimator, getattr(estimator, "_model", None)):
        for cls in type(held).__mro__:
            if _from_library(cls):
                return cls
    return None


def _same_estimator(fitted: object, declared: object) -> bool:
    ours, theirs = _library_class(fitted), _library_class(declared)
    if ours is None or theirs is None or _root(ours) != "lifelines":
        return ours is theirs
    # A trained ``CoxPHFitter`` is saved as the inner fitter it delegates to,
    # another class of the same module; lifelines keeps one fitter a module.
    return ours.__module__ == theirs.__module__


def _is_trained_booster(content: object, declared: object) -> bool:
    """Whether ``content`` is the dict training saves an XGBoost or LightGBM
    model as, for the declared class. A class the library does not name is the
    user's own, which the check knows under another name."""
    if not isinstance(content, dict):
        return False
    saved, library = cast("dict[str, Any]", content), _library_class(declared)
    if library is None or not saved.get("_native_format") or not saved.get("_booster_bytes"):
        return False
    name = str(saved.get("_class"))
    exported = hasattr(sys.modules.get(_root(library)), name)
    return saved.get("_framework") == _root(library) and (name == library.__name__ or not exported)


def _trained_models(fitted: Any, declared: Any) -> list[Any]:
    """The fitted models to compare: ``fitted``, or each site's model in the
    ``Voting*`` that averaging merges models without averageable parameters into."""
    voting = ("VotingClassifier", "VotingRegressor")
    if type(fitted).__name__ in voting and type(declared).__name__ not in voting:
        return list(getattr(fitted, "estimators_", None) or [fitted])
    return [fitted]


def _is_unfitted(estimator: Any, framework: str) -> bool:
    """True only when the library can tell. A class with a ``fit`` of its own may
    keep its state anywhere, so it is unfitted only by its own
    ``__sklearn_is_fitted__``."""
    fit_owner = next((cls for cls in type(estimator).__mro__ if "fit" in vars(cls)), None)
    library_fit = fit_owner is not None and _from_library(fit_owner)
    if not library_fit and not hasattr(estimator, "__sklearn_is_fitted__"):
        return False
    if framework == LIFELINES_FRAMEWORK:
        # ``CoxPHFitter`` delegates ``params_`` to an inner fitter, so it is not
        # in ``vars``; the fitters without ``params_`` set another public ``*_``.
        state = cast("dict[str, Any]", vars(estimator))
        return not hasattr(estimator, "params_") and not any(
            name.endswith("_") and not name.startswith("_") for name in state
        )
    from sklearn.exceptions import NotFittedError  # pyright: ignore[reportMissingTypeStubs]
    from sklearn.utils.validation import check_is_fitted  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

    try:
        check_is_fitted(estimator)
    except NotFittedError:
        return True
    except (AttributeError, TypeError):  # no scikit-learn estimator: it cannot tell
        return False
    return False


def _fitted_features(estimator: Any) -> int | None:
    """How many features the estimator was fitted on, when it says."""
    try:
        # An unpickled CatBoost reports ``n_features_in_`` 0 and keeps the names.
        count = estimator.n_features_in_ or len(estimator.feature_names_)
        return int(count) or None
    except (AttributeError, TypeError, ValueError):
        return None


def _accepted_features(declared: Any, framework: str) -> tuple[int, ...]:
    """The fitted feature counts a declared ``num_feature_points`` allows; empty
    when it allows any."""
    if framework == LIFELINES_FRAMEWORK or not declared:
        # A lifelines fitter takes whatever covariates it is given, and the link
        # compares no column count for one: the declared number is no width.
        return ()
    count = int(declared)
    if framework == SCIKIT_SURVIVAL_FRAMEWORK:
        # The link matches a count that includes the dataset's ``time`` column,
        # which training takes out of the features.
        return (count, count - 1)
    return (count,)


def weights_mismatch(
    fitted: Any, declared: Any, framework: str, num_feature_points: Any
) -> str | None:
    """Why ``fitted`` (the unpickled weights) is not the ``declared`` model
    fitted on ``num_feature_points`` features, or ``None`` when it is. The files
    the platform saves a trained model as pass too, so training can go on from one."""
    if _is_trained_booster(fitted, declared):
        return None
    reasons = (
        _mismatch(model, declared, framework, num_feature_points)
        for model in _trained_models(fitted, declared)
    )
    return next((reason for reason in reasons if reason), None)


def _mismatch(fitted: Any, declared: Any, framework: str, num_feature_points: Any) -> str | None:
    built = type(declared).__name__
    if not callable(getattr(fitted, "fit", None)) or isinstance(fitted, type):
        return (
            f"the weights file holds a {type(fitted).__name__}, not a fitted {built}. "
            f"Save the fitted model object itself."
        )
    if not _same_estimator(fitted, declared):
        return (
            f"the weights file holds a {type(fitted).__name__}, but the model file "
            f"builds a {built}. Save the weights of the model the file builds."
        )
    # A search may have picked another final step than the one it was built with.
    if not hasattr(fitted, "best_estimator_"):
        inner_built = final_estimator(declared)
        # A merged ``Pipeline`` ends in the ``Voting*`` of each site's last step.
        for inner in _trained_models(final_estimator(fitted), inner_built):
            if _same_estimator(inner, inner_built):
                continue
            return (
                f"the {built} in the weights file ends in a {type(inner).__name__}, but "
                f"the model file's ends in a {type(inner_built).__name__}. Save the "
                f"weights of the model the file builds."
            )
    if _is_unfitted(fitted, framework):
        return f"the {built} in the weights file is not fitted. Fit it, then save it again."
    features = _fitted_features(fitted)
    accepted = _accepted_features(num_feature_points, framework)
    if features is not None and accepted and features not in accepted:
        return (
            f"the {built} in the weights file was fitted on {features} features, but the "
            f"model file declares num_feature_points = {num_feature_points}."
        )
    return None
