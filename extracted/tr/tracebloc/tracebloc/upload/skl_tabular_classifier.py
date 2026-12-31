from typing import Any

from sklearn.ensemble import VotingClassifier  # pyright: ignore[reportMissingTypeStubs]

from tracebloc.upload.skl_tabular_base import (
    SklTabularBase,
    _mean_if_aligned,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.upload.statistical_base import _final_estimator  # pyright: ignore[reportPrivateUsage]
from tracebloc.utils.tabular_classification_utils import get_numpy_batches


class SklearnTabularClassifier(SklTabularBase):
    """sklearn tabular classification upload handler: classification
    dataloader, hard-voting ``VotingClassifier`` ensembles (incl. catboost),
    plus the naive-Bayes / clustering averaging strategies."""

    _ensemble_cls = VotingClassifier
    #: All tree-ish types share the historical "tree_" estimator names; SVM
    #: keeps "svc_". These entries pack a no-op upload smoke-fit ensemble, not a
    #: federated-averageability claim — see ``SklTabularBase._ensemble_prefixes``
    #: and #361.
    _ensemble_prefixes = {
        "tree": "tree_",
        "ensemble": "tree_",
        "catboost": "tree_",
        "xgboost": "tree_",
        "lightgbm": "tree_",
        "svm": "svc_",
    }
    _ensemble_kwargs = {"voting": "hard"}
    _family_model_types = ("naive", "clustering")
    _unsupported_error = "model type {model_type} is not supported for Sklearn"

    def _smoke_dataloader(self) -> Any:
        # NumPy batches, not a torch DataLoader: sklearn estimators fit on
        # arrays directly, and the sklearn upload path must not require torch.
        return get_numpy_batches(
            num_feature_points=self.num_feature_points, num_classes=self.classes
        )

    def _fit_batch(self, inputs: Any, targets: Any) -> None:
        self.model.fit(inputs, targets)

    def _average_family_specific(
        self, models: list[Any], model_type: str, ensemble_cls: Any
    ) -> Any:
        averaged_model = self.model

        if model_type == "naive":
            # Unwrap Pipelines to the final estimator first.
            estimators = [_final_estimator(model) for model in models]
            target = _final_estimator(averaged_model)

            if all(hasattr(est, "theta_") for est in estimators):
                # GaussianNB: average theta_ (means) and sigma_ (variances).
                thetas = _mean_if_aligned([est.theta_ for est in estimators])
                if thetas is None:
                    # Fitted on different class sets: nothing to average.
                    return averaged_model
                target.theta_ = thetas
                try:
                    sigmas = _mean_if_aligned([est.sigma_ for est in estimators])
                    if sigmas is None:
                        return averaged_model
                    target.sigma_ = sigmas
                # Not every naive-Bayes variant exposes ``sigma_`` (GaussianNB
                # dropped it for ``var_``), or values that do not average.
                except (AttributeError, TypeError, ValueError):
                    pass
                return averaged_model

            # Count-based NB (MultinomialNB / BernoulliNB / CategoricalNB): the
            # parameters are closed-form functions of integer counts, so pool
            # the per-class / per-feature counts and let sklearn recompute the
            # log-probabilities — the same exact Cat-1 merge the averaging
            # service performs (service/sklearn_mergers/naive_bayes.py). Before
            # #362 these fell straight through this branch unaveraged, so the
            # smoke check silently returned the un-merged model.
            #
            # ComplementNB is intentionally excluded: its complement-weighted
            # log-probabilities aren't a clean sum of per-edge counts, so the
            # service refuses it as unmergeable and the client's link-time
            # denylist matches (ComplementNB only, #353). Single-edge upload is
            # still allowed, so it falls through unaveraged like any other
            # non-averageable estimator.
            from sklearn.naive_bayes import ComplementNB  # pyright: ignore[reportMissingTypeStubs]

            count_based = all(hasattr(est, "class_count_") for est in estimators)
            if count_based and not isinstance(target, ComplementNB):
                target.class_count_ = sum(est.class_count_ for est in estimators)
                if all(hasattr(est, "category_count_") for est in estimators):
                    # CategoricalNB: sum the per-feature category-count tables.
                    n_feat = len(target.category_count_)
                    target.category_count_ = [
                        sum(est.category_count_[f] for est in estimators)
                        for f in range(n_feat)
                    ]
                elif all(hasattr(est, "feature_count_") for est in estimators):
                    # MultinomialNB / BernoulliNB.
                    target.feature_count_ = sum(
                        est.feature_count_ for est in estimators
                    )
                target._update_feature_log_prob(target.alpha)
                target._update_class_log_prior()
            # else: estimator(s) unfitted at this upload-time smoke check, or
            # ComplementNB — skip averaging and keep averaged_model as-is.
            return averaged_model

        if model_type == "clustering":
            # Ensemble strategy for k-NN. Historical behavior preserved
            # verbatim: this iterates over the *string* ``self.model_type``
            # (10 chars of "clustering"), not over the loaded models —
            # candidate for a behavior-changing fix in a follow-up, kept
            # as-is in this behavior-preserving refactor.
            voting_classifiers = [
                ("knn_" + str(i), self.model_type[i])
                for i in range(len(self.model_type))
            ]
            return ensemble_cls(estimators=voting_classifiers, voting="soft")

        return super()._average_family_specific(models, model_type, ensemble_cls)


# --- Deprecated aliases (see compat/deprecation.py) ---
from tracebloc.compat.deprecation import deprecated_aliases

__getattr__, __dir__ = deprecated_aliases({
    "SKLTabularClassifier": "SklearnTabularClassifier",
})
