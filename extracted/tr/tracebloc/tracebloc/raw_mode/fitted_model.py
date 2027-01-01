"""The fitted raw-mode model: its uploaded weights, loaded as training loads them,
or a named refusal."""

from __future__ import annotations

import os
from typing import Any

from ..exceptions import RawModeCheckError

from ..utils.errors import format_exception
from ..utils.pickled_weights import load_fitted_weights

#: The ``User`` a link checks with. Raw mode reads it through its name-mangled
#: attributes (``user._User__category``), which no type declares.
LinkUser = Any

#: A fitted estimator unpickled from the user's weights: any library's.
FittedModel = Any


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


def load_or_refuse(weights_path: str) -> FittedModel:
    """The fitted model in the weights file; a failure is a named refusal, never a pass."""
    try:
        return load_fitted_weights(weights_path)
    except Exception as error:
        raise RawModeCheckError(
            f"Could not load the fitted model from its weights: "
            f"{format_exception(error)}"
        ) from error

