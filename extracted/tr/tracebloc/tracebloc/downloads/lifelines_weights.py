"""Load a downloaded lifelines coefficients file back into a lifelines fitter.

Which file a trained lifelines model downloads as depends on the run:

* trained on **two or more edges**, a Cox PH (Breslow baseline), Weibull AFT,
  log-normal AFT or log-logistic AFT model downloads as
  ``<experiment_key>.safetensors``: its coefficients, their variance matrix,
  the ``(parameter, covariate)`` names and, for Cox PH, the covariate means.
  :func:`load_lifelines_model` turns it back into a fitter;
* trained on **one edge** (or by an edge on an older engine), it downloads as a
  pickled fitter, ``.pkl``, as before. This module never opens a pickle.

What the loaded fitter can do:

* **Cox PH**: relative risk only, ``predict_partial_hazard`` and
  ``predict_log_partial_hazard``. The baseline hazard is fitted from one
  edge's own event times and is not in the file, so survival curves, the
  median and the expectation are not available.
* **AFT** (Weibull, log-normal, log-logistic): the model is fully parametric,
  so every prediction works: ``predict_median``, ``predict_expectation``,
  ``predict_percentile``, and ``predict_survival_function`` /
  ``predict_cumulative_hazard`` given explicit ``times``.

``params_``, ``variance_matrix_`` and ``standard_errors_`` are set; the fit's
summary statistics (``summary``, ``print_summary``, ``concordance_index_``)
and the training data are not in the file.

The file's format belongs to the training engine: it is read and checked by
``tracebloc.contracts.survival_payload``, the engine's own module vendored byte
for byte, and the fitter is rebuilt by that module's ``rebuild``, as the engine
rebuilds it on an edge.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import uuid
from typing import Any

# TODO(tracebloc/backend#9179): ``contracts.survival_payload`` is unannotated; the
# ignores on its calls go once it is held to strict mode.
from tracebloc.contracts import survival_payload
from tracebloc.exceptions import FrameworkNotInstalledError, LifelinesWeightsError
from tracebloc.utils.entry_point import missing_entry_point_message
from tracebloc.utils.errors import format_exception
from tracebloc.utils.safetensors_io import load_weights_with_envelope

#: The extra that installs everything :func:`load_lifelines_model` imports.
EXTRA = "lifelines"

#: The ``safetensors`` and ``lifelines`` modules the loader needs, by import name.
_REQUIRED_MODULES = ("safetensors", "lifelines")

#: The entry point a model file builds its model with, as the upload names it.
_ENTRY_POINT = "MyModel"

_NOT_COEFFICIENTS = (
    "{path} is not a lifelines coefficients file ({reason}). A lifelines model "
    "trained on two or more edges downloads as <experiment_key>.safetensors; one "
    "trained on a single edge downloads as a pickled fitter (.pkl), which this "
    "loader never opens: unpickle it only if you trust where it came from."
)


def _require_modules() -> None:
    for name in _REQUIRED_MODULES:
        try:
            importlib.import_module(name)
        except ImportError:
            raise FrameworkNotInstalledError(
                f"'{name}' is not installed (required to load a lifelines "
                f"coefficients file).\n\nInstall it with:\n"
                f"    pip install 'tracebloc[{EXTRA}]'"
            ) from None


def _model_from_file(path: str) -> object:
    """``MyModel()`` of the model file at ``path``: the downloaded ``.py``."""
    spec = importlib.util.spec_from_file_location(
        f"tracebloc_lifelines_model_{uuid.uuid4().hex}", path
    )
    if spec is None or spec.loader is None:
        raise LifelinesWeightsError(f"{path} is not a Python model file.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    entry = getattr(module, _ENTRY_POINT, None)
    if not callable(entry):
        raise LifelinesWeightsError(missing_entry_point_message(path))
    return entry()


def _read(weights_path: str | os.PathLike[str]) -> survival_payload.SurvivalCoefficients:
    """The validated coefficients in ``weights_path``."""
    from safetensors import SafetensorError

    try:
        tensors, envelope = load_weights_with_envelope(os.fspath(weights_path))
    except (SafetensorError, ValueError) as error:
        raise LifelinesWeightsError(
            _NOT_COEFFICIENTS.format(path=weights_path, reason=format_exception(error))
        ) from error
    try:
        return survival_payload.from_wire(tensors, envelope)  # pyright: ignore[reportUnknownMemberType]
    except ValueError as error:
        raise LifelinesWeightsError(
            _NOT_COEFFICIENTS.format(path=weights_path, reason=format_exception(error))
        ) from error


def load_lifelines_model(weights_path: str | os.PathLike[str], model: object) -> Any:
    """A lifelines fitter that predicts from a downloaded coefficients file.

    Args:
        weights_path: the downloaded ``<experiment_key>.safetensors``.
        model: the model's lifelines fitter, fitted or not (it is copied, never
            modified), e.g. ``CoxPHFitter()``; or the path to the downloaded
            model ``.py``, whose ``MyModel()`` builds it. A model file is run
            as Python, so pass only one you trust.

    Returns:
        A new fitter of the file's estimator, carrying its coefficients. See the
        module docstring for what it predicts: relative risk for Cox PH, every
        prediction for an AFT model.

    Raises:
        LifelinesWeightsError: the file is not a lifelines coefficients file
            this SDK reads (a single-edge ``.pkl`` included; nothing is
            unpickled), or ``model`` is not a fitter of the file's estimator.
        FrameworkNotInstalledError: ``lifelines`` or ``safetensors`` is
            missing; ``pip install 'tracebloc[lifelines]'`` installs both.
    """
    _require_modules()
    if isinstance(model, (str, os.PathLike)):
        model = _model_from_file(os.fspath(model))
    coefficients = _read(weights_path)
    try:
        return survival_payload.rebuild(model, coefficients)  # pyright: ignore[reportUnknownMemberType]
    except ValueError as error:
        raise LifelinesWeightsError(
            f"{weights_path} holds a {coefficients.estimator}; it cannot be "
            f"loaded into the model given: {format_exception(error)}"
        ) from error
