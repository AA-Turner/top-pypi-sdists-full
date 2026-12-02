"""Compute-device choice for pre-upload validation, the memory-light setup for
large models and the CPU fallback."""

import logging
import os
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from tracebloc.console.logger import say

if TYPE_CHECKING:
    import torch

#: The user's ``torch.nn.Module``: typed only by its model file.
UserModel = Any
#: An upload handler: its ``device`` and ``model`` are set by the handler.
Handler = Any


def define_device() -> "torch.device":
    """Pick a compute device that works on *any* host.

    The SDK's pre-upload validation runs on whatever machine the user
    has — a CUDA box, an Apple-Silicon laptop, an Intel GPU, or a plain
    CPU edge device. We auto-select only backends that run the
    validation correctly without special-casing:

      * ``TRACEBLOC_DEVICE`` env var -> honored verbatim (explicit opt-in
        for MPS / XPU / a specific CUDA index; power-user escape hatch).
      * CUDA when available -> used automatically.
      * otherwise CPU, with the torch thread count raised to all cores
        (the validation training loop is otherwise ~single-threaded).

    MPS (Apple) and XPU (Intel) are intentionally **not** auto-selected:
    parts of the validation (e.g. integer ``embedding`` indices in the
    text/MLM models) hit dtype/op gaps on MPS that the CPU-fallback flag
    does not cover, so auto-enabling them would break uploads that work
    fine on CPU. Users who want to try those accelerators can opt in via
    ``TRACEBLOC_DEVICE=mps`` / ``=xpu``.
    """
    import os
    import torch

    forced = os.environ.get("TRACEBLOC_DEVICE")
    if forced:
        defined_device = torch.device(forced)
    elif torch.cuda.is_available():
        defined_device = torch.device("cuda")
    else:
        defined_device = torch.device("cpu")

    # Device-type-specific setup, keyed on the *resolved* device so it
    # applies the same whether the device was auto-selected or forced via
    # TRACEBLOC_DEVICE.
    if defined_device.type == "mps":
        # Let unsupported ops fall back to CPU instead of erroring.
        os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    elif defined_device.type == "cpu":
        # Use all cores — the validation loop is otherwise ~single-threaded.
        try:
            torch.set_num_threads(os.cpu_count() or 1)
        except RuntimeError:
            pass

    say(f"PyTorch version: {torch.__version__} -- Using {defined_device}")
    return defined_device


# Parameter-count thresholds that auto-trigger the memory-light validation
# path. Chosen so SMALL models (the vast majority) validate exactly as before,
# and only large models — which would otherwise OOM the self-check — get the
# lighter treatment. No user action / env var required; the optional env vars
# below exist only for tuning, not as an on/off switch.
# Above this, drop the stateful optimizer (Adam/AdamW = 2x param buffers) for
# stateless SGD. ~300M params is where that optimizer state starts to matter.
LIGHT_VALIDATION_PARAM_THRESHOLD = int(
    os.environ.get("TRACEBLOC_LIGHT_PARAM_THRESHOLD", 300_000_000)
)


# Above this, also cast to bf16 (halves weight+grad memory) — needed for
# billion-param backbones (LLMs). Only applied where use_bf16=True.
BF16_VALIDATION_PARAM_THRESHOLD = int(
    os.environ.get("TRACEBLOC_BF16_PARAM_THRESHOLD", 1_000_000_000)
)


def light_validation_setup(
    model: UserModel, lora_enable: bool = False, lr: float = 1e-4, use_bf16: bool = True
) -> "tuple[UserModel, torch.optim.Optimizer | None]":
    """Automatically make the pre-upload train-step memory-light for LARGE
    models, so a user's big model doesn't OOM the self-check — no flag needed.

    The check trains a real full-parameter step. For large models the stateful
    optimizer (Adam/AdamW = two moment buffers per param, ~20 GB for a 2.5B
    model) plus fp32 weights/grads OOM the self-check on a normal machine.
    This triggers **by parameter count** (not an env flag):

      * params < LIGHT threshold -> returns ``(model, None)``: the model
        validates exactly as before (caller's normal optimizer, fp32).
      * params >= LIGHT threshold -> stateless ``SGD(momentum=0)`` (zero
        optimizer state) — the check stays FULL-PARAMETER (every param still
        gets grads + a real optimizer step), only the optimizer-state
        footprint shrinks.
      * params >= BF16 threshold AND ``use_bf16`` -> also cast to bf16
        (halves weight + gradient memory).

    LoRA is excluded (returns early): its adapter-only re-check already fits,
    and bf16 + PEFT/averaging is an untested interaction. ``use_bf16=False``
    (detection/segmentation/keypoint) keeps fp32 so structured targets stay
    safe, while still dropping the optimizer state for large models.
    """
    if lora_enable:
        return model, None
    n_params = sum(p.numel() for p in model.parameters())
    if n_params < LIGHT_VALIDATION_PARAM_THRESHOLD:
        return model, None
    import torch

    if use_bf16 and n_params >= BF16_VALIDATION_PARAM_THRESHOLD:
        model = model.to(torch.bfloat16)
    params = [p for p in model.parameters() if p.requires_grad] or list(
        model.parameters()
    )
    return model, torch.optim.SGD(params, lr=lr)


def run_training_with_cpu_fallback(
    handler: Handler, train_callable: Callable[[], object]
) -> None:
    """Run the device-bound validation training, falling back to CPU on a
    GPU-specific failure.

    The pre-upload self-check runs on ``handler.device`` (CUDA when
    available). If that device-bound work raises while on a non-CPU device,
    move the model to CPU, switch ``handler.device`` to CPU, and retry once.
    This keeps the check from rejecting an otherwise-valid model because of a
    CUDA-only failure (driver/op-coverage/OOM quirk) — it just completes the
    validation on CPU instead. A failure that's already on CPU re-raises
    unchanged (it's a real model problem, not a device one).
    """
    import torch

    try:
        train_callable()
        return
    except Exception as exc:
        device = getattr(handler, "device", None)
        if device is None or getattr(device, "type", "cpu") == "cpu":
            raise  # already on CPU -> genuine failure, surface it
        say(
            f"[tracebloc] validation failed on {device.type} "
            f"({type(exc).__name__}: {exc}). Retrying on CPU.",
            level=logging.WARNING,
        )
        handler.device = torch.device("cpu")
        try:
            handler.model.to(handler.device)
        except Exception:  # noqa: BLE001 - the user's model's own .to(); the retry below reports it
            pass
        train_callable()  # retry on CPU; if this fails, let it propagate
