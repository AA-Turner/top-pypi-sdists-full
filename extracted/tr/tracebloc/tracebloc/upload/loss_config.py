"""The upload's loss selection (RFC-0348 D.4), moved unchanged from
``upload/model_upload.py``; ``Model`` inherits it.

``configure_loss`` loads the user's ``loss.py`` when the model ships one
(and always for YOLO), else returns the category's default criterion.
"""

import os
import sys
from collections.abc import Callable
from typing import Any

from tracebloc.utils.errors import format_exception
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    SKLEARN_FRAMEWORK,
    IMAGE_CLASSIFICATION,
    OBJECT_DETECTION,
    TEXT_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    KEYPOINT_DETECTION,
    SEMANTIC_SEGMENTATION,
    TABULAR_REGRESSION,
    TABULAR_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
    TIME_TO_EVENT_PREDICTION,
    YOLO,
    missing_loss_message,
)


class LossConfigMixin:
    """``Model``'s loss selection for the smoke training loop."""

    # Set by ``Model``.
    framework: str
    tmp_dir_path: str

    def configure_loss(
        self, custom_loss: bool = False, category: str | None = None, model_type: str | None = None
    ) -> Any:
        if self.framework == SKLEARN_FRAMEWORK:
            return None

        if custom_loss or (category == OBJECT_DETECTION and model_type == YOLO):
            return self._load_custom_loss(category, model_type)

        if self.framework == PYTORCH_FRAMEWORK:
            from torch import nn
            loss_map: dict[str | None, Callable[[], Any]] = {
                IMAGE_CLASSIFICATION: nn.CrossEntropyLoss,
                TEXT_CLASSIFICATION: nn.CrossEntropyLoss,
                # Sentence-pair classification is a sequence-level
                # classification head (PyTorch only) — same CrossEntropy
                # default as text classification.
                SENTENCE_PAIR_CLASSIFICATION: nn.CrossEntropyLoss,
                # Multi-hot float targets against raw logits (``bcewithlogits``).
                MULTI_LABEL_TEXT_CLASSIFICATION: nn.BCEWithLogitsLoss,
                MASKED_LANGUAGE_MODELING: lambda: nn.CrossEntropyLoss(ignore_index=-100),
                CAUSAL_LANGUAGE_MODELING: lambda: nn.CrossEntropyLoss(
                    ignore_index=-100
                ),
                SEQ2SEQ: lambda: nn.CrossEntropyLoss(ignore_index=-100),
                # Embeddings' contrastive objective (InfoNCE) is intrinsic and
                # computed inside the uploader's training loop, not via
                # ``configure_loss``; this entry is a defensive default so a
                # stray ``configure_loss(category=embeddings)`` returns a
                # cross-entropy criterion (the InfoNCE base) rather than MSE.
                EMBEDDINGS: nn.CrossEntropyLoss,
                SEMANTIC_SEGMENTATION: nn.CrossEntropyLoss,
                TABULAR_CLASSIFICATION: nn.CrossEntropyLoss,
                TABULAR_REGRESSION: nn.MSELoss,
                TIME_TO_EVENT_PREDICTION: nn.MSELoss,
                TIME_SERIES_FORECASTING: nn.MSELoss,
                # Sequence-level classification over (B, output_classes)
                # logits with integer class targets (PyTorch only).
                TIME_SERIES_CLASSIFICATION: nn.CrossEntropyLoss,
            }
            if category == KEYPOINT_DETECTION:
                return nn.MSELoss(reduction="sum")
            cls = loss_map.get(category)
            if cls is not None:
                return cls()
            return nn.MSELoss()

        # Non-PyTorch frameworks (sklearn returns above; lifelines /
        # scikit-survival) build no loss object.
        return None

    def _load_custom_loss(self, category: str | None, model_type: str | None) -> Any:
        """Load ``Custom_loss`` from ``loss.py`` in the model's temp dir."""
        loss_file_path = os.path.join(self.tmp_dir_path, "loss.py")
        if not os.path.exists(loss_file_path):
            raise FileNotFoundError(missing_loss_message(category, model_type))

        # Load loss.py FRESH by explicit file path every call. Using the
        # global ``loss`` module name (``from loss import Custom_loss``)
        # caches the first model's module in ``sys.modules['loss']``, so a
        # second model validated in the same process (e.g. upload A then
        # upload/link B in one notebook) would silently reuse A's
        # Custom_loss — validating B against the wrong loss. importlib with
        # a unique spec re-reads the actual file each time and never touches
        # the cached module name.
        #
        # The directory is still placed on sys.path for the duration of the
        # exec so loss.py's own intra-file imports keep resolving as before.
        import importlib.util
        import inspect

        sys.path.insert(0, self.tmp_dir_path)
        try:
            spec = importlib.util.spec_from_file_location(
                "tracebloc_custom_loss", loss_file_path
            )
            if spec is None or spec.loader is None:
                raise ImportError(
                    f"Could not create import spec for {loss_file_path}."
                )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            custom_loss_obj = module.Custom_loss

            if inspect.isclass(custom_loss_obj):
                return custom_loss_obj()
            else:
                return custom_loss_obj
        except (ImportError, AttributeError) as e:
            raise ImportError(
                f"Failed to import loss function from {loss_file_path}. "
                f"Error: {format_exception(e)}"
            ) from e
        finally:
            try:
                sys.path.remove(self.tmp_dir_path)
            except ValueError:
                pass
