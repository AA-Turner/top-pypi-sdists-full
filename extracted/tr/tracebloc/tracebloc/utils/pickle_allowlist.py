"""What a saved scikit-learn, lifelines or scikit-survival model may name.

The training environment's own list. tests/test_safe_unpickle_contract.py holds this
module and ``safe_unpickle`` equal to its source: change neither here first.
"""

from __future__ import annotations

from typing import Any

ALLOWED_ROOTS = {
    "numpy",
    "scipy",
    "pandas",
    "sklearn",
    "xgboost",
    "lightgbm",
    "catboost",
    "lifelines",
    "sksurv",
}

ALLOWED_FUNCTIONS = {
    ("copyreg", "_reconstructor"),
    ("_codecs", "encode"),
    ("numpy.core.multiarray", "_reconstruct"),
    ("numpy._core.multiarray", "_reconstruct"),
    ("numpy.core.multiarray", "scalar"),
    ("numpy._core.multiarray", "scalar"),
    ("numpy.random._pickle", "__bit_generator_ctor"),
    ("numpy.random._pickle", "__randomstate_ctor"),
    ("numpy.random._pickle", "__generator_ctor"),
    ("numpy.random.bit_generator", "__pyx_unpickle_SeedSequence"),
    ("numpy.core.numeric", "_frombuffer"),
    ("numpy._core.numeric", "_frombuffer"),
    ("pandas._libs.internals", "_unpickle_block"),
    ("pandas.core.indexes.base", "_new_Index"),
    ("xgboost.collective", "communicator_print"),
}


def is_cython_reconstruction_helper(name: str) -> bool:
    return name == "newObj" or name.startswith("__pyx_unpickle_")


ALLOWED_FORMULAIC_CLASSES = {
    ("formulaic.formula", "OrderingMethod"),
    ("formulaic.formula", "SimpleFormula"),
    ("formulaic.materializers.base", "EncodedTermStructure"),
    ("formulaic.materializers.types.enums", "ClusterBy"),
    ("formulaic.materializers.types.enums", "NAAction"),
    ("formulaic.materializers.types.evaluated_factor", "EvaluatedFactor"),
    ("formulaic.materializers.types.scoped_factor", "ScopedFactor"),
    ("formulaic.materializers.types.scoped_term", "ScopedTerm"),
    ("formulaic.model_spec", "ModelSpec"),
    ("formulaic.parser.types.factor", "Factor"),
    ("formulaic.parser.types.factor", "Factor.EvalMethod"),
    ("formulaic.parser.types.factor", "Factor.Kind"),
    ("formulaic.parser.types.term", "Term"),
    ("formulaic.parser.types.token", "Token"),
    ("formulaic.parser.types.token", "Token.Kind"),
    ("formulaic.utils.variables", "Variable"),
    ("formulaic.utils.variables", "Variable.Role"),
}

ALLOWED_GLOBALS = {
    ("collections", "OrderedDict"),
    ("collections", "defaultdict"),
    ("xgboost.callback", "EvaluationMonitor"),
    ("core.contracts.class_aligned", "ClassAlignedEstimator"),
    ("interpret.glassbox._ebm._ebm", "ExplainableBoostingClassifier"),
    ("interpret.glassbox._ebm._ebm", "ExplainableBoostingRegressor"),
} | ALLOWED_FORMULAIC_CLASSES

ALLOWED_AUX_MODULES = {
    module for module, _ in ALLOWED_FUNCTIONS | ALLOWED_GLOBALS
}

DENIED_NAMES_EXACT = {
    "read_pickle",
    "read_csv",
    "read_table",
    "read_json",
    "read_html",
    "read_parquet",
    "read_orc",
    "read_feather",
    "read_excel",
    "read_xml",
    "read_sql",
    "load",
    "loads",
    "loadtxt",
    "genfromtxt",
    "fromfile",
    "fromregex",
    "loadmat",
    "load_npz",
    "memmap",
    "DataSource",
    "eval",
    "exec",
    "compile",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "system",
    "popen",
    "__import__",
}
DENIED_NAME_TOKENS = (
    "eval",
    "exec",
    "system",
    "popen",
    "spawn",
    "fork",
    "subprocess",
    "compile",
    "import",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "builtin",
    "marshal",
    "runpy",
)
DENIED_MODULE_PREFIXES = (
    "numpy.f2py",
    "numpy.distutils",
    "numpy.testing",
    "numpy.ctypeslib",
    "numpy.lib.npyio",
    "sklearn.utils._testing",
)


DENIED_CLASS_MODULE_PREFIXES = (
    "numpy.lib._npyio_impl",
    "numpy.lib._datasource",
    "numpy.lib.format",
    "numpy.lib._format_impl",
    "numpy.core.memmap",
    "numpy._core.memmap",
    "pandas.io",
    "pandas._libs.parsers",
    "pandas._libs.sas",
    "pandas._libs.json",
    "pandas._libs.writers",
    "pandas._libs.testing",
    "pandas.core.computation",
    "pandas._testing",
    "pandas.util",
    "pandas.plotting",
    "pandas.compat.compressors",
    "scipy.io",
    "scipy.datasets",
    "scipy._lib",
    "sklearn.datasets",
    "sklearn.utils._mocking",
    # Trees whose state is applied unread, and which no fitted estimator keeps.
    "scipy.spatial._ckdtree",
    "sklearn.neighbors._quad_tree",
    "xgboost.tracker",
    "xgboost.collective",
    "xgboost.federated",
    "xgboost.dask",
    "xgboost.spark",
    "xgboost.testing",
    "lightgbm.dask",
    "catboost.datasets",
    "catboost.hnsw",
    "catboost.widget",
    "catboost.eval",
)

DENIED_CLASSES = {
    ("xgboost.core", "DMatrix"),
    ("xgboost.core", "QuantileDMatrix"),
    ("xgboost.core", "ExtMemQuantileDMatrix"),
    ("xgboost.core", "DataIter"),
    ("lightgbm.basic", "Dataset"),
    ("lightgbm.basic", "Sequence"),
    # Frees the library handle its state names when it is collected.
    ("lightgbm.basic", "_InnerPredictor"),
    ("catboost.core", "Pool"),
    ("numpy", "vectorize"),
}


def class_origin_refused(obj: Any) -> bool:
    """True for a class that lives outside the listed libraries, or that opens a file or
    a connection when it is built, whatever name the file reached it by."""
    origin: Any = getattr(obj, "__module__", None)
    if not isinstance(origin, str):
        return True
    origin = MODULE_REMAP.get((origin, getattr(obj, "__qualname__", None)), origin)
    if origin.split(".", 1)[0] not in ALLOWED_ROOTS:
        return True
    if any((c.__module__, c.__qualname__) in DENIED_CLASSES for c in obj.__mro__):
        return True
    if getattr(obj, "__name__", None) in DENIED_NAMES_EXACT:
        return True
    return in_denied_class_subtree(origin)


def in_denied_class_subtree(module: str) -> bool:
    return any(
        module == p or module.startswith(p + ".")
        for p in DENIED_CLASS_MODULE_PREFIXES + DENIED_MODULE_PREFIXES
    )


def is_denied(module: str, name: str, *, exactly_allowed: bool = False) -> bool:
    if name in DENIED_NAMES_EXACT:
        return True
    if not exactly_allowed:
        low = name.lower()
        if any(tok in low for tok in DENIED_NAME_TOKENS):
            return True
    return any(
        module == p or module.startswith(p + ".") for p in DENIED_MODULE_PREFIXES
    )


SAFE_BUILTINS = {
    "list",
    "dict",
    "tuple",
    "set",
    "frozenset",
    "bytearray",
    "bytes",
    "complex",
    "range",
    "slice",
}

MODULE_REMAP: dict[tuple[Any, Any], str] = {
    key: "sklearn._loss._loss"
    for name in (
        "CyAbsoluteError",
        "CyExponentialLoss",
        "CyHalfBinomialLoss",
        "CyHalfGammaLoss",
        "CyHalfMultinomialLoss",
        "CyHalfPoissonLoss",
        "CyHalfSquaredError",
        "CyHalfTweedieLoss",
        "CyHalfTweedieLossIdentity",
        "CyHuberLoss",
        "CyLossFunction",
        "CyPinballLoss",
    )
    for key in (("_loss", name), ("_loss", f"__pyx_unpickle_{name}"))
}
