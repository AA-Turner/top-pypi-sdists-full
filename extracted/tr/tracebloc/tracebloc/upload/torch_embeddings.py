from typing import Any, cast

import torch
from torch.optim import AdamW, Optimizer

from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.validation.pytorch_checks import (
    _MAX_VALIDATION_BATCHES,  # pyright: ignore[reportPrivateUsage]
    _MAX_VALIDATION_BATCH_SIZE,  # pyright: ignore[reportPrivateUsage]
    _MAX_VALIDATION_SEQ_LEN,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.utils.errors import format_exception
from tracebloc.utils.device import light_validation_setup
from tracebloc.utils.synthetic_self_supervised import (
    embeddings_dummy_dataset,
)
from tracebloc.utils.tokenizer_checks import (
    EMBEDDINGS_REQUIRED_SPECIAL_TOKENS,
)

# Temperature for the upload-time contrastive smoke objective. Mirrors the
# training container's default (core/domains/nlp/embeddings.py) so the smoke
# train exercises the same InfoNCE numerics the federation will use.
_CONTRASTIVE_TEMPERATURE = 0.05


def _extract_last_hidden_state(outputs: Any) -> Any:
    """Pull the ``(batch, seq_len, hidden)`` hidden-state tensor from a forward.

    A text encoder for embeddings must expose token-level hidden states so the
    container can mean-pool them into one sentence embedding. Accept the shapes
    an encoder returns:

    - HF ``BaseModelOutput`` / ``AutoModel`` output → ``.last_hidden_state``
    - dict with ``last_hidden_state``
    - tuple/list whose first element is the hidden states (HF convention)
    - a bare 3D tensor

    A model that returns ``logits`` (a classification / language-model head)
    but no hidden states is rejected by the caller with an encoder-specific
    message — this helper only resolves the hidden-state tensor or returns
    ``None`` when none is present.
    """
    if hasattr(outputs, "last_hidden_state"):
        return outputs.last_hidden_state
    if isinstance(outputs, dict):
        named = cast(dict[str, Any], outputs)
        if "last_hidden_state" in named:
            return named["last_hidden_state"]
        return None
    if isinstance(outputs, (tuple, list)):
        items = cast("tuple[Any, ...] | list[Any]", outputs)
        if not items:
            return None
        first: Any = items[0]
        return first if torch.is_tensor(first) else None
    if torch.is_tensor(outputs):
        return outputs
    return None


class TorchEmbeddingsModeler(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch contrastive-embeddings models.

    Embeddings is self-supervised contrastive sentence encoding
    (``AutoModel``-style, e.g. MiniLM/BERT). The model is a plain **text
    encoder** that exposes token-level hidden states as ``last_hidden_state``
    shaped ``(batch, seq_len, hidden_size)`` — there is **no** classification or
    language-model head. The training container mean-pools those hidden states
    (attention-mask aware) into one embedding per example and trains them with
    an in-batch (+ optional hard-negative) cosine-similarity InfoNCE loss; the
    on-disk dataset contract is a ``.txt`` per sample holding
    ``anchor\\tpositive[\\tnegative]``.

    The contrastive objective is intrinsic to the task (the container derives
    the target from the text pairing — there are no per-token logits/labels a
    user could substitute), so this smoke-trains with the same objective rather
    than an external loss criterion.

    Validates that the model:
    - Has nn.Embedding layers (word + position embeddings)
    - Declared vocab_size matches the model's actual embedding dimension
    - sequence_length does not exceed max_position_embeddings (512)
    - Exposes ``last_hidden_state`` 3D ``(batch, seq_len, hidden)`` from a
      tokenized batch (i.e. is an encoder, not a classification/LM head)
    - Can complete a forward + backward pass under the contrastive objective
    - Handles input_ids as Long tensors (required by nn.Embedding)
    """

    _task_label = "Embeddings"
    _required_special_tokens = EMBEDDINGS_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = True
    _no_trainable_params_error = (
        "Model has no trainable parameters. Embeddings models must "
        "have at least word embeddings and a transformer encoder."
    )
    _no_embedding_error = (
        "Embeddings model must contain at least one nn.Embedding "
        "layer (word embeddings). No nn.Embedding found in the "
        "model."
    )
    _no_linear_error = (
        "Embeddings model has no nn.Linear layers. A transformer "
        "encoder needs Linear layers (attention / feed-forward "
        "projections), and Linear layers are required for LoRA "
        "fine-tuning."
    )

    def _check_custom_loss_supported(self, custom_loss: bool) -> None:
        # ``custom_loss`` is part of the shared NLP handler signature
        # (LinkModelDataset's loss re-validation calls small_training_loop
        # generically with custom_loss=True), but embeddings' contrastive
        # (InfoNCE) objective is INTRINSIC to the task: the runtime derives the
        # target from the anchor/positive pairing — there are no per-token
        # logits/labels a user loss could substitute, and the training
        # container ignores any supplied loss_fn. Reject a custom loss.py here,
        # at validation, so it cannot pass linking and then be silently encoded
        # into the training plan only to be ignored on the edge.
        if custom_loss:
            raise ValueError(
                "Embeddings does not support a custom loss_function. The "
                "contrastive (InfoNCE) objective is intrinsic to the task — it "
                "is computed by the training runtime from the anchor/positive "
                "text pairing, so a user-supplied loss.py would be ignored. "
                "Remove the loss argument for embeddings models."
            )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return embeddings_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    def _smoke_batch_size(self) -> int:
        # Keep batch >= 2 so the in-batch contrastive objective has at
        # least one negative; a batch of 1 yields a 1x1 similarity
        # matrix whose cross-entropy is trivially ~0 and proves nothing.
        return max(2, min(self.batch_size, _MAX_VALIDATION_BATCH_SIZE))

    def _resolve_smoke_loss(self, train_loader: Any, custom_loss: bool) -> bool:
        # The contrastive objective is intrinsic — no external loss is
        # probed or configured (a custom loss was already rejected by
        # ``_check_custom_loss_supported``).
        return False

    @staticmethod
    def _encode(
        model: Any, input_ids: torch.Tensor, attention_mask: torch.Tensor, device: Any
    ) -> torch.Tensor:
        """Forward through the encoder and mean-pool over token hidden states.

        Mirrors the training container's ``_encode``: call the model with
        keyword ``input_ids`` / ``attention_mask`` (the encoder contract),
        read ``last_hidden_state``, and mean-pool with the attention mask so
        padded positions don't dilute the sentence embedding. A model that
        exposes no hidden-state tensor is an encoder-contract violation and is
        rejected by the caller.
        """
        input_ids = input_ids.long().to(device)
        attention_mask = attention_mask.to(device)
        outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        hidden: Any = _extract_last_hidden_state(outputs)
        if hidden is None or not torch.is_tensor(hidden) or hidden.dim() != 3:
            raise ValueError(
                "Embeddings model must expose a 3D last_hidden_state "
                "(batch, seq_len, hidden_size). Got "
                f"{type(outputs).__name__} with no usable hidden-state "
                "tensor. This looks like a classification / language-model "
                "head, not a text encoder — return the encoder output "
                "(e.g. a HuggingFace BaseModelOutput exposing "
                "last_hidden_state)."
            )
        mask = attention_mask.unsqueeze(-1).float()
        summed = (hidden * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1e-9)
        return summed / counts

    def _contrastive_loss(
        self, anchor_emb: torch.Tensor, positive_emb: torch.Tensor
    ) -> torch.Tensor:
        """In-batch cosine-similarity InfoNCE loss (mirrors the container).

        Row ``i`` of the similarity matrix scores anchor ``i`` against every
        positive; the matching positive sits on the diagonal, so the targets
        are ``arange(batch_size)`` and every off-diagonal positive acts as an
        in-batch negative.
        """
        similarity = (
            torch.nn.functional.cosine_similarity(
                anchor_emb.unsqueeze(1), positive_emb.unsqueeze(0), dim=-1
            )
            / _CONTRASTIVE_TEMPERATURE
        )
        labels = torch.arange(similarity.size(0), device=similarity.device)
        return torch.nn.functional.cross_entropy(similarity, labels)

    def _validate_output_shape(self, train_loader: Any) -> None:
        """Probe the model with one batch and verify a 3D hidden-state output.

        Embeddings models must expose ``last_hidden_state`` shaped
        ``(batch, seq_len, hidden)``; a 2D output (a pooled classification
        head) or a logits-only output (a language-model head) means the model
        is not a plain text encoder. ``_encode`` raises the encoder-specific
        error when no usable hidden-state tensor is present.
        """
        sample_batch = next(iter(train_loader))
        self.model.eval()
        with torch.no_grad():
            # Reuse the exact encode path the training loop uses, so a model
            # that passes this probe also trains below (no laxer fallback here).
            self._encode(
                self.model,
                sample_batch["anchor_input_ids"],
                sample_batch["anchor_attention_mask"],
                self.device,
            )
        self.model.train()

    def _validate_declared_sequence_length(self) -> None:
        """Prove the model can process the FULL declared sequence length.

        Overrides the shared ``TorchChecks`` probe so the call matches the
        encoder contract (keyword ``input_ids`` + ``attention_mask``). The
        validation training loop runs at a capped length
        (<= ``_MAX_VALIDATION_SEQ_LEN``) for speed, but the client pads every
        batch to the declared ``sequence_length``. A model whose
        position-embedding table is smaller than the declared length passes the
        capped loop and then crashes at training time — probe one forward at the
        full length to catch it at upload.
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
                self.model(input_ids=input_ids, attention_mask=attention_mask)
            except Exception as e:
                raise ValueError(
                    f"Model failed a forward pass at the declared "
                    f"sequence_length={declared} (the client pads every "
                    f"batch to this length). Typical cause: a position-"
                    f"embedding table smaller than sequence_length. "
                    f"Original error: {format_exception(e)}"
                ) from e
        self.model.train()

    def _run_smoke_training(self, train_loader: Any, loss_exists: bool = True) -> None:
        """Contrastive variant of the generic loop (no labels, no external
        loss — ``loss_exists`` is accepted for template compatibility and
        ignored)."""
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

        for batch_idx, batch in enumerate(train_loader):
            anchor_emb = self._encode(
                self.model,
                batch["anchor_input_ids"],
                batch["anchor_attention_mask"],
                self.device,
            )
            positive_emb = self._encode(
                self.model,
                batch["positive_input_ids"],
                batch["positive_attention_mask"],
                self.device,
            )
            loss = self._contrastive_loss(anchor_emb, positive_emb)
            # The contrastive loss is intrinsic (no user loss to validate), but
            # a model that emits NaN/Inf embeddings makes it non-finite — and
            # backward() on a non-finite loss does NOT raise, so without this
            # guard such a model would pass upload and train to garbage on every
            # site. Mirrors the loss-finiteness hardening on the other handlers.
            if not torch.isfinite(loss):
                raise ValueError(
                    "The contrastive loss went non-finite (NaN/Inf) on a valid "
                    "batch — the model is emitting non-finite embeddings (e.g. "
                    "NaN weights or an unstable forward). Fix the model so its "
                    "encoder output is finite for normal inputs."
                )
            # torch leaves backward's arguments and step's closure untyped.
            loss.backward()  # pyright: ignore[reportUnknownMemberType]
            optimizer.step()  # pyright: ignore[reportUnknownMemberType]
            optimizer.zero_grad()

            # Train-ability is proven after a couple of batches; stop early
            # so large models don't pay for a full pass over the dummy data.
            if batch_idx + 1 >= _MAX_VALIDATION_BATCHES:
                break
