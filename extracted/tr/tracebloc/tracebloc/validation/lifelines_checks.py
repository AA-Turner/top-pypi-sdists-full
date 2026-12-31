from tracebloc.validation.estimator_checks import EstimatorChecks, UserEstimator
from tracebloc.validation.sklearn_checks import final_estimator, refuse_non_federatable


def non_averageable_lifelines_estimator_reason(model: UserEstimator) -> str | None:
    """Return a user-facing reason string if this lifelines model has no
    cross-edge federated merge — else ``None``.

    lifelines ships on the same pickle-family upload path as sklearn /
    scikit-survival (``_PICKLE_FRAMEWORKS``), so the link-time federated gate
    must cover it too — gating on ``sklearn`` alone would let these slip through
    and dead-letter in averaging. The averaging service registers a
    survival merger only for the Cox PH + AFT *parametric* fitters
    (``service/sklearn_mergers/survival.py`` ``SurvivalParametricMerger``:
    ``CoxPHFitter`` / ``WeibullAFTFitter`` / ``LogNormalAFTFitter`` /
    ``LogLogisticAFTFitter``) and is allowlist-default, so every other lifelines
    fitter — Kaplan-Meier, Nelson-Aalen, Aalen additive, time-varying Cox,
    generalized-gamma, piecewise-exponential, spline, the univariate
    ``*Fitter`` distributions, ... — has no coherent cross-edge merge.

    So this is an **allowlist** (unlike the sklearn / scikit-survival denylists):
    the four parametric fitters above (and subclasses, via ``isinstance``,
    mirroring the merger's ``supports``) pass; anything else linked to a
    multi-edge dataset is refused up front. Returns ``None`` when lifelines
    isn't installed (nothing to check).

    Uses :func:`final_estimator` (unwraps Pipeline / search / calibration
    wrappers) before the allowlist, matching the sklearn / scikit-survival
    gates — so a wrapped averageable fitter (e.g.
    ``Pipeline([..., CoxPHFitter()])``) still passes instead of being refused
    on the wrapper type.
    """
    try:
        from lifelines import (  # pyright: ignore[reportMissingTypeStubs]
            CoxPHFitter,
            LogLogisticAFTFitter,
            LogNormalAFTFitter,
            WeibullAFTFitter,
        )
    except ImportError:  # pragma: no cover - lifelines optional extra absent
        return None

    averageable = (
        CoxPHFitter,
        WeibullAFTFitter,
        LogNormalAFTFitter,
        LogLogisticAFTFitter,
    )
    estimator = final_estimator(model)
    if isinstance(estimator, averageable):
        return None
    return (
        f"{type(estimator).__name__} has no coherent way to be averaged across "
        "edges (no cross-edge parameter average), so it cannot be used for "
        "federated learning on a multi-edge dataset. Use CoxPHFitter or an AFT "
        "fitter (WeibullAFTFitter / LogNormalAFTFitter / LogLogisticAFTFitter) "
        "for federated survival analysis."
    )


class LifelinesChecks(EstimatorChecks):
    def is_model_supported(self) -> None:
        """
        Check if the model is a supported lifelines model.
        Validates that the model has required methods for survival analysis.
        """
        refuse_non_federatable(self)
        supported = True
        
        # Check for required methods - lifelines models must have fit()
        required_methods = ["fit"]
        for method in required_methods:
            if not hasattr(self.model, method):  # pragma: no cover
                supported = False
                break
        
        if not supported:  # pragma: no cover
            self.message = "\nModel file not provided as per docs: model does not support lifelines functions"  # pragma: no cover
            raise Exception("lifelines functions not supported")  # pragma: no cover
        
        # The risk-producing prediction method is verified AFTER the smoke-fit
        # (see LifelinesTimeToEvent._post_training_checks), NOT here: lifelines gates
        # some prediction methods behind fit(). CoxPHFitter exposes
        # predict_partial_hazard only once fitted (it delegates to an internal
        # fitter built in fit()), so a hasattr check on the *unfitted* instance
        # false-rejected Cox ("lifelines prediction methods not found"). AFT
        # fitters expose predict_expectation pre-fit, which is why only Cox hit
        # this. Verifying on the fitted model covers every fitter uniformly.
        self.progress_bar.update(3)

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False
    ) -> None:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + "need to override this function"
        )
