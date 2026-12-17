from typing import Any

import torch
from torch import nn
from tracebloc.upload.torch_handler import TorchUploadHandler
from tracebloc.upload.torch_smoke_loop import (
    check_flat_batch,
    check_flat_output,
    probe_flat_input,
)
from tracebloc.utils.time_to_event_utils import get_time_to_event_dataloader
from tracebloc.utils.custom_loss_probe import assert_custom_loss_robust
from tracebloc.validation.pytorch_checks import smoke_batch_size


class TorchTimeToEvent(TorchUploadHandler):
    _picks_device = True

    def _smoke_data(self, custom_loss: bool, criterion: Any) -> tuple[Any, Any]:
        probe_flat_input(self.model, self.num_feature_points, "time-to-event prediction")
        dataloader = get_time_to_event_dataloader(
            num_feature_points=self.num_feature_points,
            batch_size=smoke_batch_size(self.batch_size),
        )
        return dataloader, self._smoke_criterion(custom_loss, criterion)

    def _smoke_criterion(self, custom_loss: bool, criterion: Any) -> Any:
        # A custom loss.py ships to the engine, which uses it, so it runs in the
        # smoke train and is probed first: (rows,) float outputs,
        # duration and event at two row counts, called with the same
        # 3-arg/2-arg fallback the loop uses (a survival loss may take the
        # event indicator as a third argument).
        if criterion is None and custom_loss:
            criterion = self.configure_loss(
                custom_loss=True, category=self.category
            )

            def _run_at_rows(n: int, _crit: Any = criterion) -> Any:
                outputs = torch.randn(n, requires_grad=True)
                duration = torch.rand(n) * 10.0
                event = torch.randint(0, 2, (n,)).float()
                try:
                    return _crit(outputs, duration, event)
                except TypeError:
                    return _crit(outputs, duration)

            assert_custom_loss_robust(_run_at_rows)
        elif criterion is None:
            # MSE on the predicted time when no custom survival loss is given.
            criterion = nn.MSELoss()
        return criterion

    def _smoke_step(self, batch: Any, criterion: Any, custom_loss: bool) -> torch.Tensor:
        features, duration, event = batch
        check_flat_batch(features, self.num_feature_points)
        outputs = self.model(features)
        check_flat_output(outputs, "Time-to-event models", "time-to-event prediction")

        # Hazard, survival probability or time: one value per row.
        if outputs.dim() > 1 and outputs.shape[1] == 1:
            outputs_for_loss = outputs.squeeze(1)
        else:
            outputs_for_loss = outputs.squeeze() if outputs.dim() > 1 else outputs
        if outputs_for_loss.dim() == 0:
            outputs_for_loss = outputs_for_loss.unsqueeze(0)

        # Duration is the target (a time-prediction model); a loss that needs
        # the event indicator comes in as a custom loss.
        targets_for_loss = duration.float()
        if targets_for_loss.dim() > 1 and targets_for_loss.shape[1] == 1:
            targets_for_loss = targets_for_loss.squeeze(1)

        if outputs_for_loss.shape != targets_for_loss.shape:
            raise ValueError(
                f"Output and target shape mismatch after processing: "
                f"outputs {outputs_for_loss.shape} vs targets {targets_for_loss.shape}. "
                f"Model output shape should match target shape for time-to-event prediction. "
                f"Original outputs shape: {outputs.shape}, duration shape: {duration.shape}"
            )

        if custom_loss and criterion is not None:
            try:
                return criterion(outputs_for_loss, targets_for_loss, event)
            except TypeError:
                return criterion(outputs_for_loss, targets_for_loss)
        return criterion(outputs_for_loss, targets_for_loss)  # pyright: ignore[reportOptionalCall] - _smoke_criterion always picks one
