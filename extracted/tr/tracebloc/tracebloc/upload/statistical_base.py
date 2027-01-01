"""Shared scaffolding for the statistical upload modelers (WS-U Step 2, #294).

The four statistical modelers (sklearn tabular classifier/regressor,
lifelines / scikit-survival time-to-event) serialize the WHOLE fitted
estimator as their "weights" artifact (a pickle). Their four byte-identical
blocks — the ``__init__`` chain, weight-pair loading, averaged-model dump,
``load_averaged_weights`` — live here once; ``SklTabularBase`` /
``SurvivalTimeToEventBase`` own the family templates on top.

Registry dispatch is string-based on the concrete subclass module paths
(``tracebloc/utils/registry.py``), and backend's checker fork + notebooks
reference those paths — every subclass module path and class name is
preserved; only shared internals moved here.
"""

import os
import pickle
from typing import Any, cast

from tracebloc.client import TraceblocClient
from tracebloc.exceptions import ModelValidationError
from tracebloc.upload.model_upload import Model
from tracebloc.utils.constants import (
    PRETRAINED_WEIGHTS_FILENAME,
    TRAINED_WEIGHTS_FILENAME,
    AVERAGED_WEIGHTS_PATH,
)
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_params import pickled_model
from tracebloc.utils.pickled_weights import load_fitted_weights
from tracebloc.validation.own_code import own_code_in
from tracebloc.validation.sklearn_checks import final_estimator

# The canonical ``Pipeline``-unwrap helper lives in ``validation.sklearn_checks``
# — shared with the #923 non-federatable-estimator gate so the two unwrap paths
# can't diverge (Bugbot #336). Users may return a
# ``Pipeline([...preprocessing..., estimator])`` (the shipped model-zoo
# logistic-regression template is exactly this); the fitted attributes
# (``coef_`` / ``theta_`` / ``coefs_`` / ``params_`` / ``lambda_`` ...) live on
# the final step, so read/write them there. Re-exported under the original
# private name so the upload modules that import ``_final_estimator`` are
# unchanged.
_final_estimator = final_estimator


class StatisticalModelerBase(Model):
    """Shared ``__init__`` + pickled-estimator plumbing for the statistical
    upload modelers.

    ``_checks_class`` names the framework checks mixin whose ``__init__``
    runs after ``Model``'s (all three statistical mixins share the same
    signature). The mixin itself stays on the concrete class's MRO, so
    ``is_model_supported`` keeps resolving exactly as before.
    """

    _checks_class: Any = None
    tmp_dir_path: str
    progress_bar: Any
    average_weights_file_path: str | None
    model: Any
    classes: Any
    num_feature_points: Any
    model_type: str
    category: str

    def __init__(
        self,
        model_name: str,
        client: TraceblocClient,
        weights: bool,
        model_path: str,
        tmp_model_file_path: str,
        tmp_dir_path: str,
        progress_bar_1: Any,
        classes: Any,
        weights_path: str,
        model: Any,
        category: str,
        progress_bar: Any,
        message: str,
        framework: str,
        data_shape: Any,
        batch_size: int,
        model_type: str,
        num_feature_points: Any,
    ) -> None:
        super().__init__(
            model_name=model_name,
            client=client,
            weights=weights,
            model_path=model_path,
            tmp_model_file_path=tmp_model_file_path,
            tmp_dir_path=tmp_dir_path,
            progress_bar_1=progress_bar_1,
            classes=classes,
            weights_path=weights_path,
            framework=framework,
            data_shape=data_shape,
            batch_size=batch_size,
            model_type=model_type,
            num_feature_points=num_feature_points,
        )
        self._checks_class.__init__(
            self,
            model=model,
            category=category,
            progress_bar=progress_bar,
            message=message,
            classes=classes,
            model_type=model_type,
        )
        self.tmp_file_path = ""
        self.loss = None

    def _refuse_own_code(self, fit_error: Exception | None = None) -> None:
        """Refuse a trained model that holds the model file's own code, before
        it is pickled: training could not load it.

        ``fit_error`` is what the smoke fit raised, when it never succeeded. It is
        named too, for it can be the cause: a class that pickles as a library
        object does so only once it is fitted.
        """
        own = own_code_in(pickled_model(self.model, self.framework), self.tmp_dir_path)
        if own is None:
            return
        failed = "" if fit_error is None else f"; fit raised {format_exception(fit_error)}"
        raise ModelValidationError(
            f"the trained model holds {own} your model file defines, which training "
            f"cannot load{failed}; build it from the libraries' own classes"
        )

    def _load_weight_pair(self) -> list[Any]:
        """Load the pretrained/trained estimator pickles for the averaging
        self-check, setting ``average_weights_file_path`` for the save side.
        """
        weights: list[Any] = []
        weights_file_path_1 = os.path.join(
            self.tmp_dir_path, f"{PRETRAINED_WEIGHTS_FILENAME}.pkl"
        )
        weights_file_path_2 = os.path.join(
            self.tmp_dir_path, f"{TRAINED_WEIGHTS_FILENAME}.pkl"
        )
        self.average_weights_file_path = os.path.join(
            self.tmp_dir_path, f"{AVERAGED_WEIGHTS_PATH}.pkl"
        )
        if getattr(self, "weights", False):  # the user's own file, staged
            weights.append(load_fitted_weights(weights_file_path_1))
        else:
            with open(weights_file_path_1, "rb") as pkl_file:
                weights.append(pickle.load(pkl_file))
        with open(weights_file_path_2, "rb") as pkl_file:
            weights.append(pickle.load(pkl_file))
        return weights

    def _save_averaged_model(self, averaged_model: Any) -> None:
        """Persist the averaged estimator for ``load_averaged_weights``."""
        with open(cast(str, self.average_weights_file_path), "wb") as f:
            pickle.dump(averaged_model, f)
        del averaged_model
        self.progress_bar.update(1)

    def load_averaged_weights(self) -> None:
        """
        Load the averaged weights
        Set the model's weights using the averaged model.
        """
        try:
            with open(cast(str, self.average_weights_file_path), "rb") as f:
                self.model = pickle.load(f)

        except Exception as e:
            raise e

    def _stage_pretrained_weights(self) -> None:
        """Hold the user's weights file to the declared model, as PyTorch's staging
        does by loading it, so ``trains`` refuses what the upload refuses."""
        mismatch = self._pickled_weights_mismatch() if getattr(self, "weights", False) else None
        if mismatch:
            raise ModelValidationError(
                f"{self.framework} weights do not match the model: {mismatch}"
            )
        super()._stage_pretrained_weights()
