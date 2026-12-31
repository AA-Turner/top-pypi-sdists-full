"""Model parameters: PEFT-aware state extraction, parameter dumps and counts,
and weight-array resizing."""

import logging
import os
import pickle
import pickletools
from collections.abc import Sequence
from typing import Any

from termcolor import colored

from tracebloc.console.logger import say
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
)

#: The user's model, of any framework: typed only by its model file.
UserModel = Any
#: A numpy array, imported lazily here.
Array = Any


def _is_peft_model(model: UserModel) -> bool:
    """True if ``model`` is a PEFT-wrapped module (LoRA/adapters/etc.).

    Detected via the ``peft_config`` attribute that ``get_peft_model``
    attaches. Falls back to a class-name check so we don't hard-require
    ``peft`` to be importable here.
    """
    if hasattr(model, "peft_config"):
        return True
    cls_name = type(model).__name__
    return cls_name.startswith("Peft") or cls_name == "LoraModel"


def _peft_subset_keys(model: UserModel) -> set[str]:
    """Names in ``model.state_dict()`` we need to persist for a PEFT model.

    Includes:
      * every parameter with ``requires_grad=True`` (LoRA A/B + any
        ``modules_to_save`` heads — PEFT sets ``requires_grad`` on those);
      * every **buffer** belonging to a module that owns at least one
        trainable parameter. This catches BatchNorm ``running_mean`` /
        ``running_var`` inside a ``modules_to_save`` head — buffers don't
        appear in ``named_parameters()`` and would otherwise be silently
        dropped on round-trip, producing stale stats after
        ``load_averaged_weights``.
    """
    trainable_param_names: set[str] = {
        n for n, p in model.named_parameters() if p.requires_grad
    }
    # Module names that directly own a trainable parameter. ``recurse=False``
    # is critical — otherwise a frozen leaf module would be flagged just
    # because its trainable LoRA sibling lives under the same parent.
    modules_with_trainable: set[str] = {
        name
        for name, module in model.named_modules()
        if any(p.requires_grad for p in module.parameters(recurse=False))
    }
    buffer_names: set[str] = set()
    for buf_name, _ in model.named_buffers():
        # ``buf_name`` is e.g. ``base_model.model.classifier.bn.running_mean``.
        # Strip the trailing ``.<bufname>`` to get the owning module.
        owner = buf_name.rsplit(".", 1)[0] if "." in buf_name else ""
        if owner in modules_with_trainable:
            buffer_names.add(buf_name)
    return trainable_param_names | buffer_names


def _pytorch_state_for_dump(model: UserModel) -> tuple[list[str], list[Array]]:
    """Return ``(keys, tensors)`` to persist for the local averaging check.

    PEFT models: skip the frozen base entirely — averaging multi-GB
    backbones is wasted I/O and OOM-prone. Round-trip only the trainable
    subset (see ``_peft_subset_keys``).

    Caller is responsible for routing non-PEFT models through the
    full-state_dict path in ``get_model_parameters``; this helper is
    PEFT-only.
    """
    keep = _peft_subset_keys(model)
    sd: dict[str, Any] = model.state_dict()
    keys = [k for k in sd.keys() if k in keep]
    # ``.float()`` upcasts bf16/fp16 to fp32 — numpy has no bfloat16 dtype,
    # so a direct ``.numpy()`` on a bf16 model raises "Got unsupported
    # ScalarType BFloat16". No-op for models already in fp32.
    tensors = [sd[k].detach().cpu().float().numpy() for k in keys]
    return keys, tensors


def pickled_model(model: UserModel, framework: str) -> UserModel:
    """The object a statistical framework's weights file pickles for ``model``.

    For lifelines/scikit_survival: only the inner model if this is a wrapper
    (has ``_model``). Backend unpickles by importing the class module; wrapper
    classes come from user files (e.g. 13258_..._CoxPHFitter) and are not
    importable on the backend, causing "No module named '...'".
    """
    if framework in (LIFELINES_FRAMEWORK, SCIKIT_SURVIVAL_FRAMEWORK):
        return getattr(model, "_model", model)
    return model


def get_model_parameters(**kwargs: Any) -> None:
    model: UserModel = kwargs["model"]
    framework: str = kwargs["framework"]

    # ``parameters`` becomes either a flat list (legacy format, full
    # state_dict) or a dict ``{"format": "subset_v1", "keys": [...],
    # "values": [...]}`` for the PEFT path. ``average_weights`` and
    # ``load_averaged_weights`` understand both shapes.
    parameters: dict[str, Any] | list[Array] | None = None
    if framework == PYTORCH_FRAMEWORK:
        # Kept from the original body: imports torch first.
        import torch  # noqa: F401  # pyright: ignore[reportUnusedImport]

        if kwargs["preweights"]:
            from tracebloc.utils.weight_loaders import load_staged_seed

            # Staged file (see Model.copy_weights_if_enabled) keeps key names
            # verbatim; strip a wrapper prefix here against the loaded model,
            # keeping a prefix the model itself carries (e.g. self.model=timm ->
            # model.<...>) instead of a strict-load reject. The load obeys
            # the backbone-seed contract — the SAME rule check_weights
            # applies, because this gate sees the SAME artifact and runs FIRST.
            load_staged_seed(
                model,
                os.path.join(
                    kwargs["weight_file_path"], f"{kwargs['weights_file_name']}.pth"
                ),
                kwargs.get("seed_prefixes") or (),
            )
        if _is_peft_model(model):
            keys, tensors = _pytorch_state_for_dump(model)
            parameters = {
                "format": "subset_v1",
                "keys": keys,
                "values": tensors,
            }
        else:
            # ``.float()``: numpy can't represent bf16/fp16 — upcast first.
            parameters = [
                v.cpu().float().numpy() for _, v in model.state_dict().items()
            ]
    else:
        parameters = None

    weight_file_path: str = kwargs["weight_file_path"]
    weights_file_name: str = kwargs["weights_file_name"]

    if parameters:
        with open(
            os.path.join(weight_file_path, f"{weights_file_name}.pkl"), "wb"
        ) as f:
            pickled = pickle.dumps(parameters)
            optimized_pickle = pickletools.optimize(pickled)
            f.write(optimized_pickle)
    else:
        to_save = pickled_model(model, framework)
        with open(
            os.path.join(weight_file_path, f"{weights_file_name}.pkl"), "wb"
        ) as f:
            pickle.dump(to_save, f)

    del parameters


#: The count reported for an estimator that exposes nothing to count.
_FALLBACK_PARAMS_COUNT = 400


def _ensemble_params_count(framework: str, estimators: Any) -> int:
    """Sum of the counts of an ensemble's fitted members (``estimators_``).

    Boosting models keep a 2-D array, one row per stage and one column per
    class, so an array is flattened first. A fit that failed on the check's
    synthetic data can leave it empty or part-filled with ``None``: with no
    member to count, the answer is the fallback, not a zero that refuses the link.
    """
    import numpy as np

    # Only an array is flattened: an ensemble is itself a sequence, so turning a
    # list of them into an array would unpack them.
    members: Any = estimators.ravel() if isinstance(estimators, np.ndarray) else estimators  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    fitted = [est for est in members if est is not None]
    if not fitted:
        return _FALLBACK_PARAMS_COUNT
    return sum(
        get_model_params_count(framework=framework, model=est, check_zero=False)
        for est in fitted
    )


def _sklearn_params_count(model: UserModel) -> int:
    """Parameter count of a fitted scikit-learn model."""
    # Count parameters for sklearn models
    if hasattr(model, "coef_") and model.coef_ is not None:
        coef_count = model.coef_.size  # Number of elements in coef_
        intercept_count = (
            model.intercept_.size
            if (hasattr(model, "intercept_") and model.intercept_ is not None)
            else 0
        )
        params_count = coef_count + intercept_count
    elif hasattr(model, "tree_"):  # For tree-based models
        tree = model.tree_
        params_count = tree.capacity  # Number of nodes in the tree
    elif hasattr(model, "estimators_"):  # For ensemble models
        params_count = _ensemble_params_count("sklearn", model.estimators_)
    else:
        params_count = _FALLBACK_PARAMS_COUNT
    return params_count


def _lifelines_params_count(model: UserModel) -> int:
    """Parameter count of a fitted lifelines model."""
    # Count parameters for lifelines models
    if hasattr(model, "params_") and model.params_ is not None:
        # Cox models and most lifelines models have params_ attribute
        params_count = (
            model.params_.size
            if hasattr(model.params_, "size")
            else len(model.params_)
        )
    elif hasattr(model, "lambda_") and hasattr(model, "rho_"):
        # AFT models might have lambda_ and rho_ parameters
        lambda_count = (
            model.lambda_.size
            if hasattr(model.lambda_, "size")
            else len(model.lambda_)
            if hasattr(model.lambda_, "__len__")
            else 1
        )
        rho_count = (
            model.rho_.size
            if hasattr(model.rho_, "size")
            else len(model.rho_)
            if hasattr(model.rho_, "__len__")
            else 1
        )
        params_count = lambda_count + rho_count
    else:
        # Default fallback for lifelines models
        params_count = _FALLBACK_PARAMS_COUNT
    return params_count


def _scikit_survival_params_count(model: UserModel) -> int:
    """Parameter count of a fitted scikit-survival model."""
    # Count parameters for scikit_survival models (similar to sklearn)
    if hasattr(model, "coef_") and model.coef_ is not None:
        coef_count = model.coef_.size  # Number of elements in coef_
        intercept_count = (
            model.intercept_.size
            if (hasattr(model, "intercept_") and model.intercept_ is not None)
            else 0
        )
        params_count = coef_count + intercept_count
    # tree_ and estimators_ are checked BEFORE feature_importances_ on purpose:
    # RandomSurvivalForest and its trees raise NotImplementedError on
    # feature_importances_, so ``hasattr(model, "feature_importances_")`` itself
    # raises for them. Tree ensembles (RSF / GBS) sum their trees' nodes.
    elif hasattr(model, "tree_"):
        params_count = model.tree_.capacity  # Number of nodes in the tree
    elif hasattr(model, "estimators_"):  # For ensemble models
        params_count = _ensemble_params_count("scikit_survival", model.estimators_)
    elif hasattr(model, "feature_importances_"):  # For tree-based models
        # Count feature importances as a proxy for parameters
        params_count = (
            model.feature_importances_.size
            if hasattr(model.feature_importances_, "size")
            else len(model.feature_importances_)
        )
    else:
        params_count = _FALLBACK_PARAMS_COUNT
    return params_count


def _pytorch_params_count(model: UserModel) -> int:
    """Trainable parameter count of a PyTorch-style model."""
    # Default: PyTorch-style parameter counting
    params_count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return params_count


def get_model_params_count(
    framework: str = "pytorch", model: UserModel = None, check_zero: bool = True
) -> int:
    """
    calculate total trainable parameters of a given model

    Args:
        framework: The framework of the model (sklearn, pytorch, lifelines, scikit_survival)
        model: The model object
        check_zero: Whether to check and raise error if parameters count is zero.
                    Set to False for recursive calls in ensemble models.
    """
    if framework == SKLEARN_FRAMEWORK:
        params_count = _sklearn_params_count(model)
    elif framework == LIFELINES_FRAMEWORK:
        params_count = _lifelines_params_count(model)
    elif framework == SCIKIT_SURVIVAL_FRAMEWORK:
        params_count = _scikit_survival_params_count(model)
    else:
        params_count = _pytorch_params_count(model)

    # Check if model has zero parameters (only for top-level calls)
    if check_zero and params_count == 0:
        text = colored(
            "Error: Model parameters count is zero. Please try to upload model again or try different model.",
            "red",
        )
        say(text, "\n", level=logging.ERROR)
        raise ValueError(
            "Model parameters count is zero. Please try to upload model again or try different model."
        )

    return params_count


def resize_weight_arrays(weights_list_tuple: Sequence[Array]) -> list[Array]:
    import numpy as np

    max_shape = np.array(max(w.shape for w in weights_list_tuple))

    # Broadcast each weight array to the maximum shape
    resized_weights_list: list[Array] = []
    for w in weights_list_tuple:
        shape = (1,) if w.shape == () else max_shape
        broadcasted_w = np.broadcast_to(w, shape)  # pyright: ignore[reportUnknownMemberType] - numpy>=2.5 stubs: ArrayLike's Buffer is Unknown at pythonVersion 3.11
        resized_weights_list.append(broadcasted_w)

    return resized_weights_list
