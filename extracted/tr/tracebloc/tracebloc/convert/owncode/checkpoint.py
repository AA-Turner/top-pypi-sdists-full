"""The peer's checkpoint: its weights, its saved hyper-parameters, its prefixes.

A checkpoint is loaded as data only: SafeTensors, or ``torch.load`` with
``weights_only=True``. One that needs unpickling arbitrary objects is refused
rather than run.
"""

from __future__ import annotations

import argparse
import pathlib
import pickle
import pickletools
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.utils.errors import format_exception
from tracebloc.utils.torch_safe_globals import safe_globals

#: Files that hold weights the converter reads.
WEIGHT_SUFFIXES = (".ckpt", ".pt", ".pth", ".bin", ".safetensors")

#: Files that hold a model with no source to train from.
NO_SOURCE_SUFFIXES = (".onnx", ".ptl", ".torchscript", ".tflite", ".pb", ".h5")

#: The weight files a Hugging Face folder saves its model as.
HF_WEIGHT_SUFFIXES = (".safetensors", ".bin")

#: Key fragments of the layers transformers' models name (BERT, RoBERTa, GPT-2,
#: Llama, T5): a checkpoint holding one is a transformers state dict.
TRANSFORMERS_KEY_MARKERS = (
    "embeddings.word_embeddings.",
    ".attention.self.query.",
    ".self_attn.q_proj.",
    "transformer.h.",
    ".layer.0.SelfAttention.",
)

#: Keys a training checkpoint nests its weights under, in the order tried.
STATE_KEYS = ("state_dict", "model_state_dict", "model", "module")

#: Keys a checkpoint keeps its saved constructor values under.
HYPER_PARAMETER_KEYS = ("hyper_parameters", "hparams")

#: Prefixes training wrappers add to every key: data parallel, ``torch.compile``
#: and a wrapping module named ``model``.
WRAPPER_SEGMENTS = ("module", "_orig_mod", "model")


@dataclass(frozen=True)
class Checkpoint:
    """The weights and saved values read from one checkpoint file."""

    relative: str
    weights: Mapping[str, Any]
    hyper_parameters: Mapping[str, Any] = field(default_factory=dict[str, Any])


def refuse_no_source(relative: str, why: str) -> ConversionRefusedError:
    return ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"{relative} {why}: training needs the model's Python source; upload "
        "the code that defines the model, with its weights saved as a state_dict",
    )


def refuse_lone_weights(path: Path) -> ConversionRefusedError:
    """A weights file brought on its own. One that looks like a Hugging Face
    model's is pointed at the folder it came from, whose config.json builds it."""
    if path.suffix in HF_WEIGHT_SUFFIXES or transformers_keys(path):
        return ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{path.name} can't be converted on its own: it is weights without the "
            "model that defines them; bring the Hugging Face folder it came from, "
            "with its config.json, or your own code with these weights beside it",
        )
    return refuse_no_source(path.name, "is weights without the code that defines them")


def transformers_keys(path: Path) -> bool:
    """Whether the checkpoint's keys name a transformers model's layers, read
    from its pickle's strings: no tensor is loaded to choose a message."""
    if not zipfile.is_zipfile(path):
        return False
    strings = _pickle_strings(path)
    return any(marker in s for s in strings for marker in TRANSFORMERS_KEY_MARKERS)


def is_torchscript(path: Path) -> bool:
    """Whether ``path`` holds a TorchScript program; a damaged file does not say."""
    if not zipfile.is_zipfile(path):
        return False
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
        return False
    return any(n.endswith("/constants.pkl") or "/code/" in n for n in names)


def _pickle_scan(path: Path) -> tuple[list[str], list[str]]:
    """The strings and the classes a pickle names, read from its opcodes
    without loading it; a torch zip's ``data.pkl`` holds no tensor data."""
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                member = next(n for n in archive.namelist() if n.endswith("data.pkl"))
                data = archive.read(member)
        else:
            data = path.read_bytes()
        found: list[str] = []
        strings: list[str] = []
        for opcode, arg, _ in pickletools.genops(data):
            if opcode.name in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE"):
                strings.append(str(arg))
            elif opcode.name == "GLOBAL":
                found.append(str(arg).replace(" ", "."))
            elif opcode.name == "STACK_GLOBAL" and len(strings) >= 2:
                found.append(f"{strings[-2]}.{strings[-1]}")
        return strings, found
    except (StopIteration, ValueError, OSError, pickle.UnpicklingError, zipfile.BadZipFile):
        return [], []


def _pickled_globals(path: Path) -> list[str]:
    """The classes a pickle names, read from its opcodes without loading it."""
    return _pickle_scan(path)[1]


def unsafe_classes(path: Path) -> list[str]:
    """The classes a pickle names that hold neither weights nor plain values."""
    known = ("torch.", "collections.", "builtins.", "numpy.")
    return [name for name in _pickled_globals(path) if not name.startswith(known)]


def _pickle_strings(path: Path) -> list[str]:
    return _pickle_scan(path)[0]


def _tensors(mapping: Any) -> dict[str, Any] | None:
    import torch

    if not isinstance(mapping, Mapping):
        return None
    items = cast("Mapping[str, Any]", mapping).items()
    tensors = {k: v for k, v in items if isinstance(v, torch.Tensor)}
    return tensors or None


def weights_in(loaded: Any) -> dict[str, Any] | None:
    """The tensors of a loaded checkpoint: those a training nested under one of
    :data:`STATE_KEYS`, else its own."""
    if isinstance(loaded, Mapping):
        saved = cast("Mapping[Any, Any]", loaded)
        for key in STATE_KEYS:
            nested = _tensors(saved.get(key))
            if nested:
                return nested
    return _tensors(loaded)


def _plain(value: Any) -> Any:
    """Hyper-parameters as plain data: namespaces become dicts, paths strings."""
    if isinstance(value, argparse.Namespace):
        value = vars(value)
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in cast("Mapping[Any, Any]", value).items()}
    if isinstance(value, (list, tuple)):
        items = cast("list[Any] | tuple[Any, ...]", value)
        return type(items)(_plain(v) for v in items)
    if isinstance(value, pathlib.PurePath):
        return str(value)
    return value


def unreadable(
    relative: str, kind: str, error: BaseException
) -> ConversionRefusedError:
    """A damaged weights file: what failed, and how to save it again."""
    detail = " ".join(format_exception(error).split())[:120]
    return ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"{relative} cannot be read as {kind} ({detail}); "
        "the file may be damaged or cut short: save the weights again with "
        "torch.save(model.state_dict(), ...) or safetensors",
    )


def load(path: Path, relative: str) -> Checkpoint:
    """Read ``path``'s weights and hyper-parameters, or refuse it."""
    if path.suffix == ".safetensors":
        from safetensors import SafetensorError
        # safetensors leaves load_file's PathLike untyped.
        from safetensors.torch import load_file  # pyright: ignore[reportUnknownVariableType]

        try:
            return Checkpoint(relative, load_file(str(path)))
        except (SafetensorError, OSError, ValueError) as error:
            raise unreadable(relative, "SafeTensors", error) from error
    import torch

    if is_torchscript(path):
        raise refuse_no_source(relative, "is a TorchScript program")
    try:
        with torch.serialization.safe_globals(safe_globals()):
            loaded = torch.load(path, map_location="cpu", weights_only=True)
    except pickle.UnpicklingError:
        classes = unsafe_classes(path)
        named = f" ({classes[0]})" if classes else ""
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{relative} holds pickled Python objects{named} besides weights and "
            "plain values, which are never unpickled: save the model's "
            "state_dict() with torch.save (and its hyper-parameters as "
            "hparams.yaml) and upload those with the code",
        ) from None
    except Exception as error:  # noqa: BLE001 - torch reads a file that is no checkpoint with any error
        raise unreadable(relative, "a checkpoint", error) from error
    weights = weights_in(loaded)
    hyper: Mapping[str, Any] = {}
    if isinstance(loaded, Mapping):
        saved = cast("Mapping[Any, Any]", loaded)
        for key in HYPER_PARAMETER_KEYS:
            found = _plain(saved.get(key))
            if isinstance(found, Mapping):
                hyper = dict(cast("Mapping[str, Any]", found))
                break
    if not weights:
        raise refuse_no_source(relative, "holds no weights")
    return Checkpoint(relative, weights, hyper)


def first_segments(keys: Iterable[str]) -> set[str]:
    return {key.split(".", 1)[0] for key in keys}


def _covered(keys: list[str], attrs: frozenset[str] | None) -> bool:
    return attrs is not None and bool(keys) and first_segments(keys) <= attrs


def choose_prefix(
    keys: Iterable[str], attrs: frozenset[str] | None, hint: str | None = None
) -> tuple[str, list[str], bool]:
    """The prefix to strip so ``keys`` name the chosen class's own attributes.

    ``attrs`` are the attribute names the class assigns (``None`` when they
    cannot be read statically); ``hint`` is the attribute a Lightning module
    holds the class under. Returns the prefix, the keys under it, and whether
    the class's attributes cover them. The strict load is the proof.
    """
    current = sorted(keys)
    prefix = ""
    for _ in range(len(WRAPPER_SEGMENTS) + 1):
        if _covered(current, attrs):
            return prefix, current, True
        options = {
            seg: [k[len(seg) + 1 :] for k in current if k.startswith(seg + ".")]
            for seg in sorted(first_segments(current))
        }
        shared = [s for s, under in options.items() if len(under) == len(current)]
        pick = hint if hint in options else None
        if pick is None:
            good = [s for s, under in options.items() if _covered(under, attrs)]
            pick = good[0] if len(good) == 1 else None
        if pick is None and shared and shared[0] in WRAPPER_SEGMENTS:
            pick = shared[0]
        if pick is None:
            break
        prefix, current, hint = prefix + pick + ".", options[pick], None
    return prefix, current, _covered(current, attrs)


def strip(weights: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    return {k[len(prefix) :]: v for k, v in weights.items() if k.startswith(prefix)}


def save(weights: Mapping[str, Any], path: Path) -> Path:
    """Write ``weights`` as SafeTensors, each tensor its own contiguous copy."""
    # safetensors leaves save_file's PathLike untyped.
    from safetensors.torch import save_file  # pyright: ignore[reportUnknownVariableType]

    save_file({k: v.detach().contiguous().clone() for k, v in weights.items()}, path)
    return path
