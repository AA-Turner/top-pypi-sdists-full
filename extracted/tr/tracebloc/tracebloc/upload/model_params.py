"""What ``User.upload_model`` derives from a checked model file (RFC-0348 D.2).

Moved, unchanged, out of ``User.__set_model_val_params`` and
``User.__resolve_tokenizer_path`` (``tracebloc/user.py``). ``User`` keeps the
state and assigns what these return; nothing here reads or writes a ``User``.

* :func:`model_shape` maps the general checks' declared shape to the
  attributes the category sets (``data_shape`` always; ``features``,
  ``sequence_length`` and ``forecast_horizon`` only where the category
  declares them, so the caller keeps its own value elsewhere).
* :func:`category_upload_params` adds the per-category keywords to the
  task handler's constructor arguments.
* :func:`resolve_tokenizer_path` picks the contributor ``tokenizer.json``.
"""

import os
from collections.abc import Callable
from typing import Any

from tracebloc.exceptions import (
    ModelRefusedError,
    ModelValidationError,
    show_refusals_without_traceback,
)
from tracebloc.utils.constants import (
    IMAGE_CLASSIFICATION,
    OBJECT_DETECTION,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    SEMANTIC_SEGMENTATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)

#: The general checks (``ModelChecker``) or the task handler: what a model
#: file declared, read by attribute.
ModelChecks = Any

# Text categories: sequence_length is their data shape, and their upload
# carries the tokenizer (#805). Self-supervised MLM / causal LM / seq2seq /
# embeddings have no output_classes, but the same sequence_length contract.
NLP_CATEGORIES = (
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)
# The NLP categories whose upload also carries the vocabulary size.
VOCAB_CATEGORIES = (
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)


def _columns(checks: ModelChecks) -> dict[str, Any]:
    """A time-series model's ``number_of_columns``: its feature points, else 1."""
    return {
        "number_of_columns": (
            checks.num_feature_points if checks.num_feature_points else 1
        ),
    }


def model_shape(checks: ModelChecks) -> dict[str, Any]:
    """The shape attributes ``checks.category`` sets, as ``{name: value}``.

    ``data_shape`` is always present. ``features``, ``sequence_length`` and
    ``forecast_horizon`` appear only for the categories that declare them;
    the caller leaves its current value for any name that is absent.
    """
    category: str = checks.category
    if category in [IMAGE_CLASSIFICATION, OBJECT_DETECTION, SEMANTIC_SEGMENTATION]:
        # CV categories use image_size
        return {"data_shape": checks.image_size}
    if category == KEYPOINT_DETECTION:
        return {
            "data_shape": checks.image_size,
            "features": {"number_of_keypoints": checks.num_feature_points},
        }
    if category in [TABULAR_CLASSIFICATION, TABULAR_REGRESSION, TIME_TO_EVENT_PREDICTION]:
        # Tabular categories (classification, regression, and time-to-event) use num_feature_points
        return {
            "data_shape": checks.num_feature_points,
            "features": {"number_of_columns": checks.num_feature_points},
        }
    if category in NLP_CATEGORIES:
        return {"data_shape": checks.sequence_length}
    if category == TIME_SERIES_FORECASTING:
        # Time series category uses sequence_length (lookback window)
        return {
            "data_shape": checks.sequence_length,
            "sequence_length": checks.sequence_length,
            "forecast_horizon": checks.forecast_horizon,
            "features": _columns(checks),
        }
    if category == TIME_SERIES_CLASSIFICATION:
        # Time series classification: same sequence_length (pad/truncate
        # cap) contract as forecasting, but no forecast_horizon — the
        # model outputs (B, output_classes) logits, not future steps.
        # The MODEL's num_feature_points is the number_of_columns match
        # point; the backend subtracts the sequence/time bookkeeping
        # columns (k=2) on the DATASET side.
        return {
            "data_shape": checks.sequence_length,
            "sequence_length": checks.sequence_length,
            "features": _columns(checks),
        }
    # Default fallback
    return {"data_shape": checks.image_size}


def category_upload_params(
    params: dict[str, Any],
    checks: ModelChecks,
    category: str,
    *,
    model_id_llm: str | None,
    tokenizer_id: str | None,
    tokenizer_path: Callable[[], str | None],
    sequence_length: Any,
    forecast_horizon: Any,
) -> dict[str, Any]:
    """Add ``category``'s keywords to the handler's ``params``, in place.

    ``tokenizer_path`` is a zero-argument callable, called only for the NLP
    categories (it may raise :class:`ModelValidationError`).
    """
    if category in NLP_CATEGORIES:
        # All NLP tasks (#805): the tokenizer is the federation's single
        # source of truth. Pass the declared HF ``tokenizer_id`` and
        # resolve a contributor ``tokenizer.json`` (explicit arg or sibling
        # auto-detect) to ship as a model artifact. The per-task uploader
        # enforces the mandatory rule (non-HF → file required; HF →
        # tokenizer_id required) and validates special tokens / vocab.
        params.update({"model_id_llm": model_id_llm})
        params.update({"tokenizer_id": tokenizer_id})
        path = tokenizer_path()
        if path:
            params.update({"tokenizer_path": path})
    if category in VOCAB_CATEGORIES:
        params.update({"vocab_size": checks.vocab_size})
    if category == TIME_SERIES_FORECASTING:
        params.update(
            {"sequence_length": sequence_length, "forecast_horizon": forecast_horizon}
        )
    if category == TIME_SERIES_CLASSIFICATION:
        # No forecast_horizon — classification predicts a label per
        # sequence, not future timesteps.
        params.update({"sequence_length": sequence_length})
    return params


def resolve_tokenizer_path(explicit: str | None, model_file_path: str) -> str | None:
    """Resolve the contributor tokenizer.json to upload, or ``None``.

    Three sources, most specific wins: the ``tokenizer=`` argument to
    ``User.upload_model`` (``explicit``), else a ``<model>_tokenizer.json``
    sitting next to the model file (the model-zoo naming — per-model, so
    several models can share a directory without picking up each other's
    tokenizer), else a bare ``tokenizer.json`` sibling. An explicit path
    that does not exist is a hard error — the user clearly intended to
    ship one. Auto-detect is best-effort: no sibling file just means "no
    custom tokenizer", and the existing HF ``tokenizer_id`` /
    data-staged paths still apply.
    """
    if explicit:
        if not os.path.isfile(explicit):
            raise ModelValidationError(
                f"tokenizer file not found at '{explicit}'. Pass the path "
                f"to a HuggingFace ``tokenizer.json`` produced by the "
                f"``tokenizers`` library, e.g. "
                f"user.upload_model('my_model', tokenizer='tokenizer.json')."
            )
        return explicit
    model_dir = os.path.dirname(os.path.abspath(model_file_path))
    model_stem = os.path.splitext(os.path.basename(model_file_path))[0]
    for candidate in (f"{model_stem}_tokenizer.json", "tokenizer.json"):
        sibling = os.path.join(model_dir, candidate)
        if os.path.isfile(sibling):
            return sibling
    return None


def check_failure(
    model_check: ModelChecks, *, upload: bool, model_id: str | None, model_name: str | None
) -> ModelValidationError | None:
    """The error ``upload_model``'s checks end in, or ``None`` when they passed.

    ``model_check`` is the task handler after ``validate_model_file``. A
    platform refusal is a :class:`ModelRefusedError` (its traceback hidden);
    any other failure a :class:`ModelValidationError` with the handler's
    ``failure_reason``, if it set one.
    """
    if not upload and not model_check.validated:
        reason = getattr(model_check, "failure_reason", None)
        detail = f" Reason: {reason}" if reason else ""
        return ModelValidationError(f"'{model_name}' failed its model checks.{detail}")
    if upload and not model_id:
        refusal = getattr(model_check, "refusal", None)
        if isinstance(refusal, str) and refusal:
            show_refusals_without_traceback()
            return ModelRefusedError(refusal)
        # Any other failure: the handler's ``failure_reason``, if it set one.
        reason = getattr(model_check, "failure_reason", None)
        detail = f" Reason: {reason}" if reason else ""
        if getattr(model_check, "request_sent", True) is False:
            # Refused on this machine: the server was never asked.
            return ModelValidationError(f"'{model_name}' failed its model checks.{detail}")
        return ModelValidationError(
            f"'{model_name}' upload failed: "
            f"server did not return a model id.{detail}"
        )
    return None
