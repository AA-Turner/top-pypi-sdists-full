"""TrainingSummary — the plan-rendering surface extracted from LinkModelDataset.

Part of the LinkModelDataset decomposition. Pure verbatim move of:

- ``get_training_plan()`` — the terminal-colored plan dump, and
- ``_repr_html_()`` — the Jupyter rich-HTML rendering.

Like :class:`~tracebloc.training.submitter.ExperimentSubmitter` and
:class:`~tracebloc.training.loss.LossFunctionConfig`, this is a
**coordinator**, not a state-owning sub-object (see docs/ARCHITECTURE.md):
it holds only the facade reference and reads plan state live through the
read-through :class:`~tracebloc.training.facade_coordinator._FacadePrivates` shim at
call time. Both methods are pure reads — they never write facade state and
never call the error accumulator.
"""

from __future__ import annotations

import logging
from typing import Any, cast

from tracebloc.console.logger import say
from tracebloc.training.image_size import input_size
from tracebloc.training.plan_keys import unused_plan_keys
from tracebloc.training.shape import (  # training/'s shared category lists
    _IMAGE_CATEGORIES,  # pyright: ignore[reportPrivateUsage]
    _TABULAR_CATEGORIES,  # pyright: ignore[reportPrivateUsage]
    _TEXT_SEQUENCE_CATEGORIES,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.training.facade_coordinator import _FacadeCoordinator  # pyright: ignore[reportPrivateUsage]
from tracebloc.utils.class_order import class_order_text
from tracebloc.utils.constants import (
    CLASSLESS_CATEGORIES,
    TABULAR_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)

# ``_IMAGE_CATEGORIES`` are the categories whose plan carries image fields
# (``data_type`` and the image augmentations). Every other category trains on
# text, tables or sequences, where those fields do nothing, so the plan does
# not show them. The category groups are
# read from ``shape.py``, which owns the shape fields, so the plan cannot
# label a category differently from the shape config it reports.


class TrainingSummary(_FacadeCoordinator):
    """Plan-rendering coordinator for :class:`LinkModelDataset`.

    Stateless: holds only the facade reference (via
    :class:`~tracebloc.training.facade_coordinator._FacadeCoordinator`). Every read
    goes through the facade at call time, so the facade can construct it
    lazily (see ``LinkModelDataset.__summary``).
    """

    def _is_image_category(self) -> bool:
        return self._f.category in _IMAGE_CATEGORIES

    def _shape_field(self) -> tuple[str, object]:
        """The shape field's label and value for the current category.

        The one switch both plan surfaces read (``get_training_plan`` and
        ``repr_html``): two hand-kept copies disagreed with ``shape.py``
        on four NLP categories.
        """
        cat = self._f.category
        shape = self._f.shape_cfg
        if cat in _IMAGE_CATEGORIES:
            return "data_shape", shape._data_shape
        if cat in _TABULAR_CATEGORIES:
            return "feature_points", shape._data_shape
        if cat in _TEXT_SEQUENCE_CATEGORIES:
            return "sequence_length", shape._data_shape
        if cat in (TIME_SERIES_FORECASTING, TIME_SERIES_CLASSIFICATION):
            return "sequence_length", shape._time_series_sequence_length
        # Tabular regression: its width is the feature count, though not settable.
        return "feature_points", shape._data_shape

    def _augmentation_lines(self) -> list[str]:
        """The augmentation block: every image field for an image category,
        only the (category-agnostic) ``shuffle`` flag otherwise."""
        aug = self._f.aug
        if not self._is_image_category():
            return [f"shuffle: {aug._shuffle}\n"]
        return [
            "\n \033[1mAugmentation Parameters\033[0m\n\n",
            f"brightness_range: {aug._brightness_range}\n",
            f"channel_shift_range: {aug._channel_shift_range}\n",
            f"cval: {aug._cval}\n",
            f"fill_mode: {aug._fill_mode}\n",
            f"height_shift_range: {aug._height_shift_range}\n",
            f"horizontal_flip: {aug._horizontal_flip}\n",
            f"rescale: {aug._rescale}\n",
            f"rotation_range: {aug._rotation_range}\n",
            f"samplewise_center: {aug._samplewise_center}\n",
            f"samplewise_std_normalization: {aug._samplewise_std_normalization}\n",
            f"shear_range: {aug._shear_range}\n",
            f"shuffle: {aug._shuffle}\n",
            f"vertical_flip: {aug._vertical_flip}\n",
            f"width_shift_range: {aug._width_shift_range}\n",
            f"zoom_range: {aug._zoom_range}\n",
        ]

    def _lora_default(self) -> str:
        """Why LoRA started on, and what each round still sends."""
        if not self._f.converted.lora:
            return ""
        from tracebloc.training.lora import LORA_DEFAULT_MIN_PARAMETERS

        return (
            f" (on by default for converted models over "
            f"{LORA_DEFAULT_MIN_PARAMETERS // 1_000_000}M parameters; "
            "each round sends the whole model)"
        )

    def _sizing_note(self, kind: str) -> str:
        """Why memory sizing chose the batch size or LoRA, as a suffix."""
        from tracebloc.training.memory_sizing import describing

        sizing = describing(self._facade)
        note = getattr(sizing, f"{kind}_note", lambda: "")()
        return f" ({note})" if note else ""

    def _sizing_read(self) -> dict[str, Any] | None:
        """What memory sizing chose: ``{outcome, lora, note}``, or ``None``."""
        from tracebloc.training.memory_sizing import describing

        sizing = describing(self._facade)
        if sizing is None:
            return None
        return {"outcome": sizing.outcome, "lora": sizing.lora, "note": sizing.note()}

    def _preprocessing_rows(self) -> list[tuple[str, object]]:
        """The preprocessing settings the category sends, for both plan surfaces.

        Named by ``PreprocessingConfig.get_available_methods()``, so a setting
        added there is shown here. ``feature_interaction`` is always listed for
        tabular classification, the task that offers it, and elsewhere once set.
        """
        cfg = self._f.preprocess_cfg
        rows: list[tuple[str, object]] = [
            (method, getattr(cfg, f"_{method}")) for method in cfg.get_available_methods()
        ]
        interaction = self._f.features._feature_interaction
        if interaction or self._f.category == TABULAR_CLASSIFICATION:
            rows.append(("feature_interaction", interaction))
        return rows

    def get_training_plan(self) -> None:
        if self._f.eligibility_passed:
            shape_label, shape_value = self._shape_field()
            data_type_line = (
                [f"data_type: {self._f.data_type}\n"]
                if self._is_image_category()
                else []
            )
            norm = self._f.converted.normalisation
            if norm is not None:
                data_type_line.append(
                    f"normalization: mean {list(norm.mean)}, std {list(norm.std)} "
                    f"(from {norm.detail})\n"
                )
            # Regression and generative categories have no classes, so the
            # class lines would print a meaningless value (#796).
            has_classes = self._f.category not in CLASSLESS_CATEGORIES
            # The published order the head must follow (backend#5686);
            # ``allClasses`` (a count per class in no index order) only when
            # the platform sent no order.
            order_text = class_order_text(self._f.class_order)
            if order_text is not None:
                all_classes_line = [f"{order_text}\n\n"]
            else:
                all_classes_line = (
                    [f"allClasses: {self._f.class_names}\n\n"] if has_classes else []
                )
            training_classes_line = (
                [f"training_classes: {self._f.training_classes}\n"]
                if has_classes
                else []
            )
            say(
                f" \033[1mTraining Description\033[0m\n\n",
                f"experiment_name: {self._f.plan._name}\n",
                f"modelName: {self._f.model_name}\n",
                f"objective: {self._f.plan._objective}\n",
                f"\n \033[1mDataset Parameters\033[0m\n\n",
                f"datasetId: {self._f.dataset_id}\n",
                f"totalDatasetSize: {self._f.total_dataset_size}\n",
                *all_classes_line,
                f"trainingDatasetSize: {self._f.training_dataset_size}\n",
                *training_classes_line,
                f"{shape_label}: {shape_value}\n",
                *data_type_line,
                f"seed: {self._f.plan._seed}\n",
                "\n \033[1mTraining Parameters\033[0m\n\n",
                f"epochs: {self._f.plan._epochs}\n",
                f"cycles: {self._f.plan._cycles}\n",
                f"batch_size: {self._f.batch_size}{self._sizing_note('batch')}\n",
                f"validation_split: {self._f.plan._validation_split}\n",
                "\n \033[1mHyperparameters\033[0m\n\n",
                f"optimizer: {self._f.plan._optimizer}\n",
                f"loss_function: {self._loss_text()}\n",
                f"learning_rate: {self._f.plan._learning_rate}\n",
                f"layers_freeze: {self._f.layers_non_trainable}\n",
                f"early_stop_callback: {self._f.callbacks_cfg._early_stop_callback}\n",
                f"reduce_lr_callback: {self._f.callbacks_cfg._reduce_lr_callback}\n",
                f"model_checkpoint_callback: {self._f.callbacks_cfg._model_checkpoint_callback}\n",
                f"terminate_on_nan_callback: {self._f.callbacks_cfg._terminate_on_nan_callback}\n",
                *self._augmentation_lines(),
            )
            self._print_category_parameters()

        else:
            say("Error: Not all Training Parameters are set properly\n", level=logging.ERROR)
            return

    def _loss_text(self) -> object:
        """The plan's loss, or why the run sends none (``unused_plan_keys``)."""
        f = self._f
        if "loss_function" in unused_plan_keys(f.category, f.framework, f.loss_function):
            return "not sent (the detection model computes its own loss)"
        return f.loss_function

    def _print_category_parameters(self) -> None:
        """Print the preprocessing, time-series and LLM/LoRA parameters the category has."""
        rows = self._preprocessing_rows()
        if rows:
            say(
                "\n \033[1mPreprocessing Parameters\033[0m\n\n",
                *[f"{name}: {value}\n" for name, value in rows],
            )
        if self._f.category == TIME_SERIES_FORECASTING:
            say(
                "\n \033[1mTime Series Parameters\033[0m\n\n",
                f"sequence_length: {self._f.shape_cfg._time_series_sequence_length}\n",
                f"forecast_horizon: {self._f.shape_cfg._forecast_horizon}\n",
                f"scaler: {self._f.shape_cfg._scaler}\n",
            )
        if self._f.category == TIME_SERIES_CLASSIFICATION:
            # No forecast_horizon — classification predicts a label per
            # sequence, not future timesteps.
            say(
                "\n \033[1mTime Series Parameters\033[0m\n\n",
                f"sequence_length: {self._f.shape_cfg._time_series_sequence_length}\n",
                f"scaler: {self._f.shape_cfg._scaler}\n",
            )
        if self._f.category in _TEXT_SEQUENCE_CATEGORIES:
            say(
                "\n \033[1mLLM Parameters\033[0m\n\n",
                f"model_id: {self._f.model_id_llm}\n",
                f"tokenizer_id: {self._f.tokenizer_id}\n",
                f"lora_enable: {self._f.lora._lora_enable}{self._lora_default()}"
                f"{self._sizing_note('lora')}\n",
                f"lora_r: {self._f.lora._lora_r}\n",
                f"lora_alpha: {self._f.lora._lora_alpha}\n",
                f"lora_dropout: {self._f.lora._lora_dropout}\n",
                f"q_lora: {self._f.lora._q_lora}\n",
            )

    def plan(self) -> dict[str, Any]:
        """JSON-serialisable read of the state ``get_training_plan`` prints."""
        text = cast("dict[str, Any]", vars(self._facade)).get("_error_text", {})
        return {
            "cycles": self._f.plan._cycles,
            "epochs": self._f.plan._epochs,
            "batch_size": self._f.batch_size,
            "sizing": self._sizing_read(),
            "input_size": input_size(self._f.category, self._f.shape_cfg._data_shape),
            "eligible": bool(self._f.eligibility_passed),
            "errors": [
                {"method": key, "message": text.get(key, "").strip()}
                for key in self._f.error_method
            ],
        }

    def repr_html(self) -> str:
        """Rich HTML rendering of the current training plan for Jupyter.

        Jupyter notebooks call ``_repr_html_`` on an object when it's the
        last expression in a cell. Returning styled HTML here gives
        notebook users a quick at-a-glance view without having to call
        ``get_training_plan()`` and read terminal-colored text.
        """
        if not self._f.eligibility_passed:
            return (
                "<div style='color:#b00;font-family:sans-serif;'>"
                "<b>LinkModelDataset</b>: "
                "Not all training parameters are set properly."
                "</div>"
            )

        sections = self._plan_html()
        self._category_html(sections)

        return (
            "<div style='font-family:sans-serif;'>"
            "<b>LinkModelDataset</b>"
            "<table style='border-collapse:collapse;margin-top:6px;'>"
            + "".join(sections)
            + "</table></div>"
        )

    def _plan_html(self) -> list[str]:
        """The description, dataset, training and hyperparameter sections."""
        shape_label, shape_value = self._shape_field()

        sections: list[str] = []
        sections.append(
            _html_section(
                "Training Description",
                [
                    ("experiment_name", self._f.plan._name),
                    ("modelName", self._f.model_name),
                    ("objective", self._f.plan._objective),
                ],
            )
        )
        sections.append(
            _html_section(
                "Dataset",
                [
                    ("datasetId", self._f.dataset_id),
                    ("totalDatasetSize", self._f.total_dataset_size),
                    ("trainingDatasetSize", self._f.training_dataset_size),
                    (shape_label, shape_value),
                    *(
                        [("data_type", self._f.data_type)]
                        if self._is_image_category()
                        else []
                    ),
                    ("seed", self._f.plan._seed),
                ],
            )
        )
        sections.append(
            _html_section(
                "Training",
                [
                    ("epochs", self._f.plan._epochs),
                    ("cycles", self._f.plan._cycles),
                    ("batch_size", f"{self._f.batch_size}{self._sizing_note('batch')}"),
                    ("validation_split", self._f.plan._validation_split),
                ],
            )
        )
        sections.append(
            _html_section(
                "Hyperparameters",
                [
                    ("optimizer", self._f.plan._optimizer),
                    ("loss_function", self._loss_text()),
                    ("learning_rate", self._f.plan._learning_rate),
                    ("layers_freeze", self._f.layers_non_trainable),
                ],
            )
        )
        return sections

    def _category_html(self, sections: list[str]) -> None:
        """Append the preprocessing, time-series and LLM/LoRA sections the category has."""
        rows = self._preprocessing_rows()
        if rows:
            sections.append(_html_section("Preprocessing", rows))
        if self._f.category == TIME_SERIES_FORECASTING:
            sections.append(
                _html_section(
                    "Time Series",
                    [
                        (
                            "sequence_length",
                            self._f.shape_cfg._time_series_sequence_length,
                        ),
                        ("forecast_horizon", self._f.shape_cfg._forecast_horizon),
                        ("scaler", self._f.shape_cfg._scaler),
                    ],
                )
            )
        if self._f.category == TIME_SERIES_CLASSIFICATION:
            # No forecast_horizon — classification predicts a label per
            # sequence, not future timesteps.
            sections.append(
                _html_section(
                    "Time Series",
                    [
                        (
                            "sequence_length",
                            self._f.shape_cfg._time_series_sequence_length,
                        ),
                        ("scaler", self._f.shape_cfg._scaler),
                    ],
                )
            )
        if self._f.category in _TEXT_SEQUENCE_CATEGORIES:
            sections.append(
                _html_section(
                    "LLM / LoRA",
                    [
                        ("model_id", self._f.model_id_llm),
                        ("tokenizer_id", self._f.tokenizer_id),
                        (
                            "lora_enable",
                            f"{self._f.lora._lora_enable}{self._sizing_note('lora')}",
                        ),
                        ("lora_r", self._f.lora._lora_r),
                        ("lora_alpha", self._f.lora._lora_alpha),
                        ("lora_dropout", self._f.lora._lora_dropout),
                        ("q_lora", self._f.lora._q_lora),
                    ],
                )
            )


def _html_section(title: str, rows: list[tuple[str, object]]) -> str:
    from html import escape as e

    body = "".join(
        f"<tr><td style='padding:2px 12px 2px 0;color:#555;'>{e(k)}</td>"
        f"<td style='padding:2px 0;font-family:monospace;'>{e(str(v))}</td></tr>"
        for k, v in rows
    )
    return (
        f"<tr><th colspan='2' style='text-align:left;padding:8px 0 4px;"
        f"border-bottom:1px solid #ddd;'>{e(title)}</th></tr>{body}"
    )
