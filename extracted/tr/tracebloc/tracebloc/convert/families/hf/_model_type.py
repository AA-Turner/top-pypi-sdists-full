"""A Hugging Face folder's ``model_type``: its config's, or its architecture's.

ProtBERT's config.json names ``BertForMaskedLM`` and no ``model_type``;
transformers' own mappings give the model type of an architecture.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause

CONFIG_FILE = "config.json"
AUTO_PACKAGE = "transformers.models.auto"


def mapping_names(value: Any) -> tuple[str, ...]:
    """A mapping's class names for one ``model_type``: one name or several."""
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (tuple, list)):
        return tuple(cast("Iterable[str]", value))  # a mapping's names are str
    return ()


def auto_mapping(name: str) -> Mapping[str, Any]:
    return getattr(importlib.import_module(f"{AUTO_PACKAGE}.modeling_auto"), name, {})


def _architecture_model_type(folder: Path, architecture: str) -> str:
    """The ``model_type`` transformers' mappings give ``architecture``; refused
    when they give none, or several the class's own config does not settle."""
    import transformers

    modeling = importlib.import_module(f"{AUTO_PACKAGE}.modeling_auto")
    found = {
        model_type
        for name in vars(modeling)
        if name.endswith("_MAPPING_NAMES")
        for model_type, classes in auto_mapping(name).items()
        if architecture in mapping_names(classes)
    }
    if len(found) > 1:
        try:
            own = getattr(transformers, architecture).config_class.model_type
        except Exception:  # noqa: BLE001 - a class that cannot load settles nothing
            own = None
        found = {own} if own in found else found
    if len(found) == 1:
        return found.pop()
    named = f"several, {', '.join(sorted(found))}" if found else "none"
    raise ConversionRefusedError(
        RefusalCause.NO_TASK_CLASS,
        f"{folder.name}'s {CONFIG_FILE} declares no model_type, and transformers "
        f"{transformers.__version__} gives its architecture {architecture} {named}; "
        f"add the model_type it was saved with to {CONFIG_FILE}",
    )


def model_type_of(folder: Path, config: Any) -> str | None:
    """The config's ``model_type``, or its architecture's; ``None`` when the
    folder is not a transformers model or ships its own code."""
    if not isinstance(config, dict):
        return None
    read = cast("dict[str, Any]", config)  # a parsed config.json: str keys
    model_type = read.get("model_type")
    if isinstance(model_type, str):
        return model_type
    architectures = mapping_names(read.get("architectures"))
    if "auto_map" in read or not architectures:
        return None
    from tracebloc.compat.frameworks import require_module

    require_module("transformers", "converting a Hugging Face model")
    return _architecture_model_type(folder, architectures[0])
