from typing import Any

import torch

from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.utils.synthetic_self_supervised import (
    mlm_dummy_dataset,
)
from tracebloc.utils.nlp_model_probes import (
    call_model_with_optional_mask,
)
from tracebloc.utils.tokenizer_checks import (
    MLM_REQUIRED_SPECIAL_TOKENS,
)


class TorchMaskedLanguageModeler(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch Masked-Language-Modeling models.

    Validates that the model:
    - Has nn.Embedding layers (word + position embeddings)
    - Declared vocab_size matches the model's actual embedding dimension
    - sequence_length does not exceed max_position_embeddings (512)
    - Produces 3D logits (batch, seq_len, vocab_size) from an MLM batch
    - Can complete a forward + backward pass with masked inputs
    - Handles input_ids as Long tensors (required by nn.Embedding)
    """

    _task_label = "Masked-language-modeling"
    _required_special_tokens = MLM_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = True
    _no_trainable_params_error = (
        "Model has no trainable parameters. MLM models must "
        "have at least word embeddings and an LM head."
    )
    _no_embedding_error = (
        "MLM model must contain at least one nn.Embedding layer "
        "(word embeddings). No nn.Embedding found in the model."
    )
    _no_linear_error = (
        "MLM model has no nn.Linear layers. Models need "
        "at least an LM head (Linear projection to vocab_size) "
        "and Linear layers are required for LoRA fine-tuning."
    )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return mlm_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """MLM models must produce ``(batch, seq_len, vocab_size)`` logits.

        2D output (classification heads) or missing logits indicate the
        model is not an MLM architecture.
        """
        if torch.is_tensor(logits) and logits.dim() != 3:
            raise ValueError(
                f"MLM model must output 3D logits "
                f"(batch, seq_len, vocab_size), got shape "
                f"{tuple(logits.shape)}. This looks like a "
                f"classification model, not a masked language model."
            )

        # Check vocab dimension matches declared vocab_size
        if torch.is_tensor(logits) and self.declared_vocab_size is not None:
            output_vocab = logits.size(-1)
            declared = int(self.declared_vocab_size)
            if output_vocab != declared:
                raise ValueError(
                    f"Model output vocab dimension={output_vocab} does "
                    f"not match declared vocab_size={declared}. The "
                    f"model's LM head must project to vocab_size."
                )

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:
        if not loss_exists:
            # Non-HF models: nn.Embedding needs Long input_ids. Pass
            # input_ids positionally so models with any first-arg name
            # (e.g. x, inputs) still work; pass attention_mask only if the
            # model's forward accepts it (matches the edge — see
            # call_model_with_optional_mask).
            if not is_hf_model:
                input_ids = inputs["input_ids"].long()
                outputs = call_model_with_optional_mask(
                    self.model, input_ids, inputs.get("attention_mask")
                )
            else:
                outputs = self.model(**inputs)

            # Unwrap via the shared helper so a non-HF model that returns a
            # ``(logits, ...)`` tuple/list or ``{"logits": ...}`` dict is handled
            # exactly as the upload probe and the edge client handle it. A bare
            # ``getattr(outputs, "logits", outputs)`` left a tuple/dict in place
            # and raised ``AttributeError`` on ``.dim()`` — falsely rejecting a
            # valid model at upload though the edge runs it fine.
            logits = self._unwrap_probe_logits(outputs)
            if logits.dim() == 3:
                return self.loss(logits.view(-1, logits.size(-1)), labels.view(-1))
            return self.loss(logits, labels)
        outputs = self.model(**inputs, labels=labels)
        return outputs.loss
