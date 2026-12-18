import gc
from collections.abc import Collection, Sequence
from typing import Any, cast

import torch
from torch import optim
from torch.utils.data import DataLoader
# torch.amp is the successor; moving to it is a behaviour change, not this typing pass.
from torch.cuda.amp import GradScaler, autocast  # pyright: ignore[reportDeprecated]
from tracebloc.client import TraceblocClient
from tracebloc.validation.pytorch_checks import (
    TorchChecks,
    smoke_batch_size,
    smoke_batches,
)
from tracebloc.upload.model_upload import Model
from tracebloc.upload.torch_smoke_loop import TorchSmokeLoop
from tracebloc.utils.device import light_validation_setup
from tracebloc.utils.data_probes import (
    dummy_dataset_pytorch,
    detect_input_channels,
    collate_fn,
)
from tracebloc.utils.resources import get_cpu_gpu_estimate
from tracebloc.utils.constants import (
    RCNN,
    HEATMAP,
)
from tracebloc.utils.custom_loss_probe import (
    assert_custom_loss_robust,
    keypoint_loss_contract,
)


def uncapped_output_scale(items: int, declared: int, measured: int) -> float:
    """How many times ``measured`` output items the last batch of the model's own
    ``declared`` batch over ``items`` dummy items held: the resource estimate was
    sized on that batch before the smoke check capped it."""
    declared = int(declared)
    last = items if declared >= items else (items % declared or declared)
    return last / measured if measured else 1.0


def _smoke_batch_sizes(items: int, declared: Any) -> set[int]:
    """The batch sizes the smoke loop's batches can have: the full one and the last,
    smaller one over ``items`` dummy items."""
    full = smoke_batch_size(declared)
    return {min(full, items), items % full or full}


def _batch_dim(output: Any, expected: Collection[int] = ()) -> int | None:
    """The batch size ``output`` shows, or None when it shows none. Of several heads
    showing different leading dimensions, one matching a batch the smoke loop could
    have run (``expected``) wins over the first in order: a dict's insertion order says
    nothing about which head carries the batch (tracebloc-py-package#1766)."""
    if isinstance(output, dict):
        heads = list(cast("dict[Any, Any]", output).values())
    elif isinstance(output, tuple):
        heads = list(cast("tuple[Any, ...]", output))
        # collate_fn's per-image targets (keypoint R-CNN): one dict or list per image.
        # Every element must be one: a model's mixed heads (a dict beside a tensor)
        # are heads, not images.
        if heads and all(isinstance(head, (dict, list)) for head in heads):
            return len(heads)
        # a list head's len is its own length, so a head with a shape speaks first
        heads.sort(key=lambda head: isinstance(head, (dict, list)))
    else:
        shape: Any = getattr(output, "shape", None)
        if shape is not None and len(shape) > 0:
            return int(shape[0])
        return len(cast("Sequence[Any]", output)) if isinstance(output, list) else None
    shown = [m for m in (_batch_dim(head, expected) for head in heads) if m is not None]
    return next((m for m in shown if m in expected), shown[0] if shown else None)


def measured_output_items(output: Any, expected: Collection[int] = ()) -> int:
    """How many items of the smoke batch ``output`` covers. A batch-first tensor
    holds them in its first dimension; a model with several heads returns a tuple
    or dict whose ``len`` is the number of heads, so the first head showing a
    batch dimension counts. Per-image targets (a list, or a tuple of dicts or
    lists) count one per image."""
    measured = _batch_dim(output, expected)
    if measured is not None:
        return measured
    return len(cast("Sequence[Any]", output)) if isinstance(output, (tuple, dict)) else 0


class TorchKeypointDetector(TorchSmokeLoop, Model, TorchChecks):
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
        self.__weights_path = weights_path
        self.tmp_file_path = ""
        self.loss = None
        self.num_feature_points = num_feature_points

    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        train_loader = self._keypoint_loader()

        self.loss = self.configure_loss(
            custom_loss=custom_loss, category=self.category
        )

        if custom_loss and self.model_type != RCNN:
            self._probe_custom_loss()

        output = self.keypoint_training(train_loader=train_loader)

        util_analysis_result = get_cpu_gpu_estimate(
            train_loader,
            output,
            self.model,
            self.batch_size,
            self.loss,
            output_scale=uncapped_output_scale(
                self._smoke_items,
                self.batch_size,
                measured_output_items(
                    output, _smoke_batch_sizes(self._smoke_items, self.batch_size)
                ),
            ),
        )
        if util_analysis_result is None:
            raise Exception(
                "\nDecrease either image size or batch size to avoid over utilisation of resources"
            )
        self.utilisation_category = util_analysis_result

    def _keypoint_loader(self) -> DataLoader[Any]:
        # Match the model's native input-channel count (1 for
        # grayscale, 3 for RGB) so grayscale keypoint models aren't
        # false-rejected by hardcoded 3-channel dummy data.
        num_channels = detect_input_channels(self.model)
        # The helper returns a union over every category's dataset; this is one.
        train_dataset = cast(Any, dummy_dataset_pytorch(
            data_shape=self.data_shape,
            num_classes=self.classes,
            num_channels=num_channels,
            category=self.category,
            model_type=self.model_type,
            tmp_path=self.tmp_dir_path,
            num_feature_points=self.num_feature_points,
        ))
        self._smoke_items = len(train_dataset)
        if self.model_type == RCNN:
            return DataLoader(
                train_dataset,
                batch_size=smoke_batch_size(self.batch_size),
                shuffle=True,
                collate_fn=collate_fn,
            )
        return DataLoader(train_dataset, batch_size=smoke_batch_size(self.batch_size), shuffle=True)

    def _probe_custom_loss(self) -> None:
        """Validate the custom loss BEFORE the smoke-train.

        The probe is the sole finiteness+scalar+shape check: it runs the loss
        on clean synthetic tensors at two "unround" row counts (catching
        NaN/Inf/non-scalar and row-coupled losses). It must run first — the
        keypoint smoke-train regresses raw pixel coordinates and can diverge to
        Inf on its own (so an in-loop finiteness guard false-rejected valid
        losses), and a non-scalar loss would otherwise blow up in backward()
        with a generic autograd error before any validation runs. RCNN uses
        the model's built-in loss_dict (loss.py never runs) — nothing to probe.
        """
        ds = self.data_shape
        height, width = (
            (int(cast(Sequence[Any], ds)[0]), int(cast(Sequence[Any], ds)[1]))
            if isinstance(ds, (tuple, list))
            else (int(ds), int(ds))
        )
        assert_custom_loss_robust(
            keypoint_loss_contract(
                self.loss,
                self.num_feature_points or 1,
                height,
                width,
                is_heatmap=self.model_type == HEATMAP,
            )
        )

    def keypoint_training(self, train_loader: DataLoader[Any]) -> Any:
        _lopt: optim.Optimizer | None
        self.model, _lopt = light_validation_setup(
            self.model, getattr(self, "lora_enable", False), use_bf16=False
        )
        optimizer = _lopt or optim.SGD(self.model.parameters(), lr=0.001, momentum=0.9)
        scaler = GradScaler()  # pyright: ignore[reportDeprecated]

        try:
            total_loss: float = 0
            num_batches = 0
            self.model.train()

            for data in smoke_batches(train_loader):
                optimizer.zero_grad()
                images, targets = data

                with autocast():  # pyright: ignore[reportDeprecated] - mixed precision
                    if self.model_type == RCNN:
                        loss_dict = self.model(images, targets)
                        losses = cast(torch.Tensor, sum(loss for loss in loss_dict.values()))
                        outputs = targets
                    elif self.model_type == HEATMAP:
                        keypoints_targets = targets[
                            "heatmap"
                        ]  # Shape: (batch_size, num_feature_points, data_shape)
                        outputs = self.model(images)
                        losses = self.loss(outputs, keypoints_targets)
                    else:
                        keypoints_targets = targets[
                            "keypoints"
                        ]  # Shape: (batch_size, num_feature_points, 3)
                        outputs = self.model(images)
                        losses = self.loss(outputs, keypoints_targets)

                # NOTE: custom-loss finiteness is validated by
                # ``assert_custom_loss_robust`` in ``small_training_loop`` on
                # clean synthetic inputs — NOT here. This smoke-train regresses
                # raw pixel coordinates and can diverge to Inf on its own, so an
                # in-loop finiteness assert here would false-reject valid losses.
                # Scaled loss for mixed precision; torch leaves backward's arguments untyped.
                scaler.scale(losses).backward()  # pyright: ignore[reportUnknownMemberType]
                scaler.step(optimizer)
                scaler.update()

                total_loss += losses.item()
                num_batches += 1

                # Clear memory
                del images, targets, losses
                torch.cuda.empty_cache()
                gc.collect()
            return outputs  # pyright: ignore[reportPossiblyUnboundVariable] - the dummy loader is never empty

        except Exception as e:
            raise e


# --- Deprecated aliases (see _deprecation.py) ---
from tracebloc.compat.deprecation import deprecated_aliases

__getattr__, __dir__ = deprecated_aliases({
    "TorchKeyPointDetector": "TorchKeypointDetector",
})
