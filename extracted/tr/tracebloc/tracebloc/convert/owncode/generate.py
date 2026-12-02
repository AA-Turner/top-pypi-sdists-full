"""The generated entry file: a zero-argument ``MyModel`` around the peer's class.

The peer's class is never edited. ``MyModel`` builds it with the values the
converter found and, where needed, adds a forward adapter that picks the
task's output, or resizes the final layer when the constructor takes no class
count. The header values ``output_classes`` and ``image_size`` are the module
names the package writer puts at the top of this file.
"""

from __future__ import annotations

import ast
import pprint
from typing import Any, Mapping

from tracebloc.convert.interfaces import (
    Provenance,
    SourcedValue,
    UseCaseTask,
    ValueSource,
)
from tracebloc.convert.outputs import OUTPUT_ADAPTER
from tracebloc.utils.constants import Framework, TaskCategory
from tracebloc.validation.header_rules import NO_OUTPUT_CLASSES, SELF_SUPERVISED_NLP
from tracebloc.validation.header_rules import SHAPE_VALUES
from tracebloc.validation.header_rules import required_values


#: The generated file that defines ``MyModel``.
ENTRY_FILE = "my_model.py"

#: How many inputs the platform gives a model's forward, by task.
TWO_INPUT_TASKS = (
    TaskCategory.OBJECT_DETECTION,
    *(
        category
        for category in SHAPE_VALUES["sequence_length"]
        if category
        not in (
            TaskCategory.TIME_SERIES_FORECASTING,
            TaskCategory.TIME_SERIES_CLASSIFICATION,
        )
    ),
)

#: Defaults for header values neither the model nor the dataset gave.
DEFAULTS = {
    "image_size": 224,
    "sequence_length": 128,
    "forecast_horizon": 1,
    "batch_size": 16,
}

_ADAPTER = """

def {adapter}(output):
    if isinstance(output, dict):
        for key in ("logits", "out"):
            if key in output:
                return output[key]
        return next(iter(output.values()))
    if hasattr(output, "logits"):
        return output.logits
    if isinstance(output, (tuple, list)):
{pick}        return output[0]
    return output
"""

_PICK = """        for item in output:
            if isinstance(item, torch.Tensor) and item.dim() > 1:
                if item.shape[{axis}] == output_classes:
                    return item
"""

#: Tasks whose output holds the classes on axis 1 (``(N, C, H, W)``); every
#: other task's output holds them on its last axis.
CHANNEL_FIRST = (TaskCategory.SEMANTIC_SEGMENTATION, TaskCategory.KEYPOINT_DETECTION)

_RESIZE = """

def _resize_head(model, path, trained, classes):
    layer = model.get_submodule(path)
    if not isinstance(layer, torch.nn.Linear) or layer.out_features != trained:
        raise ValueError(f"{path} is not the {trained}-class linear head")
    parent, _, child = path.rpartition(".")
    owner = model.get_submodule(parent) if parent else model
    owner.add_module(
        child, torch.nn.Linear(layer.in_features, classes, bias=layer.bias is not None)
    )
"""


def has_output_classes(category: TaskCategory) -> bool:
    return category not in NO_OUTPUT_CLASSES


def forward_inputs(category: TaskCategory) -> int:
    return 2 if category in TWO_INPUT_TASKS else 1


def returns_structure(forward: ast.FunctionDef | None) -> bool:
    """Whether ``forward`` may return a tuple, a dict or an output object."""
    if forward is None:
        return True
    for node in ast.walk(forward):
        if isinstance(node, ast.Return) and node.value is not None:
            value = node.value
            if isinstance(value, (ast.Tuple, ast.List, ast.Dict)):
                return True
            if isinstance(value, ast.Call):
                func = value.func
                name = (
                    func.attr
                    if isinstance(func, ast.Attribute)
                    else getattr(func, "id", "")
                )
                if name.endswith("Output") or name == "dict":
                    return True
    return False


def call_text(arguments: Mapping[str, Any], class_count: str | None) -> str:
    parts = [
        f"{name}={value!r}" for name, value in arguments.items() if name != class_count
    ]
    if class_count:
        parts.append(f"{class_count}=output_classes")
    return ", ".join(parts)


def entry_source(
    *,
    imports: list[str],
    class_name: str,
    construct: str,
    adapter: bool,
    resize: tuple[str, int] | None,
    category: TaskCategory,
    preamble: str = "",
) -> str:
    """The entry file's source, the header aside. ``resize`` is the head's
    module path and the class count it was trained for, when it is replaced."""
    axis = "1" if category in CHANNEL_FIRST else "-1"
    pick = _PICK.replace("{axis}", axis) if has_output_classes(category) else ""
    uses_torch = resize is not None or (adapter and bool(pick))
    lines = (["import torch"] if uses_torch else []) + imports
    text = "\n".join(lines) + "\n"
    if preamble:
        text += f"\n{preamble}\n"
    if adapter:
        text += _ADAPTER.replace("{pick}", pick).replace("{adapter}", OUTPUT_ADAPTER)
    call = ""
    if resize is not None:
        text += _RESIZE
        call = f"_resize_head({{}}, {resize[0]!r}, {resize[1]}, output_classes)"
    if adapter:
        resize_line = "\n        " + call.format("self") if call else ""
        text += (
            f"\n\nclass MyModel({class_name}):\n"
            "    def __init__(self):\n"
            f"        super().__init__({construct}){resize_line}\n\n"
            "    def forward(self, *args, **kwargs):\n"
            f"        return {OUTPUT_ADAPTER}(super().forward(*args, **kwargs))\n"
        )
    elif call:
        text += (
            "\n\ndef MyModel():\n"
            f"    model = {class_name}({construct})\n"
            f"    {call.format('model')}\n"
            "    return model\n"
        )
    else:
        text += f"\n\ndef MyModel():\n    return {class_name}({construct})\n"
    return text


def config_literal(config: Mapping[str, Any]) -> str:
    return "CONFIG = " + pprint.pformat(dict(config), sort_dicts=False, width=88)


def header(
    task: UseCaseTask,
    found: Mapping[str, SourcedValue],
) -> dict[str, SourcedValue]:
    """The header values today's format needs for this task, each with its source."""
    category = TaskCategory(task.category)
    origin = Provenance(ValueSource.DATASET, "use case")
    values: dict[str, SourcedValue] = {
        "framework": SourcedValue(
            Framework.PYTORCH, Provenance(ValueSource.MODEL, "a torch.nn.Module")
        ),
        "category": SourcedValue(category, origin),
    }
    for name in required_values(Framework.PYTORCH, category):
        if name in task.counts:
            values[name] = SourcedValue(task.counts[name], origin)
        elif name in found:
            values[name] = found[name]
        elif name in DEFAULTS:
            values[name] = SourcedValue(DEFAULTS[name], Provenance(ValueSource.DEFAULT))
    return values


def is_self_supervised(category: TaskCategory) -> bool:
    return category in SELF_SUPERVISED_NLP
