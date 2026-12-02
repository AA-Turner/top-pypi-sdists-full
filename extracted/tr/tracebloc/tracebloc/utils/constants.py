"""Shared constants for the tracebloc SDK.

:class:`Framework` and :class:`TaskCategory` are :class:`str` enums
(so ``Framework.PYTORCH == "pytorch"`` works and existing string
comparisons keep working). The original SCREAMING_SNAKE_CASE names
are preserved as aliases, so no call site needs to change — except
the two removed categories, which resolve through the module's
``__getattr__`` with a DeprecationWarning (see ``_REMOVED_CATEGORIES``).

Adopting the enums for new code enables:
- IDE autocomplete for valid values
- ``isinstance(x, Framework)`` checks
- Typo prevention (``Framework.TENSRFLOW`` is a NameError, the old
  string ``"tensrflow"`` was a silent bug)
"""

import warnings
from enum import Enum


class _StringEnum(str, Enum):
    """Base: ``str``-subclass enum whose ``str()`` / f-string is the value.

    Without this, ``f"{Framework.PYTORCH}"`` would render as
    ``"Framework.PYTORCH"`` — breaking every error message and wire
    payload that interpolates the framework/category name. The
    override makes behavior consistent with plain string constants
    across Python 3.9–3.12.
    """

    def __str__(self) -> str:
        return self.value

    def __format__(self, format_spec: str) -> str:
        return format(self.value, format_spec)


class Framework(_StringEnum):
    """Supported ML frameworks."""

    PYTORCH = "pytorch"
    SKLEARN = "sklearn"
    LIFELINES = "lifelines"
    SCIKIT_SURVIVAL = "scikit_survival"


class TaskCategory(_StringEnum):
    """The task categories the platform supports.

    GATED equal, as a set and in both directions, to ``data-ingestors``'
    ``tracebloc_ingestor/contracts/schema/ingest.v1.json`` category enum — the
    customer-facing gate every ingest is validated against. The check is
    ``scripts/check_category_enum.py``, run by ``tests/test_category_gate.py``
    in the required ``tests (3.x)`` jobs. Adding a category is therefore a
    cross-repo change that stays red here until this list and the producer's
    agree. It is also held equal to the backend's ``task_ids`` in
    ``contracts/shared_enums.v1.json``, vendored and pinned under
    ``tests/contracts/backend/`` (``tests/test_shared_enums_contract.py``).

    ``instance_segmentation`` and ``time_series_regression`` were removed in
    1.2.0: this enum was the last place on the platform that named either
    of them. See ``_REMOVED_CATEGORIES`` below.
    """

    IMAGE_CLASSIFICATION = "image_classification"
    TEXT_CLASSIFICATION = "text_classification"
    KEYPOINT_DETECTION = "keypoint_detection"
    OBJECT_DETECTION = "object_detection"
    TABULAR_CLASSIFICATION = "tabular_classification"
    TABULAR_REGRESSION = "tabular_regression"
    TIME_TO_EVENT_PREDICTION = "time_to_event_prediction"
    SEMANTIC_SEGMENTATION = "semantic_segmentation"
    TIME_SERIES_FORECASTING = "time_series_forecasting"
    TIME_SERIES_CLASSIFICATION = "time_series_classification"
    MASKED_LANGUAGE_MODELING = "masked_language_modeling"
    CAUSAL_LANGUAGE_MODELING = "causal_language_modeling"
    SEQ2SEQ = "seq2seq"
    EMBEDDINGS = "embeddings"
    TOKEN_CLASSIFICATION = "token_classification"
    SENTENCE_PAIR_CLASSIFICATION = "sentence_pair_classification"
    MULTI_LABEL_TEXT_CLASSIFICATION = "multi_label_text_classification"
    TEXT_REGRESSION = "text_regression"


# --- Legacy string aliases (kept for backwards compatibility) -------------
# These are indistinguishable from the enum members for equality and
# hashing, since ``Framework`` subclasses ``str``. New code should
# prefer the enums for IDE support and typo prevention.
PYTORCH_FRAMEWORK = Framework.PYTORCH
SKLEARN_FRAMEWORK = Framework.SKLEARN
LIFELINES_FRAMEWORK = Framework.LIFELINES
SCIKIT_SURVIVAL_FRAMEWORK = Framework.SCIKIT_SURVIVAL

IMAGE_CLASSIFICATION = TaskCategory.IMAGE_CLASSIFICATION
TEXT_CLASSIFICATION = TaskCategory.TEXT_CLASSIFICATION
KEYPOINT_DETECTION = TaskCategory.KEYPOINT_DETECTION
OBJECT_DETECTION = TaskCategory.OBJECT_DETECTION
TABULAR_CLASSIFICATION = TaskCategory.TABULAR_CLASSIFICATION
TABULAR_REGRESSION = TaskCategory.TABULAR_REGRESSION
TIME_TO_EVENT_PREDICTION = TaskCategory.TIME_TO_EVENT_PREDICTION
SEMANTIC_SEGMENTATION = TaskCategory.SEMANTIC_SEGMENTATION
TIME_SERIES_FORECASTING = TaskCategory.TIME_SERIES_FORECASTING
TIME_SERIES_CLASSIFICATION = TaskCategory.TIME_SERIES_CLASSIFICATION
MASKED_LANGUAGE_MODELING = TaskCategory.MASKED_LANGUAGE_MODELING
CAUSAL_LANGUAGE_MODELING = TaskCategory.CAUSAL_LANGUAGE_MODELING
SEQ2SEQ = TaskCategory.SEQ2SEQ
EMBEDDINGS = TaskCategory.EMBEDDINGS
TOKEN_CLASSIFICATION = TaskCategory.TOKEN_CLASSIFICATION
SENTENCE_PAIR_CLASSIFICATION = TaskCategory.SENTENCE_PAIR_CLASSIFICATION
MULTI_LABEL_TEXT_CLASSIFICATION = TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION
TEXT_REGRESSION = TaskCategory.TEXT_REGRESSION

# Categories whose datasets carry no classes: regression targets
# (tabular and text regression, time-series forecasting) and the generative /
# representation text tasks. Every surface that prints a dataset's
# classes (``allClasses`` / ``trainingClasses`` / ``output_classes``)
# leaves them out for these. A tuple, not a set: ``in`` then compares by
# equality, so a plain category string matches its enum member.
CLASSLESS_CATEGORIES = (
    TABULAR_REGRESSION,
    TEXT_REGRESSION,
    TIME_SERIES_FORECASTING,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)

#: Every text category: a transformer over a sequence of tokens.
TEXT_SEQUENCE_CATEGORIES = (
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


# Platform-canonical time-series defaults.
# The backend Experiment model is the single source of truth for a no-touch
# experiment's lookback window / forecast horizon. The SDK never *invents* a
# plan value — link-time and reset_training_plan() leave an unset param as
# None so `requests` drops it from the form payload and the backend default
# applies. These constants exist only for the one place the SDK must build a
# smoke-train batch before the plan reaches the backend (the TS upload
# handlers): the fallback width mirrors the backend default so the model is
# validated at the same shape it will train with.
# --- Removed categories, importable for one more minor -------------------
# Both named a category no part of the platform implemented: absent from
# data-ingestors' ingest schema and ModalitySpec registry, 0 files in the
# engine, 0 in the model-zoo, and not in the backend's live task choices.
# They survived here because nothing gates this list against those (the
# platform called instance_segmentation a zombie in June and then decided it
# dead, and three repos had already acted while the SDK was never told).
#
# They are off ``TaskCategory`` as of 1.2.0 so the list can be gated. The
# module-level NAMES resolve for one more minor with a DeprecationWarning
# rather than an ImportError, because
# ``from tracebloc.utils.constants import INSTANCE_SEGMENTATION`` is public
# API this project's SemVer covers — the same shape as the hf_token removal,
# which was softened to a warning and shipped as a minor. They resolve to the
# plain string they always equalled (the enum was a ``str`` subclass), so a
# caller comparing or sending it sees no change until the name goes.
_REMOVED_CATEGORIES = {
    "INSTANCE_SEGMENTATION": "instance_segmentation",
    "TIME_SERIES_REGRESSION": "time_series_regression",
}


def __getattr__(name: str) -> str:
    """Resolve a removed category name once, with a warning.

    Module-level ``__getattr__`` (PEP 562) runs only for a name that is not
    already defined, so this costs nothing for every other attribute.
    """
    if name in _REMOVED_CATEGORIES:
        warnings.warn(
            f"tracebloc.utils.constants.{name} names a task category the "
            f"platform does not support and never implemented; it was removed "
            f"from TaskCategory in 1.2.0 and this alias will be "
            f"removed in the next major. There is no replacement.",
            DeprecationWarning,
            stacklevel=2,
        )
        return _REMOVED_CATEGORIES[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


TS_DEFAULT_SEQUENCE_LENGTH = 25
TS_DEFAULT_FORECAST_HORIZON = 1


# --- Unchanged string constants -------------------------------------------
MODEL_PARAMS_LIMIT = 3000000000  # Gemma-2 billion model parameters as the ceiling
YOLO = "yolo"
RCNN = "rcnn"
# Engine OD family vocabulary (tracebloc-engine object_detection_families.v2.json).
# torchvision_detection is the FAMILY name the model-zoo templates
# declare for torchvision detectors; rcnn is its legacy accepted alias. Those two
# families are the whole vocabulary — hf_transformer (the DETR family) was
# retired when the platform stopped supporting HuggingFace models, and an upload
# declaring it now takes the generic unsupported-model_type refusal like any
# other unknown value.
# Architecture-level names (fcos/retinanet/detr/…) are NOT accepted by the engine
# (schema not_accepted); a template declares the family, not the architecture.
TORCHVISION_DETECTION = "torchvision_detection"
HEATMAP = "heatmap"
#: The image modes a run converts to: ``"grayscale"`` as 1-channel images,
#: ``"rgb"`` as 3.
COLOUR_DATA_TYPES = ("rgb", "grayscale")
#: Image classification's mode for images read with every channel as stored,
#: 1 to ``MAX_IMAGE_CHANNELS`` of them, the count being the model's.
MULTICHANNEL = "multichannel"
MAX_IMAGE_CHANNELS = 64
#: What a training plan's ``data_type()`` accepts.
IMAGE_DATA_TYPES = COLOUR_DATA_TYPES + (MULTICHANNEL,)
CONSTANT = "constant"
STANDARD = "standard"
ADAPTIVE = "adaptive"
CUSTOM = "custom"
TYPE = "type"
FUNCTION = "function"
VALUE = "value"
PRETRAINED_WEIGHTS_FILENAME = "pretrained_weights"
TRAINED_WEIGHTS_FILENAME = "trained_weights"
AVERAGED_WEIGHTS_PATH = "averaged"
SUCCESS = "success"
TORCH_HUB_PATTERN = "torch.hub"
DNN = "fcn"
ML = "ml"


def missing_loss_message(category: str | None = None, model_type: str | None = None) -> str:
    """The error ``configure_loss`` raises when the upload carries no ``loss.py``.

    A YOLO object detector always trains with its own ``loss.py``, so the
    model zoo ships each YOLO template as a folder (``model.py`` + ``loss.py``)
    next to a ready-to-upload flat zip of it. Uploading the folder's
    ``model.py`` alone lands here, so the YOLO message names the zip.
    """
    if category == OBJECT_DETECTION and model_type == YOLO:
        return (
            "loss.py file missing in the zip. A YOLO model trains with its "
            "own loss.py, so upload model.py and loss.py together as one zip.\n"
            "For a model zoo YOLO template, upload the ready-made zip next to "
            "its folder, e.g. model_zoo/object_detection/pytorch/yolo_v8.zip "
            "instead of yolo_v8/model.py.\n"
            "For your own YOLO model, zip model.py and loss.py flat (both at "
            "the root of the zip, no folder inside) and upload the .zip.\n"
            "Please refer to the documentation for more information."
        )
    return (
        "loss.py file missing in the zip.\n"
        "Please refer to the documentation for more information."
    )
