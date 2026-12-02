"""The output comparison of the acceptance check, and its tolerances.

The generated model and the original are run on one fixed random probe the
task's model takes, in eval mode, on CPU. An exact proof needs every output
bit for bit; a tolerance proof needs each within its input kind's tolerance.
With a fresh head, the backbone's output is compared instead.

Stdlib and ``tracebloc`` core at import; torch is imported by the functions.
"""

from __future__ import annotations

import inspect
import json
import struct
import sys
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence, cast

from tracebloc.convert.interfaces import (
    CheckFinding,
    ComparedOutput,
    ConverterWiringError,
    Family,
    GeneratedPackage,
    Proof,
)
from tracebloc.convert.package import SEED_EXCLUDED_PREFIXES, WrittenPackage
from tracebloc.utils.constants import Framework, TaskCategory
from tracebloc.utils.errors import format_exception
from tracebloc.validation.header_rules import SHAPE_VALUES

#: The probe's batch, and its sequence length's ceiling.
PROBE_BATCH = 2
PROBE_TOKENS = 16
#: The random state every forward on the probe starts from.
PROBE_SEED = 4321

IMAGE_TASKS = frozenset(SHAPE_VALUES["image_size"])
FEATURE_TASKS = frozenset(SHAPE_VALUES["num_feature_points"]) - IMAGE_TASKS
TEXT_TASKS = frozenset(SHAPE_VALUES["sequence_length"]) - FEATURE_TASKS
SERIES_TASKS = FEATURE_TASKS & frozenset(SHAPE_VALUES["sequence_length"])


@dataclass(frozen=True)
class Tolerance:
    """``max |generated - original| <= atol + rtol * max |original|``, per output."""

    rtol: float
    atol: float


#: The worst ``max |bf16 - fp32| / max |fp32|`` measured per input kind, the
#: same model with its weights rounded to bf16, on the fixed probe. The models
#: and the measurement are tests/test_convert_tolerance.py's: every PyTorch
#: model-zoo template, the Hugging Face family's test models (ESM, BERT, ViT,
#: DINOv2, T5) and timm and torchvision image models, measured 2026-10-29 on
#: torch 2.14.1, CPU. The regression set re-measures it.
BF16_MEASURED = {"image": 0.0077, "text": 0.0060, "tabular": 0.0029, "series": 0.0024}

#: The tolerance a template-rebuilt family's output is held to, per input kind,
#: for weights shipped in fp32 and in bf16. Rebuilt in fp32, every model above
#: matched its original bit for bit, so fp32 allows float32 noise only. bf16
#: allows four times the worst measured; a dropped normalisation or a wrong
#: layer is off by far more.
FP32_TOLERANCE = Tolerance(rtol=1e-5, atol=1e-6)
TOLERANCES: Mapping[tuple[str, str], Tolerance] = {
    **{(kind, "fp32"): FP32_TOLERANCE for kind in BF16_MEASURED},
    **{
        (kind, "bf16"): Tolerance(rtol=4 * worst, atol=1e-6)
        for kind, worst in BF16_MEASURED.items()
    },
}


def input_kind(category: str) -> str:
    """``image``, ``text``, ``series`` or ``tabular``: what the task's input is."""
    if category in IMAGE_TASKS:
        return "image"
    if category in SERIES_TASKS:
        return "series"
    if category in FEATURE_TASKS:
        return "tabular"
    if category in TEXT_TASKS:
        return "text"
    raise ConverterWiringError(f"no input kind for category {category!r}")


def _one_line(error: BaseException) -> str:
    text = " ".join(format_exception(error).split())
    text = text if len(text) <= 300 else text[:297] + "..."
    return text


# --- the output comparison ---------------------------------------------------

#: The function a generated entry file passes its class's output through to
#: return the task's output (``owncode.generate``); the original's goes through it too.
OUTPUT_ADAPTER = "_task_output"


def task_output(model: Any) -> Callable[[Any], Any]:
    """What the generated ``MyModel.forward`` keeps of its class's output, read
    from the entry file defining it; the output itself when it adapts none."""
    forward = vars(cast("type[Any]", type(model))).get("forward")
    adapter = getattr(forward, "__globals__", {}).get(OUTPUT_ADAPTER)
    return adapter if callable(adapter) else lambda output: output


def original_builder(family: Family | None) -> Callable[..., Any] | None:
    """The family's ``build_original``, or its module's (the own-code converter's)."""
    if family is None:
        return None
    builder = getattr(family, "build_original", None)
    if callable(builder):
        return builder
    module = sys.modules.get(type(family).__module__)
    builder = getattr(module, "build_original", None) if module is not None else None
    return builder if callable(builder) else None


def _vocabulary(model: Any, header: Mapping[str, Any]) -> int:
    import torch

    if isinstance(header.get("vocab_size"), int):
        return header["vocab_size"]
    for module in model.modules():
        if isinstance(module, torch.nn.Embedding):
            return module.num_embeddings
    raise ConverterWiringError("a text model with no embedding and no vocab_size")


@dataclass(frozen=True)
class Probe:
    """A fixed input: ``tensor`` for a positional call, ``named`` for a keyword one."""

    tensor: Any
    named: Mapping[str, Any]
    shown: str

    def call(self, model: Any) -> Any:
        """``model`` on the probe, keyword arguments filtered to what it takes.

        Each call starts from :data:`PROBE_SEED`, so a forward that draws random
        numbers in eval (random features, sampling) draws the same on both sides.
        """
        import torch

        # torch leaves these two partly untyped.
        with torch.random.fork_rng(devices=[]):  # pyright: ignore[reportUnknownMemberType]
            torch.manual_seed(PROBE_SEED)  # pyright: ignore[reportUnknownMemberType]
            return self._call(model)

    def _call(self, model: Any) -> Any:
        if not self.named:
            return model(self.tensor)
        accepted: Mapping[str, inspect.Parameter]
        try:
            accepted = inspect.signature(model.forward).parameters
        except (TypeError, ValueError):
            accepted = {}
        takes_any = any(p.kind is p.VAR_KEYWORD for p in accepted.values())
        named = {k: v for k, v in self.named.items() if takes_any or k in accepted}
        if "input_ids" not in named:
            return model(self.tensor)
        return model(**named)


def probe_for(category: str, header: Mapping[str, Any], model: Any) -> Probe:
    """A fixed random input the task's model takes, seeded so both sides see it."""
    import torch

    generator = torch.Generator().manual_seed(1234)
    kind = input_kind(category)
    if kind == "image":
        from tracebloc.utils.data_probes import detect_input_channels

        side = int(header.get("image_size") or 224)
        channels = detect_input_channels(model)
        tensor = torch.randn(PROBE_BATCH, channels, side, side, generator=generator)
        return Probe(tensor, {}, f"{tuple(tensor.shape)} image batch")
    if kind in ("tabular", "series"):
        features = int(header["num_feature_points"])
        shape: tuple[int, ...] = (PROBE_BATCH, features)
        if kind == "series":
            shape = (
                PROBE_BATCH,
                int(header.get("sequence_length") or PROBE_TOKENS),
                features,
            )
        tensor = torch.randn(*shape, generator=generator)
        return Probe(tensor, {}, f"{shape} feature batch")
    length = min(int(header.get("sequence_length") or PROBE_TOKENS), PROBE_TOKENS)
    vocabulary = _vocabulary(model, header)
    ids = torch.randint(0, vocabulary, (PROBE_BATCH, length), generator=generator)
    named = {"input_ids": ids, "attention_mask": torch.ones_like(ids)}
    if category == TaskCategory.SEQ2SEQ:
        named["decoder_input_ids"] = ids
    return Probe(ids, named, f"{tuple(ids.shape)} token batch")


def output_tensors(output: Any) -> list[Any]:
    """The tensors an output compares on: its logits or last hidden state when it
    names them, else every tensor it holds, in order."""
    import torch

    if torch.is_tensor(output):
        return [output]
    if isinstance(output, Mapping):
        named = cast("Mapping[str, Any]", output)
        for name in ("logits", "last_hidden_state"):
            if torch.is_tensor(named.get(name)):
                return [named[name]]
        return [t for value in named.values() for t in output_tensors(value)]
    if isinstance(output, (list, tuple)):
        return [t for value in cast("Sequence[Any]", output) for t in output_tensors(value)]
    return []


def _keys(module: Any) -> dict[str, tuple[int, ...]]:
    return {key: tuple(value.shape) for key, value in module.state_dict().items()}


def backbone_of(model: Any, original: Any) -> Any:
    """The submodule of ``model`` holding the original backbone's parameters.

    Its keys and shapes are the original's, all of them or all but one of the
    original's top-level modules (a pooler only a head reads); the largest
    such submodule, or ``None`` when there is none.
    """
    wanted = _keys(original)
    best, best_size = None, 0
    for name, module in model.named_modules():
        keys = _keys(module)
        if not name or not keys or any(wanted.get(k) != s for k, s in keys.items()):
            continue
        left = {key.split(".")[0] for key in wanted if key not in keys}
        if len(left) <= 1 and len(keys) > best_size:
            best, best_size = module, len(keys)
    return best


def _module_at(model: Any, name: str) -> Any:
    try:
        return model.get_submodule(name)
    except AttributeError:
        return None


def head_inputs(
    model: Any, original: Any, heads: Sequence[str], probe: Probe
) -> tuple[list[Any], list[Any]] | None:
    """What reaches the head in each model on ``probe``: the backbone's output.

    The head is found at the same module path in both, or, for a generated
    model that wraps the original, at that path less its leading parts.
    ``None`` when the original has no module there, or a head is a bare
    top-level key: it names no module, and the whole model is no head.
    """
    pairs: list[tuple[Any, Any]] = []
    for head in heads:
        name = head.rstrip(".") if head.endswith(".") else head.rpartition(".")[0]
        if not name:
            return None
        generated = _module_at(model, name)
        parts = name.split(".")
        paths = [".".join(parts[start:]) for start in range(len(parts))]
        found = (_module_at(original, path) for path in paths)
        theirs = next((module for module in found if module is not None), None)
        if generated is None or theirs is None:
            return None
        pairs.append((generated, theirs))
    captured: tuple[list[Any], list[Any]] = ([], [])

    def recorder(into: list[Any]) -> Callable[..., None]:
        def record(_module: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> None:
            into.extend(output_tensors((*args, *kwargs.values())))

        return record

    handles: list[Any] = []
    for generated, theirs in pairs:
        for into, module in ((captured[0], generated), (captured[1], theirs)):
            handle = module.register_forward_pre_hook(recorder(into), with_kwargs=True)
            handles.append(handle)
    try:
        probe.call(model)
        probe.call(original)
    finally:
        for handle in handles:
            handle.remove()
    return captured


def compare(
    generated: list[Any], original: list[Any], proof: Proof, tolerance: Tolerance
) -> tuple[bool, str]:
    """Whether two output lists agree under ``proof``, and how far apart they are."""
    import torch

    if not generated or len(generated) != len(original):
        return (
            False,
            f"{len(generated)} output tensors against the original's {len(original)}",
        )
    worst = 0.0
    for index, (ours, theirs) in enumerate(zip(generated, original, strict=True)):
        if tuple(ours.shape) != tuple(theirs.shape):
            return (
                False,
                f"output {index} is {tuple(ours.shape)}, the original's {tuple(theirs.shape)}",
            )
        if proof is Proof.EXACT or not ours.is_floating_point():
            if ours.dtype != theirs.dtype or not torch.equal(ours, theirs):
                diff = (ours.double() - theirs.double()).abs().max().item()
                return (
                    False,
                    f"output {index} differs from the original by up to {diff:.3g}",
                )
            continue
        if not ours.numel():
            continue
        ours, theirs = ours.detach().double(), theirs.detach().double()
        diff, scale = (ours - theirs).abs().max().item(), theirs.abs().max().item()
        if not diff <= tolerance.atol + tolerance.rtol * scale:
            return False, (
                f"output {index} differs from the original by up to {diff:.3g} at a "
                f"scale of {scale:.3g}, outside rtol {tolerance.rtol:g}"
            )
        worst = max(worst, diff / scale if scale else diff)
    if proof is Proof.EXACT:
        return True, "bit for bit"
    return True, f"within rtol {tolerance.rtol:g} (worst {worst:.3g})"


def _heads(package: GeneratedPackage) -> tuple[str, ...]:
    for source in (package.header, package.values):
        found = source.get(SEED_EXCLUDED_PREFIXES) or source.get("head_prefixes")
        if found is not None:
            return tuple(found.value)
    return ()


def torch_output_check(
    model: Any,
    original: Any,
    package: GeneratedPackage,
    precision: str,
) -> CheckFinding:
    """The generated model gives the original's output on a fixed probe.

    Exact for own code; within the category's tolerance for a template-rebuilt
    family or bf16 weights. The original's output is kept as the generated
    model keeps its class's (:func:`task_output`). With a fresh head, the backbone's output is
    compared: the original's backbone against the submodule holding its
    parameters, or what reaches the head in each.
    """
    import torch

    header = {name: sourced.value for name, sourced in package.header.items()}
    category = str(header["category"])
    proof = package.proof
    if precision == "bf16" and proof is Proof.EXACT:
        proof = Proof.TOLERANCE
    tolerance = TOLERANCES[(input_kind(category), precision)]
    try:
        probe = probe_for(category, header, model)
        with torch.no_grad():
            if package.compared_output is ComparedOutput.MODEL:
                adapt = task_output(model)
                ours, theirs = (
                    output_tensors(probe.call(model)),
                    output_tensors(adapt(probe.call(original))),
                )
                compared = "the model's output"
            else:
                backbone = backbone_of(model, original)
                if backbone is not None:
                    ours = output_tensors(probe.call(backbone))
                    theirs = output_tensors(probe.call(original))
                else:
                    captured = head_inputs(model, original, _heads(package), probe)
                    if captured is None:
                        detail = (
                            "the original has no backbone or head to compare against"
                        )
                        return CheckFinding("output", False, detail)
                    ours, theirs = captured
                compared = "the backbone's output"
                probe.call(model)  # the head is fresh, so only this runs it
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        return CheckFinding(
            "output", False, f"comparing outputs raised {_one_line(error)}"
        )
    agreed, how = compare(ours, theirs, proof, tolerance)
    return CheckFinding("output", agreed, f"{compared} on a fixed {probe.shown}: {how}")


def pickle_output_check(
    fitted: Any, original: Any, package: GeneratedPackage
) -> CheckFinding:
    """The shipped fitted model predicts what the original does on fixed features."""
    import numpy as np

    header = {name: sourced.value for name, sourced in package.header.items()}
    if (
        str(header["framework"]) != Framework.SKLEARN
        or "num_feature_points" not in header
    ):
        return shape_only(
            f"no probe for {header['framework']}: the strict load is the proof"
        )
    features = np.random.default_rng(1234).standard_normal(
        (8, int(header["num_feature_points"]))
    )
    try:
        ours, theirs = (
            np.asarray(fitted.predict(features)),
            np.asarray(original.predict(features)),
        )
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        return CheckFinding("output", False, f"predicting raised {_one_line(error)}")
    if ours.shape != theirs.shape or not np.array_equal(ours, theirs):  # pyright: ignore[reportUnknownMemberType] - numpy>=2.5 stubs: ArrayLike's Buffer is Unknown at pythonVersion 3.11
        return CheckFinding(
            "output", False, "the shipped model predicts otherwise than the original"
        )
    return CheckFinding(
        "output",
        True,
        "the shipped model predicts the original's output on fixed features, exactly",
    )


def same_parameters(model: Any, original: Any, package: GeneratedPackage) -> CheckFinding:
    """Without weights the outputs are two random inits: every parameter's name and
    shape must be the original's instead, outside a head that starts fresh."""
    heads = tuple(_heads(package))
    ours, theirs = (
        {k: s for k, s in _keys(m).items() if not (heads and k.startswith(heads))}
        for m in (model, original)
    )
    if ours != theirs:
        differ = sorted(set(ours.items()) ^ set(theirs.items()))[:3]
        return CheckFinding("output", False, f"no weights, and the parameters differ: {differ}")
    detail = f"no weights: all {len(ours)} parameters have the original's names and shapes"
    return CheckFinding("output", True, detail)


def shape_only(why: str) -> CheckFinding:
    """The comparison falls back to the strict load: names and shapes."""
    return CheckFinding("output", True, f"shape-only: {why}")


def weights_precision(written: WrittenPackage) -> str:
    """``bf16`` when the shipped SafeTensors hold a bfloat16 tensor, else ``fp32``."""
    if written.weights is None or written.weights.suffix != ".safetensors":
        return "fp32"
    with open(written.weights, "rb") as handle:
        size = struct.unpack("<Q", handle.read(8))[0]
        header = json.loads(handle.read(size))
    dtypes = {
        entry.get("dtype") for key, entry in header.items() if key != "__metadata__"
    }
    return "bf16" if "BF16" in dtypes else "fp32"
