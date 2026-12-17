from typing import Any, cast

import torch
import torch.optim as optim
from torch.utils.data import DataLoader

from tracebloc.client import TraceblocClient
from tracebloc.utils.detection_utils import get_bboxes
from tracebloc.validation.pytorch_checks import TorchChecks
from tracebloc.upload.model_upload import Model
from tracebloc.upload.torch_smoke_loop import TorchSmokeLoop
from tracebloc.utils.device import light_validation_setup
from tracebloc.utils.data_probes import (
    dummy_dataset_pytorch,
    detect_input_channels,
    collate_fn,
)
from tracebloc.utils.custom_loss_probe import assert_finite_scalar_loss
from tracebloc.utils.constants import (
    YOLO,
    RCNN,
    TORCHVISION_DETECTION,
)
from tracebloc.exceptions import UnsupportedModelTypeError
from tracebloc.validation.pytorch_checks import smoke_batch_size, smoke_batches

# Torchvision detectors whose smoke-train shares the RCNN path's shape:
# DataLoader with ``collate_fn`` and ``model(images, targets)`` returning a loss
# dict the loop sums. torchvision_detection is the engine's FAMILY name for this
# group (object_detection_families.v2.json) and the value the
# model-zoo templates declare; rcnn is its legacy accepted alias. Architecture
# names like fcos/retinanet are NOT accepted by the engine (schema
# not_accepted) — accepting them here would pass upload only to fail at
# resolve_family on the engine, so they fall to the unsupported branch below,
# not this one.
TORCHVISION_DETECTORS = (RCNN, TORCHVISION_DETECTION)

# Families the upload smoke-train dispatches. This is now the WHOLE engine OD
# vocabulary, not a subset of it: hf_transformer (the DETR family) was retired
# when the platform stopped supporting HuggingFace models, and with it
# the dedicated "recognized but not yet supported" branch that used to sit
# between these two and the generic refusal below. That branch existed to stop a
# DETR model falling silently onto the torchvision loss-dict path it does not
# speak; the generic unsupported-model_type error now does that job just as
# well, because hf_transformer is not recognized by anything any more.
# Re-adding a family-specific branch here without the engine registering the
# family first would put back exactly the dead code #2973 removed.
SUPPORTED_OD_MODEL_TYPES = (YOLO,) + TORCHVISION_DETECTORS


class TorchObjectDetector(TorchSmokeLoop, Model, TorchChecks):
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
        # Object-detection validation runs entirely on CPU; the training /
        # get_bboxes path does not move the model or tensors to self.device,
        # so this stays CPU rather than define_device() to avoid a
        # device/log mismatch. Device-enabling OD is a separate change.
        self.device = torch.device("cpu")
        self.__weights_path = weights_path
        self.tmp_file_path = ""
        self.loss = None
        self.optimizer: optim.Optimizer | None = None

    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        # Match the model's native input-channel count (1 for grayscale, 3 for
        # RGB) so grayscale detectors aren't false-rejected by hardcoded
        # 3-channel dummy data — consistent with the classification /
        # segmentation / keypoint upload paths.
        num_channels = detect_input_channels(self.model)
        # The helper returns a union over every category's dataset; this is one.
        train_dataset = cast(Any, dummy_dataset_pytorch(
            data_shape=self.data_shape,
            num_classes=self.classes,
            category=self.category,
            model_type=self.model_type,
            num_channels=num_channels,
            tmp_path=self.tmp_dir_path,
        ))

        self.loss = self.configure_loss(
            custom_loss=custom_loss,
            category=self.category,
            model_type=self.model_type,
        )

        _lopt: optim.Optimizer | None
        self.model, _lopt = light_validation_setup(
            self.model, getattr(self, "lora_enable", False), use_bf16=False
        )
        self.optimizer = _lopt or optim.Adam(self.model.parameters(), lr=0.001)

        if self.model_type == YOLO:
            train_loader = DataLoader(
                train_dataset, batch_size=smoke_batch_size(self.batch_size), shuffle=True
            )
            # YOLO always runs the user's loss.py: configure_loss loads it
            # for OBJECT_DETECTION+YOLO regardless of the custom_loss flag,
            # so the finiteness guard always applies on this path.
            self._yolo_training(train_loader=train_loader, enforce_finite_loss=True)
        elif self.model_type in TORCHVISION_DETECTORS:
            train_loader = DataLoader(
                train_dataset,
                batch_size=smoke_batch_size(self.batch_size),
                shuffle=True,
                collate_fn=collate_fn,
            )
            self._rcnn_training(
                train_loader=train_loader, enforce_finite_loss=custom_loss
            )
        else:
            supported = ", ".join(SUPPORTED_OD_MODEL_TYPES)
            raise UnsupportedModelTypeError(
                f"model_type {self.model_type!r} is not yet supported for "
                f"upload; supported: {supported}",
                fix=f"Set model_type in the model file to one of: "
                f"{supported}. Then run the check again.",
            )

    def _yolo_training(
        self, train_loader: DataLoader[Any], enforce_finite_loss: bool = False
    ) -> None:
        def step(data: tuple[Any, Any]) -> Any:
            inputs, labels = data
            labels = torch.as_tensor(labels, dtype=torch.long)
            loss = self.loss(self.model(inputs), labels)
            # A custom loss runs here, so one that RAISES or returns a
            # non-scalar is already caught — but a NaN/Inf loss trains
            # silently (backward() does not raise), so it would pass upload
            # and ship to the backend. Reject it on the custom-loss path only.
            if enforce_finite_loss:
                assert_finite_scalar_loss(loss)
            # OD intentionally has no shape-probe. The YOLO loss uses an
            # architecture-specific grid tensor with asymmetric pred/target
            # layouts, and RCNN uses the model's built-in loss_dict — a
            # generic synthetic probe would false-reject valid losses, so OD
            # keeps the finiteness guard only.
            get_bboxes(
                loader=smoke_batches(train_loader),
                model=self.model,
                iou_threshold=0.4,
                threshold=0.4,
                C=self.classes,
            )
            loss.item()  # a non-scalar loss fails here, before backward
            return loss

        self._smoke_epoch(train_loader, self.optimizer, step)

    def _rcnn_training(
        self, train_loader: DataLoader[Any], enforce_finite_loss: bool = False
    ) -> None:
        def step(data: tuple[Any, Any]) -> Any:
            images, targets = data
            losses = cast(torch.Tensor, sum(loss for loss in self.model(images, targets).values()))
            # The aggregated dict-loss must be a finite scalar on the
            # custom-loss path; a NaN/Inf would otherwise train silently and
            # ship to the backend.
            if enforce_finite_loss:
                assert_finite_scalar_loss(losses)
            losses.item()  # a non-scalar loss fails here, before backward
            return losses

        self._smoke_epoch(train_loader, self.optimizer, step)
