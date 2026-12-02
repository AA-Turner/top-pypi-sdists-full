"""Shape/finite robustness checks for tabular custom losses (#240).

A custom ``loss.py`` is loaded and used by the training engine, so a loss that
raises, returns a non-scalar, or returns NaN/Inf must be rejected at upload
rather than crashing the client. The probe runs the loss at two distinct,
deliberately "unround" row counts so a loss hardcoded to one fixed shape (e.g.
``outputs.view(2, ...)`` or ``assert rows == 256``) is caught — the client
batches differently than the upload smoke-train.

Crucially the probe feeds the loss the SAME tensor layout the smoke-train (and
the client) feed it, so it neither rejects a valid loss nor validates a layout
training never uses:

* regression — float outputs/targets shaped ``(rows,)`` for single-output models
  (the loop squeezes ``(B, 1)`` -> ``(B,)``) or ``(rows, output_dim)`` for
  multi-output models;
* classification — the REAL model output (``(B, C)`` multi-class or ``(B, 1)``
  single-logit) with float labels, exactly as the classification dataloader
  yields them.
"""
from __future__ import annotations

from typing import Any

import torch

from tracebloc.utils.loss_shape import UserLoss

#: The user's model: typed only by its model file.
UserModel = Any

_ROW_COUNTS = (7, 13)


def _assert_loss_verdict(
    loss_fn: UserLoss, outputs: torch.Tensor, targets: torch.Tensor, n: int
) -> None:
    """Run ``loss_fn(outputs, targets)`` once and reject it if it raises, does
    not return a scalar tensor, or returns a non-finite value."""
    try:
        result = loss_fn(outputs, targets)
    except Exception as e:
        raise ValueError(
            f"loss_function: the custom loss failed on a {n}-row batch "
            f"({type(e).__name__}: {e}). A loss must work for any batch size, "
            f"not a hardcoded shape — the client batches differently than the "
            f"upload smoke-train, so a shape-coupled loss that passes upload "
            f"would crash on the edge."
        ) from e
    if not (torch.is_tensor(result) and result.dim() == 0):
        shape = tuple(result.shape) if torch.is_tensor(result) else None
        raise ValueError(
            f"loss_function: the custom loss must return a scalar tensor for "
            f"any input shape; on a {n}-row batch it returned "
            f"{type(result).__name__}"
            + (f" of shape {shape}" if shape is not None else "")
            + "."
        )
    if not torch.isfinite(result):
        raise ValueError(
            f"loss_function: the custom loss returned a non-finite value "
            f"({result.item()}) on a valid {n}-row batch. A loss that is "
            f"NaN/Inf trains the model to garbage on every site — fix the loss "
            f"so it is finite for normal inputs."
        )


def assert_tabular_regression_loss_robust(loss_fn: UserLoss, output_dim: Any) -> None:
    """Probe a regression custom loss against the smoke-train contract: float
    outputs and float targets of shape ``(rows,)`` for single-output models or
    ``(rows, output_dim)`` for multi-output models. Using the true output rank
    means a valid multi-output loss is not wrongly rejected, and a loss coupled
    to a fixed ``(rows, K)`` shape is still caught.
    """
    # output_dim may be a numpy integer, "", or None (as the dataloader also
    # tolerates) — coerce instead of an isinstance(int) gate that would treat a
    # numpy.int64 multi-output dim as single-output and shape the probe wrong.
    try:
        dim = int(output_dim)
    except (TypeError, ValueError):
        dim = 1
    if dim < 1:
        dim = 1
    for n in _ROW_COUNTS:
        if dim > 1:
            outputs = torch.randn(n, dim, requires_grad=True)
            targets = torch.randn(n, dim)
        else:
            # the loop squeezes (B, 1) -> (B,)
            outputs = torch.randn(n, requires_grad=True)
            targets = torch.randn(n)
        _assert_loss_verdict(loss_fn, outputs, targets, n)


def assert_tabular_classifier_loss_robust(
    model: UserModel, loss_fn: UserLoss, num_feature_points: int
) -> None:
    """Probe a classification custom loss using the REAL model output, so the
    validated tensor layout is exactly the one the smoke-train and the client
    feed the loss (raw model outputs + float labels, per the dataloader). This
    validates multi-class ``(B, C)`` heads and legacy single-logit ``(B, 1)``
    heads against their true contract rather than a guessed
    ``(rows, num_classes)`` integer-target layout.

    The model is run OUTSIDE the loss try-block so a model-shape failure is not
    misattributed to the loss; it surfaces as the handler's own model error.
    """
    for n in _ROW_COUNTS:
        inputs = torch.randn(n, num_feature_points)
        outputs = model(inputs)
        n_cols = outputs.shape[-1] if outputs.dim() >= 2 else 1
        # dataloader labels are float in [0, num_classes); mirror that dtype —
        # the auto path casts to long only for the built-in CrossEntropy, never
        # for the custom loss, so the custom loss sees float labels here too.
        targets = torch.randint(0, max(n_cols, 2), (n,)).float()
        _assert_loss_verdict(loss_fn, outputs, targets, n)
