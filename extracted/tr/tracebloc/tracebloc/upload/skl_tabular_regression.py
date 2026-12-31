from typing import Any

import numpy as np

from sklearn.ensemble import VotingRegressor  # pyright: ignore[reportMissingTypeStubs]

from tracebloc.upload.skl_tabular_base import SklTabularBase
from tracebloc.utils.tabular_regression_utils import get_regression_numpy_batches


class SklearnTabularRegressor(SklTabularBase):
    """sklearn tabular regression upload handler: NumPy regression batches
    (no torch; single-output targets squeezed) and
    prediction-averaging ``VotingRegressor`` ensembles."""

    _ensemble_cls = VotingRegressor
    #: Historical prefix ternary: ``svr_`` for SVM, ``tree_`` for
    #: tree/ensemble, ``<model_type>_`` for the boosting libraries. No
    #: "catboost" here — it was never in the regressor's ensemble set and
    #: keeps raising the unsupported-type error. Like the classifier, these
    #: entries pack a no-op upload smoke-fit ensemble, not a
    #: federated-averageability claim — see ``SklTabularBase._ensemble_prefixes``
    #: and #361.
    _ensemble_prefixes = {
        "tree": "tree_",
        "ensemble": "tree_",
        "xgboost": "xgboost_",
        "lightgbm": "lightgbm_",
        "svm": "svr_",
    }
    _ensemble_kwargs = {}
    _unsupported_error = (
        "model type {model_type} is not supported for Sklearn regression"
    )

    def _smoke_dataloader(self) -> Any:
        return get_regression_numpy_batches(
            num_feature_points=self.num_feature_points,
            output_dim=self.classes,
        )

    def _fit_batch(self, inputs: Any, targets: Any) -> None:
        inputs_np, targets_np = np.asarray(inputs), np.asarray(targets)
        # Handle single output vs multi-output
        if targets_np.ndim > 1 and targets_np.shape[1] == 1:
            targets_np = targets_np.squeeze()
        self.model.fit(inputs_np, targets_np)


# --- Deprecated aliases (see compat/deprecation.py) ---
from tracebloc.compat.deprecation import deprecated_aliases

__getattr__, __dir__ = deprecated_aliases({
    "SKLTabularRegression": "SklearnTabularRegressor",
})
