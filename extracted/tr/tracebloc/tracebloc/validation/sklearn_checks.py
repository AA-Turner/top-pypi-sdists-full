from collections.abc import Iterator
from types import ModuleType
from typing import Any, cast

from tracebloc.validation.estimator_checks import EstimatorChecks, UserEstimator


def _transparent_wrapper_types() -> tuple[type[Any], ...]:
    """Meta-estimator classes that delegate ``fit``/``predict`` to exactly one
    inner estimator, so the inner estimator is what actually gets federated.

    Deliberately *excludes* ensembles that hold independently-fit bases —
    ``Bagging*`` / ``Voting*`` (averageable like ``RandomForest``, see the
    averaging-service ``TreeBaggingMerger``) and ``Stacking*`` (denylisted as a
    whole). Those must be classified on the wrapper itself, not on an inner
    base, so they are not unwrapped here. Note ``Bagging*`` also exposes an
    ``.estimator`` attribute, which is exactly why unwrapping must be gated on
    this whitelist rather than blindly following ``.estimator``.
    """
    import importlib

    types: list[type[Any]] = []

    def _add(module: str, *names: str) -> None:
        try:
            mod = importlib.import_module(module)
        except ImportError:  # pragma: no cover - sklearn is present on this path
            return
        for name in names:
            try:
                # Some names (e.g. the experimental Halving searches) raise
                # ImportError from ``__getattr__`` unless a feature flag is
                # imported first — skip those rather than crash.
                cls = getattr(mod, name, None)
            except ImportError:
                continue
            if cls is not None:
                types.append(cls)

    # The Halving searches are experimental: their names raise ImportError from
    # sklearn.model_selection.__getattr__ until this flag module is imported.
    # Import it first so they resolve (harmless flag flip; no-op ImportError on
    # sklearn versions that predate them) — otherwise a denied estimator inside
    # a HalvingGridSearchCV would slip past the unwrap.
    try:
        import sklearn.experimental.enable_halving_search_cv  # noqa: F401  # pyright: ignore[reportMissingTypeStubs, reportUnusedImport]
    except ImportError:  # pragma: no cover - older sklearn without halving
        pass
    _add(
        "sklearn.model_selection",
        "GridSearchCV",
        "RandomizedSearchCV",
        "HalvingGridSearchCV",
        "HalvingRandomSearchCV",
    )
    _add("sklearn.calibration", "CalibratedClassifierCV")
    _add(
        "sklearn.multiclass",
        "OneVsRestClassifier",
        "OneVsOneClassifier",
        "OutputCodeClassifier",
    )
    _add(
        "sklearn.multioutput",
        "MultiOutputClassifier",
        "MultiOutputRegressor",
        "ClassifierChain",
        "RegressorChain",
    )
    _add("sklearn.compose", "TransformedTargetRegressor")
    # Prefit wrapper (sklearn >= 1.6): FrozenEstimator(est) exposes the wrapped
    # estimator on ``.estimator``. Without it, e.g.
    # CalibratedClassifierCV(FrozenEstimator(SVC())) would stop unwrapping at
    # the FrozenEstimator and slip past the denylist.
    _add("sklearn.frozen", "FrozenEstimator")
    return tuple(types)


def _denylist_wrapper_types() -> tuple[type[Any], ...]:
    """Further single-estimator wrappers, unwrapped only for a check that
    REFUSES what it finds inside (:func:`non_averageable_estimator_reason`).

    They stay out of :func:`_transparent_wrapper_types` because the lifelines and
    scikit-survival checks ACCEPT what they find inside: unwrapping ``RFE`` there
    would pass ``RFE(CoxPHSurvivalAnalysis())``, which the averaging service
    cannot merge.
    """
    from sklearn.feature_selection import RFE, RFECV  # pyright: ignore[reportMissingTypeStubs]
    from sklearn.linear_model import RANSACRegressor  # pyright: ignore[reportMissingTypeStubs]
    from sklearn.model_selection import (  # pyright: ignore[reportMissingTypeStubs]
        FixedThresholdClassifier,
        TunedThresholdClassifierCV,
    )
    from sklearn.semi_supervised import SelfTrainingClassifier  # pyright: ignore[reportMissingTypeStubs]

    return (
        FixedThresholdClassifier,
        TunedThresholdClassifierCV,
        SelfTrainingClassifier,
        RFE,
        RFECV,
        RANSACRegressor,
    )


def final_estimator(
    model: UserEstimator, also_unwrap: tuple[type[Any], ...] = ()
) -> UserEstimator:
    """Unwrap transparent meta-estimators to the estimator that actually
    predicts, so the denylists below classify the real estimator.

    An sklearn model file may return a wrapper rather than a bare estimator —
    the rewriter explicitly supports factory functions returning a ``Pipeline``
    (``edit_sklearn``), and ``is_classifier``/``is_regressor`` treat these
    wrappers as supported. So the checks must inspect the *inner* estimator, or

    - ``Pipeline([..., KNeighborsClassifier()])``,
    - ``GridSearchCV(SVC(), ...)`` / ``CalibratedClassifierCV(SVC())``,
    - ``OneVsRestClassifier(SVC())`` / ``MultiOutputRegressor(SVR())``

    would slip through the gate and only dead-letter in averaging. Unwraps
    ``Pipeline`` (final step) plus the single-estimator wrappers in
    :func:`_transparent_wrapper_types` and ``also_unwrap``, iterating so nested
    wrappers (``Pipeline([..., GridSearchCV(SVC())])``) resolve to the innermost
    estimator. ``Bagging*`` / ``Voting*`` are intentionally left wrapped (they
    are averageable ensembles). Returns ``model`` unchanged when it isn't a
    recognised wrapper.

    Used by :func:`non_averageable_estimator_reason` (the link-time gate).
    :func:`non_federatable_estimator_reason` uses the stronger
    :func:`_resolve_estimators` walk instead.
    """
    try:
        from sklearn.pipeline import Pipeline  # pyright: ignore[reportMissingTypeStubs]
    except ImportError:  # pragma: no cover - sklearn is present on this path
        return model

    wrapper_types = _transparent_wrapper_types() + also_unwrap
    # A fitted search/calibration wrapper exposes the chosen estimator on a
    # trailing-underscore attribute; an unfitted one (the usual link-time case,
    # freshly built by the user's factory) only has the constructor arg.
    inner_attrs = ("best_estimator_", "estimator", "base_estimator", "regressor")
    estimator = model
    # Wrappers can't be cyclic, but cap the walk defensively regardless.
    for _ in range(10):
        if isinstance(estimator, Pipeline):
            estimator = getattr(estimator, "_final_estimator", None)
            continue
        if wrapper_types and isinstance(estimator, wrapper_types):
            inner = None
            for attr in inner_attrs:
                value = getattr(estimator, attr, None)
                if value is not None and value is not estimator:
                    inner = value
                    break
            if inner is not None:
                estimator = inner
                continue
        break
    return estimator


# --- raw-data-bearing estimator detection (upload gate, issue #923) ---------
#
# A model graph too deep to finish descending (depth cap) — a denied estimator
# could still be hiding below it, so a privacy check must fail CLOSED on this. It
# is the ONLY fail-closed case: empty / "passthrough" compositions and plain
# wrappers that hold no denied estimator resolve to ``None`` (allowed).
_UNRESOLVABLE_ESTIMATOR = "an unresolvable estimator"

# Recursion/DoS backstop. Real estimator graphs are shallow (well under ~15
# object hops even when nested); nothing legitimate approaches this.
_MAX_WALK_DEPTH = 25


def _resolve_estimators(
    model: object, _depth: int = 0, _seen: set[int] | None = None
) -> Iterator[object]:
    """Yield every object reachable from ``model`` in its object graph, so the
    caller can isinstance-check each against the denylist.

    Walks BY VALUE over the whole graph: the object itself, then its container
    elements (list / tuple / set / dict values) and its instance attributes
    (``__dict__``), recursively. Because it scans ANY object's ``__dict__`` — not
    a fixed attr-name list and not only ``BaseEstimator``s — a denied estimator
    hidden inside a Pipeline, a meta-estimator, a search grid, OR a plain
    (non-sklearn) ``MyModel`` wrapper that merely holds it on ``self`` cannot slip
    past (review).

    Robustness:
    - primitives / strings / ``None`` hold no estimator and are skipped;
    - a module is skipped: its globals reach the whole process, not the model, and
      a model that holds one cannot be pickled, which the smoke train says;
    - anything without an instance ``__dict__`` and that isn't a builtin
      container (ndarrays, scalars) yields only itself — never iterated, so no
      ambiguous-truth crash and no walking a huge ``support_vectors_`` array;
    - reads ``__dict__`` directly, so a property that raises before fit can't
      crash the walk;
    - ``_seen`` (object ids) breaks reference cycles (e.g. Mock graphs), and the
      depth cap is a final recursion/DoS backstop that fails closed.
    """
    if _seen is None:
        _seen = set()
    if _depth > _MAX_WALK_DEPTH:
        yield _UNRESOLVABLE_ESTIMATOR
        return
    if model is None or isinstance(
        model, (str, bytes, bool, int, float, complex, ModuleType)
    ):
        return
    marker = id(model)
    if marker in _seen:
        return
    _seen.add(marker)
    yield model
    for child in _child_values(model):
        yield from _resolve_estimators(child, _depth + 1, _seen)


def _child_values(model: object) -> list[object]:
    """Objects reachable one hop from ``model``: mapping values, container
    elements (list / tuple / set / frozenset / ``deque`` / any other ``Sequence``
    or ``Set``), and instance-attribute values — both ``__dict__`` AND
    ``__slots__`` across the MRO, so a denied estimator kept on a slotted holder
    or in a ``deque`` isn't missed (review). Empty for anything with none of
    those. Never iterates strings, generators/iterators, or numpy arrays (a
    scalar / ndarray yields only itself)."""
    import collections
    import collections.abc as abc
    import contextlib

    # Tested through a second name, so ``model`` stays ``object`` to the type checker.
    held: object = model
    # A container of the user's own may refuse to iterate: what it stores, read
    # below, still shows what it holds.
    with contextlib.suppress(Exception):
        if isinstance(held, abc.Mapping):
            return list(cast("abc.Mapping[object, object]", held).values())
        if isinstance(held, (collections.deque, abc.Sequence, abc.Set)) and not isinstance(
            held, (str, bytes, bytearray)
        ):
            return list(cast("abc.Iterable[object]", held))
    # Only a container that refused reaches here as a builtin: its base class reads
    # the elements past the override.
    values: list[object] = []
    if issubclass(type(model), dict):
        values.extend(dict[object, object].values(cast("dict[object, object]", model)))
    builtins: tuple[Any, ...] = (list, tuple, set, frozenset, collections.deque)
    for builtin in builtins:
        if issubclass(type(model), builtin):
            values.extend(cast("abc.Iterable[object]", builtin.__iter__(model)))
    attrs = getattr(model, "__dict__", None)
    if isinstance(attrs, dict):
        values.extend(cast(dict[str, object], attrs).values())
    for klass in type(model).__mro__:
        slots = getattr(klass, "__slots__", ())
        if isinstance(slots, str):
            slots = (slots,)
        for slot in slots:
            try:
                values.append(getattr(model, slot))
            except Exception:  # noqa: BLE001 - an unset slot or the user's raising descriptor: absent
                continue
    return values


#: The model types refused at upload, by public path: the same ones the platform
#: refuses. A subclass is refused with its base, so only the base is listed.
NON_FEDERATABLE_ESTIMATORS = (
    # neighbors: keep the training matrix as ``_fit_X`` (+ ``_fit_y``)
    "sklearn.neighbors.KNeighborsClassifier",
    "sklearn.neighbors.KNeighborsRegressor",
    "sklearn.neighbors.RadiusNeighborsClassifier",
    "sklearn.neighbors.RadiusNeighborsRegressor",
    "sklearn.neighbors.NearestNeighbors",
    "sklearn.neighbors.LocalOutlierFactor",
    "sklearn.neighbors.KNeighborsTransformer",
    "sklearn.neighbors.RadiusNeighborsTransformer",
    # kernel density: stores the training points in ``tree_``
    "sklearn.neighbors.KernelDensity",
    # label propagation / spreading: store the training matrix as ``X_``
    "sklearn.semi_supervised.LabelPropagation",
    "sklearn.semi_supervised.LabelSpreading",
    # manifold embeddings: keep the fit rows in ``nbrs_._fit_X`` after fit
    "sklearn.manifold.Isomap",
    "sklearn.manifold.LocallyLinearEmbedding",
    # gaussian process: store ``X_train_`` + the kernel Gram matrix
    "sklearn.gaussian_process.GaussianProcessClassifier",
    "sklearn.gaussian_process.GaussianProcessRegressor",
    # kernel PCA / kernel ridge: store the fit data as ``X_fit_``
    "sklearn.decomposition.KernelPCA",
    "sklearn.kernel_ridge.KernelRidge",
    # Nystroem: stores a subset of training rows as ``components_``
    "sklearn.kernel_approximation.Nystroem",
    # KNN imputer: stores the fit matrix as ``_fit_X`` for neighbor lookup
    "sklearn.impute.KNNImputer",
    # SVMs: persist ``support_vectors_`` (literal training rows)
    "sklearn.svm.SVC",
    "sklearn.svm.NuSVC",
    "sklearn.svm.SVR",
    "sklearn.svm.NuSVR",
    "sklearn.svm.OneClassSVM",
    # also on the platform's list
    "sklearn.cluster.HDBSCAN",
    "sklearn.cluster.DBSCAN",
    "sklearn.cluster.AffinityPropagation",
    "sklearn.cluster.Birch",
    "sklearn.preprocessing.QuantileTransformer",
    "sksurv.svm.FastKernelSurvivalSVM",
    "sksurv.svm.MinlipSurvivalAnalysis",
    "sksurv.kernels.ClinicalKernelTransform",
)


def _non_federatable_types() -> tuple[type[Any], ...]:
    """The listed classes whose module is loaded. A model can hold no instance of
    a class from a module nothing imported, and scikit-survival is optional."""
    import sys

    found: list[type[Any]] = []
    for path in NON_FEDERATABLE_ESTIMATORS:
        module, _, name = path.rpartition(".")
        # An older library version may not have the class yet.
        cls = getattr(sys.modules.get(module), name, None)
        if isinstance(cls, type):
            found.append(cls)
    return tuple(found)


def non_federatable_estimator_reason(model: UserEstimator) -> str | None:
    """Return a user-facing reason string if ``model`` holds an estimator the
    platform refuses at upload (:data:`NON_FEDERATABLE_ESTIMATORS`), else ``None``.

    Recurses through ``Pipeline`` steps AND every meta-estimator / composition
    wrapper (``GridSearchCV`` and its candidates, ``CalibratedClassifierCV``,
    ``FeatureUnion``, ``ColumnTransformer``, voting/stacking, ...) via
    :func:`_resolve_estimators`, and uses ``isinstance`` so user subclasses are
    caught. Empty / ``"passthrough"`` compositions hold no estimator, so they are
    skipped; only a model too deeply nested to finish descending fails closed.
    """
    refused = _non_federatable_types()
    for estimator in _resolve_estimators(model):
        if estimator is _UNRESOLVABLE_ESTIMATOR:
            return (
                "This model is wrapped too deeply to resolve to a concrete "
                "estimator, so it cannot be validated for federated training. "
                "Please reduce the wrapper nesting."
            )
        if isinstance(estimator, refused):
            return (
                f"{type(estimator).__name__} is not supported for federated "
                "training on tracebloc, alone or as a step inside another model. "
                "Use another model type instead, e.g. LogisticRegression, "
                "RandomForest, a neural network or, for time to event, Cox PH."
            )
    return None


def refuse_non_federatable(checks: EstimatorChecks) -> None:
    """Refuse a model the platform would refuse at upload. Every framework of the
    scikit-learn family runs this: a file may declare one and build another's."""
    reason = non_federatable_estimator_reason(checks.model)
    if reason:
        checks.message = reason
        raise Exception(reason)


def non_averageable_estimator_reason(model: UserEstimator) -> str | None:
    """Return a user-facing reason string if ``model``'s final estimator has no
    cross-edge parameter average — i.e. it cannot be federated across multiple
    edges — else ``None``.

    Every estimator caught here trains perfectly well on a SINGLE edge and does
    NOT leak raw data (raw-data-bearing estimators are refused earlier, at
    upload, by :func:`non_federatable_estimator_reason`); they only have no
    coherent way to be *averaged* across edges:

    - single ``DecisionTree`` — no parameter-space average (use RandomForest or a
      boosting framework),
    - sklearn boosting (``GradientBoosting`` / ``HistGradientBoosting`` /
      ``AdaBoost``) — sequential, interdependent learners,
    - ``Stacking*`` — meta-learner fit on held-out base predictions,
    - ``ComplementNB`` — complement-weighted log-probabilities aren't a clean sum
      of per-edge counts.

    So they are refused only when linked to a *federated* (multi-edge) dataset —
    caught here in the client, before a training cycle is spent, instead of
    dead-lettering in the averaging service afterwards. This list mirrors the
    averaging-service refuse-list — ``service/framework_plugins.py``
    ``SklearnTabularPlugin._UNMERGEABLE`` / ``_reject_unmergeable`` (issue #112;
    Pipeline-unwrap #209). That service is allowlist-default: anything with no
    registered merger *and* not explicitly denied also fails there, so this
    client list is the fail-fast front door, not the only line of defence.

    ``isinstance`` (not exact class match) so user subclasses are caught, and
    :func:`final_estimator` unwraps ``Pipeline`` / search / calibration /
    one-vs-rest / multi-output wrappers, and those in
    :func:`_denylist_wrapper_types`, first so a wrapped denied estimator
    (e.g. ``GridSearchCV(DecisionTreeClassifier())``) can't slip past.
    ``RandomForest`` / ``Bagging`` / ``Voting`` / ``LinearSVC`` /
    XGBoost-LightGBM-CatBoost are NOT in the list — they are averageable and pass.
    The kernel SVMs are NOT here either: they store ``support_vectors_`` (raw
    rows) and are refused at upload as raw-data-bearing, not merely non-averageable.
    """
    from sklearn.ensemble import (  # pyright: ignore[reportMissingTypeStubs]
        AdaBoostClassifier,
        AdaBoostRegressor,
        GradientBoostingClassifier,
        GradientBoostingRegressor,
        HistGradientBoostingClassifier,
        HistGradientBoostingRegressor,
        StackingClassifier,
        StackingRegressor,
    )
    from sklearn.naive_bayes import ComplementNB  # pyright: ignore[reportMissingTypeStubs]
    from sklearn.tree import (  # pyright: ignore[reportMissingTypeStubs]
        DecisionTreeClassifier,
        DecisionTreeRegressor,
    )

    non_averageable = (
        DecisionTreeClassifier,
        DecisionTreeRegressor,
        GradientBoostingClassifier,
        GradientBoostingRegressor,
        HistGradientBoostingClassifier,
        HistGradientBoostingRegressor,
        AdaBoostClassifier,
        AdaBoostRegressor,
        StackingClassifier,
        StackingRegressor,
        ComplementNB,
    )
    estimator = final_estimator(model, also_unwrap=_denylist_wrapper_types())
    if isinstance(estimator, non_averageable):
        return (
            f"{type(estimator).__name__} has no coherent way to be averaged "
            "across edges (no cross-edge parameter average), so it cannot be "
            "used for federated learning on a multi-edge dataset."
        )
    return None


class SklearnChecks(EstimatorChecks):
    def is_model_supported(self) -> bool | None:
        from sklearn.base import (  # pyright: ignore[reportMissingTypeStubs]
            is_classifier,  # pyright: ignore[reportUnknownVariableType]
            is_regressor,  # pyright: ignore[reportUnknownVariableType]
        )

        # Before the classifier/regressor gate, so a refused transformer gets this
        # message rather than a generic "unsupported".
        refuse_non_federatable(self)

        supported = True
        if not (is_classifier(self.model) or is_regressor(self.model)):
            return False

        # Check for required methods
        required_methods = ["fit", "predict"]
        for method in required_methods:
            if not hasattr(self.model, method):  # pragma: no cover
                supported = False
            if not supported:  # pragma: no cover
                self.message = "\nModel file not provided as per docs: model does not support sklearn functions"  # pragma: no cover
                raise Exception("sklearn functions not supported")  # pragma: no cover
        self.progress_bar.update(3)

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False
    ) -> None:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + "need to override this function"
        )
