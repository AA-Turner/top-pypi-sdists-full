"""DataPlanMethods: part of the LinkModelDataset facade (RFC-0348 D.5).

The public methods are reached through ``LinkModelDataset``, which composes
this mixin; they read and write the facade's own attributes."""

from __future__ import annotations

import json
import logging
import numbers
from typing import TYPE_CHECKING, Any, cast

from termcolor import colored

from tracebloc.api.responses import error_text
from tracebloc.client import BUSY_MESSAGE
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError
from tracebloc.training import subdataset
from tracebloc.training.subdataset import class_set_error, dataset_error, request_error
from tracebloc.utils.data_probes import get_images_count
from tracebloc.utils.constants import (
    IMAGE_DATA_TYPES,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
)

if TYPE_CHECKING:
    from tracebloc.client import TraceblocClient
    from tracebloc.training.augmentation import AugmentationConfig
    from tracebloc.training.plan import TrainingPlan
    from tracebloc.training.preprocessing import PreprocessingConfig
    from tracebloc.training.shape import DataShapeConfig


def _json_object(body: bytes) -> dict[str, Any]:
    """``body`` as a JSON object; ``{}`` for a proxy's HTML page or any other JSON."""
    try:
        content: object = json.loads(body.decode("utf-8"))
    except ValueError:  # not JSON, or not UTF-8
        return {}
    return cast("dict[str, Any]", content) if isinstance(content, dict) else {}


class DataPlanMethods:
    """Dataset-side plan setters of :class:`LinkModelDataset`: training classes and size,
    category-gated shape, tabular preprocessing and the image data type.
    """

    # The facade's state these setters read and write; LinkModelDataset sets it.
    _aug: AugmentationConfig
    _category: Any
    _channels: int | None
    _class_names: Any
    _client: TraceblocClient
    _data_per_class: str
    _data_per_edge: Any
    _data_type: str
    _dataset_id: str
    _error_method: list[str]
    _plan: TrainingPlan
    _preprocess_cfg: PreprocessingConfig
    _shape_cfg: DataShapeConfig
    _subdataset: str | dict[str, Any]
    _total_images: Any
    _training_classes: Any
    _training_dataset_size: Any

    if TYPE_CHECKING:  # defined on LinkModelDataset

        def _print_error(self, method: str, error: object) -> None: ...

        def _remove_error_method(self, method: str) -> None: ...

        def _validate_image_channels(self) -> str | None: ...

        def _warn_unsupported(self, method: str, message: str) -> None: ...

    def training_classes(self, training_dataset: dict[str, Any]) -> None:
        """
        creates sub dataset of the current dataset of the no of data items per class selected by user
        Please provide number of data items per class, totalling no more
        than the data items the dataset holds. No class labels: training_size(n)
        On patient data a class whose count shows as "<10" (or None) is given
        as "<10": all of its data items.
        example: dataset: {'car': 65, 'person': 42}
        Classes in dataset car, person

        trainingObject.training_classes({'car': 30, 'person': 30})
        """
        # Guard the input type before any ``.keys()`` access below. Without
        # this, a non-dict argument (string, list, int, None) raises an
        # unhandled ``AttributeError: '<type>' object has no attribute 'keys'``
        # instead of the clean validation message every other setter emits.
        if not isinstance(training_dataset, dict):  # pyright: ignore[reportUnnecessaryIsInstance] - a user's value
            self._print_error(
                "training_classes",
                "training_classes: input must be a dict mapping class names to "
                f"image counts, got {type(training_dataset).__name__}\n",
            )
            return
        names, total = self._class_names, self._total_images
        class_names = subdataset.sizing_classes(names, self._category, total)  # #947
        # DATASET-LEVEL, so it runs before any request check; see its docstring
        # for why placing it after the loop made it unreachable.
        if impossible := dataset_error(class_names, self._total_images):
            self._print_error("training_classes", impossible)
            return
        if problem := subdataset.whole_class_error(training_dataset, class_names):
            self._print_error("training_classes", problem)
            return
        if not self._check_class_counts(training_dataset, class_names):
            return
        if problem := request_error(training_dataset, class_names, self._total_images):
            self._print_error("training_classes", problem)
            return
        return self._apply_training_classes(training_dataset)

    def _check_class_counts(
        self, training_dataset: dict[str, Any], class_names: dict[str, Any]
    ) -> bool:
        """Check each requested class count; False once it reported an error."""
        for class_name in class_names:
            if subdataset.is_held(class_names[class_name]):
                continue  # asked whole, or missing: whole_class_error, request_error
            num_images = int(class_names[class_name])
            least_data = 5 if num_images > 5 else 1
            if class_name in training_dataset.keys():
                value = training_dataset[class_name]
                # Guard the count type before the numeric comparison below.
                # Without this, a non-numeric value (e.g. a string) raises an
                # unhandled ``TypeError: '<' not supported between 'int' and
                # 'str'`` instead of a clean validation message. ``bool`` is a
                # subclass of ``int`` but is not a valid count, so reject it too.
                # ``numbers.Integral`` accepts ``int`` plus NumPy / pandas
                # integer scalars (``np.int64`` etc.), which users routinely
                # get from ``df["col"].value_counts().to_dict()``.
                if isinstance(value, bool) or not isinstance(value, numbers.Integral):
                    error_msg = (
                        f"training_classes: num of images for class {class_name} "
                        f"must be an integer, got {type(value).__name__}\n"
                    )
                    self._print_error("training_classes", error_msg)
                    return False
                # Plain int: json.dumps(training_dataset) can't take np.int64.
                value = int(value)
                training_dataset[class_name] = value
                if not least_data < value <= num_images:
                    error_msg = (
                        f"training_classes: Please provide num of images for class {class_name}\n "
                        f"greater than {least_data} and less than equal to {num_images}\n"
                    )
                    self._print_error("training_classes", error_msg)
                    return False
            else:
                self._print_error(
                    "training_classes", class_set_error(training_dataset, class_names)
                )
                return False
        return True

    def _apply_training_classes(self, training_dataset: dict[str, Any]) -> None:
        """Recalculate the per-edge split for the chosen counts and store the plan."""
        # recalculate the validation split
        data = {
            "edges_involved": json.dumps(list(self._data_per_edge.keys())),
            "data_per_class": json.dumps(training_dataset),
            "type": "recalculate_image_count_per_edge",
            "dataset_key": self._dataset_id,
        }
        try:
            re = self._client.post(
                "check-model/", data=data, raise_on_error=False, retry_on_429=True
            )
        except APIError as error:  # no answer, or a 426: start() must not run on all the data
            self._print_error("training_classes", f"training_classes: {error.message}\n")
            raise
        busy = re.status_code == 429  # wait budget spent: no body to parse
        content = {"message": BUSY_MESSAGE} if busy else _json_object(re.content)
        per_edge = content.get("total_data_per_edge")
        if re.status_code == 200 and isinstance(per_edge, dict) and per_edge:
            if problem := subdataset.resolved_error(per_edge, training_dataset):
                return self._print_error(
                    "training_classes", problem
                )  # never start on 0 or all (#947)
            self._store_subset(training_dataset, cast("dict[str, Any]", per_edge))
        else:
            # Terse in production, the platform's reason elsewhere (#534).
            shown = busy or self._client.config.verbose_errors
            self._print_error(
                "training_classes",
                (error_text(content) if shown else None)
                or "training_classes:Error while setting subdataset\n",
            )

    def _store_subset(
        self, training_dataset: dict[str, Any], per_edge: dict[str, Any]
    ) -> None:
        """Store the sub-dataset the platform split over the edges, and clear its errors."""
        self._training_classes = training_dataset
        held = subdataset.any_held(training_dataset)  # a sum no number states
        self._training_dataset_size = (
            None if held else get_images_count(training_dataset)
        )
        self._data_per_edge = per_edge
        # The plan's split state, which the facade keeps in step with the counts.
        self._plan._data_per_edge = self._data_per_edge  # pyright: ignore[reportPrivateUsage]
        split = self._plan._validation_split  # pyright: ignore[reportPrivateUsage]
        minimum = self._plan._minimum_validation_split()  # pyright: ignore[reportPrivateUsage]
        if split < minimum:
            self._plan._validation_split = minimum  # pyright: ignore[reportPrivateUsage]
            say(
                colored(
                    f"validation_split changed from {split} to {minimum}, "
                    "the smallest split this sub-dataset allows.",
                    "yellow",
                ),
                level=logging.WARNING,
            )
        self._data_per_class = json.dumps(training_dataset)  # sub-dataset counts
        self._subdataset = json.dumps(
            {
                "training_dataset_size": self._training_dataset_size,
                "training_classes": self._training_classes,
            }
        )
        if "training_size" in self._error_method:  # same sub-dataset written
            self._error_method.remove("training_size")
        self._remove_error_method("training_classes")

    def training_size(self, size: int) -> None:
        """
        Train on a sub-dataset of ``size`` data items, for a dataset without
        class labels (causal language modeling, regression, ...). Labelled
        dataset: use training_classes. A size that cannot apply blocks start().
        trainingObject.training_size(300)
        """
        total = self._total_images
        names = subdataset.sizing_classes(self._class_names, self._category, total)
        if impossible := subdataset.no_size_error(names, total):
            return self._print_error("training_size", impossible)
        if problem := subdataset.size_error(size, names, total):
            return self._print_error("training_size", problem)
        self.training_classes({subdataset.UNLABELLED_CLASS: int(size)})

    def data_shape(self, value: int) -> None:
        """
        Unsupported for computer-vision models. Image size is fixed per model
        for pytorch and is not user-settable, so a caller-chosen value cannot be
        applied; ``start()`` refuses if this is called on an image model. Remove
        the call to configure a valid plan.
        (For non-image categories this is a no-op warning, as before.)
        """
        self._shape_cfg.data_shape(value)

    def feature_points(self, value: int) -> None:
        """
        Set number of feature points for tabular classification and time-to-event models
        parameters: integer. value must be positive
        example: trainingObject.feature_points(10)
        default: based on model input
        """
        self._shape_cfg.feature_points(value)

    def sequence_length(self, value: int) -> None:
        """
        Set sequence length for text classification or time series forecasting models.
        For text: the maximum token sequence length
        For time series: the lookback window (number of past time steps used as input)
        parameters: integer. value must be positive
        example: trainingObject.sequence_length(512)  # text
                 trainingObject.sequence_length(25)   # time series
        default: the model template's declared width if any, else the
                 platform default (25); left unset, the backend applies it
        """
        self._shape_cfg.sequence_length(value)

    def forecast_horizon(self, value: int) -> None:
        """
        Set forecast horizon (number of future steps to predict) for time series forecasting models
        parameters: integer. value must be positive
        example: trainingObject.forecast_horizon(1)
        default: the model template's declared horizon if any, else the
                 platform default (1); left unset, the backend applies it
        """
        self._shape_cfg.forecast_horizon(value)

    def scaler(self, value: str | None) -> None:
        """
        Set the feature scaler.
        Supported scalers: 'MinMaxScaler', 'StandardScaler', 'RobustScaler', 'MaxAbsScaler', 'Normalizer', 'PowerTransformer'
        ('QuantileTransformer' is refused platform-wide: its fitted state memorizes raw feature values — a preprocessing-artifact privacy leak.)
        example: trainingObject.scaler('RobustScaler')
        default: time-series 'MinMaxScaler'; tabular / time-to-event 'StandardScaler'
        """
        # Tabular / time-to-event scaling is a preprocessing concern (RFC 0003 L1b)
        # and lives on PreprocessingConfig, defaulting to StandardScaler. Time-series
        # forecasting/classification keep their shape-config scaler.
        if self._category in (
            TABULAR_CLASSIFICATION,
            TABULAR_REGRESSION,
            TIME_TO_EVENT_PREDICTION,
        ):
            self._preprocess_cfg.scaler(value)
        else:
            self._shape_cfg.scaler(value)

    def get_available_methods(self) -> list[str]:
        """Get list of available methods based on current category"""
        return (
            self._shape_cfg.get_available_methods()
            + self._preprocess_cfg.get_available_methods()
        )

    def handle_missing_values(self, value: bool) -> None:
        """
        Enable/disable the built-in missing-value imputation step (tabular,
        time-to-event, time-series-classification). Set False to hand raw NaNs
        to a model that owns its own imputation (e.g. an sklearn Pipeline, or a
        native-NaN model like XGBoost/LightGBM).
        parameters: bool
        example: trainingObject.handle_missing_values(False)
        default: True
        """
        self._preprocess_cfg.handle_missing_values(value)

    def imputation_strategy(self, value: str) -> None:
        """
        Set the strategy for the built-in imputer (tabular, time-to-event,
        time-series-classification).
        Supported: 'median' (default), 'mean', 'most_frequent', 'constant',
        'iterative' (MICE), or 'none' to disable imputation.
        example: trainingObject.imputation_strategy('iterative')
        default: 'median'
        """
        self._preprocess_cfg.imputation_strategy(value)

    def encoding_strategy(self, value: str) -> None:
        """
        Set the categorical-feature encoding (tabular, time-to-event,
        time-series-classification).
        Supported: 'label' (default), 'onehot'.
        example: trainingObject.encoding_strategy('onehot')
        default: 'label'
        """
        self._preprocess_cfg.encoding_strategy(value)

    def normalize_features(self, value: bool) -> None:
        """
        Enable/disable z-score normalization of numeric features (tabular,
        time-to-event, time-series-classification).
        parameters: bool
        example: trainingObject.normalize_features(False)
        default: True
        """
        self._preprocess_cfg.normalize_features(value)

    def missingness_indicators(self, value: bool) -> None:
        """
        Emit a 0/1 `<column>__missing` channel per numeric feature carrying the
        raw NaN mask (time-series-classification only; opt-in, widens the model).
        example: trainingObject.missingness_indicators(True)
        default: False
        """
        self._preprocess_cfg.missingness_indicators(value)

    def data_type(self, data_type: str) -> None:
        """
        Set image type to be used for training
        parameters: one of IMAGE_DATA_TYPES, 'rgb', 'grayscale' (not 'gray')
            or, for image classification, 'multichannel': every image's
            channels read as stored, as many as the model's first Conv2d takes
            (1 to 64)
        example: trainingObject.data_type('rgb')
        default: rgb
        """
        allowed_types = list(IMAGE_DATA_TYPES)
        if type(data_type) is not str:
            self._print_error("data_type", "data_type:enter image type as string\n")
            return
        if data_type.lower() not in allowed_types:
            self._print_error("data_type", f"data_type:Enter values from {allowed_types}\n")
            return
        previous = (self._data_type, self._channels)
        self._data_type = data_type.lower()
        # PyTorch (and other frameworks): the model's input channels
        # are fixed, so the chosen data_type must match them.
        # Report/clear the mismatch immediately under the
        # channel-check key.
        channel_error = self._validate_image_channels()
        if channel_error:
            # Roll back so _data_type stays consistent with the
            # model the user actually has.
            self._data_type, self._channels = previous
            return
        dropped = self._aug.drop_colour_settings(self._data_type)
        if dropped:
            self._warn_unsupported(
                "data_type",
                f"data_type:{', '.join(dropped)} cleared: data_type "
                f"{self._data_type!r} does not take it\n",
            )
        self._remove_error_method("data_type")
