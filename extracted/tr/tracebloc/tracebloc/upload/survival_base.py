"""Shared template for the survival time-to-event upload handlers
(WS-U Step 2, #294).

The lifelines/scikit-survival pair was 75% similar — the smoke-fit differs
only in how the synthetic data is packaged for ``fit``, and their
``average_weights`` bodies shared the deepcopy/unwrap scaffold plus a
byte-identical generic ndarray fallback; only the per-family chain of
recognized fitted parameters differed. That chain is now the
``_averageable_params()`` hook: an ordered tuple of dict specs, walked
first-match-wins —

- ``require``: attrs ALL estimators must expose; each is mean-averaged onto
  the target (the ``all(hasattr(...))`` guards tolerate an unfitted
  estimator whose ``.fit`` failed on the synthetic upload-time data).
- ``optional``: averaged only if all estimators expose them (sksurv's
  ``intercept_``).
- ``optional_guarded``: like ``optional`` but None-filtered and skipped
  when the values do not average (lifelines' ``variance_matrix_``).
- ``keep_first_when``: if the first estimator exposes this attr, keep the
  first loaded model unaveraged (sksurv ensembles — see the subclass).

No spec matched → the generic fallback averages every public ndarray
attribute; on any error there it keeps the first loaded model. Contract
frozen by ``tests/upload/test_tabular_survival_bases_template.py``.
"""

import copy
from typing import Any

import numpy as np

from tracebloc.upload.statistical_base import (
    StatisticalModelerBase,
    _final_estimator,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_params import get_model_parameters
from tracebloc.utils.constants import TRAINED_WEIGHTS_FILENAME
from tracebloc.utils.time_to_event_utils import (
    generate_time_to_event_data,
)


#: One ``_averageable_params`` spec: ``require`` / ``optional`` /
#: ``optional_guarded`` name tuples, or ``keep_first_when`` an attribute name.
AveragingSpec = dict[str, Any]


class SurvivalTimeToEventBase(StatisticalModelerBase):
    """Upload-time functional check template for survival models."""

    # --- hooks ---

    def _fit_smoke(self, features: Any, duration: Any, event: Any) -> None:
        """Fit ``self.model`` on the synthetic survival data."""
        raise NotImplementedError

    def _averageable_params(self) -> tuple[AveragingSpec, ...]:
        """Return the ordered parameter-averaging specs for this family."""
        raise NotImplementedError

    # --- template ---

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False, criterion: Any = None
    ) -> None:
        """
        Run a small training loop on dummy time-to-event data.
        """
        try:
            # Generate time-to-event data
            features, duration, event = generate_time_to_event_data(
                num_samples=50,
                num_feature_points=self.num_feature_points,
            )

            self._fit_smoke(features, duration, event)
            self._refuse_own_code()

            # Dump weights from trained model will be used in averaging check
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
        Average two weight files for survival models.
        Weight files contain inner fitted models (not wrappers) so the
        backend can unpickle them; the averaged model is built from the
        loaded instances and saved as an inner model (never a wrapper).
        """
        weights = self._load_weight_pair()

        # Build averaged model from loaded inner models (never use self.model wrapper)
        averaged_model = copy.deepcopy(weights[0])

        # Unwrap Pipelines to their final estimator before reading fitted
        # attributes: the fitted params live on the final step, not the
        # Pipeline wrapper. ``target`` is the write side. The
        # ``all(hasattr(...))`` guards also tolerate an unfitted estimator
        # (its .fit may have failed on the synthetic upload-time data) so the
        # self-check never raises AttributeError.
        estimators = [_final_estimator(m) for m in weights]
        base = estimators[0]
        target = _final_estimator(averaged_model)

        for spec in self._averageable_params():
            keep_first_when = spec.get("keep_first_when")
            if keep_first_when is not None:
                if hasattr(base, keep_first_when):
                    averaged_model = weights[0]
                    break
                continue
            required = spec["require"]
            if not all(
                hasattr(est, attr) for attr in required for est in estimators
            ):
                continue
            for attr in required:
                setattr(
                    target,
                    attr,
                    np.mean([getattr(est, attr) for est in estimators], axis=0),
                )
            for attr in spec.get("optional", ()):
                if all(hasattr(est, attr) for est in estimators):
                    setattr(
                        target,
                        attr,
                        np.mean(
                            [getattr(est, attr) for est in estimators], axis=0
                        ),
                    )
            for attr in spec.get("optional_guarded", ()):
                if all(hasattr(est, attr) for est in estimators):
                    try:
                        values: list[Any] = [
                            getattr(est, attr, None) for est in estimators
                        ]
                        if all(v is not None for v in values):
                            setattr(target, attr, np.mean(values, axis=0))
                    except (TypeError, ValueError):  # values that do not average
                        pass
            break
        else:
            averaged_model = self._average_ndarray_attrs(
                weights, estimators, base, target, averaged_model
            )

        # Save averaged inner model (backend can unpickle; no wrapper)
        self._save_averaged_model(averaged_model)

    @staticmethod
    def _average_ndarray_attrs(
        weights: list[Any], estimators: list[Any], base: Any, target: Any, averaged_model: Any
    ) -> Any:
        """Generic fallback: average every public ndarray attribute all
        estimators expose; keep the first loaded model on any error."""
        try:
            for attr in dir(base):
                if not attr.startswith("_") and hasattr(base, attr):
                    try:
                        attr_value = getattr(base, attr)
                        if isinstance(attr_value, np.ndarray) and all(
                            hasattr(est, attr) for est in estimators
                        ):
                            avg_value = np.mean(
                                [getattr(est, attr) for est in estimators],
                                axis=0,
                            )
                            setattr(target, attr, avg_value)
                    except (AttributeError, TypeError):
                        pass
        except Exception:  # noqa: BLE001 - reads every public attribute of the user's estimator
            averaged_model = weights[0]
        return averaged_model
