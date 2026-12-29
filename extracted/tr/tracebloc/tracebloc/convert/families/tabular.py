"""Fitted scikit-learn, XGBoost, LightGBM, CatBoost, lifelines and scikit-survival models.

A fitted estimator or ``Pipeline`` becomes its framework's zoo template: ``MyModel``
builds the estimator from its own parameters, and the fitted model ships as the
weights. It serves the tabular task of its type: classifier, regressor or survival."""

from __future__ import annotations

import importlib
import inspect
import io
import math
import numbers
import pickle
import re
import sys
import threading
from pathlib import Path
from typing import Any, Iterable, Iterator, cast

from tracebloc.convert.interfaces import (
    ComparedOutput, ConversionInput, ConversionRefusedError, GeneratedFile,
    GeneratedPackage, Proof, Provenance, Recognition, RefusalCause, SourcedValue,
    UseCaseTask, ValueSource,
)
from tracebloc.compat.frameworks import extra_for_module
from tracebloc.utils.constants import Framework, TaskCategory
from tracebloc.utils.errors import format_exception

#: The libraries whose fitted models this family reads, by top-level module.
FRAMEWORK_OF_ROOT = {
    **dict.fromkeys(("sklearn", "xgboost", "lightgbm", "catboost", "interpret"), Framework.SKLEARN),
    "lifelines": Framework.LIFELINES,
    "sksurv": Framework.SCIKIT_SURVIVAL,
}

#: The estimator type each tabular task needs. A task is served only when its
#: (task, framework) pair also has an upload handler (``utils.registry``).
KIND_OF_TASK = {
    TaskCategory.TABULAR_CLASSIFICATION: "classifier",
    TaskCategory.TABULAR_REGRESSION: "regressor",
    TaskCategory.TIME_TO_EVENT_PREDICTION: "survival",
}

#: The ``model_type`` values the sklearn upload handlers know an estimator by,
#: in order of preference, matched on its class's module and name prefix.
_MODEL_TYPES = (
    ("xgboost", "", ("xgboost", "tree")),
    ("lightgbm", "", ("lightgbm", "tree")),
    ("catboost", "", ("catboost", "tree")),
    ("sklearn.ensemble", ("Stacking", "Voting", "Bagging"), ("ensemble",)),
    ("sklearn.ensemble", "", ("tree",)),
    ("sklearn.tree", "", ("tree",)),
    ("interpret", "", ("tree",)),
    ("sklearn.linear_model", "", ("linear",)),
    ("sklearn.discriminant_analysis", "", ("linear",)),
    ("sklearn.neural_network", "", ("neural_network",)),
    ("sklearn.naive_bayes", "", ("naive",)),
    ("sklearn.svm", "", ("svm",)),
    ("sklearn.neighbors", "", ("clustering", "ensemble")),
    ("sklearn.cluster", "", ("clustering",)),
)

#: Where a fitted model's state lives besides the frameworks themselves.
_DATA_ROOTS = frozenset({"numpy", "scipy", "pandas", "formulaic", "joblib"})
#: The functions and builtins a fitted model's pickle reduces through. Not
#: ``getattr`` or ``functools.partial``: the training image refuses both.
_FUNCTIONS = frozenset(
    [("builtins", n) for n in ("bytearray", "complex", "frozenset", "set", "slice")]
    + [("collections", "OrderedDict"), ("collections", "defaultdict")]
    + [("copyreg", "_reconstructor"), ("_codecs", "encode")]
    + [(f"numpy.{c}.multiarray", f) for c in ("core", "_core") for f in ("_reconstruct", "scalar")]
    + [(f"numpy.{c}.numeric", "_frombuffer") for c in ("core", "_core")]
    + [("numpy.random._pickle", f"__{k}_ctor") for k in ("bit_generator", "randomstate", "generator")]
    + [("pandas._libs.internals", "_unpickle_block"), ("pandas.core.indexes.base", "_new_Index")]
)

_KNOWN_ROOTS = frozenset(FRAMEWORK_OF_ROOT) | _DATA_ROOTS
_PICKLE_SUFFIXES = (".pkl", ".pickle", ".joblib")
_JOBLIB_LOCK = threading.Lock()
#: Each library's own error for saved model bytes its loader cannot read.
_LOAD_ERRORS = (("xgboost.core", "XGBoostError"), ("lightgbm.basic", "LightGBMError"), ("catboost", "CatBoostError"))
_FROM_MODEL = Provenance(ValueSource.MODEL, "fitted estimator", verified=True)


class _UnloadableError(Exception):
    """The pickle names something no fitted model of these libraries holds."""

    def __init__(self, module: str, name: str):
        super().__init__(f"{module}.{name}")
        self.module = module


class _UnwritableError(Exception):
    """A parameter value the template cannot write as source."""


class _Allowlisted:
    """``find_class`` admitting the frameworks' and data libraries' classes and
    :data:`_FUNCTIONS`, refusing any other module before it is imported. The file
    is the peer's own, loaded where their code runs: this keeps recognition to
    what the frameworks build, and is not a sandbox."""

    def find_class(self, module: str, name: str) -> Any:
        if (module, name) in _FUNCTIONS:
            return super().find_class(module, name)  # type: ignore[misc]
        if module.split(".")[0] not in _KNOWN_ROOTS:
            raise _UnloadableError(module, name)
        found = cast(object, super().find_class(module, name))  # type: ignore[misc]
        cython = name == "newObj" or name.startswith("__pyx_unpickle_")
        if (isinstance(found, type) and _root(found) in _KNOWN_ROOTS) or cython:
            return found
        raise _UnloadableError(module, name)


class _Unpickler(_Allowlisted, pickle.Unpickler): ...


def _load_pickled(path: Path) -> Any:
    if path.suffix.lower() != ".joblib":
        with path.open("rb") as handle:
            return _Unpickler(handle).load()
    import joblib  # pyright: ignore[reportMissingTypeStubs]
    from joblib import numpy_pickle  # pyright: ignore[reportMissingTypeStubs]

    # joblib builds its unpickler by this module-level name, so the
    # allowlisted subclass stands in for it during this one load.
    original = numpy_pickle.NumpyUnpickler
    allowlisted = type("_Joblib", (_Allowlisted, original), {})
    with _JOBLIB_LOCK:
        numpy_pickle.NumpyUnpickler = allowlisted  # type: ignore[misc]
        try:
            return joblib.load(path)  # pyright: ignore[reportUnknownMemberType]
        finally:
            numpy_pickle.NumpyUnpickler = original  # type: ignore[misc]


def _load(source: ConversionInput) -> Any:
    """The model the input holds: a live object, or a saved one loaded."""
    if source.path is None:
        return source.live_object
    path = Path(source.path)
    if not path.is_file() or path.suffix.lower() not in _PICKLE_SUFFIXES:
        return None
    try:
        return _load_pickled(path)
    except _UnloadableError as refused:
        root = refused.module.split(".")[0]
        if root not in sys.stdlib_module_names and root not in _KNOWN_ROOTS:
            return None  # a class of the peer's own: their own code
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{path.name} names {refused} in its saved state, which training does "
            f"not load; pass the fitted model object itself instead",
        ) from None
    except ModuleNotFoundError as missing:
        if missing.name not in _KNOWN_ROOTS:
            return None  # a part of an installed library that this version lacks
        install = f"tracebloc[{extra}]" if (extra := extra_for_module(missing.name)) else missing.name
        message = f"{path.name} needs {missing.name}, which is not installed: pip install '{install}'"
        raise ConversionRefusedError(RefusalCause.VERSIONS, message) from None
    except Exception as error:
        loaded = (getattr(sys.modules.get(m), n, None) for m, n in _LOAD_ERRORS)
        if isinstance(error, tuple(c for c in loaded if isinstance(c, type))):
            detail = " ".join(format_exception(error).split())[:120]
            message = f"{path.name} holds model bytes its library cannot read ({detail})"
            raise ConversionRefusedError(RefusalCause.NO_SOURCE, f"{message}; save it again") from None
        if isinstance(error, (pickle.UnpicklingError, EOFError, ValueError, IndexError, ImportError, AttributeError, TypeError)):
            return None
        raise


def _root(cls: type) -> str:
    return cls.__module__.split(".")[0]


def _terminal(model: object) -> object:
    """``model`` with every ``Pipeline`` unwrapped to its last step."""
    while type(model).__name__ == "Pipeline" and _root(type(model)) == "sklearn":
        model = cast(Any, model).steps[-1][1]
    return model


def _constructor_values(obj: object) -> dict[str, Any]:
    """``get_params()``, or a lifelines fitter's constructor arguments."""
    if hasattr(obj, "get_params"):
        return dict(cast(Any, obj).get_params(deep=False))
    parameters = inspect.signature(type(obj)).parameters.values()
    variadic = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    named = [p.name for p in parameters if p.kind not in variadic]
    return {name: getattr(obj, name) for name in named if hasattr(obj, name)}


def _parts(value: object) -> Iterator[object]:
    """The estimators ``value`` is or holds, outermost first."""
    if isinstance(value, (list, tuple, dict)):
        for item in cast("Iterable[object]", value.values() if isinstance(value, dict) else value):
            yield from _parts(item)
    elif hasattr(value, "fit") and not isinstance(value, type):
        yield value
        for inner in _constructor_values(value).values():
            yield from _parts(inner)


def _is_fitted(model: Any, framework: Framework) -> bool:
    if framework is Framework.LIFELINES:
        return hasattr(model, "params_")
    from sklearn.exceptions import NotFittedError  # pyright: ignore[reportMissingTypeStubs]
    from sklearn.utils.validation import check_is_fitted  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

    try:
        check_is_fitted(model)
    except (NotFittedError, TypeError, AttributeError):
        return False
    return True


def _kind(model: Any, framework: Framework) -> str | None:
    """``classifier``, ``regressor`` or ``survival``: the estimator's type."""
    if framework is Framework.LIFELINES:
        from lifelines.fitters import RegressionFitter  # pyright: ignore[reportMissingTypeStubs]

        return "survival" if isinstance(model, RegressionFitter) else None
    if framework is Framework.SCIKIT_SURVIVAL:
        return "survival"
    from sklearn.base import is_classifier, is_regressor  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

    return "classifier" if is_classifier(model) else "regressor" if is_regressor(model) else None


def _feature_count(model: object, framework: Framework) -> int | None:
    if framework is Framework.LIFELINES:
        index = cast(Any, model).params_.index
        covariates = index.get_level_values(-1) if index.nlevels > 1 else index
        return len(set(covariates) - {"Intercept"}) or None
    if _root(type(model)) == "catboost":  # an unpickled CatBoost reports 0 here
        return len(cast(Any, model).feature_names_) or None
    count = getattr(model, "n_features_in_", None)
    return int(count) if count else None


def served_tasks(framework: Framework, kind: str | None) -> tuple[TaskCategory, ...]:
    """The tasks a fitted ``framework`` model of estimator type ``kind`` serves."""
    from tracebloc.utils.registry import legal_pairs

    pairs = legal_pairs()
    return tuple(t for t, k in KIND_OF_TASK.items() if k == kind and (t, framework) in pairs)


def _import_path(cls: type) -> str:
    """The shortest public module that exports ``cls``."""
    parts = cls.__module__.split(".")
    for end in range(1, len(parts) + 1):
        if any(part.startswith("_") for part in parts[1:end]):
            break
        module = ".".join(parts[:end])
        if getattr(importlib.import_module(module), cls.__name__, None) is cls:
            return module
    return cls.__module__


def _same(value: Any, default: Any) -> bool:
    if isinstance(value, bool) != isinstance(default, bool):
        return False
    if isinstance(value, float) and isinstance(default, float) and math.isnan(value):
        return math.isnan(default)
    try:
        return bool(value == default)
    except (TypeError, ValueError):
        return False


def _defaults(cls: type) -> dict[str, Any]:
    try:
        return _constructor_values(cls())
    except TypeError:
        parameters = inspect.signature(cls).parameters.values()
        return {p.name: p.default for p in parameters if p.default is not p.empty}


def _source(value: Any, imports: set[tuple[str, str]]) -> str:
    """``value`` as Python source; an estimator is its class called with the
    parameters that differ from the class's defaults."""
    if value is None or isinstance(value, bool):
        return repr(value)
    if isinstance(value, str):
        return repr(str(value))
    if isinstance(value, numbers.Integral):
        return repr(int(value))
    if isinstance(value, numbers.Real):
        number = float(value)
        return repr(number) if math.isfinite(number) else f'float("{number}")'
    if isinstance(value, slice):
        s = cast("slice[Any, Any, Any]", value)
        return f"slice({', '.join(_source(part, imports) for part in (s.start, s.stop, s.step))})"
    if isinstance(value, (list, tuple)):
        items = [_source(item, imports) for item in cast("Iterable[Any]", value)]
        if isinstance(value, list):
            return f"[{', '.join(items)}]"
        return f"({', '.join(items)}{',' if len(items) == 1 else ''})"
    if isinstance(value, dict):
        kv = cast("dict[Any, Any]", value).items()
        return "{" + ", ".join(f"{_source(k, imports)}: {_source(v, imports)}" for k, v in kv) + "}"
    if not isinstance(value, type) and getattr(value, "ndim", None) is not None:
        return _source(value.tolist(), imports)  # a numpy array or scalar
    cls = value if isinstance(value, type) else type(value)
    known = _root(cls) in _KNOWN_ROOTS
    estimator = isinstance(value, type) or hasattr(value, "fit")
    if "." in cls.__qualname__ or not known or not estimator:
        raise _UnwritableError(value)
    imports.add((_import_path(cls), cls.__name__))
    if isinstance(value, type):
        return cls.__name__
    defaults = _defaults(cls)
    arguments = [
        f"{name}={_source(given, imports)}"
        for name, given in _constructor_values(value).items()
        if name not in defaults or not _same(given, defaults[name])
    ]
    return f"{cls.__name__}({', '.join(arguments)})"


def model_type(terminal: Any, task: TaskCategory) -> str | None:
    """The ``model_type`` the task's sklearn upload handler knows ``terminal`` by."""
    from tracebloc.utils.registry import get_task_class

    supported = get_task_class(task, Framework.SKLEARN).supported_model_types()
    module, name = type(terminal).__module__ + ".", type(terminal).__name__
    for prefix, name_prefix, preferred in _MODEL_TYPES:
        if module.startswith(prefix + ".") and name.startswith(name_prefix):
            return next((kind for kind in preferred if kind in supported), None)
    return None


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


class TabularFamily:
    """Fitted estimators of the tabular and survival libraries."""

    name = "tabular"

    def recognise(self, source: ConversionInput) -> Recognition | None:
        model = _load(source)
        terminal = _terminal(model)
        framework = FRAMEWORK_OF_ROOT.get(_root(type(terminal)))
        if framework is None or not hasattr(terminal, "fit"):
            return None
        if any(_root(type(part)) not in FRAMEWORK_OF_ROOT for part in _parts(model)):
            return None  # built with a class of the peer's own: their own code
        estimator = type(terminal).__name__
        if not _is_fitted(model, framework):
            raise ConversionRefusedError(
                RefusalCause.MISSING_PART,
                f"{estimator} is not fitted; fit it, or upload its model file",
            )
        kind = _kind(model, framework)
        library = _root(type(terminal))
        version = getattr(importlib.import_module(library), "__version__", "")
        installed = Provenance(ValueSource.MODEL, "installed library")
        values = {
            "entry_point": SourcedValue(estimator, _FROM_MODEL),
            "estimator_type": SourcedValue(kind, _FROM_MODEL),
            "library_version": SourcedValue(f"{library} {version}".strip(), installed),
        }
        features = _feature_count(model, framework)
        if features is not None:
            values["num_feature_points"] = SourcedValue(features, _FROM_MODEL)
        classes = getattr(model, "classes_", None) if kind == "classifier" else None
        if classes is not None and not any(getattr(c, "ndim", 0) for c in classes):
            # a multi-output classifier keeps one array of classes per output: no single list
            names = tuple(c.item() if hasattr(c, "item") else c for c in classes)
            values["class_names"] = SourcedValue(names, _FROM_MODEL)
        served = served_tasks(framework, kind)
        return Recognition(
            self.name, source, framework, served[0] if served else None, values,
            state={"model": model, "kind": kind},
        )

    def build(self, recognition: Recognition, task: UseCaseTask, workdir: Path) -> GeneratedPackage:
        model, kind = recognition.state["model"], recognition.state["kind"]
        framework, terminal = recognition.framework, _terminal(model)
        estimator = recognition.values["entry_point"].value
        _check_task(estimator, framework, kind, task.category)
        category_origin = Provenance(ValueSource.DATASET, "use case", verified=True)
        if not task.from_use_case:
            category_origin = Provenance(ValueSource.MODEL, "estimator type")
        header = {"framework": SourcedValue(framework, _FROM_MODEL)}
        header["category"] = SourcedValue(task.category, category_origin)
        header.update(_counts(recognition, task))
        if framework is Framework.SKLEARN:
            found = model_type(terminal, task.category)
            if found is None:
                raise ConversionRefusedError(
                    RefusalCause.NO_TASK_CLASS,
                    f"scikit-learn {task.category} has no model_type for {estimator}",
                )
            header["model_type"] = SourcedValue(found, _FROM_MODEL)
        if model is not terminal and getattr(model, "feature_names_in_", None) is not None:
            origin = Provenance(ValueSource.MODEL, "Pipeline steps", verified=True)
            header["DATA_PREPARATION"] = SourcedValue("model", origin)
        imports: set[tuple[str, str]] = set()
        try:
            built = _source(model, imports)
        except _UnwritableError as unwritable:
            raise ConversionRefusedError(
                RefusalCause.NO_SOURCE,
                f"{estimator} holds a {type(unwritable.args[0]).__name__} parameter that "
                f"cannot be written into the model file; set it to a plain value and fit again",
            ) from None
        lines = [f"from {module} import {name}" for module, name in sorted(imports)]
        body = "\n".join(lines) + f"\n\n\ndef MyModel():\n    return {built}\n"
        stem, notes = _snake(estimator), list[str]()
        weights = _write_weights(model, workdir / f"{stem}_weights.pkl", notes)
        notes.extend(_averaging_notes(model, framework))
        return GeneratedPackage(
            self.name, (GeneratedFile(f"{stem}.py", body),), f"{stem}.py", header,
            Proof.EXACT if weights else Proof.TOLERANCE, ComparedOutput.MODEL,
            dict(recognition.values), weights, notes=tuple(notes),
        )


def _check_task(estimator: str, framework: Framework, kind: str | None, task: TaskCategory) -> None:
    """Refuse, in one message, a task the estimator's type cannot serve."""
    served = served_tasks(framework, kind)
    if task in served:
        return
    cause = RefusalCause.NO_TASK_CLASS if task in KIND_OF_TASK else RefusalCause.MODALITY
    what = f"a {kind}" if kind else "not a classifier, regressor or survival model"
    serves = " or ".join(served) if served else "no task"
    raise ConversionRefusedError(
        cause,
        f"a fitted {estimator} is {what}, so it serves {serves}, not {task}; use a "
        f"use case of the task it serves, or a model fitted for {task}",
    )


def _counts(recognition: Recognition, task: UseCaseTask) -> dict[str, SourcedValue]:
    """The counts the header needs: the model's, held to the dataset's. A fitted model
    cannot take another count; lifelines fits whatever covariates it is given."""
    from tracebloc.validation.header_rules import required_values

    estimator = recognition.values["entry_point"].value
    refits = recognition.framework is Framework.LIFELINES
    counts: dict[str, SourcedValue] = {}
    for name in required_values(recognition.framework, task.category):
        own: int | None = getattr(recognition.values.get(name), "value", None)
        if name == "output_classes" and "class_names" in recognition.values:
            own = len(recognition.values["class_names"].value)
        given = task.counts.get(name)
        if given is None and own is None:
            raise ConversionRefusedError(
                RefusalCause.MISSING_PART,
                f"{estimator} does not record its {name}; link it to a dataset",
            )
        if given is None:
            counts[name] = SourcedValue(own, _FROM_MODEL)
            continue
        if own not in (None, given) and not (refits and name == "num_feature_points"):
            raise ConversionRefusedError(
                RefusalCause.MISSING_PART,
                f"{estimator} was fitted with {name} {own} but the dataset has "
                f"{given}; fit it on the dataset's columns and classes",
            )
        origin = Provenance(ValueSource.DATASET, "dataset", verified=own == given)
        counts[name] = SourcedValue(given, origin)
    return counts


def _write_weights(model: Any, path: Path, notes: list[str]) -> Path | None:
    """Pickle the fitted model as the weights, if training can load it back."""
    data = pickle.dumps(model)
    try:
        _Unpickler(io.BytesIO(data)).load()
    except _UnloadableError as refused:
        name = type(_terminal(model)).__name__
        notes.append(f"The fitted {name} is not shipped: its saved state names {refused}, "
                     "which training does not load. Training fits it from the dataset.")
        return None
    path.write_bytes(data)
    return path


def _averaging_notes(model: Any, framework: Framework) -> list[str]:
    """What the SDK knows of merging this model. The platform decides at upload,
    against the averaging service's own list, and refuses a run across more than
    one secure environment for a model that service cannot merge."""
    notes = [
        "Federated training across secure environments needs a model the "
        "averaging service can merge; the platform checks it at upload."
    ]
    if framework is Framework.SKLEARN:
        from tracebloc.validation.sklearn_checks import non_averageable_estimator_reason

        notes.extend(filter(None, [non_averageable_estimator_reason(model)]))
    return notes


FAMILY = TabularFamily()
