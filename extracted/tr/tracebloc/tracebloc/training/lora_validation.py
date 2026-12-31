"""LoraValidator — the LoRA link-time validation path extracted from LinkModelDataset.

Part of the LinkModelDataset decomposition. Pure verbatim move of:

- ``set_lora_parameters()`` — store + validate the five LoRA hyperparameters
  (delegating the value checks to ``LoraConfig``), then, for PyTorch NLP
  models, run a small training loop + averaging round-trip to catch
  misconfiguration before submission, and
- ``_validate_lora_averaging()`` — the averaging round-trip simulation.

docs/ARCHITECTURE.md flagged this loop as facade-level plumbing that
"pulls from ~12 facade attributes and doesn't cleanly fit any existing
sub-object" — so, like :class:`~tracebloc.training.submitter.ExperimentSubmitter`
and :class:`~tracebloc.training.loss.LossFunctionConfig`, it lands as a
**coordinator**, not on the state-owning ``LoraConfig``. It holds only the
facade reference and reads the ~12 privates live through the read-through
:class:`~tracebloc.training.facade_coordinator._FacadePrivates` shim.

The LoRA-validation failure is reported with
``self._f.print_error("set_lora_parameters", ...)``: the key is the facade's
public setter, so a later valid ``set_lora_parameters`` call clears it.
:meth:`_FacadeCoordinator._clear_errors` derives the keys it clears from this
class's method names, so keep the key and the method name the same.
"""

from __future__ import annotations

import logging
from typing import Any

from tracebloc.console.logger import say
from tracebloc.exceptions import ModelValidationError
from tracebloc.training.facade_coordinator import _FacadeCoordinator  # pyright: ignore[reportPrivateUsage]
from tracebloc.utils.errors import format_exception
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)


class LoraValidator(_FacadeCoordinator):
    """LoRA link-time validation coordinator for :class:`LinkModelDataset`.

    Stateless: holds only the facade reference (via
    :class:`~tracebloc.training.facade_coordinator._FacadeCoordinator`). Every read
    goes through the facade at call time, so the facade can construct it
    lazily (see ``LinkModelDataset.__lora_validator``). The LoRA
    hyperparameter *state* stays on the facade's ``LoraConfig`` (``__lora``);
    this coordinator only orchestrates the link-time smoke validation.
    """

    def _validate_lora_averaging(self, task_instance: Any) -> None:
        """Simulate the production averaging round-trip after LoRA training.

        The client merges LoRA deltas into the base weights, strips PEFT
        keys, and saves bare state_dict values as a positional list.  The
        averaging service averages these positionally and loads them into
        a bare model.  This method replicates that flow so mismatches
        (extra keys, shape drift) are caught before submission.
        """
        import copy
        import os
        import pickle
        import pickletools

        import torch

        from tracebloc.utils.constants import (
            PRETRAINED_WEIGHTS_FILENAME,
        )

        model = task_instance.model
        tmp = self._facade.tmp_path

        trained_path = self._save_trained_weights(model, tmp)

        # --- 2. Save pretrained weights from bare model ---
        bare_model = copy.deepcopy(self._f.model)
        pretrained_params = [
            v.cpu().numpy() for _, v in bare_model.state_dict().items()
        ]
        pretrained_path = os.path.join(tmp, f"{PRETRAINED_WEIGHTS_FILENAME}.pkl")
        with open(pretrained_path, "wb") as f:
            pickled = pickle.dumps(pretrained_params)
            f.write(pickletools.optimize(pickled))
        del pretrained_params

        avg_path = self._average_saved_weights(tmp, trained_path, pretrained_path)

        # --- 4. Load into bare model (simulates averaging service) ---
        with open(avg_path, "rb") as f:
            parameters = pickle.load(f)
        keys = list(bare_model.state_dict().keys())
        if len(parameters) != len(keys):
            raise ModelValidationError(
                f"The averaged weights hold {len(parameters)} arrays but the model's "
                f"state_dict has {len(keys)} entries, so they cannot be loaded back "
                "into the model."
            )
        state_dict = {k: torch.tensor(v) for k, v in zip(keys, parameters, strict=True)}
        bare_model.load_state_dict(state_dict, strict=True)
        del bare_model, state_dict, parameters

    def _save_trained_weights(self, model: Any, tmp: str) -> str:
        """Save the trained weights as the client does: LoRA merged, PEFT keys gone."""
        import os
        import pickle
        import pickletools
        from tracebloc.utils.constants import TRAINED_WEIGHTS_FILENAME

        # --- 1. Save trained weights the way the client does ---
        # Merge LoRA deltas into base weights, strip PEFT keys.
        if hasattr(model, "merge_adapter"):
            model.merge_adapter()
            try:
                full_sd = model.base_model.model.state_dict()
                # Keep only base weights (skip lora adapter keys),
                # clone before unmerge reverts shared storage.
                trained_params = [
                    v.clone().cpu().numpy()
                    for k, v in full_sd.items()
                    if not any(s in k for s in ("lora_A", "lora_B", "lora_embedding"))
                ]
                del full_sd
            finally:
                model.unmerge_adapter()
        else:
            trained_params = [v.cpu().numpy() for _, v in model.state_dict().items()]

        trained_path = os.path.join(tmp, f"{TRAINED_WEIGHTS_FILENAME}.pkl")
        with open(trained_path, "wb") as f:
            pickled = pickle.dumps(trained_params)
            f.write(pickletools.optimize(pickled))
        del trained_params
        return trained_path

    def _average_saved_weights(self, tmp: str, trained_path: str, pretrained_path: str) -> str:
        """Average the saved weights as the averaging service does; return the file."""
        import os
        import pickle
        import numpy as np
        from tracebloc.utils.constants import AVERAGED_WEIGHTS_PATH

        # --- 3. Average (same logic as model_upload.average_weights) ---
        from tracebloc.utils.model_params import resize_weight_arrays

        with open(pretrained_path, "rb") as f1, open(trained_path, "rb") as f2:
            pretrained = pickle.load(f1)
            trained = pickle.load(f2)
        if len(trained) != len(pretrained):
            raise ModelValidationError(
                f"After LoRA training the model's state_dict has {len(trained)} entries "
                f"(LoRA merged, lora_A / lora_B / lora_embedding dropped), but before it "
                f"had {len(pretrained)}. Make sure the model creates every parameter and "
                "buffer in __init__, not in forward(), and that no module of its own has "
                "lora_A, lora_B or lora_embedding in its name."
            )
        no_images_array = [100, 100]
        new_weights: list[Any] = []
        for index, pair in enumerate(zip(pretrained, trained, strict=True)):
            resized = resize_weight_arrays(pair)
            if len(resized[0]) != len(resized[1]):
                raise ModelValidationError(
                    f"State_dict entry {index} has shape {pair[0].shape} before LoRA "
                    f"training and {pair[1].shape} after it. Make sure the model does "
                    "not change a parameter's or buffer's shape while it trains."
                )
            new_weights.append(
                np.array(
                    [
                        np.average(np.array(w), weights=no_images_array, axis=0)
                        for w in zip(*resized, strict=True)
                    ]
                )
            )
        del pretrained, trained

        avg_path = os.path.join(tmp, f"{AVERAGED_WEIGHTS_PATH}.pkl")
        with open(avg_path, "wb") as f:
            pickle.dump(new_weights, f)
        del new_weights
        return avg_path

    def set_lora_parameters(
        self, lora_r: int, lora_alpha: int, lora_dropout: float, q_lora: bool
    ) -> None:
        """Store + validate LoRA hyperparameters, then smoke-validate for PyTorch NLP.

        The public docstring lives on the facade delegator
        (``LinkModelDataset.set_lora_parameters``).
        """
        if not self._f.lora._lora_enable:
            say(
                "set_lora_parameters: LoRA is not enabled. "
                "Call enable_lora() before set_lora_parameters().",
                level=logging.ERROR,
            )
            return
        if self._f.category not in (
            TEXT_CLASSIFICATION,
            TOKEN_CLASSIFICATION,
            SENTENCE_PAIR_CLASSIFICATION,
            MULTI_LABEL_TEXT_CLASSIFICATION,
            TEXT_REGRESSION,
            MASKED_LANGUAGE_MODELING,
            CAUSAL_LANGUAGE_MODELING,
            SEQ2SEQ,
            EMBEDDINGS,
        ):
            say(
                "Operation not allowed. LoRA parameters are only supported for NLP models "
                "(text_classification, token_classification, "
                "sentence_pair_classification, multi_label_text_classification, "
                "text_regression, masked_language_modeling, "
                "causal_language_modeling, seq2seq, embeddings).",
                level=logging.ERROR,
            )
            return

        before = self._f.lora.as_parameters_dict()
        # Store + validate inputs. Returns False if an AssertionError
        # was raised on any of the type/value checks.
        if not self._f.lora.set_lora_parameters(
            lora_r, lora_alpha, lora_dropout, q_lora
        ):
            return

        # PyTorch + NLP models: run a small training loop to catch
        # misconfiguration (incompatible ranks etc.) before submitting
        # the experiment.
        if self._f.framework == PYTORCH_FRAMEWORK and self._f.category in (
            TEXT_CLASSIFICATION,
            TOKEN_CLASSIFICATION,
            SENTENCE_PAIR_CLASSIFICATION,
            MULTI_LABEL_TEXT_CLASSIFICATION,
            TEXT_REGRESSION,
            MASKED_LANGUAGE_MODELING,
            CAUSAL_LANGUAGE_MODELING,
            SEQ2SEQ,
            EMBEDDINGS,
        ) and not self._smoke_validate_lora():
            # Values that failed are not kept: enable_lora(False) clears the
            # error, and turning LoRA on again must not start on them.
            self._f.lora.restore(before)

    def _smoke_validate_lora(self) -> bool:
        """Smoke-train a LoRA copy of the model, then its averaging round-trip.
        False once it reported an error."""
        say("Validating LoRA configuration...")

        from tracebloc.utils.constants import TRAINED_WEIGHTS_FILENAME
        from tracebloc.utils.registry import get_task_class

        task_class = get_task_class(self._f.category, PYTORCH_FRAMEWORK)

        if task_class:
            # Deep-copy the model so validation doesn't mutate the
            # original — PEFT's get_peft_model modifies modules
            # in-place (replaces nn.Linear with lora.Linear).
            import copy

            model_copy = copy.deepcopy(self._f.model)
            model_upload_params = {
                "model": model_copy,
                "model_name": self._facade._model_name,
                "client": self._f.client,
                "category": self._f.category,
                "classes": self._f.num_classes,
                "framework": self._f.framework,
                "message": "",
                "progress_bar": None,
                "tmp_model_file_path": self._facade.tmp_path,
                "tmp_dir_path": self._facade.tmp_path,
                "model_type": self._f.model_type,
                "num_feature_points": self._f.link_num_feature_points(),
                "data_shape": self._f.shape_cfg._data_shape,
                "batch_size": self._f.batch_size,
                "weights": self._f.weights,
                "model_path": self._facade.model_path,
                "weights_path": self._facade.tmp_path,
                "progress_bar_1": None,
                "model_id_llm": self._f.model_id_llm,
                "tokenizer_id": self._f.tokenizer_id,
                "lora_enable": True,
                # Link-time re-validation: the contributor tokenizer was
                # validated at upload and isn't re-supplied here, so skip
                # the mandatory tokenizer check (same as the custom-loss
                # path). Decoupled from lora_enable so both re-entry points
                # share one honest signal.
                "skip_tokenizer_validation": True,
                "parameters": self._f.lora.as_parameters_dict(),
            }

            task_instance = task_class(**model_upload_params)

            try:
                task_instance.small_training_loop(
                    weight_filename=TRAINED_WEIGHTS_FILENAME
                )
                # Validate the averaging round-trip.  Mirrors the
                # production flow: client merges LoRA deltas into
                # base weights, strips PEFT keys, saves as bare
                # state_dict → averaging service averages
                # positionally → loads into bare model.
                self._validate_lora_averaging(task_instance)
                say("LoRA configuration validated successfully!")
            except Exception as e:  # noqa: BLE001 - trains the user's model; its error is the answer
                self._f.print_error("set_lora_parameters", f"LoRA validation failed: {format_exception(e)}")
                return False
            finally:
                del model_copy, task_instance
        else:
            say(
                "Could not validate LoRA configuration - task class not found.",
                level=logging.WARNING,
            )
        return True
