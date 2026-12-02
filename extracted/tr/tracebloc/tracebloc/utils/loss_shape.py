"""The shape check every NLP custom loss passes at upload."""

from typing import Any

#: The user's custom loss: typed only by its ``loss.py``.
UserLoss = Any


def assert_custom_loss_shape_robust(
    loss_fn: UserLoss, num_outputs: Any, multi_hot: bool = False, scalar: bool = False
) -> None:
    """Reject a custom loss coupled to a fixed input shape (#805 hardening).

    Every NLP custom loss is applied to ``(rows, num_outputs)`` logits and
    ``(rows,)`` targets, where ``rows`` is ``batch * sequence_length`` (or just
    ``batch`` for sequence classification); with ``multi_hot`` the targets are
    ``(rows, num_outputs)`` floats of 0 and 1; with ``scalar`` both are ``(rows,)``
    floats (a regression head squeezed). The smoke-train exercises the loss
    at ONE fixed ``rows`` value, so a loss hardcoded to that shape — e.g.
    ``outputs.view(2, 64, -1)`` or ``assert outputs.shape[0] == 256`` — passes
    upload and then crashes on the edge, where ``batch * sequence_length``
    differs. (Demonstrated live: such a loss aborted a seq2seq run on the edge.)

    Exercise the loss at two distinct, deliberately "unround" row counts that no
    reasonable loss would hardcode. A shape-coupled loss raises (or returns a
    non-scalar) on at least one and is rejected here, at upload, instead of on
    the client. A shape-agnostic loss (the documented contract) handles both.
    """
    import torch

    c = max(int(num_outputs) if num_outputs else 5, 1 if multi_hot else 2)  # multi-hot is valid at width 1
    for rows in (7, 13):
        out = torch.randn(rows, *(() if scalar else (c,)), requires_grad=True)
        if scalar:
            tgt = torch.randn(rows)
        elif multi_hot:
            tgt = torch.randint(0, 2, (rows, c)).float()
        else:
            tgt = torch.randint(0, c, (rows,))
        batch = "x".join(str(n) for n in out.shape)
        try:
            result = loss_fn(out, tgt)
        except Exception as e:
            raise ValueError(
                f"loss_function: the custom loss failed on a {batch} batch "
                f"({type(e).__name__}: {e}). A loss must work for any "
                f"batch*sequence_length, not a hardcoded shape — the client "
                f"pads every batch to the declared sequence_length, so a "
                f"shape-coupled loss that passes upload would crash on the edge."
            ) from e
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
                f"NaN/Inf trains the model to garbage on every site — fix the "
                f"loss so it is finite for normal inputs."
            )
