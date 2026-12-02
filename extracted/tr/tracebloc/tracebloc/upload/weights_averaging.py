"""The upload's averaging round-trip (RFC-0348 D.4), moved unchanged from
``upload/model_upload.py``; ``Model`` inherits it.

``run_training_step`` stages a pretrained-weights file, averages it with
the just-trained weights, and loads the average back, the same way a
federated round does. ``StatisticalModelerBase`` overrides
``load_averaged_weights`` for the pickled-estimator frameworks.
"""

import os
import pickle
import shutil
from collections import OrderedDict
from collections.abc import Callable, Sequence
from typing import Any, cast

from tracebloc.exceptions import ModelValidationError
from tracebloc.utils.model_params import (
    get_model_parameters,
    resize_weight_arrays,
)
from tracebloc.utils.weight_loaders import (
    seed_excluded_prefixes_for,
)
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    PRETRAINED_WEIGHTS_FILENAME,
    TRAINED_WEIGHTS_FILENAME,
    AVERAGED_WEIGHTS_PATH,
)

#: ``resize_weight_arrays`` read as typed: a pair of weight lists in, a pair out.
_resize: Callable[[Any], Any] = resize_weight_arrays


def _paired(pair: Sequence[Any], what: str) -> list[tuple[Any, Any]]:
    """``zip(strict=True)`` over two dumps of one model, which the dump makes equal
    in length; a mismatch is a broken dump, refused in words the user can act on."""
    first, second = pair
    try:
        return list(zip(first, second, strict=True))
    except ValueError as e:
        raise ModelValidationError(
            f"The averaging check could not pair the model's weights: {what} "
            f"({len(first)} against {len(second)}). Make sure the model's "
            "state_dict() lists the same entries, in the same order and shapes, "
            "every time it is called."
        ) from e


def _is_subset_v1(payload: Any) -> bool:
    """A ``subset_v1`` weights pickle (the PEFT path): a dict naming its format."""
    return isinstance(payload, dict) and cast(dict[str, Any], payload).get("format") == "subset_v1"


class WeightsAveragingMixin:
    """``Model``'s pretrained/trained/averaged weights round-trip."""

    # Set by ``Model``; the averaged path once ``average_weights`` ran.
    framework: str
    tmp_dir_path: str
    model: Any
    progress_bar: Any
    average_weights_file_path: str | None

    def _stage_pretrained_weights(self) -> None:
        """Ensure a pretrained-weights file exists for the averaging check.

        ``average_weights`` needs a pretrained + trained weights pair. If
        ``copy_weights_if_enabled`` did not stage user-provided weights,
        fall back to the just-trained parameters (statistical frameworks
        copy the whole serialized model instead).
        """
        if self.framework == PYTORCH_FRAMEWORK:
            if os.path.exists(
                os.path.join(self.tmp_dir_path, f"{PRETRAINED_WEIGHTS_FILENAME}.pth")
            ):
                get_model_parameters(
                    model=self.model,
                    weight_file_path=self.tmp_dir_path,
                    weights_file_name=PRETRAINED_WEIGHTS_FILENAME,
                    framework=PYTORCH_FRAMEWORK,
                    preweights=True,
                    seed_prefixes=seed_excluded_prefixes_for(self),
                )
                self.progress_bar.update(1)
            else:
                get_model_parameters(
                    model=self.model,
                    weight_file_path=self.tmp_dir_path,
                    weights_file_name=PRETRAINED_WEIGHTS_FILENAME,
                    framework=PYTORCH_FRAMEWORK,
                    preweights=False,
                )
                self.progress_bar.update(2)
        else:
            # sklearn / lifelines / scikit-survival: the "weights"
            # artifact is the whole serialized model, already dumped by
            # the smoke fit — copy it as the pretrained file.
            if not os.path.exists(
                os.path.join(self.tmp_dir_path, f"{PRETRAINED_WEIGHTS_FILENAME}.pkl")
            ):
                shutil.copy(
                    os.path.join(
                        self.tmp_dir_path, f"{TRAINED_WEIGHTS_FILENAME}.pkl"
                    ),
                    os.path.join(
                        self.tmp_dir_path, f"{PRETRAINED_WEIGHTS_FILENAME}.pkl"
                    ),
                )
                self.progress_bar.update(1)

    def average_weights(self) -> None:
        import numpy as np

        weights: list[Any] = []
        new_weights: Any = []

        if self.framework == PYTORCH_FRAMEWORK:
            no_images_array = [100, 100]
        else:
            no_images_array = [20, 20]

        weights_file_path_1 = os.path.join(
            self.tmp_dir_path, f"{PRETRAINED_WEIGHTS_FILENAME}.pkl"
        )
        weights_file_path_2 = os.path.join(
            self.tmp_dir_path, f"{TRAINED_WEIGHTS_FILENAME}.pkl"
        )
        self.average_weights_file_path = os.path.join(
            self.tmp_dir_path, f"{AVERAGED_WEIGHTS_PATH}.pkl"
        )

        self._read_weight_files(weights, weights_file_path_1, weights_file_path_2)

        # ``subset_v1`` format (PEFT path): both pickles are dicts with
        # ``{"format", "keys", "values"}``. Average only ``values`` and
        # carry ``keys`` through so ``load_averaged_weights`` can do a
        # partial state_dict update without round-tripping the frozen
        # base. Falls back to the legacy flat-list format otherwise.
        is_subset = _is_subset_v1(weights[0]) and _is_subset_v1(weights[1])

        try:
            if is_subset:
                if weights[0]["keys"] != weights[1]["keys"]:
                    raise ValueError(
                        "subset_v1 weight files disagree on key ordering "
                        "— refusing to average mismatched tensors."
                    )
                values_pair = (weights[0]["values"], weights[1]["values"])
                averaged_values = [
                    np.array(
                        [
                            np.average(np.array(w), weights=no_images_array, axis=0)
                            for w in _paired(_resize(t), "one weight's rows")
                        ]
                    )
                    for t in _paired(values_pair, "the number of trainable weights")
                ]
                new_weights = {
                    "format": "subset_v1",
                    "keys": list(weights[0]["keys"]),
                    "values": averaged_values,
                }
            else:
                new_weights = [
                    np.array(
                        [
                            np.average(np.array(w), weights=no_images_array, axis=0)
                            for w in _paired(_resize(weights_list_tuple), "one weight's rows")
                        ]
                    )
                    # Both dumps are state_dict() of one model after its smoke train.
                    for weights_list_tuple in _paired(weights, "the number of weights")
                ]
            del weights
            del no_images_array

        except Exception:
            raise

        self._save_averaged_weights(new_weights)

    def _read_weight_files(
        self, weights: list[Any], weights_file_path_1: str, weights_file_path_2: str
    ) -> None:
        """Append the unpickled pretrained then trained weights to weights."""
        # Load weights from files
        try:
            with open(weights_file_path_1, "rb") as pkl_file, open(
                weights_file_path_2, "rb"
            ) as pkl_file2:
                weights.append(pickle.load(pkl_file))
                weights.append(pickle.load(pkl_file2))
        except Exception:
            raise

    def _save_averaged_weights(self, new_weights: Any) -> None:
        """Pickle the averaged weights to average_weights_file_path."""
        # Save averaged weights
        try:
            with open(cast(str, self.average_weights_file_path), "wb") as f:
                pickle.dump(new_weights, f)
            del new_weights
            if self.progress_bar is not None:
                self.progress_bar.update(1)
        except Exception:
            raise

    def load_averaged_weights(self) -> None:
        try:
            with open(cast(str, self.average_weights_file_path), "rb") as f:
                parameters: Any = pickle.load(f)

            # ``subset_v1`` format: partial update. We persisted only the
            # trainable subset (LoRA adapters + modules_to_save), so the
            # backing base weights stay as ``MyModel()`` produced them.
            # ``strict=False`` because we deliberately omit frozen keys.
            if _is_subset_v1(parameters):
                import torch
                keys = parameters["keys"]
                values = parameters["values"]
                full_sd = self.model.state_dict()
                for k, v in _paired((keys, values), "averaged weight names and values"):
                    if k not in full_sd:
                        raise KeyError(
                            f"averaged weight key {k!r} missing from model "
                            "state_dict — was the model structure changed "
                            "between dump and load?"
                        )
                    full_sd[k] = torch.tensor(v)
                self.model.load_state_dict(full_sd, strict=False)
                del full_sd

            elif hasattr(self.model, "set_weights"):
                self.model.set_weights(parameters)

            elif hasattr(self.model, "load_state_dict"):
                import torch
                params_dict = _paired(
                    (self.model.state_dict().keys(), parameters),
                    "the model's state_dict entries and the averaged weights",
                )
                state_dict = OrderedDict({k: torch.tensor(v) for k, v in params_dict})
                self.model.load_state_dict(state_dict, strict=True)
                del params_dict
                del state_dict

            del parameters
            if self.progress_bar is not None:
                self.progress_bar.update(1)

        except Exception as e:
            raise e
