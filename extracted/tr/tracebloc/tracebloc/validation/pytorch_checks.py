import itertools
import os
from collections.abc import Iterable, Iterator
from typing import Any, TypeVar

import torch

from tracebloc.utils.errors import format_exception
from tracebloc.utils.data_probes import validate_kwargs
from tracebloc.utils.model_params import (
    _is_peft_model,  # pyright: ignore[reportPrivateUsage]
)

#: The user's torch module, as their model file builds it.
UserModule = Any

# Validation-budget knobs (#267: single home — the NLP upload handlers
# import these; they used to carry byte-identical per-module copies).
#
# Validation proves train-ability at a short, capped sequence length for
# speed (attention cost scales with sequence length squared). The capped
# loop never exercises the FULL declared sequence_length, so a separate
# probe (``_validate_declared_sequence_length``) checks that length once.
# This is what keeps large-seq backbones (e.g. ModernBERT at
# seq_len=512) from taking minutes per batch on CPU. Capped, never
# raised above the model's declared values; env-tunable.
_MAX_VALIDATION_SEQ_LEN = int(os.environ.get("TRACEBLOC_MAX_VALIDATION_SEQ_LEN", "64"))
# The validation training loop only needs to prove the model can do a
# forward -> loss -> backward -> optimizer.step() cycle. A couple of
# batches proves that just as well as a full pass over the dummy
# samples, and keeps upload fast for large backbones on CPU/edge hosts.
_MAX_VALIDATION_BATCHES = int(os.environ.get("TRACEBLOC_MAX_VALIDATION_BATCHES", "2"))
# A tiny batch exercises the same forward -> backward -> step path as
# the model's full declared batch size at a fraction of the cost.
_MAX_VALIDATION_BATCH_SIZE = int(
    os.environ.get("TRACEBLOC_MAX_VALIDATION_BATCH_SIZE", "2")
)


def _capped_seq_len(declared: str | int | None) -> int:  # pyright: ignore[reportUnusedFunction] - the NLP handlers import it
    """Cap the validation sequence length without exceeding the declared one."""
    if declared is None or declared == "":
        return _MAX_VALIDATION_SEQ_LEN
    return min(int(declared), _MAX_VALIDATION_SEQ_LEN)


_Batch = TypeVar("_Batch")


def smoke_batch_size(declared: Any) -> int:
    """The batch a smoke check runs: the model's declared one, never above
    ``_MAX_VALIDATION_BATCH_SIZE``, so the check's memory does not grow with the
    batch the model trains at (tracebloc-py-package#1753)."""
    try:
        size = int(declared)
    except (TypeError, ValueError):
        return _MAX_VALIDATION_BATCH_SIZE
    if size < 1:
        # Training could never run this batch: fail the check, as the uncapped
        # DataLoader did, rather than check a batch the model does not declare.
        raise ValueError(
            f"batch_size should be a positive integer value, but got batch_size={size}"
        )
    return min(size, _MAX_VALIDATION_BATCH_SIZE)


def smoke_batches(batches: Iterable[_Batch]) -> Iterator[_Batch]:
    """At most ``_MAX_VALIDATION_BATCHES`` of ``batches``: a smoke check proves one
    forward -> backward -> step, never a pass over all its dummy data."""
    return itertools.islice(batches, _MAX_VALIDATION_BATCHES)


class TorchChecks:
    def __init__(self, **kwargs: Any) -> None:
        validate_kwargs(
            kwargs,
            {
                "model",
                "category",
                "message",
                "progress_bar",
                "classes",
            },
        )
        self.message: str | None = kwargs["message"]
        self.model: UserModule = kwargs["model"]
        self.category: str = kwargs["category"]
        self.progress_bar: Any = kwargs["progress_bar"]
        self.classes: Any = kwargs["classes"]
        self.average_weights_file_path: str | None = None
        self.loss: Any = None
        self.utilisation_category = "low"

    def is_model_supported(self) -> None:
        """
        Check if model contains:
            - forward function
            - is NOT already PEFT/LoRA-wrapped (LoRA must be configured via
              the training plan, not baked into the model file)
        """
        model = self.model
        self.progress_bar.update(1)
        if not hasattr(model, "forward"):  # pragma: no cover
            self.message = "\nModel file not provided as per docs: forward function not found in  Model"
            raise Exception("forward func missing")
        # Reject models that return a PEFT/LoRA-wrapped object from
        # MyModel(). LoRA is a training-plan setting on tracebloc — the
        # platform applies it on every edge from the experiment's
        # parameters. A model file that wraps itself with get_peft_model()
        # bakes a second, conflicting LoRA config into the architecture
        # (different rank/target_modules than the training plan), which
        # double-wraps on the edge and breaks weight averaging across the
        # federation. Fail at upload with an actionable message rather
        # than mid-experiment.
        if _is_peft_model(model):
            guidance = (
                "Your model file returns a PEFT/LoRA-wrapped model "
                "(e.g. via get_peft_model(...)). tracebloc applies LoRA "
                "for you from the training plan, so the uploaded model "
                "must be the plain base model.\n\n"
                "Fix: return the unwrapped base model from MyModel(), built "
                "in the file; to start from pretrained weights, upload them "
                "as the model's weights file (upload_model(..., weights=True)) "
                "instead of loading them in code. Then enable LoRA via the "
                "training plan:\n"
                "    plan = user.link_model_dataset(dataset_id=...)\n"
                "    plan.enable_lora(True)\n"
                "    plan.set_lora_parameters(lora_r=..., lora_alpha=..., "
                "lora_dropout=..., q_lora=...)"
            )
            self.message = "\n" + guidance
            # Raise WITH the guidance as the exception text: the
            # model_func_checks template (Model) catches this and rebuilds
            # self.message as f"...failed with error:\n {format_exception(e)}",
            # overwriting the message set above. Carrying the guidance in the
            # exception is what actually surfaces it to the user.
            raise Exception(guidance)

    def _validate_declared_sequence_length(self) -> None:
        """Prove the model can process the FULL declared sequence length.

        Shared across all NLP handlers (text/token classification, MLM,
        causal-LM). The validation training loop runs at a capped length
        (<= ``_MAX_VALIDATION_SEQ_LEN``) for speed, but the client pads
        every batch to the declared ``sequence_length``
        (``padding="max_length"``). A model whose position-embedding table
        is smaller than the declared length passes the capped loop and then
        crashes at training time — probe one forward at the full length to
        catch it at upload, otherwise the SDK green-lights a model that
        breaks on the edge.
        """
        data_shape = getattr(self, "data_shape", None)
        if not data_shape or data_shape == "":
            return
        declared = int(data_shape)
        if declared <= _MAX_VALIDATION_SEQ_LEN:
            return  # the training loop already exercises this length

        device = getattr(self, "device", torch.device("cpu"))

        # HF models expose the limit on config — clearer error, no forward.
        if hasattr(self.model, "config"):
            max_pos = getattr(self.model.config, "max_position_embeddings", None)
            if max_pos is not None and declared > int(max_pos):
                raise ValueError(
                    f"sequence_length={declared} exceeds the model's "
                    f"max_position_embeddings={int(max_pos)}. The client "
                    f"pads every batch to sequence_length, so position IDs "
                    f"would go out of bounds at training time."
                )

        input_ids = torch.zeros(1, declared, dtype=torch.long, device=device)
        attention_mask = torch.ones(1, declared, dtype=torch.long, device=device)
        self.model.eval()
        with torch.no_grad():
            try:
                if hasattr(self.model, "config"):
                    self.model(input_ids=input_ids, attention_mask=attention_mask)
                else:
                    # Non-HF forwards vary: some take attention_mask, some
                    # only input_ids. The client inspects the signature and
                    # calls model(input_ids) for mask-less models
                    # (nlp/pytorch_strategy.py), and ``_validate_output_shape``
                    # falls back the same way. Mirror that here so a valid
                    # mask-less model isn't false-rejected: a TypeError means
                    # the forward doesn't accept attention_mask, not that the
                    # sequence length is unsupported (that surfaces as a
                    # RuntimeError/IndexError and still propagates below).
                    try:
                        self.model(input_ids, attention_mask=attention_mask)
                    except TypeError:
                        self.model(input_ids)
            except Exception as e:
                raise ValueError(
                    f"Model failed a forward pass at the declared "
                    f"sequence_length={declared} (the client pads every "
                    f"batch to this length). Typical cause: a position-"
                    f"embedding table smaller than sequence_length. "
                    f"Original error: {format_exception(e)}"
                ) from e
        self.model.train()

    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False
    ) -> None:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + "need to override this function"
        )
