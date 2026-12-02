import os
import time
from typing import Any

import torch
from torch.optim import AdamW, Optimizer

from tracebloc.console.logger import say
from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.validation.pytorch_checks import (
    _MAX_VALIDATION_BATCHES,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.utils.device import light_validation_setup
from tracebloc.utils.declared_classes import declared_classes
from tracebloc.utils.synthetic_text import (
    text_dummy_dataset,
)
from tracebloc.utils.tokenizer_checks import (
    CLASSIFICATION_REQUIRED_SPECIAL_TOKENS,
)

# Wall-clock threshold for the synthetic-data fwd/bwd pass. Past this we
# print a "still running" line so the user knows the SDK is alive and
# just CPU-bound on a large model — common with billion-parameter LLMs
# in LoRA fine-tunes. The loop still runs to completion; this is purely
# informational and tunable via env var.
_TRAINING_LOOP_HEARTBEAT_SECONDS = float(
    os.environ.get("TRACEBLOC_TRAINING_LOOP_HEARTBEAT_SECONDS", "30")
)


class TorchTextClassifier(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch text-classification models.

    Sequence-level classification: the model must produce **2D logits**
    ``(batch, num_classes)`` matching the declared ``output_classes``.
    Inherits the shared NLP template; overrides the smoke training loop to
    add a wall-clock heartbeat and trainable-parameter filtering (LoRA
    fine-tunes of large backbones run this loop for minutes on CPU).
    """

    _task_label = "Text-classification"
    _required_special_tokens = CLASSIFICATION_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = False
    _no_trainable_params_error = (
        "Model has no trainable parameters. Text-classification "
        "models must have at least an encoder and a classifier head."
    )
    _no_linear_error = (
        "Text-classification model has no nn.Linear layers. "
        "Models need at least a classifier head (Linear projection "
        "to num_classes) and Linear layers are required for LoRA "
        "fine-tuning."
    )
    # Historical phrasing pinned by the text-classification suite/users.
    _smoke_failure_template = (
        "\nModel not support training on {category} dataset "
        "as there is error {error} "
    )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        """Build the synthetic dataset the smoke-train forward/backward runs on.

        Sequence-level classification consumes single-text encodings. The
        ``sentence_pair_classification`` subclass overrides this hook to
        tokenize sentence *pairs* (``tokenizer(text_a, text_b)``) instead,
        without duplicating the surrounding train loop.
        """
        return text_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            num_classes=self.classes,
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    _custom_loss_probe_size = declared_classes

    def _default_smoke_loss(self) -> Any:
        return self.configure_loss(custom_loss=False, category=self.category)

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """Text-classification models must produce ``(batch, num_classes)``
        logits where ``num_classes >= 2`` and matches the declared
        ``output_classes``. A 1-logit head silently collapses to the
        majority class; a 3D head indicates a token-classification
        architecture was uploaded instead.
        """
        if not torch.is_tensor(logits):
            raise ValueError(
                f"Could not extract a logits tensor from the model output "
                f"(got {type(outputs).__name__}). Text-classification "
                f"models must return a tensor, an object with a `.logits` "
                f"attribute, a dict with a 'logits' key, or a tuple/list "
                f"whose first element is the logits."
            )

        if logits.dim() != 2:
            raise ValueError(
                f"Text-classification model must output 2D logits "
                f"(batch, num_classes), got shape {tuple(logits.shape)}. "
                f"A 3D output suggests a token-classification architecture; "
                f"a 1D output suggests a regression head."
            )

        # Enforce at least 2 classes and match declared output_classes.
        output_classes = logits.size(-1)
        min_required = max(2, int(self.classes)) if self.classes else 2
        if output_classes != min_required:
            raise ValueError(
                f"Model output class dimension={output_classes} does not "
                f"match declared output_classes={self.classes} "
                f"(expected {min_required}). A single-logit head causes "
                f"silent majority-class collapse; the head must project to "
                f"at least 2 classes and match output_classes."
            )

    def check_loss_availability(self, loader: Any) -> bool:
        # Check for loss computation capability. Historical variant: prints
        # the probe outcome and accepts a ``loss`` key even when its value
        # is None (the other NLP families use the quiet base probe).
        try:
            # Perform a single forward pass to see if loss is computed
            sample_batch = next(iter(loader))
            inputs = {
                k: v.to(self.device) for k, v in sample_batch.items() if k != "labels"
            }
            labels = sample_batch["labels"].to(self.device)
            outputs = self.model(**inputs, labels=labels)
            if "loss" in outputs:
                say("Model is configured to compute loss.")
                loss_exists = True
            else:
                say("No loss computed in the model output.")
                loss_exists = False
        except Exception:  # noqa: BLE001 - the user's model's forward; no loss is the answer
            loss_exists = False
        return loss_exists

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:
        if not loss_exists:
            if is_hf_model:
                # HF model on the external-loss path (e.g. a custom loss
                # was forced on, or the built-in-loss probe failed): keep
                # Long input_ids and pass every tokenizer input via
                # ``**inputs`` (the float-cast below is only safe for
                # non-HF models whose first layer may accept float
                # features). Then apply self.loss to the logits. Mirrors
                # the token/MLM/causal handlers.
                outputs = self.model(**inputs)
                logits = self._unwrap_probe_logits(outputs)
                return self.loss(logits, labels)
            # Determine the dtype of the model's parameters
            model_dtype = next(self.model.parameters()).dtype

            # Convert input_ids to the right dtype for the model's first
            # layer. fp32/fp64 represent vocab IDs exactly, so cast to the
            # model dtype (original behavior). For LOW-precision floats
            # (bf16/fp16 — bf16 is used by light validation) we must NOT
            # cast IDs to that dtype: bf16 has 8 mantissa bits and would
            # round any ID > 256 to the wrong index, corrupting embeddings.
            # Keep them as Long integer indices (also what nn.Embedding
            # requires); the model's embedding/first layer handles dtype.
            if model_dtype in (torch.float32, torch.float64):
                # Every smoke batch carries input_ids.
                input_tensor = inputs.get("input_ids").to(  # pyright: ignore[reportOptionalMemberAccess]
                    device=self.device, dtype=model_dtype
                )
            elif model_dtype in (
                torch.float16,
                torch.bfloat16,
                torch.int32,
                torch.int64,
            ):
                input_tensor = inputs.get("input_ids").long().to(self.device)  # pyright: ignore[reportOptionalMemberAccess]
            else:
                raise ValueError("Unsupported model dtype")
            outputs = self.model(input_tensor)
            # Unwrap via the shared helper: a model may return a bare tensor, an
            # output object (e.g. HF SequenceClassifierOutput), a ``{"logits":
            # ...}`` dict, or a ``(logits, ...)`` tuple/list. A bare
            # ``getattr(outputs, "logits", outputs)`` left a tuple/dict in place
            # and made ``self.loss`` raise — falsely rejecting a valid non-HF
            # model at upload though the edge (and the probe) accept it.
            logits = self._unwrap_probe_logits(outputs)
            return self.loss(logits, labels)  # Use logits and labels for the loss
        outputs = self.model(**inputs, labels=labels)
        return outputs.loss

    def _run_smoke_training(self, train_loader: Any, loss_exists: bool = True) -> None:
        """Heartbeat variant of the generic loop (text classification only).

        Adds: optimizer over ``requires_grad`` parameters only (PEFT/LoRA
        freezes the base model — see below), and a wall-clock heartbeat so
        long CPU-bound batches don't look like a hang.
        """
        # Check and enable LoRa training if applicable
        if self.lora_enable:
            self.model = self.enable_lora_training()

        # Optimizer — only feed parameters that actually need updating.
        # For PEFT/LoRA the base model is frozen, so handing AdamW the
        # full parameter list wastes setup time and confuses users who
        # expect "LoRA-only" to mean LoRA-only. ``requires_grad`` is the
        # framework-agnostic signal; PEFT already sets it correctly.
        trainable_params = [p for p in self.model.parameters() if p.requires_grad]
        if not trainable_params:
            # No trainable params at all — fall back to full list so the
            # original behaviour is preserved for non-PEFT user models
            # that forgot to set ``requires_grad``.
            trainable_params = list(self.model.parameters())
        # Opt-in memory-light validation for large full-parameter models
        # (bf16 + stateless SGD; only when not LoRA). Falls back to AdamW.
        light_opt: Optimizer | None
        self.model, light_opt = light_validation_setup(self.model, self.lora_enable)
        optimizer = (
            light_opt if light_opt is not None else AdamW(trainable_params, lr=5e-5)
        )

        # Training loop
        self.model.to(self.device)
        self.model.train()
        is_hf_model = hasattr(self.model, "config")
        loop_start = time.monotonic()
        last_heartbeat = loop_start
        # ``train_loader`` may be a plain iterator (notably in unit tests
        # that bypass DataLoader). ``len`` is purely for the heartbeat
        # progress string, so treat absence as "unknown total" rather
        # than failing the whole upload.
        try:
            total_batches = len(train_loader)
        except TypeError:
            total_batches = None
        for batch_idx, batch in enumerate(train_loader):
            inputs = {k: v.to(self.device) for k, v in batch.items() if k != "labels"}
            labels = batch["labels"].to(self.device)
            loss = self._training_step(inputs, labels, loss_exists, is_hf_model)
            loss.backward()
            optimizer.step()  # pyright: ignore[reportUnknownMemberType] - torch's closure parameter
            optimizer.zero_grad()

            # Heartbeat: large LoRA models on CPU can sit inside one
            # batch for tens of seconds. Without this, users see no
            # output between "Model is configured to compute loss." and
            # the final "all check passed" — looks like a hang.
            now = time.monotonic()
            if now - last_heartbeat >= _TRAINING_LOOP_HEARTBEAT_SECONDS:
                elapsed = now - loop_start
                progress = (
                    f"{batch_idx + 1}/{total_batches}"
                    if total_batches is not None
                    else str(batch_idx + 1)
                )
                say(
                    f"[tracebloc] local validation training: "
                    f"batch {progress} done "
                    f"({elapsed:.0f}s elapsed). Large LoRA models on CPU "
                    f"can take several minutes — this is not a hang."
                )
                last_heartbeat = now

            # Train-ability is proven after a couple of batches; stop early
            # so large models don't pay for a full pass over the dummy data.
            if batch_idx + 1 >= _MAX_VALIDATION_BATCHES:
                break
