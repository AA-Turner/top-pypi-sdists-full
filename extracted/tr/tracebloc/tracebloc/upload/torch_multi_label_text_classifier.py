from typing import Any

import random

import torch

from tracebloc.upload.torch_text_classifier import TorchTextClassifier
from tracebloc.utils.nlp_model_probes import call_model_with_optional_mask

#: Seed of the smoke labels, so an upload's check is the same on every run.
_SMOKE_LABEL_SEED = 7


def multi_hot_smoke_labels(
    samples: int, classes: int, seed: int = _SMOKE_LABEL_SEED
) -> list[list[float]]:
    """``samples`` multi-hot float vectors over ``classes``, each with at least
    one class and, where there are two or more classes, never all of them."""
    rng = random.Random(seed)
    most = max(1, classes - 1)
    labels: list[list[float]] = []
    for _ in range(samples):
        on = set(rng.sample(range(classes), rng.randint(1, most)))
        labels.append([1.0 if index in on else 0.0 for index in range(classes)])
    return labels


class TorchMultiLabelTextClassifier(TorchTextClassifier):
    """Upload-time functional check for PyTorch multi-label text-classification models.

    Every class that applies to one text or sequence: the model must produce
    logits ``(batch, output_classes)``, one per class, trained against
    multi-hot float targets. As the engine does, the model is called without
    ``labels`` and the plan's criterion (``bcewithlogits``) applied to its
    logits, so a model's own loss is never what is checked.
    """

    _task_label = "Multi-label text-classification"
    _no_trainable_params_error = (
        "Model has no trainable parameters. Multi-label text-classification "
        "models must have at least an encoder and a classifier head."
    )
    _no_linear_error = (
        "Multi-label text-classification model has no nn.Linear layers. "
        "Models need at least a classifier head (Linear projection to "
        "output_classes) and Linear layers are required for LoRA fine-tuning."
    )
    _smoke_failure_template = (
        "\nModel not supported for training on {category} dataset "
        "as there is error {error} "
    )
    _model_loss_allowed = False
    _multi_hot_targets = True

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        classes = self._class_count()
        dataset = super()._build_smoke_dataset(smoke_seq_len)
        dataset.labels = multi_hot_smoke_labels(len(dataset), classes)
        return dataset

    def _class_count(self):
        """The declared ``output_classes``; refused unless a positive whole number."""
        try:
            classes = 0 if isinstance(self.classes, bool) else int(self.classes)
        except (TypeError, ValueError):
            classes = 0
        if classes < 1:
            raise ValueError(
                f"Multi-label text-classification models declare output_classes, "
                f"the dataset's number of classes; got {self.classes!r}."
            )
        return classes

    def _assert_probe_logits(self, outputs: Any, logits: Any) -> None:
        """Logits must be floating point, shaped ``(batch, output_classes)``:
        one independent score per class, as many as the dataset has."""
        if not torch.is_tensor(logits):
            raise ValueError(
                f"Could not extract a logits tensor from the model output "
                f"(got {type(outputs).__name__}). Multi-label text-classification "
                f"models must return a tensor, an object with a `.logits` "
                f"attribute, a dict with a 'logits' key, or a tuple/list "
                f"whose first element is the logits."
            )
        classes = self._class_count()
        expected = (getattr(self, "_probe_batch", logits.shape[0]), classes)
        if logits.dim() != 2 or tuple(logits.shape) != expected:
            raise ValueError(
                f"Multi-label text-classification model must output logits of "
                f"shape (batch, output_classes) = {expected}, one score per "
                f"class, got {tuple(logits.shape)}. A 3D output suggests a "
                f"token-classification architecture."
            )
        if not logits.is_floating_point():
            raise ValueError(
                f"Multi-label text-classification model must output floating-"
                f"point logits, got {logits.dtype}."
            )

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:
        if is_hf_model:
            outputs = self.model(**inputs)
        else:
            # The edge passes attention_mask only when forward accepts it, and
            # a forward error must surface, not be retried without the mask.
            outputs = call_model_with_optional_mask(
                self.model, inputs["input_ids"].long(), inputs.get("attention_mask")
            )
        logits = self._unwrap_probe_logits(outputs)
        return self.loss(logits, labels.to(logits.dtype))
