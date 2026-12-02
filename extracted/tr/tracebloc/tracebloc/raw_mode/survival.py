"""Raw mode for time-to-event: lifelines and scikit-survival (backend#5679).

The time-to-event half of :mod:`tracebloc.raw_mode` (RFC-0243 D9). The engine
(tracebloc/tracebloc-engine#1755) gives such a model a pandas DataFrame of the
survival feature columns: every column except ``time`` (the duration),
``label`` (the event) and the platform's bookkeeping columns, by name, in schema
order, raw. It reads one risk score per row (lifelines: ``predict_partial_hazard``,
else ``predict_expectation``, else ``predict``; scikit-survival: ``predict``).

The fitted model is in the pickled weights, so its covariates are read here:

* scikit-survival estimators and sklearn ``Pipeline``\\ s ending in one:
  ``feature_names_in_``;
* lifelines regression fitters: the columns their covariate mappings read
  (``regressors``: column lists less lifelines' own ``Intercept``, the
  variables a formula requires) and their ``strata``;
* a wrapper class from the model file (lifelines has no ``Pipeline``): the
  input columns of the preparation it holds (a fitted transformer's
  ``feature_names_in_``), else of the estimator or fitter it holds.

Refused by name: a covariate that is not a feature column, the duration or the
event used as one, a model that names no covariates (fitted on an array, or a
fitter with none), and a model with no risk-score method the engine reads.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any, cast

from ..exceptions import RawModeCheckError
from .declaration import CONTRACT_HEADER
from .fitted_model import FittedModel, LinkUser, load_beside, load_or_refuse, require_fitted_weights
from .schema import LABEL_COLUMN, dataset_schema
from .sklearn_check import model_feature_names

#: The duration column of a time-to-event table (the engine's ``_TIME_COLUMN``).
TIME_COLUMN = "time"

#: The engine's survival bookkeeping columns (``survival_pipeline.IGNORE_COLUMNS``),
#: which never reach a survival model. Not the tabular set: ``data_intent`` and
#: ``ingestor_id`` are not in it, so the engine passes them as features.
SURVIVAL_EXCLUDED = frozenset(
    {
        "pass_fg",
        "reason",
        "id",
        "created_at",
        "updated_at",
        "status",
        "data_id",
        "filename",
        "extension",
        "annotation",
    }
)

#: The constant column lifelines adds itself for a fitter with an intercept.
LIFELINES_INTERCEPT = "Intercept"

#: The risk-score methods the engine reads, in its order.
RISK_METHODS = ("predict_partial_hazard", "predict_expectation", "predict")

_NO_COVARIATES = (
    "The model names no covariate columns, and the platform passes the dataset's "
    "feature columns by name. Fit it on a pandas DataFrame of those columns (a "
    "scikit-survival Pipeline, or a lifelines fitter on a DataFrame) and save its "
    "weights again."
)


def _unique(names: Iterable[str]) -> list[str]:
    seen: list[str] = []
    for name in names:
        if name not in seen:
            seen.append(name)
    return seen


def lifelines_covariates(fitter: FittedModel) -> list[str] | None:
    """The columns a fitted lifelines regression fitter reads, or ``None``."""
    regressors = getattr(fitter, "regressors", None)
    mappings = getattr(regressors, "mappings", None)
    if not isinstance(mappings, dict):
        return None
    names: list[str] = []
    transform: Any
    for transform in cast("dict[str, Any]", mappings).values():
        required = getattr(transform, "required_variables", None)
        if required is not None:  # a formula: the variables it reads
            names.extend(sorted(str(name) for name in required))
        elif isinstance(transform, (list, tuple)):
            columns = cast("Sequence[Any]", transform)
            names.extend(
                str(name)
                for name in columns
                if not (
                    name == LIFELINES_INTERCEPT
                    and getattr(regressors, "force_intercept", False)
                )
            )
    strata = getattr(fitter, "strata", None)
    if strata is not None:
        names.extend([strata] if isinstance(strata, str) else [str(s) for s in strata])
    return _unique(names)


def _held(model: FittedModel) -> list[Any]:
    """The objects a wrapper class holds as its own attributes."""
    try:
        held = cast("dict[str, Any]", vars(model))
        return [value for value in held.values() if value is not model]
    except TypeError:  # no __dict__
        return []


def survival_covariates(model: FittedModel) -> list[str] | None:
    """The columns the fitted survival model reads, or ``None`` when it names none."""
    names = model_feature_names(model)
    if names is not None:
        return names
    names = lifelines_covariates(model)
    if names is not None:
        return names
    held = _held(model)
    preparations = [
        model_feature_names(part)
        for part in held
        if callable(getattr(part, "transform", None))
    ]
    for group in (
        preparations,
        [model_feature_names(part) for part in held],
        [lifelines_covariates(part) for part in held],
    ):
        found = [names for names in group if names is not None]
        if found:
            return _unique(name for names in found for name in names)
    return None


def check_survival_model(model: FittedModel, *, features: Sequence[str]) -> str:
    """Check a fitted survival model against the dataset's feature columns;
    return its input contract. Raises :class:`RawModeCheckError`."""
    names = survival_covariates(model)
    if not names:
        raise RawModeCheckError(_NO_COVARIATES)
    targets = [name for name in names if name in (TIME_COLUMN, LABEL_COLUMN)]
    if targets:
        raise RawModeCheckError(
            f"The model uses {targets} as covariate(s): the duration ('time') and "
            "the event ('label') are what it predicts, and never reach its input."
        )
    missing = [name for name in names if name not in features]
    if missing:
        raise RawModeCheckError(
            f"The model reads {len(missing)} column(s) this dataset does not "
            f"have: {missing}. A model that brings its own data preparation "
            f"receives the dataset's feature columns by name: {list(features)}."
        )
    risk = [method for method in RISK_METHODS if callable(getattr(model, method, None))]
    if not risk:
        raise RawModeCheckError(
            f"The model has none of {list(RISK_METHODS)}, so the platform cannot "
            "read a risk score from it."
        )
    unused = [column for column in features if column not in names]
    return "\n".join(
        [
            CONTRACT_HEADER,
            f"  input : a pandas DataFrame of the dataset's {len(features)} feature "
            f"column(s), by name, in this order: {list(features)}",
            "          raw dtypes, categoricals as strings, missing values as NaN; "
            "the duration ('time') and the event ('label') are never in it",
            f"  model : reads {len(names)} of them"
            + (f", ignores {unused}" if unused else ""),
            f"  output: a risk score per row, higher = earlier event (read through "
            f"{risk[0]})",
        ]
    )


def survival_input_contract(user: LinkUser, dataset_id: str) -> tuple[str, FittedModel]:
    """``raw_mode_input_contract``'s time-to-event step: the checked input
    contract and the fitted model it was checked on."""
    weights_path = require_fitted_weights(user)
    model = load_or_refuse(load_beside(user._User__model_file_path), weights_path)
    schema = dataset_schema(user._User__client, dataset_id, excluded=SURVIVAL_EXCLUDED)
    features = [c for c in schema if c not in (TIME_COLUMN, LABEL_COLUMN)]
    if not features:
        raise RawModeCheckError(
            f"Dataset '{dataset_id}''s schema names no feature column besides "
            "'time' and 'label', so the model cannot be checked against it."
        )
    return check_survival_model(model, features=features), model
