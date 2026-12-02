"""Vision models: torchvision and timm, pathology encoders among them.

A timm folder is recognised by its ``config.json`` ``architecture``; any other
checkpoint by its weights' key names and shapes (:mod:`._matching`). Pathology
encoders published as timm folders (UNI, UNI2-h, Virchow, Virchow2, H-optimus,
Prov-GigaPath) carry their own normalisation in that config; their licence is
recorded here and judged by the licence hook.
"""

from __future__ import annotations

import json
import re
import struct
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from tracebloc.convert.families.vision._matching import (
    FitResult,
    fit,
    model_source,
    predicts_more_than_boxes,
    read_shapes,
    timm_candidate,
    timm_candidates,
    timm_model_args,
    torchvision_candidates,
    write_weights,
)
from tracebloc.convert.interfaces import ComparedOutput, ConversionInput, Proof
from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.interfaces import GeneratedFile, GeneratedPackage, Recognition
from tracebloc.convert.interfaces import Provenance, SourcedValue, ValueSource
from tracebloc.convert.interfaces import UseCaseTask
from tracebloc.utils.constants import TORCHVISION_DETECTION, Framework, TaskCategory
from tracebloc.validation.header_rules import SHAPE_VALUES

#: What the engine normalises with when a run names nothing else.
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
DEFAULT_IMAGE_SIZE = 224
DEFAULT_BATCH_SIZE = 16

TIMM_CONFIG = "config.json"
HF_PREPROCESSOR = "preprocessor_config.json"
WEIGHT_SUFFIXES = (".safetensors", ".pth", ".pt", ".bin", ".ckpt")
#: The weights files a hub folder names, preferred in this order.
FOLDER_WEIGHTS = ("model.safetensors", "pytorch_model.bin")
#: The tasks whose input is an image: those whose header reads ``image_size``.
IMAGE_TASKS = frozenset(SHAPE_VALUES["image_size"])
_DEFAULT = Provenance(ValueSource.DEFAULT, "default")
#: ``(state, head keys, class count, values)`` for a recognised model.
Found = tuple[dict[str, Any], tuple[str, ...], int, dict[str, SourcedValue]]


def _sourced(value: Any, detail: str, verified: bool = False) -> SourcedValue:
    return SourcedValue(value, Provenance(ValueSource.MODEL, detail, verified))


def _side(size: object) -> int | None:
    """One side in pixels, from a timm ``input_size`` or a Hugging Face size."""
    if isinstance(size, (list, tuple)) and size:
        size = cast("list[object] | tuple[object, ...]", size)[-1]
    if isinstance(size, Mapping):
        sizes = cast("Mapping[str, object]", size)  # a parsed JSON object: str keys
        size = sizes.get("height", sizes.get("shortest_edge"))
    return size if isinstance(size, int) and size > 0 else None


def _image_values(mean: Any, std: Any, side: Any, detail: str) -> dict[str, SourcedValue]:
    """Normalisation and input side from one declaration; ImageNet's otherwise."""
    declared = mean is not None and std is not None

    def pick(value: Any, default: Any) -> SourcedValue:
        return _sourced(value, detail) if value else SourcedValue(default, _DEFAULT)

    means, stds = cast("Iterable[Any]", mean), cast("Iterable[Any]", std)
    return {
        "normalization_mean": pick(declared and tuple(means), IMAGENET_MEAN),
        "normalization_std": pick(declared and tuple(stds), IMAGENET_STD),
        "image_size": pick(_side(side), DEFAULT_IMAGE_SIZE),
    }


def _json(path: Path) -> dict[str, Any]:
    loaded = json.loads(path.read_text()) if path.is_file() else None
    return cast("dict[str, Any]", loaded) if isinstance(loaded, dict) else {}


def read_normalisation(folder: Path) -> dict[str, SourcedValue]:
    """The normalisation and input size a model folder declares.

    Read from timm's ``config.json`` ``pretrained_cfg`` (``mean``, ``std``,
    ``input_size``) or a Hugging Face ``preprocessor_config.json``
    (``image_mean``, ``image_std``, ``crop_size`` or ``size``); what neither
    declares is ImageNet's, sourced as the default. Keyed
    ``normalization_mean``, ``normalization_std`` and ``image_size``.
    """
    config = _json(folder / TIMM_CONFIG)
    pretrained = config.get("pretrained_cfg")
    if isinstance(pretrained, Mapping):
        cfg = cast("Mapping[str, Any]", pretrained)  # a parsed JSON object: str keys
        model_args: Mapping[str, Any] = config.get("model_args") or {}
        side = cfg.get("input_size") or model_args.get("img_size")
        detail = f"{TIMM_CONFIG} pretrained_cfg"
        return _image_values(cfg.get("mean"), cfg.get("std"), side, detail)
    pre = _json(folder / HF_PREPROCESSOR)
    side = _side(pre.get("crop_size")) or pre.get("size")
    mean, std = pre.get("image_mean"), pre.get("image_std")
    return _image_values(mean, std, side, HF_PREPROCESSOR)


def _folder_weights(folder: Path) -> Path | None:
    for name in FOLDER_WEIGHTS:
        if (folder / name).is_file():
            return folder / name
    found = sorted(p for p in folder.iterdir() if p.suffix.lower() in WEIGHT_SUFFIXES)
    if len(found) > 1:
        names = ", ".join(p.name for p in found)
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{folder.name} holds several weights files ({names}) and none named "
            f"{' or '.join(FOLDER_WEIGHTS)}; keep the one to upload in the folder",
        )
    return found[0] if found else None


def _timm_folder(
    folder: Path, config: Mapping[str, Any], weights_path: Path | None
) -> Found | None:
    """``(state, head keys, class count, values)`` for a timm folder, else ``None``."""
    kwargs = timm_model_args(config["architecture"], config.get("model_args") or {})
    if kwargs is None:
        return None
    notes: list[str] = []
    if kwargs.get("global_pool") == "":
        kwargs["global_pool"] = "token"
        notes.append("the head reads the class token; the encoder pools nothing")
    values = read_normalisation(folder)
    pretrained: Mapping[str, Any] = config.get("pretrained_cfg") or {}
    licence = pretrained.get("license")
    if licence:
        values["licence"] = _sourced(licence, f"{TIMM_CONFIG} pretrained_cfg")
    weights = read_shapes(weights_path)[0] if weights_path else {}
    state = timm_candidate(config["architecture"], kwargs, weights)
    state["notes"] = notes
    if weights_path is None:
        return state, (), int(config.get("num_classes") or 0), values
    found = fit([state], weights)
    if not found:
        return None
    state["notes"] = notes + state["notes"]
    return *found, values


def _by_keys(weights_path: Path) -> Found | None:
    """``(state, head keys, class count, values)`` the weights' keys name."""
    weights, arch = read_shapes(weights_path)
    found: FitResult | None = None
    if weights:
        found = fit(torchvision_candidates(weights), weights)
        found = found or fit(timm_candidates(weights, arch), weights)
    if not found:
        return None
    if found[0]["library"] == "torchvision":
        detector = found[0]["task"] is TaskCategory.OBJECT_DETECTION
        if detector and predicts_more_than_boxes(found[0]):
            found[0]["task"] = None
        return *found, _image_values(None, None, None, "")
    import timm

    name = found[0]["name"]
    cfg = timm.models.get_pretrained_cfg(name)
    if cfg is None:
        return *found, _image_values(None, None, None, "")
    detail = f"timm's pretrained_cfg for {name}"
    return *found, _image_values(cfg.mean, cfg.std, cfg.input_size, detail)


class VisionFamily:
    name = "vision"

    def recognise(self, source: ConversionInput) -> Recognition | None:
        path = source.path
        if path is None or not path.exists():
            return None
        weights_path = path if path.suffix.lower() in WEIGHT_SUFFIXES else None
        found: Found | None = None
        try:  # unreadable input is not ours; refusals are not ValueErrors
            config = _json(path / TIMM_CONFIG) if path.is_dir() else {}
            if isinstance(config.get("architecture"), str):
                weights_path = _folder_weights(path)
                found = _timm_folder(path, config, weights_path)
            elif not config:  # a config here is Hugging Face's
                weights_path = _folder_weights(path) if path.is_dir() else weights_path
                found = _by_keys(weights_path) if weights_path else None
        except (OSError, ValueError, struct.error):
            return None
        if not found:
            return None
        state, head, count, values = found
        detail = "the weights' key names and shapes" if weights_path else TIMM_CONFIG
        label, verified = f"{state['library']} {state['name']}", bool(weights_path)
        values["entry_point"] = _sourced(label, detail, verified)
        if count:
            values["output_classes"] = _sourced(count, detail, verified)
        state.update(weights=weights_path, head=head, notes=tuple(state["notes"]))
        return Recognition(
            family=self.name,
            source=source,
            framework=Framework.PYTORCH,
            declared_task=state["task"] if count else None,
            values=values,
            state=state,
        )

    def build(
        self, recognition: Recognition, task: UseCaseTask, workdir: Path
    ) -> GeneratedPackage:
        state, values = recognition.state, recognition.values
        label = values["entry_point"].value
        _check_task(state, label, task.category)
        if "output_classes" in task.counts:
            dataset = Provenance(ValueSource.DATASET, "dataset", verified=True)
            classes = SourcedValue(task.counts["output_classes"], dataset)
        elif "output_classes" in values:
            classes = values["output_classes"]
        else:
            raise ConversionRefusedError(
                RefusalCause.NO_TASK_CLASS,
                f"{label} is a backbone without a head, so it names no classes; "
                "upload it with dataset_id so the use case names them",
            )
        stem = re.sub(r"\W", "_", state["name"])
        weights: Path | None = None
        fresh: tuple[str, ...] = ()
        if state["weights"] is not None:
            weights = workdir / f"{stem}_weights.safetensors"
            fresh = write_weights(state, classes.value, state["weights"], weights)
        category = Provenance(ValueSource.DATASET, "use case")
        if not task.from_use_case:
            category = Provenance(ValueSource.MODEL, "the weights' head")
        header = {
            "framework": _sourced(Framework.PYTORCH, label),
            "category": SourcedValue(task.category, category),
            "output_classes": classes,
            "image_size": values["image_size"],
            "batch_size": SourcedValue(DEFAULT_BATCH_SIZE, _DEFAULT),
        }
        if state["task"] is TaskCategory.OBJECT_DETECTION:
            header["model_type"] = _sourced(TORCHVISION_DETECTION, label)
        return GeneratedPackage(
            family=self.name,
            files=(GeneratedFile(f"{stem}.py", model_source(state)),),
            entry_file=f"{stem}.py",
            header=header,
            proof=Proof.TOLERANCE,
            compared_output=ComparedOutput.BACKBONE if fresh else ComparedOutput.MODEL,
            values={key: value for key, value in values.items() if key not in header},
            weights=weights,
            notes=state["notes"],
        )


def _check_task(state: Mapping[str, Any], label: str, category: TaskCategory) -> None:
    """Refuse, in one message, a task the backbone cannot serve."""
    if category not in IMAGE_TASKS:
        cause = RefusalCause.MODALITY
        why = f"takes images, and a {category} use case does not give images"
        instead = f"a model built for {category}"
    elif category == state["task"]:
        return
    elif state["library"] == "timm":
        cause = RefusalCause.BLOCKED_FAMILY
        why = "is a timm model, and timm trains only in image_classification use cases"
        instead = f"a torchvision or Hugging Face model for {category}"
    else:
        cause = RefusalCause.NO_TASK_CLASS
        built = state["task"] or "masks or keypoints, which no use case trains"
        why = f"is built for {built} and cannot serve a {category} use case"
        instead = f"a torchvision model built for {category}"
    raise ConversionRefusedError(cause, f"{label} {why}; bring {instead}")


FAMILY = VisionFamily()
