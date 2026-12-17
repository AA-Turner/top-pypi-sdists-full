from typing import Any

import torch
from torch import nn
from tracebloc.upload.torch_handler import TorchUploadHandler
from tracebloc.upload.torch_smoke_loop import (
    check_flat_batch,
    check_flat_output,
    probe_flat_input,
)
from tracebloc.utils.tabular_regression_utils import get_regression_dataloader
from tracebloc.validation.pytorch_checks import smoke_batch_size
from tracebloc.utils.tabular_custom_loss_utils import (
    assert_tabular_regression_loss_robust,
)

_HARDCODED_INPUT_TIP = (
    " Tip: Check your model's Linear/Conv layers - they may have hardcoded dimensions "
    "that don't match the actual number of features in your dataset."
)


class TorchTabularRegression(TorchUploadHandler):
    _picks_device = True

    def _unguarded_smoke_setup(self, custom_loss: bool, criterion: Any) -> Any:
        # MSE by default, created per call. A custom loss.py ships to the
        # engine, which uses it for tabular, so it runs in the smoke train and
        # is probed first for finiteness and shape independence against the
        # regression contract (float outputs + float targets; self.classes is
        # the output_dim the dataloader is built with).
        if criterion is None and custom_loss:
            criterion = self.configure_loss(
                custom_loss=True, category=self.category
            )
            assert_tabular_regression_loss_robust(criterion, self.classes)
        elif criterion is None:
            criterion = nn.MSELoss()
        return criterion

    def _smoke_data(self, custom_loss: bool, criterion: Any) -> tuple[Any, Any]:
        probe_flat_input(
            self.model, self.num_feature_points, "regression", tip=_HARDCODED_INPUT_TIP
        )
        dataloader = get_regression_dataloader(
            num_feature_points=self.num_feature_points,
            batch_size=smoke_batch_size(self.batch_size),
            output_dim=self.classes,
        )
        return dataloader, criterion

    def _smoke_step(self, batch: Any, criterion: Any, custom_loss: bool) -> torch.Tensor:
        inputs, targets = batch
        check_flat_batch(inputs, self.num_feature_points)
        outputs = self.model(inputs)
        check_flat_output(outputs, "Regression models", "regression")

        # Match the training code: squeeze a (batch, 1) output, float labels.
        if outputs.dim() > 1 and outputs.shape[1] == 1:
            outputs_for_loss = outputs.squeeze()
        else:
            outputs_for_loss = outputs
        targets_for_loss = targets.float()
        # squeeze() makes a batch of one a scalar: give it its batch dim back.
        if outputs_for_loss.dim() == 0:
            outputs_for_loss = outputs_for_loss.unsqueeze(0)
        if targets_for_loss.dim() > 1 and targets_for_loss.shape[1] == 1:
            targets_for_loss = targets_for_loss.squeeze(1)

        if outputs_for_loss.shape != targets_for_loss.shape:
            raise ValueError(
                f"Output and target shape mismatch after processing: "
                f"outputs {outputs_for_loss.shape} vs targets {targets_for_loss.shape}. "
                f"Model output shape should match target shape for regression. "
                f"Original outputs shape: {outputs.shape}, original targets shape: {targets.shape}"
            )
        return criterion(outputs_for_loss, targets_for_loss)
