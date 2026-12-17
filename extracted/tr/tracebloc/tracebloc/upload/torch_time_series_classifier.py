from typing import Any

import torch
from torch import nn

from tracebloc.client import TraceblocClient
from tracebloc.validation.pytorch_checks import TorchChecks
from tracebloc.upload.model_upload import Model
from tracebloc.upload.torch_smoke_loop import DOES_NOT_SUPPORT_TEMPLATE, TorchSmokeLoop
from tracebloc.utils.device import define_device
from tracebloc.utils.constants import TS_DEFAULT_SEQUENCE_LENGTH
from tracebloc.utils.time_series_utils import (
    get_time_series_classification_dataloader,
)
from tracebloc.utils.custom_loss_probe import assert_custom_loss_robust
from tracebloc.validation.pytorch_checks import smoke_batch_size


class TorchTimeSeriesClassifier(TorchSmokeLoop, Model, TorchChecks):
    """
    Model upload handler for PyTorch time series classification models.

    Validates and uploads models that assign one class label per
    sequence. Contract: inputs are ``(B, sequence_length, num_features)``
    float32, scaled first and zero post-padded; the model emits
    ``(B, output_classes)`` logits and derives any padding mask internally
    via ``(x.abs().sum(-1) > 0)``.
    Unlike forecasting there is no ``forecast_horizon``.
    """
    # #267 delta: these handlers landed (#281) with the plural success
    # message; their tests and user-facing output pin it.
    _success_message = "all checks passed"
    _smoke_failure_template = DOES_NOT_SUPPORT_TEMPLATE
    _smoke_to_device = True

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
        num_feature_points: Any,
        sequence_length: int | None = None,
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
        )
        TorchChecks.__init__(
            self,
            model=model,
            category=category,
            progress_bar=progress_bar,
            message=message,
            classes=classes,
        )
        self.__weights_path = weights_path
        self.tmp_file_path = ""
        self.device: torch.device = define_device()
        self.loss = None
        # Time series specific parameters. The link-time custom-loss path
        # constructs handlers WITHOUT the explicit ``sequence_length`` kwarg
        # (link_model_dataset passes ``data_shape`` only) — and for sequence
        # categories ``data_shape`` IS the plan's sequence length (user.py
        # shape ladder). Derive it so the smoke-train always exercises the
        # declared input width instead of a hardcoded fallback. The last
        # resort (direct construction with neither value) mirrors the
        # backend-canonical default so the model is validated at the same
        # width it will train with (was 24).
        if not sequence_length and isinstance(data_shape, int) and data_shape > 0:
            sequence_length = data_shape
        self.sequence_length = sequence_length or TS_DEFAULT_SEQUENCE_LENGTH
        self.num_feature_points = num_feature_points

    def _smoke_data(self, custom_loss: bool, criterion: Any) -> tuple[Any, Any]:
        # A custom loss.py runs in the smoke train and is probed first:
        # (rows, output_classes) float logits against integer class targets
        # at two row counts, exactly what the loop feeds the criterion.
        if criterion is None and custom_loss:
            criterion = self.configure_loss(
                custom_loss=True, category=self.category
            )
            num_classes = int(self.classes)

            def _run_at_rows(n: int, _crit: Any = criterion, _c: int = num_classes) -> Any:
                outputs = torch.randn(n, _c, requires_grad=True)
                targets = torch.randint(0, _c, (n,))
                return _crit(outputs, targets)

            assert_custom_loss_robust(_run_at_rows)
        elif criterion is None:
            # CrossEntropy is the default for sequence classification
            criterion = nn.CrossEntropyLoss()

        # Fake (B, sequence_length, F) float32 batches with variable
        # valid lengths + zero post-padding, so a model's internal
        # masked pooling is genuinely exercised; integer class targets.
        dataloader = get_time_series_classification_dataloader(
            num_samples=50,
            sequence_length=self.sequence_length,
            num_features=self.num_feature_points,
            num_classes=int(self.classes),
            batch_size=smoke_batch_size(self.batch_size),
        )
        return dataloader, criterion

    def _smoke_step(self, batch: Any, criterion: Any, custom_loss: bool) -> torch.Tensor:
        sequences, targets = batch
        sequences = sequences.to(self.device)
        outputs = self.model(sequences)

        # Contract: logits of shape (B, output_classes). A regression head
        # (e.g. a forecaster's horizon-wide output) or a mismatched class
        # count must fail here with a readable message, not deep inside the
        # loss.
        expected = (sequences.size(0), int(self.classes))
        if outputs.dim() != 2 or tuple(outputs.shape) != expected:
            raise ValueError(
                f"model output shape {tuple(outputs.shape)} does "
                f"not match the expected logits shape {expected} "
                f"(batch_size, output_classes) for time series "
                f"classification"
            )
        return criterion(outputs, targets.to(self.device))
