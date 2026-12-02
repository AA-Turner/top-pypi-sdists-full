"""The scikit-learn tabular pair's check: the fitted model's input columns and
classes against the dataset (scikit-learn, xgboost, lightgbm)."""

from __future__ import annotations

from collections.abc import Sequence

from ..exceptions import RawModeCheckError
from ..utils.constants import TABULAR_CLASSIFICATION
from .classes import foreign_classes
from .declaration import CONTRACT_HEADER
from .fitted_model import FittedModel


_FIT_ON_A_DATAFRAME = (
    "The model was fitted on an array, so it names no input columns, and the "
    "platform passes the dataset's columns by name. Fit it on a pandas "
    "DataFrame of the dataset's columns (e.g. a Pipeline whose ColumnTransformer "
    "selects them by name) and save its weights again."
)



def model_feature_names(model: FittedModel) -> list[str] | None:
    """The column names the model was fitted on, or ``None`` when it names none.

    ``feature_names_in_`` (scikit-learn estimators and Pipelines, xgboost 1.6+,
    lightgbm 4+), else xgboost's booster names, else lightgbm's
    ``feature_name_``. lightgbm names an array's columns ``Column_0`` ...; those
    are no names at all.
    """
    readers = (
        lambda: model.feature_names_in_,
        lambda: model.get_booster().feature_names,
        lambda: model.feature_name_,
    )
    names = None
    for read in readers:
        try:
            names = read()
        except Exception:  # noqa: BLE001 - the user's estimator, whatever its library
            names = None
        if names is not None:
            break
    if names is None:
        return None
    names = [str(name) for name in names]
    if type(model).__module__.startswith("lightgbm") and names == [
        f"Column_{index}" for index in range(len(names))
    ]:
        return None
    return names



def check_raw_model(
    model: FittedModel, *, columns: Sequence[str], category: str, dataset_classes: Sequence[object]
) -> str:
    """Check a fitted raw-mode model against the dataset; return its input
    contract as text. Raises :class:`RawModeCheckError` with a named reason.

    ``columns`` are the dataset's non-label columns in schema order;
    ``dataset_classes`` the use case's class names (classification).
    """
    names = model_feature_names(model)
    if names is None:
        raise RawModeCheckError(_FIT_ON_A_DATAFRAME)
    missing = [name for name in names if name not in columns]
    if missing:
        raise RawModeCheckError(
            f"The model reads {len(missing)} column(s) this dataset does not "
            f"have: {missing}. A model that brings its own data preparation "
            f"receives the dataset's columns by name: {list(columns)}."
        )
    if category == TABULAR_CLASSIFICATION:
        model_classes = getattr(model, "classes_", None)
        if model_classes is None:
            raise RawModeCheckError(
                "The model names no classes (classes_): fit it on the dataset's "
                "labels and save its weights again."
            )
        foreign = foreign_classes(list(model_classes), dataset_classes)
        if foreign:
            raise RawModeCheckError(
                f"The model predicts class(es) {foreign} that are not among this "
                f"dataset's classes {[str(c) for c in dataset_classes]}."
            )
        output = (
            "class names (the dataset's labels) or class indices; "
            "predict_proba columns follow the model's classes_"
        )
    else:
        output = "the target in its original units"
    unused = [column for column in columns if column not in names]
    lines = [
        CONTRACT_HEADER,
        f"  input : a pandas DataFrame of the dataset's {len(columns)} non-label "
        f"column(s), by name, in this order: {list(columns)}",
        "          raw dtypes, categoricals as strings, missing values as NaN; "
        "the label is never in it",
        f"  model : reads {len(names)} of them" + (f", ignores {unused}" if unused else ""),
        f"  output: {output}",
    ]
    return "\n".join(lines)

