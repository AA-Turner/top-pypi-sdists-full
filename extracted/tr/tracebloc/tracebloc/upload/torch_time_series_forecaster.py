from typing import Any

import torch
from torch import nn

from tracebloc.client import TraceblocClient
from tracebloc.validation.pytorch_checks import TorchChecks
from tracebloc.upload.model_upload import Model
from tracebloc.upload.torch_smoke_loop import DOES_NOT_SUPPORT_TEMPLATE, TorchSmokeLoop
from tracebloc.utils.device import define_device
from tracebloc.utils.constants import (
    TS_DEFAULT_SEQUENCE_LENGTH,
    TS_DEFAULT_FORECAST_HORIZON,
)
from tracebloc.utils.time_series_utils import get_time_series_dataloader
from tracebloc.utils.custom_loss_probe import assert_custom_loss_robust
from tracebloc.validation.pytorch_checks import smoke_batch_size


class TorchTimeSeriesForecaster(TorchSmokeLoop, Model, TorchChecks):
    """
    Model upload handler for PyTorch time series forecasting models.
    
    Validates and uploads time series forecasting models that predict
    future values based on historical sequences.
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
        forecast_horizon: int | None = None,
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
        self.tmp_file_path = ""
        self.device: torch.device = define_device()
        self.loss = None
        # Time series specific parameters. The link-time custom-loss path
        # constructs handlers WITHOUT the explicit ``sequence_length`` kwarg
        # (link_model_dataset passes ``data_shape`` only) — and for sequence
        # categories ``data_shape`` IS the plan's sequence length (user.py
        # shape ladder). Derive it so the smoke-train always exercises the
        # declared lookback window instead of a hardcoded fallback (#282,
        # mirrors the TSC fix #281). ``forecast_horizon`` has no carrier in
        # ``data_shape`` (it holds only the lookback), so the link sites
        # thread it explicitly. Both last-resort fallbacks (direct
        # construction with neither value) mirror the backend-canonical
        # defaults so the model is validated at the same shape it will train
        # with (were 24/12).
        if not sequence_length and isinstance(data_shape, int) and data_shape > 0:
            sequence_length = data_shape
        self.sequence_length = sequence_length or TS_DEFAULT_SEQUENCE_LENGTH
        self.forecast_horizon = forecast_horizon or TS_DEFAULT_FORECAST_HORIZON
        self.num_feature_points = num_feature_points

    def _smoke_data(self, custom_loss: bool, criterion: Any) -> tuple[Any, Any]:
        # A custom loss.py ships to the engine, which uses it as Custom_loss, so
        # it runs in the smoke train and is probed first: (rows,
        # forecast_horizon) float tensors at two row counts, exactly what the
        # loop feeds the criterion.
        if criterion is None and custom_loss:
            criterion = self.configure_loss(
                custom_loss=True, category=self.category
            )
            horizon = self.forecast_horizon or 1

            def _run_at_rows(n: int, _crit: Any = criterion, _h: int = horizon) -> Any:
                # mirror the loop: one step is (rows,) on both sides
                shape = (n,) if _h == 1 else (n, _h)
                outputs = torch.randn(shape, requires_grad=True)
                return _crit(outputs, torch.randn(shape))

            assert_custom_loss_robust(_run_at_rows)
        elif criterion is None:
            # Use MSE loss by default for time series forecasting
            criterion = nn.MSELoss()

        # Create fake time series data for validation
        dataloader = get_time_series_dataloader(
            num_samples=50,
            sequence_length=self.sequence_length,
            forecast_horizon=self.forecast_horizon,
            num_features=self.num_feature_points,
            batch_size=smoke_batch_size(self.batch_size),
        )
        return dataloader, criterion

    def _smoke_step(self, batch: Any, criterion: Any, custom_loss: bool) -> torch.Tensor:
        sequences, targets = batch
        outputs = self.model(sequences.to(self.device))
        # One value per forecast step. Unchecked, MSE broadcasts a wrong width.
        if (
            outputs.dim() == 0
            or len(outputs) != len(targets)
            or outputs.numel() != targets.numel()
        ):
            raise ValueError(
                f"model output shape {tuple(outputs.shape)} does not match "
                f"the expected forecast shape {tuple(targets.shape)} "
                f"(batch_size, forecast_horizon). Make the model output one "
                f"value per forecast step"
            )
        # The loss gets what training gives it: (B,) for one step, else (B, H).
        if targets.size(-1) == 1:
            targets = targets.reshape(len(targets))
        return criterion(outputs.reshape(targets.shape), targets.to(self.device))
