"""Structural validation and output-shape probe for the torch NLP handlers.

Split out of ``torch_nlp_base`` (RFC-0348 A.5) so the template module stays
under its line budget. ``TorchNLPModelerBase`` inherits this mixin; every
method keeps its name and body, so the per-family overrides
(``_assert_probe_logits``, seq2seq / embeddings ``_validate_output_shape``)
and the template order frozen by ``tests/upload/test_torch_nlp_base_template.py``
are unchanged.
"""

from typing import Any, cast

import torch

from tracebloc.utils.tokenizer_checks import (
    validate_tokenizer_fits_embedding,
    validate_custom_tokenizer_file,
    validate_tokenizer_requirement,
)
from tracebloc.utils.nlp_model_probes import (
    find_word_embedding,
)
from tracebloc.utils.sequence_length import (
    check_declared_sequence_length,
    resolve_sequence_limit,
)


class TorchNLPProbesMixin:
    """``_validate_structure`` and the output-shape probe hooks."""

    # Set by the handler (``Model``, ``TorchChecks``, ``TorchNLPModelerBase``).
    model: Any
    device: Any
    data_shape: Any
    category: str
    tokenizer_id: Any
    model_id_llm: Any
    sequence_limit: Any
    _probe_batch: int
    # The family's knobs, set on each handler class.
    _task_label: str
    #: Each entry: the accepted spellings of one required special token.
    _required_special_tokens: tuple[tuple[str, ...], ...]
    _requires_embedding_layer: bool
    _no_trainable_params_error: str
    _no_embedding_error: str
    _no_linear_error: str

    # ------------------------------------------------------------------
    # Structural validation (runs before the training loop)
    # ------------------------------------------------------------------

    def _validate_structure(self) -> None:
        """Fail fast on models structurally incompatible with the task.

        Checks run before the dummy training loop so incompatible models
        fail with a clear message instead of a cryptic CUDA
        ``vectorized_gather_kernel: index out of bounds``.
        """
        is_hf_model = hasattr(self.model, "config")
        declared_vocab = getattr(self, "declared_vocab_size", None)

        # 0. Model must have trainable parameters (client does
        #    next(model.parameters()).device which raises StopIteration
        #    on an empty model).
        try:
            next(self.model.parameters())
        except StopIteration:
            raise ValueError(self._no_trainable_params_error) from None

        # 1. sequence_length within the model's own limit (sequence_length.py).
        if self.data_shape and self.data_shape != "":
            parameters: dict[str, Any] = getattr(self, "parameters", None) or {}
            self.sequence_limit = resolve_sequence_limit(
                self.model,
                category=self.category,
                batch_size=getattr(self, "batch_size", None),
                tokenizer_path=getattr(self, "tokenizer_path", None),
                lora_enabled=bool(getattr(self, "lora_enable", False)),
                lora_r=parameters.get("lora_r"),
                q_lora=bool(parameters.get("q_lora")),
            )
            check_declared_sequence_length(int(self.data_shape), self.sequence_limit)

        self._validate_vocab_and_layers(is_hf_model, declared_vocab)

        # 6. The tokenizer (see _validate_tokenizer).
        self._validate_tokenizer()

    def _validate_vocab_and_layers(self, is_hf_model: bool, declared_vocab: Any) -> None:
        """Checks 2-5: the embedding table, the declared vocab, nn.Linear for LoRA."""
        # 2. nn.Embedding check for non-HF models (vocab families only).
        if self._requires_embedding_layer and not is_hf_model:
            embeddings = [
                (name, m)
                for name, m in self.model.named_modules()
                if isinstance(m, torch.nn.Embedding)
            ]
            if not embeddings:
                raise ValueError(self._no_embedding_error)

            # 3. vocab_size vs actual word-embedding dimension. Identify
            #    the word/token table by NAME, not as the largest Embedding:
            #    a small-vocab encoder can have a position table larger than
            #    its vocab, and a "largest" heuristic would compare
            #    declared_vocab against the position table and false-reject
            #    a valid model (#262 follow-up).
            if declared_vocab is not None:
                declared = int(declared_vocab)
                # The model has an nn.Embedding (checked above), so one is found.
                word_emb = cast(
                    tuple[str, torch.nn.Embedding], find_word_embedding(self.model, declared)
                )
                actual = word_emb[1].num_embeddings
                if declared != actual:
                    raise ValueError(
                        f"Declared vocab_size={declared} does not match the "
                        f"model's word embedding size={actual} "
                        f"(layer '{word_emb[0]}'). These must match or the "
                        f"model will crash with an embedding index out of "
                        f"bounds error during training."
                    )

        # 4. LoRA compatibility: model must have nn.Linear layers.
        if not is_hf_model:
            has_linear = any(
                isinstance(m, torch.nn.Linear) for m in self.model.modules()
            )
            if not has_linear:
                raise ValueError(self._no_linear_error)

        # 5. For HF models, cross-check declared vocab_size vs config.
        if is_hf_model and declared_vocab is not None:
            config_vocab = getattr(self.model.config, "vocab_size", None)
            if config_vocab is not None:
                declared = int(declared_vocab)
                if declared != config_vocab:
                    raise ValueError(
                        f"Declared vocab_size={declared} does not match "
                        f"model.config.vocab_size={config_vocab}. "
                        f"These must match or tokenized input IDs will "
                        f"exceed the embedding table size."
                    )

    def _validate_tokenizer(self) -> None:
        # 6. Tokenizer is the federation's single source of truth (#805):
        #    non-HF models must ship a tokenizer.json; HF models must declare
        #    a tokenizer_id. Enforce that, then validate the actual tokenizer
        #    against the embedding table. A contributor tokenizer.json is
        #    validated directly (and must contain the family's required
        #    special tokens); HF tokenizers go through the id-based check
        #    shared by all NLP handlers.
        tokenizer_path = getattr(self, "tokenizer_path", None)
        # Both link-time re-validations (LoRA and custom-loss) re-run this
        # smoke-train after the real upload already validated the contributor
        # tokenizer (presence, special tokens, vocab<->embedding fit). The
        # tokenizer is not re-supplied at link time, so skip the mandatory
        # check here; the smoke-train tokenizes dummy data with the
        # contributor tokenizer_id (HF) or a default fallback (non-HF).
        # Without this skip, LoRA/custom-loss on any NLP model would fail
        # with a spurious tokenizer error.
        if not getattr(self, "skip_tokenizer_validation", False):
            validate_tokenizer_requirement(
                self.model,
                tokenizer_path,
                self.tokenizer_id,
                self._task_label,
            )
            if tokenizer_path:
                validate_custom_tokenizer_file(
                    self.model, tokenizer_path, self._required_special_tokens
                )
            else:
                validate_tokenizer_fits_embedding(
                    self.model, self.tokenizer_id or self.model_id_llm
                )

    # ``_validate_declared_sequence_length`` is inherited from TorchChecks
    # (shared NLP probe; see tracebloc/validation/pytorch_checks.py).
    # Seq2seq and embeddings override it — their forward contracts need
    # decoder inputs / keyword arguments.

    # ------------------------------------------------------------------
    # Output-shape probe
    # ------------------------------------------------------------------

    def _probe_forward(self, inputs: dict[str, Any]) -> Any:
        """One forward pass matching the family training loops' contract.

        HF models take every tokenizer output as keywords; non-HF models get
        Long ``input_ids`` positionally with ``attention_mask`` as keyword —
        mirroring the actual training loop. Last resort: bare positional.
        Records the batch size, which a family's probe may hold the logits to.
        """
        self._probe_batch = int(inputs["input_ids"].shape[0])
        is_hf_model = hasattr(self.model, "config")
        try:
            if is_hf_model:
                return self.model(**inputs)
            input_ids = inputs["input_ids"].long()
            attn_mask = inputs.get("attention_mask")
            if attn_mask is not None:
                return self.model(input_ids, attention_mask=attn_mask)
            return self.model(input_ids)
        except Exception:  # noqa: BLE001 - the user's model's forward; the bare call is the answer
            # Last resort: bare positional call.
            return self.model(inputs["input_ids"].long().to(self.device))

    @staticmethod
    def _unwrap_probe_logits(outputs: Any) -> Any:
        """Pull a logits tensor out of a model's forward output.

        HF ModelOutput has ``.logits``; non-HF models may return the bare
        tensor, ``{"logits": tensor}``, or a ``(logits, ...)`` tuple/list
        (e.g. ``(logits, hidden_states)``) — unwrap the same element the
        edge client reads. An empty tuple/list resolves to ``None`` so the
        per-family assertions treat it as "no tensor".
        """
        logits = getattr(outputs, "logits", outputs)
        if isinstance(logits, dict):
            named = cast(dict[str, Any], logits)
            logits = named.get("logits", named)
        elif isinstance(logits, (tuple, list)):
            items = cast("tuple[Any, ...] | list[Any]", logits)
            logits = items[0] if len(items) else None
        return logits

    def _validate_output_shape(self, train_loader: Any) -> None:
        """Probe the model with one batch and validate the family's output.

        Scaffolding is shared (no-grad probe + unwrap); the family-specific
        shape assertions live in ``_assert_probe_logits``. Seq2seq and
        embeddings override this method wholesale — their probes need
        decoder inputs / the encoder ``_encode`` path.
        """
        sample_batch = next(iter(train_loader))
        self.model.eval()
        with torch.no_grad():
            inputs = {
                k: v.to(self.device) for k, v in sample_batch.items() if k != "labels"
            }
            outputs = self._probe_forward(inputs)
            logits = self._unwrap_probe_logits(outputs)
            self._assert_probe_logits(outputs, logits)
        self.model.train()

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:  # pragma: no cover
        """Family-specific output-shape assertions on the probed logits."""
        raise NotImplementedError(
            self.__class__.__name__ + " must override _assert_probe_logits"
        )
