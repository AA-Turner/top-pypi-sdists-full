"""Recognising torchvision and timm weights by their key names and shapes.

Each candidate model is built with its parameters on the meta device, so
matching allocates nothing, and weights are read as a SafeTensors header or
with ``weights_only``, so no pickled code runs. The keys whose shapes change
with the class count are the head; everything else must match exactly.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import json
import keyword
import struct
import warnings
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterable, Mapping, cast

from tracebloc.convert.literals import as_source
from tracebloc.utils.constants import TaskCategory

if TYPE_CHECKING:
    import torch

#: torchvision's model modules and the one task each serves.
TORCHVISION_TASKS = {
    "torchvision.models": TaskCategory.IMAGE_CLASSIFICATION,
    "torchvision.models.detection": TaskCategory.OBJECT_DETECTION,
    "torchvision.models.segmentation": TaskCategory.SEMANTIC_SEGMENTATION,
}
#: The two class counts a candidate is built with. The keys whose shapes differ
#: between them are its head, and each head shape is linear in the count.
PROBE_COUNTS = (3, 5)
#: The builders that switch ``transform_input`` on for torchvision's published
#: weights and leave it off otherwise; the weights do not record it.
INPUT_TRANSFORM = ("googlenet", "inception_v3")
#: Module attributes that change no output: the size a model was built for,
#: which its input size carries, and what only sets the initial weights.
_RECORDS = {"img_size", "grid_size", "num_patches", "feature_size", "init_values"}
_NBT = ".num_batches_tracked"

Shapes = Mapping[str, tuple[int, ...]]
#: ``(state, head keys, class count)``: the candidate the weights fit, and how.
FitResult = tuple[dict[str, Any], tuple[str, ...], int]


def _torch_load(path: Path) -> Any:
    """``torch.load`` with ``weights_only``; ``None`` when the file needs more.

    The shared allowlist admits ``argparse.Namespace``: timm's training script
    saves its arguments beside the weights.
    """
    import torch

    from tracebloc.utils.torch_safe_globals import safe_globals

    try:
        with torch.serialization.safe_globals(safe_globals()):
            return torch.load(path, map_location="cpu", weights_only=True)
    except Exception:  # noqa: BLE001 - torch reads a file that is no checkpoint with any error
        return None


def _unwrap(state: Any) -> dict[str, Any]:
    from tracebloc.utils.weight_loaders import extract_torch_state_dict

    if not isinstance(state, dict):
        return {}
    return cast("dict[str, Any]", extract_torch_state_dict(state))


def read_shapes(path: Path) -> tuple[dict[str, tuple[int, ...]], str | None]:
    """The weights' shapes, and the timm model name the checkpoint declares."""
    if path.suffix.lower() == ".safetensors":
        with path.open("rb") as handle:
            (length,) = struct.unpack("<Q", handle.read(8))
            if length > path.stat().st_size:
                raise ValueError(
                    f"{path.name}: the safetensors header length is garbled"
                )
            parsed: object = json.loads(handle.read(length))
        if not isinstance(parsed, dict):
            raise ValueError(f"{path.name}: the safetensors header is not an object")
        header = cast("dict[str, object]", parsed)  # a JSON object: str keys
        header.pop("__metadata__", None)
        shapes: dict[str, tuple[int, ...]] = {}
        for key, entry in header.items():
            fields = cast("dict[str, object]", entry) if isinstance(entry, dict) else {}
            shape = fields.get("shape")
            dims = cast("list[object]", shape) if isinstance(shape, list) else None
            if dims is None or not all(
                isinstance(n, int) and not isinstance(n, bool) for n in dims
            ):
                raise ValueError(f"{path.name}: {key!r} has no tensor shape")
            shapes[key] = tuple(cast("list[int]", dims))
        return _unwrap(shapes), None
    loaded = _torch_load(path)
    arch = cast("dict[str, object]", loaded).get("arch") if isinstance(loaded, dict) else None
    state = _unwrap(loaded)
    shapes = {k: tuple(v.shape) for k, v in state.items() if hasattr(v, "shape")}
    return shapes, arch if isinstance(arch, str) else None


def read_tensors(path: Path) -> dict[str, Any]:
    """The weights' tensors, unwrapped, with a wrapper's prefix stripped."""
    if path.suffix.lower() == ".safetensors":
        from safetensors.torch import load_file  # pyright: ignore[reportUnknownVariableType]

        return _unwrap(load_file(str(path)))
    state = _unwrap(_torch_load(path))
    return {key: value for key, value in state.items() if hasattr(value, "shape")}


# --- building candidates ----------------------------------------------------


def _freeze_batch_norms(module: "torch.nn.Module") -> None:
    """Swap each BatchNorm2d under ``module`` for a FrozenBatchNorm2d.

    torchvision builds a pretrained detector's backbone with frozen norms,
    which save no ``num_batches_tracked``.
    """
    import torch
    from torchvision.ops.misc import FrozenBatchNorm2d  # pyright: ignore[reportMissingTypeStubs]

    for name, child in module.named_children():
        if isinstance(child, torch.nn.BatchNorm2d):
            setattr(module, name, FrozenBatchNorm2d(child.num_features, child.eps))
        else:
            _freeze_batch_norms(child)


def _construct(state: Mapping[str, Any], classes: int) -> Any:
    """The model ``state`` names, for ``classes`` classes: what ``MyModel`` calls."""
    if state["library"] == "timm":
        import timm

        kwargs = dict(state["kwargs"])
        if state["swiglu"]:
            import torch
            from timm.layers import SwiGLUPacked  # pyright: ignore[reportPrivateImportUsage]

            kwargs.update(mlp_layer=SwiGLUPacked, act_layer=torch.nn.SiLU)
        return timm.create_model(
            state["name"], pretrained=False, num_classes=classes, **kwargs
        )
    import torchvision  # pyright: ignore[reportMissingTypeStubs]

    builder = torchvision.models.get_model_builder(state["name"])
    model = builder(**state["kwargs"], num_classes=classes + state["offset"])
    if state["frozen"] is not None:
        _freeze_batch_norms(model.get_submodule(state["frozen"]))
    return model


def _on_meta(build: Callable[[], Any]) -> Any:
    """Run ``build`` with its parameters on the meta device.

    A builder that computes its widths with tensors (torchvision's RegNets)
    fails on a meta default device, so it runs again moving only each new
    parameter to meta.
    """
    import torch

    register = torch.nn.Module.register_parameter
    try:
        with torch.device("meta"):
            return build()
    except (NotImplementedError, RuntimeError):
        pass

    def to_meta(module: Any, name: str, param: Any) -> None:
        if param is not None:
            param = torch.nn.Parameter(param.to("meta"), param.requires_grad)
        register(module, name, param)

    torch.nn.Module.register_parameter = to_meta  # type: ignore[method-assign,assignment]
    try:
        return build()
    finally:
        torch.nn.Module.register_parameter = register  # type: ignore[method-assign]


@functools.lru_cache(maxsize=None)
def _probe(key: str, classes: int) -> tuple[tuple[str, tuple[int, ...]], ...]:
    model = _on_meta(lambda: _construct(json.loads(key), classes))
    return tuple((k, tuple(v.shape)) for k, v in model.state_dict().items())


def _shapes(state: Mapping[str, Any], classes: int) -> dict[str, tuple[int, ...]]:
    """The candidate's shapes for ``classes`` classes, built once per process."""
    names = ("library", "name", "kwargs", "offset", "frozen", "swiglu")
    key = json.dumps({name: state[name] for name in names}, sort_keys=True)
    return dict(_probe(key, classes))


def _tracked(shapes: Shapes) -> dict[str, tuple[int, ...]]:
    return {key: shape for key, shape in shapes.items() if not key.endswith(_NBT)}


def frozen_prefix(built: Shapes, weights: Shapes) -> str | None:
    """The submodule whose norms the weights saved frozen; ``""`` is the model.

    ``None`` when every norm tracked its batches, and ``"?"`` when no one
    submodule holds exactly the frozen ones.
    """
    norms = [key[: -len(_NBT)] for key in built if key.endswith(_NBT)]
    frozen = [name for name in norms if name + _NBT not in weights]
    if not frozen:
        return None
    common: list[str] = []
    for level in zip(*(name.split(".")[:-1] for name in frozen), strict=False):
        if len(set(level)) != 1:
            break
        common.append(level[0])
    prefix = ".".join(common)
    inside = [name for name in norms if not prefix or name.startswith(prefix + ".")]
    return prefix if inside == frozen else "?"


def _count(low: tuple[int, ...], high: tuple[int, ...], given: tuple[int, ...]) -> int:
    """The class count at which a head shape, linear in it, is ``given``; else 0."""
    if len(given) != len(low):
        return 0
    (n_low, n_high), counts = PROBE_COUNTS, set[int]()
    for at_low, at_high, at_given in zip(low, high, given, strict=False):
        slope, uneven = divmod(at_high - at_low, n_high - n_low)
        if uneven or (not slope and at_given != at_low):
            return 0
        if slope:
            count, remainder = divmod(at_given - (at_low - slope * n_low), slope)
            if remainder or count < 1:
                return 0
            counts.add(count)
    return counts.pop() if len(counts) == 1 else 0


def match_head(state: Mapping[str, Any], weights: Shapes) -> tuple[tuple[str, ...], int] | None:
    """``(head keys, class count)`` at which the weights fit ``state``.

    Every key outside the head matches by name and shape, and every head key
    fits one whole class count, or the head is absent: a bare backbone, count 0.
    """
    low, high = (_tracked(_shapes(state, n)) for n in PROBE_COUNTS)
    head = tuple(sorted(key for key in low if low[key] != high[key]))
    body = {key: shape for key, shape in low.items() if key not in head}
    given = _tracked(weights)
    if given == body:
        return (head, 0) if head else None
    if set(given) != set(low) or any(given[key] != body[key] for key in body):
        return None
    counts = {_count(low[key], high[key], given[key]) for key in head}
    return (head, counts.pop()) if len(counts) == 1 and 0 not in counts else None


# --- recognising ------------------------------------------------------------


def _candidate(library: str, name: str, **fields: Any) -> dict[str, Any]:
    state: dict[str, Any] = dict(
        library=library, name=name, module=None, kwargs={}, offset=0, notes=[]
    )
    state.update(frozen=None, swiglu=False, task=TaskCategory.IMAGE_CLASSIFICATION)
    return {**state, **fields}


def torchvision_candidates(weights: Shapes) -> Iterable[dict[str, Any]]:
    import torchvision  # pyright: ignore[reportMissingTypeStubs]

    aux = any(key.startswith("aux_classifier.") for key in weights)
    for module, task in TORCHVISION_TASKS.items():
        kwargs: dict[str, Any] = {"weights": None}
        if task is not TaskCategory.IMAGE_CLASSIFICATION:
            kwargs["weights_backbone"] = None
        if task is TaskCategory.SEMANTIC_SEGMENTATION and aux:
            kwargs["aux_loss"] = True
        offset = int(task is TaskCategory.OBJECT_DETECTION)
        for name in torchvision.models.list_models(importlib.import_module(module)):
            fields: dict[str, Any] = dict(
                module=module, task=task, kwargs=kwargs, offset=offset
            )
            if name in INPUT_TRANSFORM:
                fields["kwargs"] = {**kwargs, "transform_input": True}
                fields["notes"] = [
                    "built with transform_input=True, as torchvision's published "
                    f"{name} weights need; the weights do not say if yours were "
                    "trained without it"
                ]
            yield _candidate("torchvision", name, **fields)


def timm_candidate(name: str, kwargs: Mapping[str, Any], weights: Shapes) -> dict[str, Any]:
    """A timm candidate. A packed SwiGLU MLP shows as ``fc1`` twice ``fc2``'s width."""
    fc1 = weights.get("blocks.0.mlp.fc1.weight")
    fc2 = weights.get("blocks.0.mlp.fc2.weight")
    swiglu = bool(fc1 and fc2 and fc1[0] == 2 * fc2[-1])
    return _candidate("timm", name, kwargs=dict(kwargs), swiglu=swiglu)


def timm_model_args(name: str, model_args: Mapping[Any, Any]) -> dict[str, Any] | None:
    """The architecture arguments of a timm config; ``None`` when it names no model.

    ``create_model``'s own loading options and ``num_classes`` are dropped, as the
    model file sets them, and a key that is not a Python name refuses the config:
    the arguments are written into the model file.
    """
    import timm

    if not timm.is_model(name) or not all(
        isinstance(key, str) and key.isidentifier() and not keyword.iskeyword(key)
        for key in model_args
    ):
        return None
    own = {*inspect.signature(timm.create_model).parameters, "num_classes"}
    return {key: value for key, value in model_args.items() if key not in own}


def _listed(value: Any) -> list[str]:
    if isinstance(value, (list, tuple)):
        return list(cast("Iterable[str]", value))
    return [value] if value else []


def timm_candidates(weights: Shapes, arch: str | None) -> Iterable[dict[str, Any]]:
    """The timm model the weights name, else those holding their stem and head keys."""
    import timm

    known = timm.list_models()
    for name in [arch] if arch in known else known:
        cfg = timm.models.get_pretrained_cfg(name)
        ends = [*_listed(cfg.first_conv), *_listed(cfg.classifier)] if cfg else []
        if name == arch or (ends and all(end + ".weight" in weights for end in ends)):
            yield timm_candidate(name, {}, weights)


def _plain(value: Any) -> Any:
    """A module attribute as a value two builds can compare."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in cast("Iterable[Any]", value)]
    return getattr(value, "__qualname__", type(value).__qualname__)


def _computation(state: Mapping[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    """Each module's name, type and settings: what the model does with its weights."""
    model = _on_meta(lambda: _construct(state, PROBE_COUNTS[0]))
    return [
        (
            name,
            type(module).__qualname__,
            {
                key: _plain(value)
                for key, value in cast("dict[str, Any]", vars(module)).items()
                if not key.startswith("_") and key not in _RECORDS
            },
        )
        for name, module in model.named_modules()
    ]


def fit(candidates: Iterable[dict[str, Any]], weights: Shapes) -> FitResult | None:
    """``(state, head keys, class count)`` for the first candidate the weights fit.

    The report names any other that fits and computes the same. One that
    computes differently would change the predictions, so the fit is refused
    until the checkpoint names its model.
    """
    fits: list[FitResult] = []
    given = set(_tracked(weights))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for state in candidates:
            try:
                built = _shapes(state, PROBE_COUNTS[0])
                if not given <= set(_tracked(built)):
                    continue
                if state["task"] is TaskCategory.OBJECT_DETECTION:
                    state["frozen"] = frozen_prefix(built, weights)
                found = match_head(state, weights) if state["frozen"] != "?" else None
            except (TypeError, ValueError, RuntimeError, NotImplementedError):
                continue
            if found:
                fits.append((state, *found))
        if len(fits) > 1:
            first, *others = (_computation(state) for state, *_ in fits)
            if any(other != first for other in others):
                raise _ambiguous([state["name"] for state, *_ in fits])
    if not fits:
        return None
    others = ", ".join(other["name"] for other, *_ in fits[1:])
    if others:
        fits[0][0]["notes"].append(f"the weights fit {others} as well")
    return fits[0]


def _ambiguous(names: list[str]) -> Exception:
    from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause

    return ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"the weights fit {', '.join(names)}, which compute differently; name the "
        "one they were trained with: torch.save({'arch': '<name>', 'state_dict': "
        "model.state_dict()}, 'model.pth'), and upload that file",
    )


def match(weights: Shapes, arch: str | None) -> FitResult | None:
    """The model the weights fit: the one the checkpoint names, else by their shapes.

    torchvision goes before timm, whose models of the same name compute the same.
    """
    name = (arch or "").split(".")[0]  # timm's scripts save a pretrained tag with it
    found: FitResult | None = None
    if name:
        named = (s for s in torchvision_candidates(weights) if s["name"] == name)
        found = fit(named, weights)
    if name and not found:
        import timm

        if name in timm.list_models():
            found = fit(timm_candidates(weights, name), weights)
    found = found or fit(torchvision_candidates(weights), weights)
    return found or fit(timm_candidates(weights, name), weights)


def predicts_more_than_boxes(state: Mapping[str, Any]) -> bool:
    """Whether a torchvision detector's heads also predict masks or keypoints."""
    model = _on_meta(lambda: _construct(state, PROBE_COUNTS[0]))
    heads = getattr(model, "roi_heads", None)
    return heads is not None and (heads.has_mask() or heads.has_keypoint())


def write_weights(
    state: Mapping[str, Any], classes: int, given: Path, target: Path
) -> tuple[str, ...]:
    """Write the weights for ``classes`` to ``target``; return the head keys reset.

    Every key outside the head keeps the checkpoint's tensor, as does a head
    already that wide. A resized head starts from its layers' own initialisation.
    """
    import torch
    from safetensors.torch import save_file  # pyright: ignore[reportUnknownVariableType]

    tensors = read_tensors(given)
    model = _on_meta(lambda: _construct(state, classes))
    shapes = {key: tuple(value.shape) for key, value in model.state_dict().items()}
    fresh = tuple(
        key
        for key in state["head"]
        if key not in tensors or tuple(tensors[key].shape) != shapes[key]
    )
    torch.manual_seed(0)  # pyright: ignore[reportUnknownMemberType]
    for owner in sorted({key.rsplit(".", 1)[0] for key in fresh}):
        layer = model.get_submodule(owner)
        layer.to_empty(device="cpu", recurse=False)
        layer.reset_parameters()
    built, out = model.state_dict(), dict[str, Any]()
    for key, shape in shapes.items():
        if key in fresh:
            out[key] = built[key].detach()
        elif key in tensors:
            out[key] = tensors[key]
        else:  # a norm's batch count, which the checkpoint did not save
            out[key] = torch.zeros(shape, dtype=torch.long)
    save_file({key: value.contiguous() for key, value in out.items()}, str(target))
    return fresh


def model_source(state: Mapping[str, Any]) -> str:
    """The model file: ``_construct``'s calls, with every download switched off."""
    args = [f"{key}={as_source(value)!r}" for key, value in state["kwargs"].items()]
    if state["library"] == "timm":
        args[:0] = [
            repr(state["name"]),
            "pretrained=False",
            "num_classes=output_classes",
        ]
        imports = "import timm\n"
        if state["swiglu"]:
            imports += "import torch\nfrom timm.layers import SwiGLUPacked\n"
            args += ["mlp_layer=SwiGLUPacked", "act_layer=torch.nn.SiLU"]
        call = f"timm.create_model({', '.join(args)})"
        return f"{imports}\n\ndef MyModel():\n    return {call}\n"
    args.append(f"num_classes=output_classes{' + 1' if state['offset'] else ''}")
    body = f"    model = {state['module']}.{state['name']}({', '.join(args)})\n"
    helper = ""
    if state["frozen"] is not None:
        helper = "\n\n" + inspect.getsource(_freeze_batch_norms)
        body += f"    _freeze_batch_norms(model.get_submodule({state['frozen']!r}))\n"
    return f"import torchvision\n{helper}\n\ndef MyModel():\n{body}    return model\n"
