import importlib
from typing import Any

from tracebloc.utils.constants import (
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    SEMANTIC_SEGMENTATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
    PYTORCH_FRAMEWORK,
    IMAGE_CLASSIFICATION,
    OBJECT_DETECTION,
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
)

#: A pair's dotted class path, replaced by the class once it is imported.
_TASK_CLASS_REGISTRY: dict[tuple[str, str], Any] = {
    (
        IMAGE_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_image_classifier.TorchImageClassifier",
    (
        OBJECT_DETECTION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_object_detector.TorchObjectDetector",
    (
        KEYPOINT_DETECTION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_key_point_detector.TorchKeypointDetector",
    (
        TEXT_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_text_classifier.TorchTextClassifier",
    (
        MASKED_LANGUAGE_MODELING,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_masked_language_modeler.TorchMaskedLanguageModeler",
    (
        CAUSAL_LANGUAGE_MODELING,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_causal_language_modeler.TorchCausalLanguageModeler",
    (
        SEQ2SEQ,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_seq2seq_modeler.TorchSeq2SeqModeler",
    (
        EMBEDDINGS,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_embeddings.TorchEmbeddingsModeler",
    (
        TOKEN_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_token_classifier.TorchTokenClassifier",
    (
        SENTENCE_PAIR_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_sentence_pair_classifier.TorchSentencePairClassifier",
    (
        MULTI_LABEL_TEXT_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_multi_label_text_classifier.TorchMultiLabelTextClassifier",
    (
        TEXT_REGRESSION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_text_regressor.TorchTextRegressor",
    (
        TABULAR_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_tabular_classifier.TorchTabularClassifier",
    (
        TABULAR_CLASSIFICATION,
        SKLEARN_FRAMEWORK,
    ): "tracebloc.upload.skl_tabular_classifier.SklearnTabularClassifier",
    (
        TABULAR_REGRESSION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_tabular_regression.TorchTabularRegression",
    (
        TABULAR_REGRESSION,
        SKLEARN_FRAMEWORK,
    ): "tracebloc.upload.skl_tabular_regression.SklearnTabularRegressor",
    (
        TIME_TO_EVENT_PREDICTION,
        LIFELINES_FRAMEWORK,
    ): "tracebloc.upload.lifelines_time_to_event.LifelinesTimeToEvent",
    (
        TIME_TO_EVENT_PREDICTION,
        SCIKIT_SURVIVAL_FRAMEWORK,
    ): "tracebloc.upload.scikit_survival_time_to_event.ScikitSurvivalTimeToEvent",
    (
        TIME_TO_EVENT_PREDICTION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_time_to_event.TorchTimeToEvent",
    (
        SEMANTIC_SEGMENTATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_semantic_segmentation.TorchSemanticSegmentation",
    (
        TIME_SERIES_FORECASTING,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_time_series_forecaster.TorchTimeSeriesForecaster",
    (
        TIME_SERIES_CLASSIFICATION,
        PYTORCH_FRAMEWORK,
    ): "tracebloc.upload.torch_time_series_classifier.TorchTimeSeriesClassifier",
}


def legal_pairs() -> frozenset[tuple[str, str]]:
    """Every ``(category, framework)`` pair the SDK can upload and train.

    The registry above is the single source of that list; this is a read-only
    view of it for callers that only need to ask whether a pair is legal.
    """
    return frozenset(_TASK_CLASS_REGISTRY)


def get_task_class(task: str, framework: str) -> Any:
    key = (task, framework)
    entry = _TASK_CLASS_REGISTRY.get(key)
    if entry is None:
        return None
    if isinstance(entry, str):
        # Verify the framework is actually installed *before* trying to
        # import our wrapper module — otherwise the user sees a raw
        # ModuleNotFoundError for torch/etc. with no pointer
        # to the right pip install command.
        from tracebloc.compat.frameworks import (
            extra_for_module,
            require_framework,
        )
        from tracebloc.exceptions import FrameworkNotInstalledError

        require_framework(framework, purpose=f"uploading {task} models")

        module_path, class_name = entry.rsplit(".", 1)
        try:
            mod = importlib.import_module(module_path)
        except ImportError as exc:
            # A secondary optional dep (e.g. peft, transformers, timm)
            # might be missing even after the primary framework check.
            # Re-raise with extras guidance if we recognise the name.
            missing = getattr(exc, "name", None)
            extra = extra_for_module(missing) if missing else None
            if extra:
                raise FrameworkNotInstalledError(
                    f"'{missing}' is not installed (required for "
                    f"uploading {task} models).\n"
                    f"\n"
                    f"Install it with:\n"
                    f"    pip install 'tracebloc[{extra}]'"
                ) from None
            raise
        cls = getattr(mod, class_name)
        _TASK_CLASS_REGISTRY[key] = cls
        return cls
    return entry
