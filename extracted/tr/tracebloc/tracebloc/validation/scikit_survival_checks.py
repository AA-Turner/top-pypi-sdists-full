from tracebloc.validation.estimator_checks import EstimatorChecks, UserEstimator
from tracebloc.validation.sklearn_checks import final_estimator, refuse_non_federatable


def non_averageable_survival_estimator_reason(model: UserEstimator) -> str | None:
    """Return a user-facing reason string if this scikit-survival model has no
    cross-edge federated merge — else ``None``.

    scikit-survival ships on the same pickle-family upload path as plain
    sklearn (``_PICKLE_FRAMEWORKS``), so the link-time federated gate must cover
    it too — naming only ``sklearn`` would let these slip through and
    dead-letter in averaging. The averaging service registers
    survival mergers only for Cox PH (``CoxPHSurvivalAnalysis``), the
    tree-bagging forests (``RandomSurvivalForest`` / ``ExtraSurvivalTrees``) and
    the gradient-boosted survival ensembles (``GradientBoostingSurvivalAnalysis``
    / ``ComponentwiseGradientBoostingSurvivalAnalysis``), and it is
    allowlist-default — so every other survival estimator (``SurvivalTree`` /
    ``ExtraSurvivalTree``, the survival SVMs, ``CoxnetSurvivalAnalysis``,
    ``IPCRidge``, the ``sksurv.meta`` ``Stacking`` / ``EnsembleSelection``
    meta-estimators, ...) has no coherent cross-edge merge.

    So this is an **allowlist** (like lifelines, and matching the service's
    allowlist-default semantics): those five mergeable estimators — and
    subclasses, via ``isinstance`` (e.g. ``ExtraSurvivalTrees`` and the extra
    survival forest pass) — link fine; every *other* scikit-survival estimator
    on a multi-edge dataset is refused up front. A denylist here would silently
    fail open on any estimator not explicitly enumerated (e.g. a new sksurv
    class or ``sksurv.meta.Stacking``), which is exactly the dead-letter this
    gate exists to prevent.

    Uses :func:`final_estimator` (unwraps Pipeline / search / calibration
    wrappers) so a wrapped mergeable estimator still passes. Returns ``None``
    when scikit-survival isn't installed (nothing to check).
    """
    averageable: list[type[object]] = []

    def _collect(module: str, *names: str) -> None:
        import importlib

        try:
            mod = importlib.import_module(module)
        except ImportError:  # pragma: no cover - sksurv optional extra absent
            return
        for name in names:
            cls = getattr(mod, name, None)
            if cls is not None:
                averageable.append(cls)

    _collect("sksurv.linear_model", "CoxPHSurvivalAnalysis")
    _collect(
        "sksurv.ensemble",
        "RandomSurvivalForest",
        "ExtraSurvivalTrees",
        "GradientBoostingSurvivalAnalysis",
        "ComponentwiseGradientBoostingSurvivalAnalysis",
    )

    if not averageable:  # pragma: no cover - sksurv absent
        return None

    estimator = final_estimator(model)
    if isinstance(estimator, tuple(averageable)):
        return None
    return (
        f"{type(estimator).__name__} has no coherent way to be averaged "
        "across edges (no cross-edge parameter average), so it cannot be used "
        "for federated learning on a multi-edge dataset. Use Cox PH "
        "(CoxPHSurvivalAnalysis), a survival forest (RandomSurvivalForest / "
        "ExtraSurvivalTrees) or a survival booster "
        "(GradientBoostingSurvivalAnalysis / "
        "ComponentwiseGradientBoostingSurvivalAnalysis) for federated survival "
        "analysis."
    )


class ScikitSurvivalChecks(EstimatorChecks):
    def is_model_supported(self) -> None:
        """
        Check if the model is a supported scikit_survival model.
        Validates that the model has required methods for survival analysis.
        """
        refuse_non_federatable(self)
        supported = True
        
        # Check for required methods - scikit_survival models must have fit()
        required_methods = ["fit"]
        for method in required_methods:
            if not hasattr(self.model, method):  # pragma: no cover
                supported = False
                break
        
        if not supported:  # pragma: no cover
            self.message = "\nModel file not provided as per docs: model does not support scikit_survival functions"  # pragma: no cover
            raise Exception("scikit_survival functions not supported")  # pragma: no cover
        
        # The client extracts risk via model.predict(X) uniformly across
        # sksurv estimators (core/domains/time_to_event/
        # scikit_survival_strategy.py — .predict returns the risk score), so
        # .predict is the method that must exist. The survival-curve methods
        # (predict_survival_function / predict_cumulative_hazard_function) are
        # NOT sufficient on their own — a model exposing only those would pass
        # upload and then AttributeError at the client. All standard sksurv
        # estimators expose .predict. Keep in sync with the client strategy.
        prediction_methods = [
            "predict",
        ]
        has_prediction_method = any(
            hasattr(self.model, method) for method in prediction_methods
        )
        
        if not has_prediction_method:
            self.message = "\nModel file not provided as per docs: scikit_survival model must have at least one prediction method"
            raise Exception("scikit_survival prediction methods not found")
        
        self.progress_bar.update(3)

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False
    ) -> None:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + "need to override this function"
        )
