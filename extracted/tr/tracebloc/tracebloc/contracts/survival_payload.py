"""The slim survival payload: a fitted lifelines model as numbers (backend#1699).

WHAT CROSSES THE WIRE. A lifelines Cox PH or AFT model of a run on two or more
edges travels between an edge and the averaging service as its coefficients and
nothing else, in a SafeTensors container (RFC 0004) written by each repo's own
``safetensors_io``. A single-edge run keeps the pickled fitter both ways, so its
downloadable model keeps its baseline hazard; the engine's
``core.weights.sklearn._uploads_survival_payload`` decides.

  envelope (RFC 0004 §4)  framework="lifelines", layout="named",
                          producer="engine" (edge upload) | "averaging" (aggregate)
  envelope, this schema   survival_payload="1"   the schema version, and the marker
                          estimator              a key of :data:`ESTIMATORS`
                          param_index            [[parameter, covariate], ...],
                                                 one pair per coefficient, in order
                          combiner               aggregate only: how it was merged
  tensors (float64)       params                 (k,)   the coefficient vector
                          variance_matrix        (k, k) its variance matrix
                          norm_mean              (k,)   Cox only: the covariate
                                                 means predictions are centred on

The pickled fitted object it replaces needed ``builtins.getattr`` and
``functools.partial`` to load an AFT fitter, which neither SEC-03 unpickler may
admit, and it carried the edge's training durations and events. Nothing here
unpickles anything, and neither repo's allowlist grows for it.

WHO OWNS IT. tracebloc-engine, because the edge is the producer the averaging
service must parse: the untrusted bytes are the engine's upload. averaging-service
holds a byte-identical copy of this module and of ``fixtures/survival_payload/``
at the same paths, imports the copy at runtime, and ``SHARED`` in
``scripts/check_safe_unpickle_mirror.py`` fails CI in either repo when a byte
differs. Change it here first, then carry it on a branch of the same name.

THE GOLDEN. ``fixtures/survival_payload/manifest.json`` states each case's
envelope fields and tensors; the ``.safetensors`` beside it are that manifest
written by ``safetensors_io``. Each repo's tests read every blob back to its
manifest case and re-emit every case byte for byte with its own writer.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import (
    Any,
    Final,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    TypeGuard,
    TypeVar,
    Union,
)

import numpy as np
import numpy.typing as npt

SCHEMA_KEY: Final = "survival_payload"
SCHEMA_VERSION: Final = "1"
ESTIMATOR_KEY: Final = "estimator"
PARAM_INDEX_KEY: Final = "param_index"
COMBINER_KEY: Final = "combiner"

FRAMEWORK: Final = "lifelines"
LAYOUT: Final = "named"

PARAMS: Final = "params"
VARIANCE: Final = "variance_matrix"
NORM_MEAN: Final = "norm_mean"

COX: Final = "CoxPHFitter"

#: Each estimator the payload carries -> its lifelines parameter names, in the
#: order its ``params_`` lists them. Cox PH is the Breslow-baseline fitter only:
#: a spline or piecewise baseline is fitted structure, not a coefficient.
ESTIMATORS: Final[dict[str, Tuple[str, ...]]] = {
    COX: ("beta_",),
    "WeibullAFTFitter": ("lambda_", "rho_"),
    "LogNormalAFTFitter": ("mu_", "sigma_"),
    "LogLogisticAFTFitter": ("alpha_", "beta_"),
}

INVERSE_VARIANCE: Final = "inverse_variance"
SAMPLE_COUNT: Final = "sample_count"
COMBINERS: Final = (INVERSE_VARIANCE, SAMPLE_COUNT)

_INTERCEPT: Final = "Intercept"

GOLDEN_DIR: Final = Path(__file__).resolve().parent / "fixtures" / "survival_payload"

FloatArray = npt.NDArray[np.float64]
#: ``[(parameter, covariate), ...]``, one pair per coefficient, in order.
ParamIndex = Tuple[Tuple[str, str], ...]
#: The envelope fields :func:`to_wire` adds: strings, and ``param_index``.
WireMetadata = dict[str, Union[str, list[list[str]]]]

_Fitter = TypeVar("_Fitter")


def _is_list_or_tuple(value: object) -> TypeGuard[Sequence[object]]:
    return isinstance(value, (list, tuple))


def _is_mapping(value: object) -> TypeGuard[Mapping[str, object]]:
    return isinstance(value, Mapping)


def _float64(name: str, value: object) -> FloatArray:
    """A read-only float64 copy; its shape is checked by the caller."""
    array = np.asarray(value)
    if array.dtype != np.float64:
        raise ValueError(
            f"survival payload {name!r} must be a float64 array, got {array.dtype}"
        )
    copied = np.array(array, dtype=np.float64, copy=True)
    copied.setflags(write=False)
    return copied


def _pair(entry: object) -> Optional[Tuple[str, str]]:
    """``entry`` as a ``(parameter, covariate)`` pair of non-empty strings."""
    if not _is_list_or_tuple(entry) or len(entry) != 2:
        return None
    parameter, covariate = entry
    if not (isinstance(parameter, str) and parameter):
        return None
    if not (isinstance(covariate, str) and covariate):
        return None
    return parameter, covariate


def _param_index(raw: object) -> ParamIndex:
    if not _is_list_or_tuple(raw):
        raise ValueError(f"survival payload param_index {raw!r} is not a list")
    pairs: list[Tuple[str, str]] = []
    for entry in raw:
        pair = _pair(entry)
        if pair is None:
            raise ValueError(
                f"survival payload param_index entry {entry!r} is not a "
                f"[parameter, covariate] pair of non-empty strings"
            )
        pairs.append(pair)
    if len(set(pairs)) != len(pairs):
        raise ValueError("survival payload param_index repeats a coefficient")
    return tuple(pairs)


def _check_parameters(estimator: str, pairs: ParamIndex) -> None:
    """The estimator's parameters and no other, each in one contiguous run, in
    :data:`ESTIMATORS` order: the order lifelines itself fits them in."""
    names = ESTIMATORS[estimator]
    runs: list[str] = []
    for parameter, _covariate in pairs:
        if not runs or runs[-1] != parameter:
            runs.append(parameter)
    if tuple(runs) != names:
        raise ValueError(
            f"survival payload: {estimator}'s coefficients must list the "
            f"parameters {list(names)} in that order, each once, got {runs}"
        )


@dataclass(frozen=True, eq=False, init=False)
class SurvivalCoefficients:
    """One lifelines model's coefficients, validated on construction.

    Every way in -- :func:`from_wire`, :func:`from_fitted`, a merge -- builds
    one of these, so a payload that does not satisfy the contract never exists.
    Arrays are read-only float64 copies. The constructor takes untrusted
    values, hence ``object``; the fields hold them once validated.
    """

    estimator: str
    param_index: ParamIndex
    params: FloatArray
    variance_matrix: FloatArray
    norm_mean: Optional[FloatArray] = None
    combiner: Optional[str] = None

    def __init__(
        self,
        estimator: object,
        param_index: object,
        params: object,
        variance_matrix: object,
        norm_mean: object = None,
        combiner: object = None,
    ) -> None:
        if not isinstance(estimator, str) or estimator not in ESTIMATORS:
            raise ValueError(
                f"survival payload estimator {estimator!r} is not one of "
                f"{sorted(ESTIMATORS)}"
            )
        pairs = _param_index(param_index)
        _check_parameters(estimator, pairs)
        k = len(pairs)
        params_array = _float64(PARAMS, params)
        variance = _float64(VARIANCE, variance_matrix)
        if params_array.shape != (k,) or variance.shape != (k, k):
            raise ValueError(
                f"survival payload holds {k} coefficients but params is "
                f"{params_array.shape} and variance_matrix {variance.shape}"
            )
        if not np.isfinite(params_array).all():
            raise ValueError("survival payload params must all be finite")
        norm_mean_array: Optional[FloatArray] = None
        if estimator == COX:
            norm_mean_array = _float64(NORM_MEAN, norm_mean)
            if norm_mean_array.shape != (k,) or not np.isfinite(norm_mean_array).all():
                raise ValueError(
                    f"survival payload norm_mean must be {k} finite values, got "
                    f"{norm_mean_array.shape}"
                )
        elif norm_mean is not None:
            raise ValueError(f"survival payload: {estimator} has no norm_mean")
        if combiner is not None and combiner not in COMBINERS:
            raise ValueError(
                f"survival payload combiner {combiner!r} is not one of "
                f"{list(COMBINERS)}"
            )
        object.__setattr__(self, "estimator", estimator)
        object.__setattr__(self, "param_index", pairs)
        object.__setattr__(self, "params", params_array)
        object.__setattr__(self, "variance_matrix", variance)
        object.__setattr__(self, "norm_mean", norm_mean_array)
        object.__setattr__(self, "combiner", combiner)


def to_wire(
    coefficients: SurvivalCoefficients,
) -> Tuple[dict[str, FloatArray], WireMetadata]:
    """``(tensors, extra_metadata)`` for a ``safetensors_io`` writer, which
    is called with ``framework=FRAMEWORK, layout=LAYOUT`` and the producer."""
    tensors = {PARAMS: coefficients.params, VARIANCE: coefficients.variance_matrix}
    if coefficients.norm_mean is not None:
        tensors[NORM_MEAN] = coefficients.norm_mean
    metadata: WireMetadata = {
        SCHEMA_KEY: SCHEMA_VERSION,
        ESTIMATOR_KEY: coefficients.estimator,
        PARAM_INDEX_KEY: [list(pair) for pair in coefficients.param_index],
    }
    if coefficients.combiner is not None:
        metadata[COMBINER_KEY] = coefficients.combiner
    return tensors, metadata


def from_wire(
    tensors: Mapping[str, npt.NDArray[np.generic]], envelope: object
) -> SurvivalCoefficients:
    """Validate one SafeTensors read (``load_weights_safetensors``'s pair).

    The input is untrusted: on the averaging side it is a federated
    participant's upload. Anything that is not exactly this schema raises
    ``ValueError``.
    """
    if not _is_mapping(envelope) or envelope.get(SCHEMA_KEY) != SCHEMA_VERSION:
        found = envelope.get(SCHEMA_KEY) if _is_mapping(envelope) else None
        raise ValueError(
            f"not a slim survival payload version {SCHEMA_VERSION}: "
            f"{SCHEMA_KEY}={found!r}"
        )
    for key, expected in (
        ("framework", FRAMEWORK),
        ("layout", LAYOUT),
        ("payload_kind", "weights"),
    ):
        if envelope.get(key) != expected:
            raise ValueError(
                f"survival payload envelope {key}={envelope.get(key)!r}, "
                f"expected {expected!r}"
            )
    estimator = envelope.get(ESTIMATOR_KEY)
    expected_keys: set[str] = {PARAMS, VARIANCE} | (
        {NORM_MEAN} if estimator == COX else set()
    )
    if set(tensors) != expected_keys:
        raise ValueError(
            f"survival payload tensors {sorted(tensors)} are not "
            f"{sorted(expected_keys)}"
        )
    return SurvivalCoefficients(
        estimator=estimator,
        param_index=_param_index(envelope.get(PARAM_INDEX_KEY)),
        params=tensors[PARAMS],
        variance_matrix=tensors[VARIANCE],
        norm_mean=tensors.get(NORM_MEAN),
        combiner=envelope.get(COMBINER_KEY),
    )


def is_slim_eligible(model: object) -> bool:
    """Whether ``model`` is a lifelines fitter this payload carries."""
    cls = type(model)
    if cls.__name__ not in ESTIMATORS or not cls.__module__.startswith("lifelines."):
        return False
    if cls.__name__ == COX:
        return getattr(model, "baseline_estimation_method", None) == "breslow"
    return True


def from_fitted(model: object) -> SurvivalCoefficients:
    """A fitted lifelines model's coefficients. ``ValueError`` when the model
    is not one :func:`is_slim_eligible` accepts, or is not fitted."""
    if not is_slim_eligible(model):
        raise ValueError(
            f"{type(model).__module__}.{type(model).__name__} has no slim survival "
            f"payload; it carries {sorted(ESTIMATORS)} (Cox PH with a Breslow "
            f"baseline)"
        )
    if not hasattr(model, "params_"):
        raise ValueError(f"{type(model).__name__} is not fitted")
    # A lifelines fitter: lifelines ships no stubs for its fitted attributes.
    fitted: Any = model
    estimator = type(model).__name__
    index = fitted.params_.index
    if estimator == COX:
        pairs = [("beta_", covariate) for covariate in index]
        norm_mean = np.asarray(fitted._norm_mean, dtype=np.float64)
    else:
        pairs = [tuple(entry) for entry in index]
        norm_mean = None
    return SurvivalCoefficients(
        estimator=estimator,
        param_index=pairs,
        params=np.asarray(fitted.params_, dtype=np.float64),
        variance_matrix=np.asarray(fitted.variance_matrix_, dtype=np.float64),
        norm_mean=norm_mean,
    )


def _covariate_mapping(coefficients: SurvivalCoefficients) -> object:
    """lifelines' ``CovariateParameterMappings`` for ``param_index``: each
    parameter reads exactly the columns it has coefficients for, the
    ``Intercept`` column added to the frame when any parameter has one."""
    # lifelines ships no stubs.
    from lifelines.utils import (  # pyright: ignore[reportMissingTypeStubs]
        CovariateParameterMappings,
    )

    columns: dict[str, list[str]] = {}
    for parameter, covariate in coefficients.param_index:
        columns.setdefault(parameter, []).append(covariate)
    # lifelines types ``df`` as a DataFrame but reads it only for a formula seed.
    mapping: Any = CovariateParameterMappings(
        columns, None, force_intercept=False  # pyright: ignore[reportArgumentType]
    )
    mapping.force_intercept = any(
        _INTERCEPT in names for names in mapping.mappings.values()
    )
    return mapping


def rebuild(template: _Fitter, coefficients: SurvivalCoefficients) -> _Fitter:
    """A copy of ``template`` (an instance of the payload's estimator, fitted
    or not) that predicts from ``coefficients``.

    Relative risk (``predict_partial_hazard``) for Cox PH, and every AFT
    prediction given explicit ``times``. A Cox baseline hazard is fitted from
    an edge's own event times and is not in the payload, so a rebuilt Cox
    model has none. ``template`` itself is not modified.
    """
    import pandas as pd  # pyright: ignore[reportMissingTypeStubs]  # no stubs

    estimator = coefficients.estimator
    cls = type(template)
    if cls.__name__ != estimator or not cls.__module__.startswith("lifelines."):
        raise ValueError(
            f"a {estimator} payload cannot be loaded into a "
            f"{cls.__module__}.{cls.__name__}"
        )
    if not is_slim_eligible(template):
        raise ValueError(
            f"a {estimator} payload carries a Breslow-baseline model; this one's "
            f"baseline_estimation_method is "
            f"{getattr(template, 'baseline_estimation_method', None)!r}"
        )
    # lifelines fitters: lifelines ships no stubs for the attributes set here.
    model: Any = copy.deepcopy(template)
    target: Any
    pairs = coefficients.param_index
    if estimator == COX:
        from lifelines.fitters.coxph_fitter import (  # pyright: ignore[reportMissingTypeStubs]
            SemiParametricPHFitter,
        )

        index = pd.Index([covariate for _, covariate in pairs], name="covariate")
        target = SemiParametricPHFitter(
            penalizer=model.penalizer,
            l1_ratio=model.l1_ratio,
            strata=model.strata,
            alpha=model.alpha,
            label=model._label,
        )
        target._norm_mean = pd.Series(coefficients.norm_mean, index=index)
        model._model = target
    else:
        index = pd.MultiIndex.from_tuples(pairs, names=["param", "covariate"])
        target = model
        target._fitted_parameter_names = list(ESTIMATORS[estimator])
        # The training durations; ``times`` must be passed to predict a curve.
        target.timeline = None
    target.regressors = _covariate_mapping(coefficients)
    # Named as lifelines names them: Cox's coefficients "coef", AFT's unnamed.
    name = "coef" if estimator == COX else None
    target.params_ = pd.Series(coefficients.params, index=index, name=name)
    target.variance_matrix_ = pd.DataFrame(
        coefficients.variance_matrix, index=index, columns=index
    )
    with np.errstate(invalid="ignore"):
        standard_errors = np.sqrt(coefficients.variance_matrix.diagonal())
    target.standard_errors_ = pd.Series(standard_errors, index=index, name="se")
    return model


def golden_cases() -> list[Tuple[str, Path, str, SurvivalCoefficients]]:
    """The golden corpus, ``[(name, path, producer, coefficients)]``: each
    manifest case, and the blob a ``safetensors_io`` writer makes of it."""
    manifest = json.loads((GOLDEN_DIR / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get(SCHEMA_KEY) != SCHEMA_VERSION:
        raise ValueError(
            f"the golden manifest is {SCHEMA_KEY} {manifest.get(SCHEMA_KEY)!r}; "
            f"this module writes {SCHEMA_VERSION!r}. Regenerate the corpus."
        )
    cases: list[Tuple[str, Path, str, SurvivalCoefficients]] = []
    for case in manifest["cases"]:
        norm_mean = case.get("norm_mean")
        coefficients = SurvivalCoefficients(
            estimator=case["estimator"],
            param_index=case["param_index"],
            params=np.asarray(case["params"], dtype=np.float64),
            variance_matrix=np.asarray(case["variance_matrix"], dtype=np.float64),
            norm_mean=None if norm_mean is None else np.asarray(norm_mean, np.float64),
            combiner=case.get("combiner"),
        )
        cases.append(
            (case["name"], GOLDEN_DIR / case["file"], case["producer"], coefficients)
        )
    return cases
