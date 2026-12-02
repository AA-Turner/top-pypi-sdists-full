"""The fitted raw-mode model: its uploaded weights, unpickled beside the model
file, or a named refusal."""

from __future__ import annotations

import os
import pickle
import sys
import zipfile
from collections.abc import Callable
from typing import Any

from ..exceptions import RawModeCheckError

from ..utils.errors import format_exception

#: The ``User`` a link checks with. Raw mode reads it through its name-mangled
#: attributes (``user._User__category``), which no type declares.
LinkUser = Any

#: A fitted estimator unpickled from the user's weights: any library's.
FittedModel = Any


def load_fitted_model(weights_path: str) -> FittedModel:
    """The fitted estimator in the weights file (``.joblib``, else pickle)."""
    if os.path.splitext(weights_path)[1].lower() == ".joblib":
        # joblib ships no type stubs.
        import joblib  # pyright: ignore[reportMissingTypeStubs]

        return joblib.load(weights_path)  # pyright: ignore[reportUnknownMemberType]
    # The user's own weights file, which upload_model already unpickles in this
    # process (``Model.validate_model_file``): no new trust boundary.
    with open(weights_path, "rb") as file:
        return pickle.load(file)  # nosec B301



def load_beside(model_file_path: str | None) -> Callable[[str], FittedModel]:
    """``load_fitted_model`` with the model file's folder importable, so a class
    pickled from that file unpickles; a zip model is importable as the archive
    itself. The entry goes to the FRONT of ``sys.path`` for the load only, so a
    folder already on the path (a notebook's own) cannot win with a same-named
    module, and comes out after. Modules imported from those entries are dropped
    after the load, so a later model reads its own. Every raw pair that unpickles
    a fitted model loads through this."""
    if not model_file_path:
        entries = []
    elif zipfile.is_zipfile(model_file_path):
        entries = [os.path.abspath(model_file_path)]
    else:
        entries = [os.path.dirname(os.path.abspath(model_file_path))]

    def load(weights_path: str) -> FittedModel:
        before = set(sys.modules)
        sys.path[:0] = entries
        try:
            return load_fitted_model(weights_path)
        finally:
            for entry in entries:
                sys.path.remove(entry)  # the first copy: the one put in front
            for name in set(sys.modules) - before:
                origin = getattr(sys.modules.get(name), "__file__", None)
                if origin and any(
                    os.path.abspath(origin).startswith(entry + os.sep)
                    for entry in entries
                ):
                    sys.modules.pop(name, None)

    return load



def require_fitted_weights(user: LinkUser) -> str:
    """The uploaded weights file of a model scored as fitted, or a named
    refusal when there is none."""
    weights_path = user._User__weights_file_path
    if not user._User__weights or not weights_path or not os.path.isfile(weights_path):
        raise RawModeCheckError(
            "A model that brings its own data preparation is scored as fitted: "
            "upload it with its fitted weights (weights=True, e.g. "
            "<model>_weights.pkl)."
        )
    return weights_path



def load_or_refuse(load: Callable[[str], FittedModel], weights_path: str) -> FittedModel:
    """``load(weights_path)``; a failure is a named refusal, never a pass."""
    try:
        return load(weights_path)
    except Exception as error:
        raise RawModeCheckError(
            f"Could not load the fitted model from its weights: "
            f"{format_exception(error)}"
        ) from error

