from typing import Any

import random

import torch

from tracebloc.upload.torch_text_classifier import TorchTextClassifier
from tracebloc.utils.nlp_model_probes import call_model_with_optional_mask

#: Seed of the smoke targets, so an upload's check is the same on every run.
_SMOKE_TARGET_SEED = 7
#: The one output a text regression head has: the predicted number.
REGRESSION_OUTPUTS = 1


def float_smoke_targets(samples: int, seed: int = _SMOKE_TARGET_SEED) -> list[float]:
    """``samples`` finite float targets, spread so a squared error is never zero."""
    rng = random.Random(seed)
    return [rng.uniform(-3.0, 3.0) for _ in range(samples)]


class TorchTextRegressor(TorchTextClassifier):
    """Upload-time functional check for PyTorch text regression models.

    One number predicted from one text or sequence: the model must produce
    floating logits ``(batch, 1)``, trained against one float target per
    sample. As the engine does, the model is called without ``labels`` and the
    plan's criterion (``mse`` or ``l1``) applied to the logits squeezed to
    ``(batch,)``, so a model's own loss is never what is checked.
    """

    _task_label = "Text regression"
    _no_trainable_params_error = (
        "Model has no trainable parameters. Text regression models must have "
        "at least an encoder and a regression head."
    )
    _no_linear_error = (
        "Text regression model has no nn.Linear layers. Models need at least a "
        "regression head (Linear projection to 1 output) and Linear layers are "
        "required for LoRA fine-tuning."
    )
    _smoke_failure_template = (
        "\nModel not supported for training on {category} dataset "
        "as there is error {error} "
    )
    _model_loss_allowed = False
    _scalar_targets = True

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        self._output_count()
        dataset = super()._build_smoke_dataset(smoke_seq_len)
        dataset.labels = float_smoke_targets(len(dataset))
        return dataset

    def _output_count(self):
        """The declared ``output_classes``; refused unless exactly 1."""
        try:
            declared = None if isinstance(self.classes, bool) else int(self.classes)
        except (TypeError, ValueError):
            declared = None
        if declared != REGRESSION_OUTPUTS:
            raise ValueError(
                f"Text regression models predict one number per text, so they "
                f"declare output_classes = {REGRESSION_OUTPUTS}; got {self.classes!r}."
            )
        return REGRESSION_OUTPUTS

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """Logits must be floating point, shaped ``(batch, 1)``: one predicted
        number per text. A single output is the regression head, not a collapse."""
        if not torch.is_tensor(logits):
            raise ValueError(
                f"Could not extract a logits tensor from the model output "
                f"(got {type(outputs).__name__}). Text regression models must "
                f"return a tensor, an object with a `.logits` attribute, a dict "
                f"with a 'logits' key, or a tuple/list whose first element is "
                f"the logits."
            )
        expected = (
            getattr(self, "_probe_batch", logits.shape[0]),
            self._output_count(),
        )
        if logits.dim() != 2 or tuple(logits.shape) != expected:
            raise ValueError(
                f"Text regression model must output logits of shape (batch, 1) "
                f"= {expected}, one predicted number per text, got "
                f"{tuple(logits.shape)}. A wider head is a classifier; a 3D "
                f"output suggests a token-classification architecture."
            )
        if not logits.is_floating_point():
            raise ValueError(
                f"Text regression model must output floating-point logits, "
                f"got {logits.dtype}."
            )

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:
        if is_hf_model:
            outputs = self.model(**inputs)
        else:
            # As the edge calls it: the mask only when forward accepts it.
            outputs = call_model_with_optional_mask(
                self.model, inputs["input_ids"].long(), inputs.get("attention_mask")
            )
        logits = self._unwrap_probe_logits(outputs)
        return self.loss(logits.squeeze(-1), labels.to(logits.dtype))
