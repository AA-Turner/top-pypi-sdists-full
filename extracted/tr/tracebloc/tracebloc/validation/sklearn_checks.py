from collections.abc import Iterator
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


def final_estimator(model: UserEstimator) -> UserEstimator:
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
    :func:`_transparent_wrapper_types`, iterating so nested wrappers
    (``Pipeline([..., GridSearchCV(SVC())])``) resolve to the innermost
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

    wrapper_types = _transparent_wrapper_types()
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
    if model is None or isinstance(model, (str, bytes, bool, int, float, complex)):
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

    if isinstance(model, abc.Mapping):
        return list(cast("abc.Mapping[object, object]", model).values())
    if isinstance(model, collections.deque):
        return list(cast("collections.deque[object]", model))
    if isinstance(model, (abc.Sequence, abc.Set)) and not isinstance(
        model, (str, bytes, bytearray)
    ):
        try:
            return list(cast("abc.Iterable[object]", model))
        except Exception:  # noqa: BLE001 - iterates the user's own container
            return []
    values: list[object] = []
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


def _non_federatable_estimator_types() -> tuple[type[Any], ...] | None:
    """The raw-data-bearing estimator classes ``non_federatable_estimator_reason``
    refuses, or ``None`` without sklearn."""
    try:
        from sklearn.decomposition import KernelPCA  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.gaussian_process import (  # pyright: ignore[reportMissingTypeStubs]
            GaussianProcessClassifier,
            GaussianProcessRegressor,
        )
        from sklearn.impute import KNNImputer  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.kernel_approximation import Nystroem  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.kernel_ridge import KernelRidge  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.manifold import Isomap, LocallyLinearEmbedding  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.neighbors import (  # pyright: ignore[reportMissingTypeStubs]
            KernelDensity,
            KNeighborsClassifier,
            KNeighborsRegressor,
            KNeighborsTransformer,
            LocalOutlierFactor,
            NearestNeighbors,
            RadiusNeighborsClassifier,
            RadiusNeighborsRegressor,
            RadiusNeighborsTransformer,
        )
        from sklearn.semi_supervised import LabelPropagation, LabelSpreading  # pyright: ignore[reportMissingTypeStubs]
        from sklearn.svm import NuSVC, NuSVR, OneClassSVM, SVC, SVR  # pyright: ignore[reportMissingTypeStubs]
    except ImportError:  # pragma: no cover - sklearn present on this path
        return None

    return (
        # neighbors — keep the training matrix as ``_fit_X`` (+ ``_fit_y``)
        KNeighborsClassifier,
        KNeighborsRegressor,
        RadiusNeighborsClassifier,
        RadiusNeighborsRegressor,
        NearestNeighbors,
        LocalOutlierFactor,
        KNeighborsTransformer,
        RadiusNeighborsTransformer,
        # kernel density — stores the training points in ``tree_``
        KernelDensity,
        # label propagation / spreading — store the training matrix as ``X_``
        LabelPropagation,
        LabelSpreading,
        # manifold embeddings — keep the fit rows in ``nbrs_._fit_X`` after fit
        Isomap,
        LocallyLinearEmbedding,
        # gaussian process — store ``X_train_`` + the kernel Gram matrix
        GaussianProcessClassifier,
        GaussianProcessRegressor,
        # kernel PCA / kernel ridge — store the fit data as ``X_fit_``
        KernelPCA,
        KernelRidge,
        # Nystroem — stores a subset of training rows as ``components_``
        Nystroem,
        # KNN imputer — stores the fit matrix as ``_fit_X`` for neighbor lookup
        KNNImputer,
        # SVMs — persist ``support_vectors_`` (literal training rows)
        SVC,
        NuSVC,
        SVR,
        NuSVR,
        OneClassSVM,
    )


def non_federatable_estimator_reason(model: UserEstimator) -> str | None:
    """Return a user-facing reason string if ``model`` resolves to a
    raw-data-bearing sklearn estimator (one that keeps the training rows inside
    the fitted model), else ``None``.

    Denylist: the neighbors family — ``KNeighbors*`` / ``RadiusNeighbors*`` /
    ``NearestNeighbors`` / ``LocalOutlierFactor`` / the ``*NeighborsTransformer``s
    (``_fit_X``/``_fit_y``); ``KernelDensity`` (training points in ``tree_``);
    ``LabelPropagation`` / ``LabelSpreading`` (``X_``); ``Isomap`` /
    ``LocallyLinearEmbedding`` (fit rows in ``nbrs_._fit_X``); ``GaussianProcess*``
    (``X_train_`` + kernel Gram matrix); ``KernelPCA`` / ``KernelRidge``
    (``X_fit_``); ``Nystroem`` (``components_``); ``KNNImputer`` (``_fit_X``);
    and the kernel SVMs ``SVC``/``NuSVC``/``SVR``/``NuSVR``/``OneClassSVM``
    (``support_vectors_``). Search wrappers' ``param_grid`` /
    ``param_distributions`` candidates are walked too.

    In federated training the fitted model is downloadable by the data
    scientist, so returning one would expose each site's private rows — a
    cross-account leak that is a property of the algorithm. These are therefore
    REFUSED AT UPLOAD (mirrors the backend's check-model gate).

    Recurses through ``Pipeline`` steps AND every meta-estimator / composition
    wrapper (``GridSearchCV``, ``CalibratedClassifierCV``, ``FeatureUnion``,
    ``ColumnTransformer``, voting/stacking, …) via :func:`_resolve_estimators`,
    uses ``isinstance`` so user subclasses are caught. Empty / ``"passthrough"``
    compositions hold no estimator and no data, so they are skipped (not
    flagged); only a model too deeply nested to finish descending fails closed.
    """
    non_federatable = _non_federatable_estimator_types()
    if non_federatable is None:  # pragma: no cover - sklearn present on this path
        return None
    for estimator in _resolve_estimators(model):
        if estimator is _UNRESOLVABLE_ESTIMATOR:
            return (
                "This model is wrapped too deeply to resolve to a concrete "
                "estimator, so it cannot be validated for federated training. "
                "Please reduce the wrapper nesting."
            )
        if isinstance(estimator, non_federatable):
            return (
                f"{type(estimator).__name__} is not supported: it stores the raw "
                "training data inside the fitted model, so a trained model would "
                "expose each site's private rows. Use a parametric model (e.g. "
                "LogisticRegression, RandomForest, or a neural network) instead."
            )
    return None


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
    one-vs-rest / multi-output wrappers first so a wrapped denied estimator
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
    estimator = final_estimator(model)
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

        # Refuse raw-data-bearing estimators at UPLOAD (issue #923): the fitted
        # model would expose each site's private rows once downloaded. Run this
        # before the classifier/regressor gate so a bare transformer that
        # memorises the data (KernelPCA, a neighbors transformer) still gets the
        # clear, specific message rather than a generic "unsupported".
        reason = non_federatable_estimator_reason(self.model)
        if reason:
            self.message = reason
            raise Exception(reason)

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
