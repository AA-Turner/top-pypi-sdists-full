"""The one loader for a user's scikit-learn, lifelines or scikit-survival weights file.

It admits what training admits (``safe_unpickle``) and refuses the rest by name,
before any of it is imported or run.
"""

from __future__ import annotations

import os
import pickle
from typing import Any


class WeightsRefusedError(pickle.UnpicklingError):
    """The weights file holds something training does not load either: ``held``, the
    dotted name of what it is, when the file names one."""

    held: str | None = None


def load_fitted_weights(weights_path: str | os.PathLike[str]) -> Any:
    """The fitted model in a weights file (``.joblib``, else pickle).

    Raises :class:`WeightsRefusedError`, which names what the file holds, for
    anything training refuses, and what the load raises for a damaged file."""
    # numpy and joblib load on first use, never on ``import tracebloc``.
    from tracebloc.utils.safe_unpickle import UnlistedGlobalError, safe_ml_load

    path = os.fspath(weights_path)
    try:
        if os.path.splitext(path)[1].lower() == ".joblib":
            from tracebloc.utils.joblib_unpickler import OldJoblibError, load_joblib

            try:
                return load_joblib(path)
            except OldJoblibError as old:
                raise WeightsRefusedError(f"the weights file {old}") from old
        return safe_ml_load(path)
    except UnlistedGlobalError as refused:
        error = WeightsRefusedError(
            f"the weights file holds '{refused.held}', which training refuses to load "
            "too, so it was not run. Save only the libraries' own classes, or upload "
            "without weights if training is to fit the model"
        )
        error.held = refused.held
        raise error from refused
