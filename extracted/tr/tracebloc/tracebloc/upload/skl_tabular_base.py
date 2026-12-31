"""Shared template for the sklearn tabular upload handlers (WS-U Step 2, #294).

The classifier/regressor pair was 81% similar; their 119/78-line
``average_weights`` override pair collapses onto the shared
``average_estimators(models, model_type, ensemble_cls)`` — the ensemble
class (``VotingClassifier`` / ``VotingRegressor``) arrives as a parameter,
the remaining per-family deltas live in class attributes plus the
``_average_family_specific`` hook.

Template contract (frozen by ``tests/upload/test_tabular_survival_bases_template.py``):
``small_training_loop`` = ``_smoke_dataloader()`` → per-batch
``_fit_batch(inputs, targets)`` (fit errors swallowed per batch) →
``_refuse_own_code`` (names the fit error when no batch fitted) →
``get_model_parameters`` dump; ``average_weights`` = ``_load_weight_pair()``
→ ``average_estimators`` → ``_save_averaged_model``.
"""

from collections.abc import Iterable
from typing import Any

import numpy as np

from tracebloc.upload.statistical_base import (
    StatisticalModelerBase,
    _final_estimator,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.exceptions import UnsupportedModelTypeError
from tracebloc.validation.sklearn_checks import SklearnChecks
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_params import get_model_parameters
from tracebloc.utils.constants import TRAINED_WEIGHTS_FILENAME


def _mean_if_aligned(arrays: Iterable[Any]) -> Any:
    """Elementwise mean of ``arrays``, or ``None`` when their shapes differ.

    Two fits of one estimator disagree on shape when they saw different class
    sets (``coef_`` is ``(n_classes, n_features)``, one row for binary); there
    is no parameter-wise mean of those.
    """
    as_arrays = [np.asarray(a) for a in arrays]
    if len({a.shape for a in as_arrays}) != 1:
        return None
    return np.mean(as_arrays, axis=0)


class SklTabularBase(StatisticalModelerBase, SklearnChecks):
    """Upload-time functional check template for sklearn tabular models."""

    _checks_class = SklearnChecks

    # --- per-family knobs (classifier/regressor set all four) ---

    #: ``VotingClassifier`` / ``VotingRegressor`` — handed to
    #: ``average_estimators`` as its ``ensemble_cls`` parameter.
    _ensemble_cls: Any = None
    #: model_type → estimator-name prefix; keys double as the family's set
    #: of ensemble-packed model types.
    #:
    #: This map drives an upload-time **smoke fit only**: ``average_estimators``
    #: packs the loaded estimators into a ``Voting*`` ensemble purely to prove
    #: the model fits and pickles, so single-edge upload keeps working. It is
    #: NOT an assertion that these model types are federated-averageable.
    #: Several of them (``DecisionTree`` / kernel ``SVC``/``NuSVC`` / sklearn
    #: boosting / ``Stacking*`` / ``ComplementNB``) have no cross-edge parameter
    #: average and are refused for a multi-edge dataset by the authoritative
    #: gates — the client's link-time ``non_averageable_estimator_reason`` and
    #: the averaging-service refuse-list. Keep the
    #: entries so those estimators still upload; do not read averageability into
    #: them (#361).
    _ensemble_prefixes: dict[str, str] = {}
    #: Extra kwargs for the ensemble class (classifier: ``voting="hard"``).
    _ensemble_kwargs: dict[str, Any] = {}
    #: model_types ``average_estimators`` averages parameter-wise.
    _parameter_averaged_model_types = ("linear", "neural_network")
    #: model_types the family's ``_average_family_specific`` handles.
    _family_model_types: tuple[str, ...] = ()
    #: ValueError template for unsupported model types.
    _unsupported_error = "model type {model_type} is not supported for Sklearn"

    @classmethod
    def supported_model_types(cls) -> tuple[str, ...]:
        """Every ``model_type`` ``average_estimators`` handles, in the order
        its branches try them."""
        return (
            *cls._parameter_averaged_model_types,
            *cls._ensemble_prefixes,
            *cls._family_model_types,
        )

    def _structure_checks(self) -> None:
        """Refuse a ``model_type`` the averaging step would refuse, before the
        smoke fit, with the values it handles."""
        super()._structure_checks()
        supported = self.supported_model_types()
        if self.model_type in supported:
            return
        choices = ", ".join(supported)
        task = f"sklearn {self.category}"
        if self.model_type:
            message = f"model_type {self.model_type!r} is not supported for {task}; use one"
        else:
            message = f"model_type missing from file; {task} needs one"
        raise UnsupportedModelTypeError(
            f"{message} of: {choices}.",
            fix=f"Set model_type in the model file to one of: {choices}. "
            f"Then run the check again.",
        )

    # --- hooks ---

    def _smoke_dataloader(self) -> Any:
        """Return the synthetic (inputs, targets) batch iterable."""
        raise NotImplementedError

    def _fit_batch(self, inputs: Any, targets: Any) -> None:
        """Fit the estimator on one synthetic batch (incl. dtype prep)."""
        raise NotImplementedError

    def _average_family_specific(
        self, models: list[Any], model_type: str, ensemble_cls: Any
    ) -> Any:
        """Family-specific averaging strategies beyond the shared table
        (classifier: naive Bayes, clustering). Default: unsupported."""
        raise ValueError(self._unsupported_error.format(model_type=model_type))

    # --- template ---

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False, criterion: Any = None
    ) -> None:
        fitted, fit_error = False, None
        try:
            for inputs, targets in self._smoke_dataloader():
                try:
                    self._fit_batch(inputs, targets)
                    fitted = True
                except Exception as error:  # noqa: BLE001 - fits the user's estimator on dummy data
                    # Dummy-data validation: some sklearn estimators can't
                    # fit on arbitrary generated batches. Skip those without
                    # swallowing KeyboardInterrupt/SystemExit.
                    fit_error = error

            self._refuse_own_code(None if fitted else fit_error)

            # dump weights from trained model will be used in averaging check
            get_model_parameters(
                model=self.model,
                weight_file_path=self.tmp_dir_path,
                weights_file_name=TRAINED_WEIGHTS_FILENAME,
                framework=self.framework,
                preweights=False,
            )
            if self.progress_bar is not None:
                self.progress_bar.update(1)
        except Exception as e:  # pragma: no cover
            self.message = f"\nModel not support training on {self.category} dataset as there is error {format_exception(e)} "
            raise

    def average_weights(self) -> None:
        """
        Average two weight dictionaries.
        """
        models = self._load_weight_pair()
        averaged_model = self.average_estimators(
            models, self.model_type, self._ensemble_cls
        )
        self._save_averaged_model(averaged_model)

    def average_estimators(
        self, models: list[Any], model_type: str, ensemble_cls: Any
    ) -> Any:
        """Combine the pretrained/trained estimator pair per ``model_type``.

        Parameter-averaged strategies (linear / neural_network, plus the
        classifier's naive Bayes) mutate the fitted attributes of
        ``self.model``'s final estimator in place and return it; ensemble
        strategies pack both loaded estimators into ``ensemble_cls``
        (``VotingClassifier`` / ``VotingRegressor``) instead.
        """
        averaged_model = self.model

        # NOTE: raw-data-bearing estimators (KNN / GaussianProcess / kernel SVM /
        # KernelPCA / …) never reach this upload-time averaging smoke check —
        # ``is_model_supported`` refuses them earlier in ``_structure_checks``
        # (issue #923), so no guard is needed here.

        if model_type == "linear":
            # Average coefficients and intercepts. Unwrap Pipelines to the
            # final estimator before reading fitted attributes.
            estimators = [_final_estimator(model) for model in models]
            if all(hasattr(est, "coef_") for est in estimators):
                coefs = _mean_if_aligned([est.coef_ for est in estimators])
                intercepts = _mean_if_aligned([est.intercept_ for est in estimators])
                if coefs is not None and intercepts is not None:
                    target = _final_estimator(averaged_model)
                    target.coef_ = coefs
                    target.intercept_ = intercepts
            # else: estimator(s) unfitted at this upload-time smoke check
            # (e.g. .fit failed on synthetic data), or fitted on different
            # class sets. Skip averaging and keep averaged_model as-is so the
            # upload proceeds.
            return averaged_model

        if model_type == "neural_network":
            # Average coefs_ and intercepts_ for each layer in MLP.
            # Unwrap Pipelines to the final estimator first.
            estimators = [_final_estimator(model) for model in models]
            if all(hasattr(est, "coefs_") for est in estimators):
                same_depth = len({len(est.coefs_) for est in estimators}) == 1
                coefs = [
                    _mean_if_aligned([est.coefs_[i] for est in estimators])
                    for i in range(len(estimators[0].coefs_))
                ] if same_depth else [None]
                intercepts = [
                    _mean_if_aligned([est.intercepts_[i] for est in estimators])
                    for i in range(len(estimators[0].intercepts_))
                ] if same_depth else [None]
                if not any(c is None for c in coefs + intercepts):
                    target = _final_estimator(averaged_model)
                    target.coefs_ = coefs
                    target.intercepts_ = intercepts
            # else: estimator(s) unfitted at this upload-time smoke check, or
            # fitted on different class sets — skip averaging and keep
            # averaged_model as-is.
            return averaged_model

        if model_type in self._ensemble_prefixes:
            # Upload-time smoke fit, NOT a federated-averageability claim (#361):
            # pack both loaded estimators into a voting ensemble (hard-voting
            # VotingClassifier for the classifier, prediction-averaging
            # VotingRegressor for the regressor) so the model proves it fits and
            # pickles, which is all single-edge upload requires. Whether the
            # estimator can actually be averaged across edges is decided by the
            # authoritative gates elsewhere: the client's link-time check and
            # the averaging-service refuse-list reject
            # the non-averageable ones (DecisionTree / kernel SVC / boosting /
            # Stacking / ComplementNB) on a multi-edge dataset.
            prefix = self._ensemble_prefixes[model_type]
            named_estimators = [
                (prefix + str(i), models[i]) for i in range(len(models))
            ]
            return ensemble_cls(estimators=named_estimators, **self._ensemble_kwargs)

        return self._average_family_specific(models, model_type, ensemble_cls)
