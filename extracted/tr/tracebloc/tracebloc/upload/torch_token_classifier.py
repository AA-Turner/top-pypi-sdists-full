from typing import Any, cast

import torch

from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.datasets.declared_classes import declared_classes
from tracebloc.utils.synthetic_text import (
    token_dummy_dataset,
)
from tracebloc.utils.nlp_model_probes import (
    call_model_with_optional_mask,
)
from tracebloc.utils.tokenizer_checks import (
    CLASSIFICATION_REQUIRED_SPECIAL_TOKENS,
)


class TorchTokenClassifier(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch token-classification models.

    Token classification (NER, POS tagging, slot filling) is the per-token
    sibling of text classification: the model must produce **3D logits**
    ``(batch, seq_len, num_labels)`` — one tag distribution per sub-word
    token — where ``num_labels`` equals the declared ``output_classes``
    (the BIO tag count). Positions labelled ``-100`` (padding / sub-word
    continuations) are ignored by the loss, mirroring the client's
    ``CrossEntropyLoss`` default ``ignore_index``.

    Validates that the model:
    - Has trainable parameters and (non-HF) nn.Linear layers for LoRA
    - sequence_length does not exceed max_position_embeddings (512)
    - Produces 3D logits whose last dim matches ``output_classes``
    - Can complete a forward + backward pass on a token batch
    """

    _task_label = "Token-classification"
    _required_special_tokens = CLASSIFICATION_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = False
    _no_trainable_params_error = (
        "Model has no trainable parameters. Token-classification "
        "models must have at least an encoder and a per-token "
        "classification head."
    )
    _no_linear_error = (
        "Token-classification model has no nn.Linear layers. "
        "Models need at least a per-token classification head "
        "(Linear projection to num_labels) and Linear layers "
        "are required for LoRA fine-tuning."
    )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return token_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            num_classes=self.classes,
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    _custom_loss_probe_size = declared_classes

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """Token-classification models must produce
        ``(batch, seq_len, num_labels)`` logits with ``num_labels`` equal
        to the declared ``output_classes``. 2D output (sequence-level
        classification heads) indicates the wrong architecture.
        """
        # If we can't get a tensor, the output shape can't be validated —
        # reject rather than silently skip the checks, so the SDK never
        # green-lights an output the client can't interpret.
        if not torch.is_tensor(logits):
            raise ValueError(
                f"Could not extract a logits tensor from the model output "
                f"(got {type(outputs).__name__}). Token-classification "
                f"models must return a tensor, an object with a `.logits` "
                f"attribute, a dict with a 'logits' key, or a tuple/list "
                f"whose first element is the logits."
            )

        if logits.dim() != 3:
            raise ValueError(
                f"Token-classification model must output 3D logits "
                f"(batch, seq_len, num_labels), got shape "
                f"{tuple(logits.shape)}. This looks like a sequence "
                f"classification model, not a token classifier."
            )

        # Check the tag dimension matches declared output_classes
        if self.classes:
            output_labels = logits.size(-1)
            declared = int(self.classes)
            if output_labels != declared:
                raise ValueError(
                    f"Model output label dimension={output_labels} does "
                    f"not match declared output_classes={declared}. The "
                    f"model's per-token head must project to the BIO "
                    f"tag count."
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

            logits = self._unwrap_probe_logits(outputs)
            if logits.dim() == 3:
                # Flatten (batch, seq_len, num_labels) -> (batch*seq_len,
                # num_labels) for CrossEntropyLoss; -100 positions are
                # ignored via ignore_index.
                return self.loss(logits.view(-1, logits.size(-1)), labels.view(-1))
            return self.loss(logits, labels)
        outputs = self.model(**inputs, labels=labels)
        # Mirror the client's _resolve_loss_and_logits: HF ModelOutput
        # subclasses dict, and a plain-dict model (probed via "loss" in
        # outputs) has no .loss attribute.
        if isinstance(outputs, dict):
            return cast(dict[str, Any], outputs).get("loss")
        return outputs.loss
