"""Shape/finite robustness check for custom losses (#240).

A custom ``loss.py`` is loaded and used by the training engine, so a loss that
raises, returns a non-scalar, or returns NaN/Inf must be rejected at upload
rather than crashing the client. The probe runs the loss at two distinct,
deliberately "unround" row counts so a loss hardcoded to one fixed shape (e.g.
``outputs.view(2, ...)`` or ``assert rows == 256``) is caught — the client
batches differently than the upload smoke-train.

The caller supplies a ``run_at_rows(n)`` closure that builds the loss inputs in
the SAME layout (shapes + dtypes, and arg arity) its training loop feeds the
criterion and returns the loss value. Keeping that closure next to the handler
means the validated layout is exactly the one training uses — including
many-arg contracts such as time-to-event's ``(outputs, duration, event)``.

``torch`` is imported lazily inside the framework-specific helpers so this
module loads without importing torch at module scope.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

#: The user's custom loss: typed only by its ``loss.py``.
UserLoss = Any

#: Builds an ``n``-row batch in the handler's layout and returns the loss on it.
RunAtRows = Callable[[int], Any]

_ROW_COUNTS = (7, 13)


def _run_at_row_counts(
    run_at_rows: RunAtRows, validate: Callable[[Any, str], None], row_counts: Iterable[int]
) -> None:
    """Run ``run_at_rows(n)`` at each row count and hand each result to
    ``validate(result, batch)``; a raise is reported as a shape-coupling failure.

    Core shared by the torch entry points — only ``validate`` (what a valid
    loss value looks like) differs between them.
    """
    for n in row_counts:
        try:
            result = run_at_rows(n)
        except Exception as e:
            raise ValueError(
                f"loss_function: the custom loss failed on a {n}-row batch "
                f"({type(e).__name__}: {e}). A loss must work for any batch "
                f"size, not a hardcoded shape — the client batches differently "
                f"than the upload smoke-train, so a shape-coupled loss that "
                f"passes upload would crash on the edge."
            ) from e
        validate(result, f"{n}-row")


def assert_scalar_finite(result: Any, batch: str) -> None:
    """Reject a loss value that is not a finite scalar tensor; ``batch`` names the
    batch it came from in the message (``7-row``)."""
    import torch

    if not (torch.is_tensor(result) and result.dim() == 0):
        shape = tuple(result.shape) if torch.is_tensor(result) else None
        raise ValueError(
            f"loss_function: the custom loss must return a scalar tensor for "
            f"any input shape; on a {batch} batch it returned "
            f"{type(result).__name__}"
            + (f" of shape {shape}" if shape is not None else "")
            + "."
        )
    if not torch.isfinite(result):
        raise ValueError(
            f"loss_function: the custom loss returned a non-finite value "
            f"({result.item()}) on a valid {batch} batch. A loss that is "
            f"NaN/Inf trains the model to garbage on every site — fix the loss "
            f"so it is finite for normal inputs."
        )


def assert_finite_scalar_loss(loss: Any) -> None:
    """Reject an in-training-loop custom loss value that is not a finite scalar.

    For handlers that run the user's ``loss.py`` *inside* their smoke-train loop
    (image classification, object detection, semantic segmentation, keypoint
    detection), a loss that returns NaN/Inf trains the model to garbage on every
    site — and ``backward()`` on a non-finite loss does **not** raise, so it
    would otherwise pass upload silently and ship to the backend. A non-scalar
    is likewise rejected (a loss must reduce to a scalar). Callers guard this on
    the custom-loss path only, so the standard built-in path is unaffected.
    """
    import torch

    if not (torch.is_tensor(loss) and loss.dim() == 0 and torch.isfinite(loss)):
        raise ValueError(
            "loss_function: the custom loss returned a non-finite or non-scalar "
            "value on a valid batch. A loss that is NaN/Inf (or not reduced to a "
            "scalar) trains the model to garbage on every site — fix the loss so "
            "it returns a finite scalar for normal inputs."
        )


def assert_custom_loss_robust(
    run_at_rows: RunAtRows, row_counts: Iterable[int] = _ROW_COUNTS
) -> None:
    """Run ``run_at_rows(n)`` at two distinct row counts and reject the loss if
    it raises, returns a non-scalar, or returns a non-finite value.

    ``run_at_rows(n)`` must build the loss inputs for an ``n``-row batch to match
    the handler's training-loop contract and return ``loss_fn(...)``.
    """
    _run_at_row_counts(run_at_rows, assert_scalar_finite, row_counts)


# --- standard CV loss contracts ------------------------------------------
#
# The *why* of the probe lives in this module's docstring; these builders carry
# the only thing that varies per CV handler — the loss's (outputs, targets)
# layout — as a named ``run_at_rows`` closure, so the call sites stay one line
# and the rationale isn't re-prosed at each handler. TS/TTE keep their own local
# closures: their ``(outputs, duration, event)`` arity is bespoke, not standard.


def classification_loss_contract(criterion: UserLoss, num_classes: int) -> RunAtRows:
    """Probe contract: logits ``[n, C]``, integer targets ``[n]`` (CrossEntropy)."""
    import torch

    def run_at_rows(n: int) -> Any:
        return criterion(
            torch.randn(n, num_classes, requires_grad=True),
            torch.randint(0, num_classes, (n,), dtype=torch.long),
        )

    return run_at_rows


def segmentation_loss_contract(criterion: UserLoss, num_classes: int, hw: int = 8) -> RunAtRows:
    """Probe contract: logits ``[n, C, H, W]``, integer masks ``[n, H, W]``.

    The probe varies the row (batch) dim — the axis a shape-coupled loss keys
    off; spatial size is fixed small and is not the failure mode.
    """
    import torch

    def run_at_rows(n: int) -> Any:
        return criterion(
            torch.randn(n, num_classes, hw, hw, requires_grad=True),
            torch.randint(0, num_classes, (n, hw, hw), dtype=torch.long),
        )

    return run_at_rows


def keypoint_loss_contract(
    criterion: UserLoss, num_keypoints: int, height: int, width: int, is_heatmap: bool
) -> RunAtRows:
    """Probe contract: heatmaps ``[n, K, H, W]`` or coordinates ``[n, K, 3]``
    (output shape == target shape)."""
    import torch

    def run_at_rows(n: int) -> Any:
        shape = (n, num_keypoints, height, width) if is_heatmap else (n, num_keypoints, 3)
        return criterion(torch.randn(*shape, requires_grad=True), torch.randn(*shape))

    return run_at_rows
