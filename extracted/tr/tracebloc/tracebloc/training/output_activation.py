"""Whether an image classifier's outputs are already probabilities.

Cross-entropy applies its own softmax. On a model that ends in one, the loss
cannot come near zero and the model learns poorly, with no error anywhere.
"""

from __future__ import annotations

from typing import Any

from tracebloc.utils.constants import IMAGE_CLASSIFICATION, PYTORCH_FRAMEWORK

#: The last step of a forward whose outputs lie between 0 and 1.
_PROBABILITY_STEPS = ("SoftmaxBackward", "SigmoidBackward")


def ends_in_probabilities(
    framework: str, category: str | None, model: Any, data_shape: Any
) -> bool:
    """True when a PyTorch image classifier's forward ends in a softmax or sigmoid.

    Reads one training-mode forward on two random images: some models apply a
    softmax only outside training. The modes, the running statistics and the
    global random state are left as they were. A model that cannot run here
    answers ``False``: the upload's own training step reports why.
    """
    if framework != PYTORCH_FRAMEWORK or category != IMAGE_CLASSIFICATION:
        return False
    import torch

    if not isinstance(model, torch.nn.Module) or not isinstance(data_shape, int):
        return False
    from tracebloc.utils.data_probes import detect_input_channels

    random_state = torch.get_rng_state()
    modes = {module: module.training for module in model.modules()}
    model.train()
    for module in modes:
        if getattr(module, "running_mean", None) is not None:
            module.eval()  # in training it would update its running statistics
    try:
        like = next(model.parameters(), None)
        images = torch.rand(
            2, detect_input_channels(model), data_shape, data_shape,
            generator=torch.Generator().manual_seed(0),
        )
        if like is not None:
            images = images.to(like.device, like.dtype)
        with torch.enable_grad():
            outputs = model(images)
        return _are_probabilities(outputs)
    except Exception:  # noqa: BLE001 - the user's own forward; the upload already trained it once
        return False
    finally:
        torch.set_rng_state(random_state)
        for module, training in modes.items():
            module.training = training


def _are_probabilities(outputs: Any) -> bool:
    import torch

    if not torch.is_tensor(outputs) or outputs.dim() != 2 or outputs.shape[1] < 2:
        return False
    step = type(outputs.grad_fn).__name__
    if step.startswith(_PROBABILITY_STEPS):
        return True
    values = outputs.detach().float()
    # A softmax followed by a reshape or a cast: each row still sums to 1.
    in_range = bool(((values >= 0) & (values <= 1)).all())
    sums = values.sum(dim=1)
    return in_range and bool(torch.allclose(sums, torch.ones_like(sums), atol=1e-3))
