"""The link-time model checks ``_apply_link_success`` runs on a passed answer.

The ``check_*`` and ``reject_*`` functions raise :class:`DatasetLinkingError`
when the model cannot train on the dataset as declared; ``warn_on_fit`` only
prints. Every message is the one the link has always printed or raised.
"""

import logging
from collections.abc import Callable, Collection, Mapping
from typing import Any

from termcolor import colored

from ..console.logger import say
from ..exceptions import DatasetLinkingError
from ..training.image_size import image_size_warning
from ..utils.resources import resource_fit_warning
from ..validation.sklearn_checks import (
    non_averageable_estimator_reason,
)
from ..validation.scikit_survival_checks import (
    non_averageable_survival_estimator_reason,
)
from ..validation.lifelines_checks import non_averageable_lifelines_estimator_reason
from ..validation.header_rules import SINGLE_OUTPUT
from tracebloc.utils.constants import (
    SKLEARN_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    PYTORCH_FRAMEWORK,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TIME_SERIES_CLASSIFICATION,
)


def reject_non_averageable(
    dataset_id: str, model: Any, framework: Any, total_images: Mapping[str, Any] | int | None
) -> None:
    """Refuse a pickle-family model that cannot be averaged on a multi-edge dataset."""
    # Hard-fail: a pickle-family estimator with no cross-edge parameter average
    # trains fine on a single edge but cannot be federated. Reject it here when
    # the dataset spans multiple edges — before a training cycle is spent —
    # instead of letting it dead-letter in the averaging service afterwards.
    #   - sklearn: DecisionTree / sklearn boosting / Stacking / ComplementNB
    #     (non_averageable_estimator_reason). NOTE the raw-data-bearing family
    #     (neighbors / GaussianProcess / KernelPCA / kernel SVMs) is NOT here —
    #     it is refused earlier, at UPLOAD, by non_federatable_estimator_reason
    #     (issue #923), because the fitted model would expose each site's rows.
    #   - scikit-survival: SurvivalTree / survival SVMs / Coxnet / IPCRidge
    #     (non_averageable_survival_estimator_reason).
    #   - lifelines: allowlist — only Cox PH + AFT parametric fitters merge;
    #     everything else is refused (non_averageable_lifelines_estimator_reason).
    # scikit-survival / lifelines are separate framework values but the SAME
    # pickle upload path, so gating on sklearn alone would let them slip through
    # (CLAUDE.md Review rules: pickle-family logic must not name only sklearn).
    reasons: dict[Any, Callable[[Any], str | None]] = {
        SKLEARN_FRAMEWORK: non_averageable_estimator_reason,
        SCIKIT_SURVIVAL_FRAMEWORK: non_averageable_survival_estimator_reason,
        LIFELINES_FRAMEWORK: non_averageable_lifelines_estimator_reason,
    }
    _non_averageable_reason = reasons.get(framework)
    edges = len(total_images) if isinstance(total_images, dict) else 0
    is_federated_dataset = edges > 1
    if _non_averageable_reason is not None and is_federated_dataset:
        reason = _non_averageable_reason(model)
        if reason is not None:
            raise DatasetLinkingError(
                f"This model cannot be used on federated dataset "
                f"'{dataset_id}' ({edges} edges): {reason}"
            )


def check_bio_tag_head(category: Any, classes: Any, class_names: Collection[Any]) -> None:
    """Refuse a token-classification head that does not match the distinct BIO tags."""
    # Hard-fail: token-classification labels are BIO tag sequences, so the
    # head must match the count of DISTINCT TAGS, not of sequences (splitting
    # is a no-op on already-split keys). A mismatch would be resized at
    # experiment start, invalidating the validated architecture.
    if category == TOKEN_CLASSIFICATION and class_names:
        distinct_tags = sorted(
            {tag for sequence in class_names for tag in str(sequence).split()}
        )
        try:
            declared_classes = int(classes)
        except (TypeError, ValueError):
            declared_classes = None
        if distinct_tags and declared_classes not in (
            None,
            len(distinct_tags),
        ):
            raise DatasetLinkingError(
                f"Model declares output_classes={declared_classes} but "
                f"this dataset has {len(distinct_tags)} distinct BIO "
                f"tags ({', '.join(distinct_tags)}). Update "
                f"output_classes to {len(distinct_tags)} in your model "
                f"file so the head validated at upload matches the "
                f"head the platform trains."
            )


def check_class_head(category: Any, classes: Any, class_names: Collection[Any]) -> None:
    """Refuse a classification head wider or narrower than the dataset's classes."""
    # Hard-fail: for text / sentence-pair / time-series classification
    # the model head width must match the number of distinct dataset
    # classes exactly — a mismatched head validated at upload would be
    # resized at experiment start, invalidating the validation.
    if (
        category
        in (
            TEXT_CLASSIFICATION,
            SENTENCE_PAIR_CLASSIFICATION,
            MULTI_LABEL_TEXT_CLASSIFICATION,
            TIME_SERIES_CLASSIFICATION,
        )
        and class_names
    ):
        dataset_classes = len(class_names)
        try:
            declared_classes = int(classes)
        except (TypeError, ValueError):
            declared_classes = None
        if declared_classes is not None and declared_classes != dataset_classes:
            raise DatasetLinkingError(
                f"Model declares output_classes={declared_classes} but "
                f"this dataset has {dataset_classes} distinct classes "
                f"({', '.join(str(c) for c in class_names)}). "
                f"Update output_classes to {dataset_classes} in your "
                f"model file."
            )


def check_single_output_head(category: Any, classes: Any) -> None:
    """Refuse a one-output category whose model declares more than one output."""
    # Hard-fail: a one-output head (text regression) has no class names to count.
    if category in SINGLE_OUTPUT:
        try:
            declared_outputs = int(classes)
        except (TypeError, ValueError):
            declared_outputs = None
        if declared_outputs is not None and declared_outputs != 1:
            raise DatasetLinkingError(
                f"Model declares output_classes={declared_outputs} but a "
                f"text regression model predicts one number per text. Set "
                f"output_classes = 1 and give the model a 1-wide head."
            )


def _parameter_count(model: Any, framework: Any) -> int | None:
    """A PyTorch model's parameter count, or ``None`` when it cannot be read."""
    if model is None or framework != PYTORCH_FRAMEWORK:
        return None
    try:
        return sum(p.numel() for p in model.parameters())
    except Exception:  # noqa: BLE001 - the user's model code; an optional check never breaks linking
        return None


def warn_on_fit(
    content: Mapping[str, Any],
    category: Any,
    model: Any,
    framework: Any,
    model_name: Any,
    data_shape: Any,
) -> dict[str, Any] | None:
    """Print the warn-only checks; return the dataset's image attributes, or None."""
    # OPTIONAL soft check: warn (do NOT block) if the model likely
    # won't fit the compute the backend assigned to this dataset.
    # No-op until the backend returns a "resources" object in the
    # check-model response (see backend ticket); never breaks linking.
    try:
        warning = resource_fit_warning(
            _parameter_count(model, framework), content.get("resources"), model_name
        )
    except (TypeError, ValueError, OverflowError):
        # A "resources" value float() cannot read: an optional check never breaks linking.
        warning = None
    if warning:
        say(warning, level=logging.WARNING)

    # #805: the backend may attach a warn-only tokenizer-fit verdict
    # (e.g. the contributor tokenizer's vocabulary does not cover the
    # dataset's dominant script). Surface it so the user can react;
    # tokenizer fit never blocks a run, so do NOT raise.
    tokenizer_warning = content.get("tokenizer_warning")
    if tokenizer_warning:
        say(colored(f"Warning: {tokenizer_warning}", "yellow"), level=logging.WARNING)

    # #802: warn (never block) when the model trains at a different size
    # from the dataset's reconciled resolution. No-op until the backend sends
    # ``image_attributes`` on the link answer, or for a dataset without them.
    image_attributes: dict[str, Any] | None = content.get("image_attributes")
    if not isinstance(image_attributes, dict):
        image_attributes = None
    size_warning = image_size_warning(
        category, data_shape, image_attributes, model_name
    )
    if size_warning:
        say(colored(size_warning, "yellow"), level=logging.WARNING)
    return image_attributes
