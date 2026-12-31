from typing import Any, cast

import torch
from torch import optim
from torch.utils.data import DataLoader

from tracebloc.upload.torch_handler import TorchUploadHandler
from tracebloc.upload.torch_smoke_loop import check_class_width
from tracebloc.validation.pytorch_checks import smoke_batch_size
from tracebloc.utils.device import (
    light_validation_setup,
    define_device,
)
from tracebloc.utils.data_probes import (
    dummy_dataset_pytorch,
    detect_input_channels,
)
from tracebloc.utils.custom_loss_probe import (
    assert_finite_scalar_loss,
    assert_custom_loss_robust,
    classification_loss_contract,
)


class TorchImageClassifier(TorchUploadHandler):
    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        # Use the model's NATIVE input-channel count so a grayscale
        # (1-channel) model is validated with 1-channel dummy data
        # instead of being false-rejected by hardcoded 3-channel data.
        num_channels = detect_input_channels(self.model)
        # The helper returns a union over every category's dataset; this is one.
        train_dataset = cast(Any, dummy_dataset_pytorch(
            data_shape=self.data_shape,
            num_classes=self.classes,
            num_channels=num_channels,
            category=self.category,
            model_type=self.model_type,
            tmp_path=self.tmp_dir_path,
        ))

        train_loader = DataLoader(
            train_dataset, batch_size=smoke_batch_size(self.batch_size), shuffle=True
        )

        self.loss = self.configure_loss(
            custom_loss=custom_loss, category=self.category
        )

        # A custom loss runs in the loop below, so one that RAISES or returns
        # a non-scalar is already caught (by the call / by backward). But a
        # loss that returns NaN/Inf trains silently — backward() on a
        # non-finite loss does not raise — so it would pass upload, ship to
        # the backend, and train the model to garbage on every site. Reject
        # it here, on the custom-loss path only.
        self.classification_training(
            train_loader=train_loader, enforce_finite_loss=custom_loss
        )

        if custom_loss:
            assert_custom_loss_robust(
                classification_loss_contract(self.loss, self.classes)
            )

    def classification_training(
        self, train_loader: DataLoader[Any], enforce_finite_loss: bool = False
    ) -> None:
        _lopt: optim.Optimizer | None
        self.model, _lopt = light_validation_setup(
            self.model, getattr(self, "lora_enable", False), use_bf16=False
        )
        optimizer = _lopt or optim.SGD(self.model.parameters(), lr=0.001, momentum=0.9)
        device: torch.device = define_device()
        self.model.to(device)

        def step(data: tuple[torch.Tensor, torch.Tensor]) -> Any:
            inputs, labels = data
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = self.model(inputs)
            check_class_width(outputs, self.classes)
            labels = torch.as_tensor(labels, dtype=torch.long)
            loss = self.loss(outputs, labels)
            if enforce_finite_loss:
                # reject NaN/Inf/non-scalar on the custom-loss path; same
                # shared guard the other vision handlers use
                assert_finite_scalar_loss(loss)
            return loss

        self._smoke_epoch(train_loader, optimizer, step)
