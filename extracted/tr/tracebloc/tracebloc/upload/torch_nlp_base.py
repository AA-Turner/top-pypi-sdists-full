"""Shared template for the PyTorch NLP upload handlers (WS-U Step 1, #293).

The torch NLP modelers (text / token / sentence-pair classification,
masked / causal LM, seq2seq, embeddings) used to carry near-identical copies
of the same upload-time functional check: structural validation → synthetic
smoke dataset → output-shape probe → declared-sequence-length probe → loss
resolution → a couple of forward/backward batches → weight dump. This base
class owns that template once; each family overrides only its genuine delta.

Template contract (frozen by ``tests/upload/test_torch_nlp_base_template.py``):

``small_training_loop`` (``TorchSmokeLoop``'s, called by
``Model.model_func_checks`` and by the link-time LoRA / custom-loss
re-validations) runs, in order:

1. ``_check_custom_loss_supported(custom_loss)`` — hook, base no-op
   (embeddings rejects a custom loss before anything else, outside the
   message-setting try block), from ``_unguarded_smoke_setup``.
2. In ``_smoke_train``: ``_validate_structure()`` — concrete six-step structural validation,
   driven by per-family class attributes.
3. ``_smoke_seq_len(custom_loss)`` → ``_build_smoke_dataset(smoke_seq_len)``
   — per-family hook building the synthetic dataset.
4. ``DataLoader(batch_size=_smoke_batch_size())``.
5. Device-bound (wrapped in ``run_training_with_cpu_fallback``):
   ``model.to(device)`` → ``_validate_output_shape(loader)`` →
   ``_validate_declared_sequence_length()`` →
   ``_resolve_smoke_loss(loader, custom_loss)`` →
   ``_run_smoke_training(loader, loss_exists)``.
6. The template: ``get_model_parameters`` dumps the trained weights;
   ``progress_bar.update(1)``; a failure in 2–6 stores
   ``_smoke_failure_template`` on ``self.message`` and re-raises.

``_run_smoke_training`` is the generic training loop: LoRA enable →
memory-light setup → AdamW → per-batch ``_training_step(inputs, labels,
loss_exists, is_hf_model)`` → backward/step/zero_grad, stopping after
``_MAX_VALIDATION_BATCHES``. The text classifier overrides the loop (it
adds a wall-clock heartbeat and trainable-parameter filtering); embeddings
overrides it wholesale (contrastive objective, no labels).

Registry dispatch is string-based on the subclass module paths
(``tracebloc/utils/registry.py``), and backend's checker fork + notebooks
reference those paths — so every subclass module path and class name is
preserved; only their internals moved here.
"""

from typing import Any, cast

import torch
from torch.utils.data import DataLoader
from torch.optim import AdamW, Optimizer

from tracebloc.client import TraceblocClient
from tracebloc.console.logger import say
from tracebloc.validation.pytorch_checks import (
    TorchChecks,
    _MAX_VALIDATION_BATCHES,  # pyright: ignore[reportPrivateUsage]
    _MAX_VALIDATION_BATCH_SIZE,  # pyright: ignore[reportPrivateUsage]
    _capped_seq_len,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.upload.model_upload import Model
from tracebloc.upload.nlp_probes import TorchNLPProbesMixin
from tracebloc.upload.torch_smoke_loop import TorchSmokeLoop
from tracebloc.utils.device import (
    define_device,
    light_validation_setup,
    run_training_with_cpu_fallback,
)
from tracebloc.utils.loss_shape import (
    assert_custom_loss_shape_robust,
)


class TorchNLPModelerBase(TorchSmokeLoop, TorchNLPProbesMixin, Model, TorchChecks):
    """Upload-time functional check template for PyTorch NLP models.

    Concrete here: ``__init__``, the ``_smoke_train`` hook of the
    ``TorchSmokeLoop`` template, the generic training loop
    (``_run_smoke_training``), ``_validate_structure``,
    ``_validate_output_shape`` (probe + unwrap scaffolding),
    ``check_loss_availability``, ``enable_lora_training``.

    Per-family hooks: ``_build_smoke_dataset``, ``_assert_probe_logits``,
    ``_training_step`` (seq2seq keeps teacher-forcing inside its override),
    plus the class attributes below for the family-specific validation
    gates and error messages.
    """

    # ------------------------------------------------------------------
    # Per-family knobs (every subclass sets the messages + labels)
    # ------------------------------------------------------------------

    #: Human-readable task label for tokenizer-requirement errors (#805).
    _task_label = "NLP"
    #: Special tokens a contributor tokenizer.json must contain.
    _required_special_tokens: tuple[tuple[str, ...], ...] = ()
    #: Whether non-HF models must contain an nn.Embedding layer (the word
    #: table). True for the self-supervised vocab families (MLM / causal /
    #: seq2seq / embeddings); the classification families skip it.
    _requires_embedding_layer = True
    #: Structural-validation error messages (family-specific phrasing,
    #: pinned by the per-family suites).
    _no_trainable_params_error = "Model has no trainable parameters."
    _no_embedding_error = (
        "Model must contain at least one nn.Embedding layer (word "
        "embeddings). No nn.Embedding found in the model."
    )
    _no_linear_error = "Model has no nn.Linear layers."
    #: Message template ``small_training_loop`` stores on ``self.message``
    #: when the smoke train fails. The text classifier keeps its historical
    #: "not support training" phrasing.
    _smoke_failure_template = (
        "\nModel not supported for training on {category} dataset "
        "as there is error {error} "
    )
    #: False where the engine applies the plan's criterion to the logits and
    #: never a model's own loss (multi-label text classification).
    _model_loss_allowed = True
    #: Whether a target is a multi-hot float vector rather than class indices.
    _multi_hot_targets = False
    #: Whether a target is one float per sample, against logits squeezed to it.
    _scalar_targets = False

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
        model_id_llm: Any,
        num_feature_points: Any,
        vocab_size: int | None = None,
        lora_enable: bool = False,
        skip_tokenizer_validation: bool = False,
        parameters: dict[str, Any] | None = None,
        tokenizer_path: str | None = None,
        tokenizer_id: Any = "",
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
            tokenizer_path=tokenizer_path,
        )
        TorchChecks.__init__(
            self,
            model=model,
            category=category,
            progress_bar=progress_bar,
            message=message,
            classes=classes,
        )
        self.tmp_file_path = ""
        self.model_id_llm = model_id_llm
        self.tokenizer_id = tokenizer_id
        self.device: torch.device = define_device()
        self.loss = None
        self.lora_enable = lora_enable
        self.skip_tokenizer_validation = skip_tokenizer_validation
        self.parameters = parameters or {}
        # Declared by the user for the self-supervised vocab families
        # (MLM / causal / seq2seq / embeddings); the facade never passes it
        # for the classification families, so it stays None there.
        self.declared_vocab_size = vocab_size

    # ------------------------------------------------------------------
    # Smoke-train template
    # ------------------------------------------------------------------

    def _check_custom_loss_supported(self, custom_loss: bool) -> None:
        """Hook: reject a custom loss before validation starts.

        Base: every family supports one — no-op. Embeddings overrides this
        to raise (its contrastive objective is intrinsic to the task), and
        does so OUTSIDE the message-setting try block, preserving the
        historical error surface.
        """

    def _smoke_seq_len(self, custom_loss: bool) -> int:
        """Sequence length for the smoke-train dataset.

        When a custom loss.py is supplied, run the smoke-train at the
        DECLARED sequence_length (the client pads every batch to it)
        instead of the capped smoke length, so a user loss coupled to the
        capped shape fails at upload rather than on the edge (#253).
        Capacity at the declared length is already proven by
        ``_validate_declared_sequence_length``.
        """
        if custom_loss and self.data_shape and self.data_shape != "":
            return int(self.data_shape)
        return _capped_seq_len(self.data_shape)

    def _smoke_batch_size(self) -> int:
        """Batch size for the smoke-train loader (embeddings floors it at 2
        so the in-batch contrastive objective has at least one negative)."""
        return min(self.batch_size, _MAX_VALIDATION_BATCH_SIZE)

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:  # pragma: no cover
        """Build the synthetic dataset the smoke-train runs on (per family)."""
        raise NotImplementedError(
            self.__class__.__name__ + " must override _build_smoke_dataset"
        )

    def check_loss_availability(self, loader: Any) -> bool:
        """Probe whether the model returns ``loss`` directly when given labels.

        HF task checkpoints (``AutoModelFor…``) do; bare ``nn.Module``
        implementations don't, in which case ``small_training_loop`` falls
        back to the family's external default loss.
        """
        try:
            sample_batch = next(iter(loader))
            inputs = {
                k: v.to(self.device) for k, v in sample_batch.items() if k != "labels"
            }
            labels = sample_batch["labels"].to(self.device)
            outputs = self.model(**inputs, labels=labels)
            loss_exists = "loss" in outputs and outputs["loss"] is not None
        except Exception:  # noqa: BLE001 - the user's model's forward; no loss is the answer
            loss_exists = False
        return loss_exists

    def _default_smoke_loss(self) -> Any:
        """External loss used when the model doesn't compute its own.

        ignore_index=-100 matches the convention used by the family dummy
        datasets and the backend NLP datasets (padding / non-target
        positions carry -100). The text classifier overrides this with its
        category-default ``configure_loss``.
        """
        return torch.nn.CrossEntropyLoss(ignore_index=-100)

    def _custom_loss_probe_size(self) -> Any:
        """Second argument for ``assert_custom_loss_shape_robust`` — the
        logits' last dimension (vocab for the LM families, classes for the
        classification families)."""
        return self.declared_vocab_size

    def _resolve_smoke_loss(self, train_loader: Any, custom_loss: bool) -> bool:
        """Decide the loss the smoke train uses; returns ``loss_exists``.

        When the training plan supplies a custom loss, force the
        explicit-loss path even if the (HF) model exposes a built-in loss —
        otherwise validation silently trains with HF's default and the
        user's loss.py is never exercised (#240). The training step reshapes
        3D logits to ``(batch*seq, dim)`` before invoking the loss, so a
        CrossEntropy-style custom loss sees the standard 2D contract.
        Embeddings overrides this to a no-op (intrinsic objective).
        """
        loss_availability = self._model_loss_allowed and self.check_loss_availability(
            loader=train_loader
        )
        if custom_loss:
            self.loss = self.configure_loss(custom_loss=True, category=self.category)
            loss_availability = False
            # Reject a loss coupled to a fixed input shape before it can
            # crash on the edge (the client pads to a different
            # batch*sequence_length than the smoke-train uses).
            assert_custom_loss_shape_robust(
                self.loss,
                self._custom_loss_probe_size(),
                multi_hot=self._multi_hot_targets,
                scalar=self._scalar_targets,
            )
        elif not loss_availability or self.model_id_llm is None:
            self.loss = self._default_smoke_loss()
        return loss_availability

    def _unguarded_smoke_setup(self, custom_loss: bool, criterion: Any) -> Any:
        self._check_custom_loss_supported(custom_loss)
        return criterion

    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        # Run structural checks before anything else.
        self._validate_structure()

        smoke_seq_len = self._smoke_seq_len(custom_loss)
        # Create fake data tokenized with the federation's tokenizer: the
        # contributor tokenizer.json for non-HF models, else the HF id.
        train_dataset = self._build_smoke_dataset(smoke_seq_len)

        train_loader = DataLoader(
            train_dataset,
            batch_size=self._smoke_batch_size(),
            shuffle=True,
        )

        def _device_bound_train() -> None:
            # Move the model to the validation device BEFORE probing, so
            # probes and loss-availability forwards aren't a CPU-model /
            # CUDA-input mismatch.
            self.model.to(self.device)
            # Validate output shape before training.
            self._validate_output_shape(train_loader)
            # Then prove the FULL declared sequence length works.
            self._validate_declared_sequence_length()
            loss_availability = self._resolve_smoke_loss(train_loader, custom_loss)
            self._run_smoke_training(
                train_loader=train_loader, loss_exists=loss_availability
            )

        # If the device-bound training fails on a GPU, retry on CPU.
        run_training_with_cpu_fallback(self, _device_bound_train)

    # ------------------------------------------------------------------
    # Generic training loop
    # ------------------------------------------------------------------

    def _run_smoke_training(self, train_loader: Any, loss_exists: bool = True) -> None:
        if self.lora_enable:
            self.model = self.enable_lora_training()

        # Opt-in memory-light validation for large full-parameter models
        # (bf16 + stateless SGD; only when not LoRA). Falls back to AdamW.
        light_opt: Optimizer | None
        self.model, light_opt = light_validation_setup(self.model, self.lora_enable)
        optimizer = (
            light_opt
            if light_opt is not None
            else AdamW(self.model.parameters(), lr=5e-5)
        )

        self.model.to(self.device)
        self.model.train()
        is_hf_model = hasattr(self.model, "config")

        for batch_idx, batch in enumerate(train_loader):
            inputs = {k: v.to(self.device) for k, v in batch.items() if k != "labels"}
            labels = batch["labels"].to(self.device)
            loss = self._training_step(inputs, labels, loss_exists, is_hf_model)
            loss.backward()
            optimizer.step()  # pyright: ignore[reportUnknownMemberType] - torch's closure parameter
            optimizer.zero_grad()

            # Train-ability is proven after a couple of batches; stop early
            # so large models don't pay for a full pass over the dummy data.
            if batch_idx + 1 >= _MAX_VALIDATION_BATCHES:
                break

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:  # pragma: no cover
        """Family-specific forward + loss for one batch; returns the loss."""
        raise NotImplementedError(
            self.__class__.__name__ + " must override _training_step"
        )

    # ------------------------------------------------------------------
    # LoRA
    # ------------------------------------------------------------------

    def enable_lora_training(self) -> Any:
        from tracebloc.compat.frameworks import require_module

        require_module("peft", purpose="LoRA fine-tuning")
        from peft import LoraConfig, get_peft_model

        # Guard: if the model is already PEFT-wrapped (e.g. from a
        # previous validation run that mutated self.model in-place),
        # unload the adapters first so we start from a clean base.
        if hasattr(self.model, "peft_config"):
            say(
                "Model already has PEFT adapters — unloading before re-applying LoRA."
            )
            self.model = self.model.merge_and_unload()

        q_lora = self.parameters.get("q_lora", False)
        lora_r = self.parameters.get("lora_r", 8)
        lora_alpha = self.parameters.get("lora_alpha", 16)
        lora_dropout = self.parameters.get("lora_dropout", 0.1)

        # Omit task_type so PEFT uses the generic PeftModel wrapper.
        # task_type=SEQ_CLS adds modules_to_save for classifier-head
        # modules, which changes the state_dict structure and breaks
        # the averaging service's positional weight loading.
        # Aligned with client: core/frameworks/pytorch_adapter.py
        lora_kwargs: dict[str, Any] = dict(
            r=lora_r,
            lora_alpha=lora_alpha,
            lora_dropout=lora_dropout,
            inference_mode=False,
        )

        # Detect nn.Linear layers BEFORE Q-LoRA prep (which replaces
        # nn.Linear with quantized wrappers) and always pass them as
        # target_modules.  This avoids the try/fallback pattern where
        # get_peft_model's first call mutates the model in-place even
        # on failure, corrupting it for any subsequent attempt.
        target_modules = [
            name
            for name, module in self.model.named_modules()
            if isinstance(module, torch.nn.Linear) and name
        ]
        if not target_modules:
            raise ValueError("No nn.Linear layers found in model for LoRA adaptation.")
        lora_config = LoraConfig(target_modules=target_modules, **lora_kwargs)

        if q_lora:
            say("Enabling Q-Lora")
            from peft import (
                prepare_model_for_kbit_training,  # pyright: ignore[reportUnknownVariableType]
            )

            self.model = cast(Any, prepare_model_for_kbit_training(self.model))

        model = get_peft_model(self.model, lora_config)
        model.print_trainable_parameters()
        return model
