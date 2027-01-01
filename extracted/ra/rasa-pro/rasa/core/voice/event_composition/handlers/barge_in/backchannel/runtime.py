"""Load the backchannel classifier selected for this process."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import structlog

from rasa.exceptions import MissingDependencyException

from .classifiers import deberta, loader
from .classifiers.constants import (
    ONNX_INTER_OP_NUM_THREADS,
    ONNX_INTRA_OP_NUM_THREADS,
)
from .classifiers.protocol import BackchannelClassifier

structlogger = structlog.get_logger()

_classifier: Optional[BackchannelClassifier] = None


def onnx_session(model_path: Path) -> Any:
    """Open an ONNX session for ``model_path`` on the CPU."""
    try:
        import onnxruntime
    except ImportError:
        raise MissingDependencyException(
            "Backchannel detection needs onnxruntime."
        ) from None

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = ONNX_INTRA_OP_NUM_THREADS
    options.inter_op_num_threads = ONNX_INTER_OP_NUM_THREADS
    return onnxruntime.InferenceSession(
        str(model_path),
        options,
        providers=["CPUExecutionProvider"],
    )


def loaded_classifier() -> Optional[BackchannelClassifier]:
    """Return the classifier loaded by :func:`warm_up`, if one is loaded."""
    return _classifier


def warm_up() -> None:
    """Load the backchannel classifier for the first voice conversation.

    Loading on the first barge-in would exceed the time budget. A model that
    cannot be loaded does not stop the conversation: speech shorter than
    ``min_words`` then never interrupts the agent.
    """
    global _classifier
    if _classifier is not None:
        return
    try:
        model_path = loader.download_model_file(
            deberta.MODEL_BASE_URL, deberta.MODEL_FILE
        )
        _classifier = deberta.DebertaBackchannelClassifier(
            loader.load_nli_model(
                deberta.MODEL_BASE_URL,
                onnx_session(model_path),
                pad_token=deberta.DebertaBackchannelClassifier.pad_token(),
            )
        )
    except Exception as error:
        structlogger.error(
            "barge_in.nli_model_unavailable",
            event_info="Speech shorter than 'min_words' will not interrupt the agent.",
            error=str(error),
            error_type=type(error).__name__,
        )
