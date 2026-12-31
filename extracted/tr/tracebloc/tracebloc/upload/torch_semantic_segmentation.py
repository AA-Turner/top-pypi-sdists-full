from typing import Any, cast

import torch
from torch import optim
from torch.utils.data import DataLoader

from tracebloc.upload.torch_handler import TorchUploadHandler
from tracebloc.upload.torch_smoke_loop import check_class_width
from tracebloc.utils.device import light_validation_setup
from tracebloc.validation.pytorch_checks import smoke_batch_size
from tracebloc.utils.data_probes import (
    dummy_dataset_pytorch,
    detect_input_channels,
)
from tracebloc.utils.custom_loss_probe import (
    assert_finite_scalar_loss,
    assert_custom_loss_robust,
    segmentation_loss_contract,
)


def _unwrap_segmentation_output(outputs: Any) -> Any:
    """Return the primary tensor from a segmentation-model forward pass.

    torchvision segmentation models (``fcn_resnet50``, ``deeplabv3_*``,
    ``lraspp_*``, etc.) return ``OrderedDict({"out": tensor, "aux": tensor})``
    rather than a raw tensor. ``CrossEntropyLoss`` needs a tensor — unwrap
    the ``"out"`` key (or first value as fallback). User-defined
    ``nn.Module`` segmentation models that already return a tensor flow
    through unchanged.

    HuggingFace ``*ForUniversalSegmentation`` (Mask2Former, MaskFormer)
    return neither ``out`` nor ``logits`` — instead
    ``{"masks_queries_logits": [B,Q,H',W'], "class_queries_logits":
    [B,Q,C+1], ...}``. We collapse those to ``[B,C,H',W']`` semantic
    logits so the checker's ``CrossEntropyLoss`` sees the same tensor the
    edge trains on (tracebloc-engine #333 does the identical collapse in
    its ``_unwrap_outputs``). Without this branch the ``next(iter(...))``
    fallback below grabs ``class_queries_logits`` and the smoke train
    rejects a raw universal-segmentation model the edge can actually run.

    Empty dict pass-through: an empty dict from a model is a programming
    error (no torchvision segmentation model returns one), but we hand
    it back unchanged so ``CrossEntropyLoss`` raises its own
    ``TypeError`` at the existing boundary rather than masking it with
    a ``StopIteration`` from a ``next(iter(...))`` evaluation here.
    """
    if isinstance(outputs, dict):
        named = cast(dict[str, Any], outputs)
        if "out" in named:
            return named["out"]
        if "logits" in named:
            return named["logits"]
        if "masks_queries_logits" in named and "class_queries_logits" in named:
            return _collapse_universal_segmentation(
                named["masks_queries_logits"],
                named["class_queries_logits"],
            )
        if named:
            return next(iter(named.values()))
        return named
    return outputs


def _collapse_universal_segmentation(
    mask_logits: torch.Tensor, class_logits: torch.Tensor
) -> torch.Tensor:
    """Reduce Mask2Former-style (mask_queries, class_queries) to seg logits.

    ``mask_logits``: ``[B, Q, H', W']``. ``class_logits``: ``[B, Q, C+1]``
    (last channel is the "no object" class — discarded). Returns
    ``[B, C, H', W']``.

    HF's ``post_process_semantic_segmentation`` uses ``softmax(class) ·
    sigmoid(mask)`` directly, but that is an *inference* recipe returning
    a probability map in ``[0, 1]``. Feeding it straight into
    ``CrossEntropyLoss`` (which applies its own ``log_softmax``)
    double-normalizes and corrupts the gradient. We return ``log(p)`` so
    ``CE = -log_softmax(log(p))[y]`` is the NLL of ``p`` renormalized
    across classes — matching tracebloc-engine #333 exactly, so a model
    that passes this check trains identically on the edge. ``argmax`` is
    unchanged (``log`` is monotone); ``clamp(min=eps)`` guards ``log(0)``.
    """
    class_probs = class_logits.softmax(dim=-1)[..., :-1]  # [B, Q, C]
    mask_probs = mask_logits.sigmoid()  # [B, Q, H', W']
    seg_probs = torch.einsum("bqc,bqhw->bchw", class_probs, mask_probs)
    return seg_probs.clamp(min=1e-8).log()


def _align_mask_to_output(outputs: Any, masks: torch.Tensor) -> torch.Tensor:
    """Resize ``masks`` to match the spatial dims of ``outputs`` if needed.

    torchvision-style segmentation models can change the spatial dims
    between input and output (e.g. ``fcn_resnet50``'s classifier head
    can up/downsample). ``CrossEntropyLoss`` requires output
    ``[B, C, H, W]`` and target ``[B, H, W]`` with matching ``H, W`` —
    so the dummy-data mask, which was generated at input resolution,
    needs to follow whatever resolution the model actually produced.

    Uses **nearest-neighbor** interpolation: masks are class indices,
    and bilinear would create non-integer values that aren't valid
    labels. Already-aligned outputs/masks pass through unchanged.

    Defensive about input. ``_unwrap_segmentation_output`` is permissive
    by design — tuples, lists, and empty dicts pass through unchanged
    so user-defined custom losses can handle them. This helper must not
    crash on those non-tensor cases (it would mask the loss step's
    clearer error). It also requires a ``[B, C, H, W]`` 4D tensor;
    anything else (3D, channel-last, etc.) passes through unchanged
    and the loss decides.
    """
    if not hasattr(outputs, "shape") or not hasattr(outputs, "dim"):
        return masks
    if outputs.dim() != 4:
        return masks
    if outputs.shape[-2:] == masks.shape[-2:]:
        return masks
    return torch.nn.functional.interpolate(
        masks.unsqueeze(1).float(),
        size=outputs.shape[-2:],
        mode="nearest",
    ).squeeze(1).long()


class TorchSemanticSegmentation(TorchUploadHandler):
    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        # Match the model's native input-channel count (1 for
        # grayscale, 3 for RGB) so grayscale seg models aren't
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
        ))

        train_loader = DataLoader(
            train_dataset, batch_size=smoke_batch_size(self.batch_size), shuffle=True
        )

        self.loss = self.configure_loss(
            custom_loss=custom_loss, category=self.category
        )

        self.semantic_segmentation_training(
            train_loader=train_loader, enforce_finite_loss=custom_loss
        )

        if custom_loss:
            assert_custom_loss_robust(
                segmentation_loss_contract(self.loss, self.classes)
            )

    def semantic_segmentation_training(
        self, train_loader: DataLoader[Any], enforce_finite_loss: bool = False
    ) -> None:
        _lopt: optim.Optimizer | None
        self.model, _lopt = light_validation_setup(
            self.model, getattr(self, "lora_enable", False), use_bf16=False
        )
        optimizer = _lopt or optim.Adam(self.model.parameters(), lr=0.001)
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(device)

        def step(data: tuple[torch.Tensor, torch.Tensor]) -> Any:
            inputs, masks = data
            inputs, masks = inputs.to(device), masks.to(device)
            outputs = _unwrap_segmentation_output(self.model(inputs))
            check_class_width(outputs, self.classes)
            masks = _align_mask_to_output(outputs, masks)

            # For semantic segmentation, outputs should be [B, C, H, W] and masks [B, H, W]
            # CrossEntropyLoss expects targets to be class indices, not one-hot encoded
            loss = self.loss(outputs, masks)
            # A custom loss runs here, so one that RAISES or returns a
            # non-scalar is already caught — but a NaN/Inf loss trains
            # silently (backward() does not raise) and would pass upload,
            # ship to the backend, and train to garbage. Reject it on the
            # custom-loss path only; the built-in CrossEntropy is unaffected.
            if enforce_finite_loss:
                assert_finite_scalar_loss(loss)
            return loss

        self._smoke_epoch(train_loader, optimizer, step)
