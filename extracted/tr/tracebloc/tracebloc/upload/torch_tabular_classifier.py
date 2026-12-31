from typing import Any

import torch
from torch import nn
from tracebloc.upload.torch_handler import TorchUploadHandler
from tracebloc.upload.torch_smoke_loop import check_class_width
from tracebloc.utils.tabular_classification_utils import get_dataloader
from tracebloc.utils.tabular_custom_loss_utils import (
    assert_tabular_classifier_loss_robust,
)


class TorchTabularClassifier(TorchUploadHandler):
    _picks_device = True

    def _unguarded_smoke_setup(self, custom_loss: bool, criterion: Any) -> Any:
        # The loss is selected per batch from the model's output shape so both
        # multi-class heads (logits [B, C] -> CrossEntropyLoss against class
        # indices) and legacy single-output binary heads ([B, 1] -> MSELoss)
        # validate. An explicit `criterion` argument, if given, overrides this.
        #
        # A custom loss.py ships to the engine, which uses it for tabular, so it
        # runs in the smoke train and is probed first: not coupled to a fixed
        # input shape, scalar and finite against the REAL model output with
        # float labels, exactly what the loop feeds the criterion.
        if criterion is None and custom_loss:
            criterion = self.configure_loss(
                custom_loss=True, category=self.category
            )
            assert_tabular_classifier_loss_robust(
                self.model, criterion, self.num_feature_points
            )
        return criterion

    def _smoke_data(self, custom_loss: bool, criterion: Any) -> tuple[Any, Any]:
        return get_dataloader(num_feature_points=self.num_feature_points), criterion

    def _smoke_step(self, batch: Any, criterion: Any, custom_loss: bool) -> torch.Tensor:
        inputs, labels = batch
        outputs = self.model(inputs)
        # (B,) is one output per row. Two classes may be read from one output.
        scores = outputs.unsqueeze(-1) if outputs.dim() == 1 else outputs
        check_class_width(scores, self.classes, binary_one_output=True)
        if criterion is not None:
            return criterion(outputs, labels)
        if outputs.ndim >= 2 and outputs.shape[-1] > 1:
            # multi-class logits [B, C] vs class indices
            return nn.CrossEntropyLoss()(outputs, labels.long())
        # legacy single-output / binary head [B, 1]
        return nn.MSELoss()(outputs.squeeze(), labels)
