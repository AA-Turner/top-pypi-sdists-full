"""The standard-loss policy table (RFC-0348 A.5).

Moved verbatim from :mod:`tracebloc.training.loss` (RFC-0348 E.4 removed its
re-exports). One row per ``(framework, category)`` gives the default loss a plan
starts with and the losses ``loss_function()`` accepts.
"""

from __future__ import annotations

from tracebloc.utils.constants import (
    STANDARD,
    TYPE,
    VALUE,
    TABULAR_CLASSIFICATION,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    IMAGE_CLASSIFICATION,
    TIME_TO_EVENT_PREDICTION,
    SKLEARN_FRAMEWORK,
    PYTORCH_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    SEMANTIC_SEGMENTATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)


# Single source of truth for standard-loss policy (#129). Keyed on
# ``(framework, category)`` → ``(default, allowed)``: the default a plan starts
# with (``LinkModelDataset.__init__``) and the losses the setter accepts
# (``loss_function()``). These used to be two ``if/elif`` cascades that nothing
# forced to agree — they drifted apart on #127. One row per category means they
# can't diverge; ``default in allowed`` is checked by the loss-policy matrix.
#
# A ``(framework, None)`` row is the framework's catch-all. Only PyTorch and
# sklearn have rows: lifelines / scikit-survival share PyTorch's policy exactly,
# so ``_resolve_loss_policy`` normalizes them to PyTorch.

# Cross-entropy is the only wired loss for these — token/sequence-level tasks
# and semantic segmentation (MSE/L1 crash against integer/Long targets).
_CROSSENTROPY_ONLY_CATEGORIES = (
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    TIME_SERIES_CLASSIFICATION,
    SEMANTIC_SEGMENTATION,
)

#: Said at link for an image classifier that ends in a softmax or sigmoid.
PROBABILITIES_NOTE = (
    "Your model already ends in a softmax or sigmoid, so this training starts "
    "with mean squared error (mse). To train with cross-entropy, take that last "
    "step out of the model file."
)
#: Why ``crossentropy`` is refused for such a model.
PROBABILITIES_ERROR = (
    "loss_function:Your model already ends in a softmax or sigmoid, and "
    "cross-entropy applies its own softmax, so the model would learn poorly. "
    "Take that last step out of the model file, or set the loss to "
    "{'type': 'standard', 'value': 'mse'}\n"
)

#: A row: the default loss and the losses the setter accepts.
LossPolicy = tuple[str, tuple[str, ...]]

_LOSS_POLICY: dict[tuple[str, str | None], LossPolicy] = {
    (PYTORCH_FRAMEWORK, TABULAR_CLASSIFICATION): (
        "crossentropy",
        ("mse", "crossentropy", "binarycrossentropy"),
    ),
    # Cox proportional-hazards across every survival framework; the PyTorch
    # runtime hardcodes cox_ph_loss_torch and ignores the rest (#762 > #113).
    (PYTORCH_FRAMEWORK, TIME_TO_EVENT_PREDICTION): ("coxph", ("coxph",)),
    (PYTORCH_FRAMEWORK, TIME_SERIES_FORECASTING): ("mse", ("mse", "l1")),
    # Multi-hot targets against the logits; the engine never reads a model's own loss.
    (PYTORCH_FRAMEWORK, MULTI_LABEL_TEXT_CLASSIFICATION): (
        "bcewithlogits",
        ("bcewithlogits",),
    ),
    # One float target per text against the (batch, 1) logits.
    (PYTORCH_FRAMEWORK, TEXT_REGRESSION): ("mse", ("mse", "l1")),
    # Class scores against one class per image.
    (PYTORCH_FRAMEWORK, IMAGE_CLASSIFICATION): (
        "crossentropy",
        ("crossentropy", "mse", "l1"),
    ),
    # Catch-all: keypoint / object-detection / tabular regression.
    (PYTORCH_FRAMEWORK, None): ("mse", ("crossentropy", "mse", "l1")),
    # sklearn's allowlist is category-independent (worker wires only MSE + binary
    # cross-entropy); its default is framework-aware (mse), closing the #129 gap.
    (SKLEARN_FRAMEWORK, None): ("mse", ("mse", "binarycrossentropy")),
}
_LOSS_POLICY.update(
    {
        (PYTORCH_FRAMEWORK, category): ("crossentropy", ("crossentropy",))
        for category in _CROSSENTROPY_ONLY_CATEGORIES
    }
)


def _resolve_loss_policy(framework: str, category: str | None) -> LossPolicy:
    """Return ``(default, allowed)`` for a ``(framework, category)`` pair.

    Tries the specific row, then the framework's ``(framework, None)``
    catch-all. lifelines / scikit-survival normalize to PyTorch (same policy).
    """
    if framework in (LIFELINES_FRAMEWORK, SCIKIT_SURVIVAL_FRAMEWORK):
        framework = PYTORCH_FRAMEWORK
    if (framework, category) in _LOSS_POLICY:
        return _LOSS_POLICY[(framework, category)]
    if (framework, None) in _LOSS_POLICY:
        return _LOSS_POLICY[(framework, None)]
    raise KeyError(f"No loss policy for framework={framework!r}")


def default_loss_for(
    framework: str, category: str | None, *, probabilities: bool = False
) -> dict[str, str]:
    """Standard loss assigned when the user sets no custom loss.

    Reads the ``default`` half of :data:`_LOSS_POLICY` — the same table the
    setter's allowlist comes from, so a plan can't start at a rejected default.
    ``probabilities``: the image classifier already ends in a softmax or sigmoid
    (:mod:`tracebloc.training.output_activation`), so it starts with ``mse``.
    """
    default, _ = _resolve_loss_policy(framework, category)
    if probabilities:
        default = "mse"
    return {TYPE: STANDARD, VALUE: default}
