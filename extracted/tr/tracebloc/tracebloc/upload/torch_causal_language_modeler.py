from typing import Any, cast

import torch

from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.utils.synthetic_self_supervised import (
    causal_dummy_dataset,
)
from tracebloc.utils.nlp_model_probes import (
    call_model_with_optional_mask,
)
from tracebloc.utils.tokenizer_checks import (
    CAUSAL_LM_REQUIRED_SPECIAL_TOKENS,
)


class TorchCausalLanguageModeler(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch Causal-Language-Modeling models.

    Causal language modeling is self-supervised autoregressive next-token
    prediction (decoder-only / ``AutoModelForCausalLM``-style). Like MLM, the
    model must produce **3D logits** ``(batch, seq_len, vocab_size)``; unlike
    MLM there is no masking — every non-padding position is a target and the
    labels are the unshifted ``input_ids``. The single next-token shift is
    applied exactly once downstream (HF models shift internally when given
    ``labels``; the non-HF training branch shifts explicitly). Positions
    labelled ``-100`` (padding) are ignored by the loss.

    Validates that the model:
    - Has nn.Embedding layers (word + position embeddings)
    - Declared vocab_size matches the model's actual embedding dimension
    - sequence_length does not exceed max_position_embeddings (512)
    - Produces 3D logits (batch, seq_len, vocab_size) from a causal-LM batch
    - Can complete a forward + backward pass with autoregressive inputs
    - Handles input_ids as Long tensors (required by nn.Embedding)
    """

    _task_label = "Causal-language-modeling"
    _required_special_tokens = CAUSAL_LM_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = True
    _no_trainable_params_error = (
        "Model has no trainable parameters. Causal-LM models must "
        "have at least word embeddings and an LM head."
    )
    _no_embedding_error = (
        "Causal-LM model must contain at least one nn.Embedding "
        "layer (word embeddings). No nn.Embedding found in the "
        "model."
    )
    _no_linear_error = (
        "Causal-LM model has no nn.Linear layers. Models need "
        "at least an LM head (Linear projection to vocab_size) "
        "and Linear layers are required for LoRA fine-tuning."
    )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return causal_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """Causal-LM models must produce ``(batch, seq_len, vocab_size)``
        logits. 2D output (classification heads) or missing logits indicate
        the model is not a causal language model.
        """
        if torch.is_tensor(logits) and logits.dim() != 3:
            raise ValueError(
                f"Causal-LM model must output 3D logits "
                f"(batch, seq_len, vocab_size), got shape "
                f"{tuple(logits.shape)}. This looks like a "
                f"classification model, not a causal language model."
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

            # Shared helper: unwraps a bare tensor, ``.logits`` output object,
            # ``{"logits": ...}`` dict, or ``(logits, ...)`` tuple/list — the
            # same element the probe and edge read. (Previously duplicated
            # inline here; folded into the one helper the other NLP handlers use.)
            logits = self._unwrap_probe_logits(outputs)
            if logits.dim() == 3:
                # Autoregressive next-token shift: logits at position t are
                # scored against the token at position t+1. Labels arrive
                # unshifted (HF convention; see the dataset), so the shift
                # is applied here exactly once — matching the client's
                # ``_wrap_loss_fn``. ignore_index=-100 drops padding.
                shift_logits = logits[..., :-1, :].contiguous()
                shift_labels = labels[..., 1:].contiguous()
                return self.loss(
                    shift_logits.view(-1, shift_logits.size(-1)),
                    shift_labels.view(-1),
                )
            return self.loss(logits, labels)
        # HF causal-LM models shift labels internally and return loss.
        outputs = self.model(**inputs, labels=labels)
        if isinstance(outputs, dict):
            return cast(dict[str, Any], outputs).get("loss")
        return outputs.loss
