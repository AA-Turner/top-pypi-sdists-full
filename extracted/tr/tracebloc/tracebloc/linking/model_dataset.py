from __future__ import annotations

import os
import json
import logging
from collections.abc import Callable
from typing import Any

from termcolor import colored
from tracebloc.console.logger import say
from tracebloc.compat.deprecation import discard_removed_kwarg
from tracebloc.training.image_channels import image_channel_check
from tracebloc.utils.data_probes import validate_kwargs
from tracebloc.utils.staging import model_staging_dir
from tracebloc.utils.model_params import get_model_params_count
from tracebloc.utils.constants import (
    MULTICHANNEL,
    CUSTOM,
    TYPE,
    VALUE,
)

from tracebloc.linking.augmentation_methods import AugmentationMethods
from tracebloc.linking.data_methods import DataPlanMethods
from tracebloc.linking.training_methods import TrainingPlanMethods


class LinkModelDataset(DataPlanMethods, TrainingPlanMethods, AugmentationMethods):
    """Training plan facade: binds a model to a dataset and holds the full config.

    This is the public entry point users get back from ``User.link_model_dataset()``.
    The configuration surface is large, so the implementation is split across
    eight composed sub-objects under :mod:`tracebloc.training`:

    - ``self._plan`` — :class:`TrainingPlan` (epochs, cycles, optimizer,
      learning rate, seed, objective, name, validation split)
    - ``self._aug`` — :class:`AugmentationConfig` (18 image-aug +
      shuffle fields)
    - ``self._callbacks_cfg`` — :class:`CallbackConfig` (early-stop,
      reduce-lr, model-checkpoint, terminate-on-nan)
    - ``self._lora`` — :class:`LoraConfig` (5 LoRA hyperparameters)
    - ``self._features`` — :class:`FeatureConfig` (feature list,
      feature-interaction registry)
    - ``self._shape_cfg`` — :class:`DataShapeConfig` (category-gated
      ``data_shape`` / ``feature_points`` / ``sequence_length`` /
      ``forecast_horizon`` / ``scaler``)
    - ``self._submitter`` — :class:`ExperimentSubmitter` (HTTP
      payload assembly + ``start()`` orchestration)
    - ``self._loss_cfg`` — :class:`LossFunctionConfig` (loss setter,
      custom-loss materialization + link-time smoke validation;
      constructed lazily on first use — see ``_loss_config()``)
    - ``self._summary_cfg`` — :class:`TrainingSummary` (``get_training_plan`` + ``_repr_html_``; lazy)
    - ``self._lora_validator_cfg`` — :class:`LoraValidator` (``set_lora_parameters`` + LoRA validation loop; lazy)

    The plan setters live in three mixins under :mod:`tracebloc.linking`
    (``data_methods``, ``training_methods``, ``augmentation_methods``;
    RFC-0348 D.5); this class keeps construction, reset, the error
    bookkeeping and ``start()``.

    Most public methods are one-line delegates; the last four sub-objects
    are coordinators (facade-by-reference, lazily built). See
    ``docs/ARCHITECTURE.md`` for the coordinator pattern and shims.

    Use ``trainingObject.start()`` to submit an experiment,
    ``trainingObject.get_training_plan()`` to inspect the current
    configuration, and ``trainingObject.reset_training_plan()`` to
    clear mutable state.
    """

    def __init__(self, **kwargs: Any) -> None:
        discard_removed_kwarg(  # before default_dict captures kwargs: never stored
            kwargs, "hf_token", "Hugging Face support is removed"
        )
        self.default_dict = kwargs
        validate_kwargs(
            kwargs,
            {
                "model_id",
                "model",
                "model_name",
                "dataset_id",
                "client",
                "weights",
                "total_dataset_size",
                "total_images",
                "num_classes",
                "class_names",
                "data_shape",
                "num_feature_points",
                "batch_size",
                "model_path",
                "environment",
                "framework",
                "model_type",
                "category",
                "loss",
                "model_id_llm",
                "tokenizer_id",
                "utilisation_category",
                "feature_modification",
                "table_name",
                "sequence_length",
                "forecast_horizon",
                "resources",
                "image_attributes",
                "class_order",
                "conversion",
                "max_batch_size",
            },
        )
        self._init_model_state(kwargs)
        self._init_converted(kwargs)
        # Plan + augmentation state live in composed sub-objects
        # (SDK.3 decomposition). Each reports through on_valid/on_invalid
        # with its public method's name as the error key (RFC-0348 D.1).
        self._init_sub_objects(kwargs)
        self._init_run_state(kwargs)
        if kwargs.get("feature_modification", False):
            say(
                "User can create new features for this dataset."
                "\nTo get feature list use 'get_features()'."
                "\nFor this you can use 'feature_interaction' method for this."
            )
            self._features.load()
        from tracebloc.training.submitter import ExperimentSubmitter

        self._submitter = ExperimentSubmitter(facade=self)
        from tracebloc.training.memory_sizing import announce, size_plan

        self._sizing = size_plan(self)
        line = announce(self._sizing)
        if line:
            say(colored(line, "yellow"), "\n", level=logging.WARNING)

    def _init_model_state(self, kwargs: dict[str, Any]) -> None:
        """The model, dataset and loss state the link answer hands over."""
        self._framework = kwargs["framework"]
        self._client = kwargs["client"]
        self._message = "training"
        self._dataset_id = kwargs["dataset_id"]
        self._model_id = kwargs["model_id"]
        self._model_name = kwargs["model_name"]
        self._model = kwargs["model"]
        self._data_type = "rgb"
        # A multichannel run's channel count, the model's; None for any other.
        self._channels = None
        self._total_dataset_size = kwargs["total_dataset_size"]
        self._category = kwargs["category"]
        self._training_dataset_size = kwargs["total_dataset_size"]
        self._training_classes = kwargs["class_names"]
        self._subdataset = {}
        # LLM model identifier; the tracebloc model id is self._model_id above.
        self._model_id_llm = kwargs["model_id_llm"]
        self._tokenizer_id = kwargs["tokenizer_id"]
        from tracebloc.training.output_activation import ends_in_probabilities

        self._probability_outputs = ends_in_probabilities(
            self._framework, self._category, self._model, kwargs["data_shape"]
        )
        if kwargs["loss"] is not None:
            self._loss_function = {TYPE: CUSTOM, VALUE: "loss.py"}
        else:
            # Default lives in the single-source _LOSS_POLICY table keyed on
            # (framework, category) — same table the setter validates against,
            # so a plan never starts at a default its own setter rejects (#129).
            from tracebloc.training.loss_policy import PROBABILITIES_NOTE, default_loss_for

            self._loss_function = default_loss_for(
                self._framework, self._category, probabilities=self._probability_outputs
            )
            if self._probability_outputs:
                say(colored(PROBABILITIES_NOTE, "yellow"), "\n", level=logging.WARNING)
        self._total_images = kwargs["total_images"]
        self._data_per_edge = kwargs["total_images"]
        self._num_classes = kwargs["num_classes"]
        self._class_names = kwargs["class_names"]
        self._batch_size = kwargs["batch_size"]
        # The model file's max_batch_size, and whether batch_size() or
        # enable_lora() set a value: see tracebloc.training.memory_sizing.
        self._max_batch_size = kwargs.get("max_batch_size")
        self._batch_explicit = False
        self._lora_explicit = False
        self._memory_refusal = None
        # The model's declared num_feature_points (keypoints / tabular columns /
        # time-series features), threaded from upload so link-time validation
        # handlers build dummy data with the right dimension. ``_data_shape`` is
        # NOT a substitute — it is image size / sequence length for non-tabular
        # categories. ``None`` for categories that don't declare it (NLP/image),
        # whose handlers ignore num_feature_points.
        self._num_feature_points = kwargs.get("num_feature_points")
        self._resources = kwargs.get("resources")  # per-run compute (#5165)
        self._image_attributes = kwargs.get("image_attributes")  # #802
        self._class_order = kwargs.get("class_order")  # backend#5686

    def _init_converted(self, kwargs: dict[str, Any]) -> None:
        """A converted model's own plan values; its sequence length becomes the data shape."""
        from tracebloc.training.converted import converted_plan

        # A converted model's own values (RFC-0309 G6, G11, G13); default_dict
        # is kwargs, so a reset keeps the length it trains at.
        self._converted = converted_plan(
            kwargs.get("conversion"),
            model=self._model,
            framework=self._framework,
            category=self._category,
            batch_size=self._batch_size,
            resources=self._resources,
        )
        if self._converted.sequence_length is not None:
            kwargs["data_shape"] = self._converted.sequence_length.value

    def _init_sub_objects(self, kwargs: dict[str, Any]) -> None:
        """Build the SDK.3 sub-objects that hold the plan state (docs/ARCHITECTURE.md)."""
        from tracebloc.training.augmentation import AugmentationConfig
        from tracebloc.training.callbacks import CallbackConfig
        from tracebloc.training.features import FeatureConfig
        from tracebloc.training.lora import LoraConfig
        from tracebloc.training.plan import TrainingPlan
        from tracebloc.training.preprocessing import PreprocessingConfig
        from tracebloc.training.shape import DataShapeConfig

        self._plan = TrainingPlan(
            framework=self._framework,
            num_classes=self._num_classes,
            data_per_edge=self._data_per_edge,
            batch_size=self._batch_size,
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
            category=self._category,
        )
        self._aug = AugmentationConfig(
            framework=self._framework,
            get_data_type=lambda: self._data_type,
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
        )
        self._callbacks_cfg = CallbackConfig(
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
        )
        self._lora = LoraConfig(
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
            default_enable=self._converted.lora,
        )
        self._features = FeatureConfig(
            client=self._client,
            dataset_id=self._dataset_id,
            table_name=kwargs.get("table_name", "welds_data"),
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
        )
        self._shape_cfg = DataShapeConfig(
            category=self._category,
            data_shape=kwargs["data_shape"],
            sequence_length=kwargs.get("sequence_length"),
            forecast_horizon=kwargs.get("forecast_horizon"),
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
            on_unsupported=self._warn_unsupported,
        )
        # Per-experiment preprocessing knobs.
        # Category-gated, so wired with on_unsupported like _shape_cfg.
        self._preprocess_cfg = PreprocessingConfig(
            category=self._category,
            on_valid=self._remove_error_method,
            on_invalid=self._print_error,
            on_unsupported=self._warn_unsupported,
        )

    def _init_run_state(self, kwargs: dict[str, Any]) -> None:
        """Run bookkeeping, the default-channel check, the staging dir and the use-case link."""
        self._layers_non_trainable = ""
        self._metrics = str(["accuracy"])
        self._model_type = kwargs["model_type"]
        self._model_params = self._set_model_params()
        self._upperbound_time = 0
        self._weights = kwargs["weights"]
        self._data_per_class = json.dumps(self._class_names)
        self._eligibility_passed = True
        self._error_method = []
        # Validate the model's input channels against the DEFAULT data_type
        # ("rgb") up front, so a 1-channel model left at the default is
        # rejected even if the user never calls data_type(). No-op for
        # non-image categories / undetectable channels.
        self._validate_image_channels()
        self._utilisation_category = kwargs["utilisation_category"]
        self.model_path = kwargs["model_path"]
        self._model_name = kwargs["model_name"]
        self.tmp_path = model_staging_dir(self.model_path, self._model_name)
        if not os.path.isdir(self.tmp_path):
            os.mkdir(self.tmp_path)
        self._environment = kwargs["environment"]
        # The use-case list start() links to (#985: why not the run), from
        # the client's config. No frontend means NO link, not a link into
        # whichever environment the stage name meant (#533).
        frontend_url = self._client.config.frontend_url.rstrip("/")
        self._use_cases_url = f"{frontend_url}/my-use-cases" if frontend_url else ""

    def reset_training_plan(self) -> None:
        self._callbacks_cfg.reset()
        self._data_type = "rgb"
        self._channels = None
        self._training_dataset_size = self.default_dict["total_dataset_size"]
        self._training_classes = self.default_dict["class_names"]
        self._batch_size = self.default_dict["batch_size"]
        self._batch_explicit = False
        self._lora_explicit = False
        self._aug.reset()
        self._layers_non_trainable = ""
        self._metrics = str(["accuracy"])
        self._model_type = self.default_dict["model_type"]
        self._category = self.default_dict["category"]
        self._upperbound_time = 0
        self._data_per_edge = self._total_images
        self._plan._data_per_edge = self._data_per_edge  # pyright: ignore[reportPrivateUsage] - kept in step with the counts
        self._plan.reset()
        self._data_per_class = json.dumps(self._class_names)
        self._features.reset()
        self._lora.reset()
        # Re-seed from the link-time kwargs only — never invent a value.
        # ``default_dict`` IS the kwargs dict passed to __init__, so this
        # mirrors DataShapeConfig's construction: a template-declared width
        # is restored, and an undeclared one stays ``None`` so the backend
        # default applies. Previously this re-seeded 24/12, which made a
        # custom-model retry after a failed start() silently train on a
        # different window than a first-try run.
        self._shape_cfg.reset(
            data_shape=self.default_dict["data_shape"],
            sequence_length=self.default_dict.get("sequence_length"),
            forecast_horizon=self.default_dict.get("forecast_horizon"),
        )
        self._preprocess_cfg.reset()
        # Clear the accumulator fully (flag + key list) so a sticky refusal can't
        # survive reset; _validate_image_channels re-flags a channel mismatch.
        self._error_method = []
        self._eligibility_passed = True
        self._validate_image_channels()
        from tracebloc.training.memory_sizing import size_plan

        self._memory_refusal = None
        self._sizing = size_plan(self)
        say("Training Plan Parameters reset")

    def _print_error(self, method: str, error: object) -> None:
        """Print ``error`` in red and file it under ``method``: the public
        setter (or the reporting helper) it belongs to. A later valid call
        clears it through :meth:`_remove_error_method` with the same key."""
        self._eligibility_passed = False
        text = colored(
            error,
            "red",
        )
        say(text, "\n", level=logging.ERROR)
        # Key by the calling method once (repeated invalid calls must not stack).
        if method not in self._error_method:
            self._error_method.append(method)
        # Latest text per key, for plan()'s ``errors``; read
        # only for keys still listed, so no clear path needs to mirror it.
        vars(self).setdefault("_error_text", {})[method] = str(error)

    def _set_model_params(self) -> int:
        return get_model_params_count(framework=self._framework, model=self._model)

    def _validate_image_channels(self) -> str | None:
        """Check the model's input channels against ``data_type``
        (``tracebloc.training.image_channels``) and report under this method's
        name, so a later corrective ``data_type()`` clears it. Returns the
        error, or ``None``; sets a multichannel run's ``channels``."""
        self._channels = None
        attributes = self._image_attributes if self._data_type == MULTICHANNEL else None
        check = image_channel_check(
            self._data_type,
            self._framework,
            self._category,
            self._model,
            attributes,
        )
        error = None
        if check is not None:
            self._channels, error = check.channels, check.error

        # Idempotent reporting: drop any prior entry from THIS check before
        # (re)reporting. _print_error appends unconditionally, so without this
        # a repeated call would stack duplicate entries and keep eligibility
        # false forever.
        self._error_method = [
            m for m in self._error_method if m != "__validate_image_channels"
        ]
        if error:
            self._print_error("__validate_image_channels", error)
        elif not self._error_method:
            self._eligibility_passed = True
        return error

    def _not_supported_parameters(
        self, parameter: str, framework: str = "pytorch", message: bool = False
    ) -> None:
        if message:
            print_statement = parameter
        else:
            print_statement = (
                f"The parameter {parameter} is not supported on {framework}\n"
            )
        text = colored(
            print_statement,
            "red",
        )
        say(text, "\n", level=logging.ERROR)
        return

    def _warn_unsupported(self, method: str, message: str) -> None:
        """Print a red warning for a setter that doesn't apply to this model's
        category, WITHOUT poisoning eligibility.

        Calling e.g. ``data_shape()`` on a text model is a no-op user mistake,
        not invalid plan state. Recording it via ``_print_error`` was a bug:
        the error key (the public setter name) could never be cleared, because
        there is no valid call of that method for this category — so a single
        wrong-category probe permanently blocked ``start()`` until a full
        ``reset_training_plan()``. So ``method`` is accepted and files no key.
        """
        self._not_supported_parameters(message, message=True)

    def _remove_error_method(self, method: str) -> None:
        """Clear ``method``'s error key; eligibility returns once none is left."""
        if method in self._error_method:
            self._error_method.remove(method)
        if len(self._error_method) == 0:
            self._eligibility_passed = True

    def start(self) -> str | None:
        """Submit the experiment; return its key, or raise ``APIError`` on non-201."""
        return self._submitter.start()

    def plan(self) -> dict[str, Any]:
        """The applied plan, JSON-serialisable: ``{cycles, epochs, batch_size,
        sizing, input_size, eligible, errors: [{method, message}]}``, where
        ``sizing`` is what memory sizing chose (``{outcome, lora, note}``) or
        ``None``, and ``input_size`` is the ``[height, width]`` every image is
        resized to, or ``None`` for a model that takes no images; prints
        nothing."""
        return self._summary().plan()

    def memory_check(self) -> dict[str, Any] | None:
        """Peak-memory estimate vs each training's memory: ``{estimate_gib,
        terms_gib, limit_gib, warning}`` (``warning``: why ``start()`` refuses
        the plan, else ``None``), or ``None`` if unsized. Never raises."""
        return self._submitter.memory_check()

    def get_function_name(self, method_object: Callable[..., Any]) -> str:
        """
        Get the name of a function or method object.

        Args:
            method_object (function): A function or method object.

        Returns:
            str: The name of the function or method.
        """
        if callable(method_object):
            return method_object.__name__
        else:
            raise ValueError("Provided object is not a callable function or method.")

    def get_training_plan(self) -> None:
        self._summary().get_training_plan()

    def _repr_html_(self) -> str:
        """Rich HTML rendering of the current training plan for Jupyter."""
        return self._summary().repr_html()


# --- Deprecated class alias (removed in 1.0.0) ---
from tracebloc.compat.deprecation import deprecated_aliases

__getattr__, __dir__ = deprecated_aliases(
    {
        "LinkModelDataSet": "LinkModelDataset",
    }
)
