"""What a Hugging Face folder holds that conversion does not read.

Both ways a folder converts, by its ``model_type`` and by its own code, read a
few file names and one transformer. Anything else that carries weights is refused
or noted here, never dropped in silence. Stdlib and ``tracebloc`` core at import.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause

#: A sentence-transformers folder's module list.
ST_MODULES = "modules.json"
#: The modules a conversion accounts for: training pools and normalises itself.
ST_READ = frozenset({"Transformer", "Pooling", "Normalize"})
#: The suffixes a model's weights are saved under, in any framework.
WEIGHT_SUFFIXES = frozenset(
    {".safetensors", ".bin", ".pt", ".pth", ".ckpt", ".gguf", ".h5", ".msgpack"}
)
#: What a trainer saves beside a checkpoint under the same suffixes: its own
#: state, never the model's weights.
TRAINER_STATE = (
    "optimizer", "scheduler", "scaler", "rng_state", "random_states", "training_args",
)  # fmt: skip


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError):
        return None


def refuse_unread_weights(folder: Path) -> None:
    """Refuse a folder whose weights sit only in files that are not read.

    For a folder none of whose weights were read: a variant beside weights that
    were (``model.fp16.safetensors`` next to ``model.safetensors``) loses nothing.
    """
    unread = sorted(
        path.name
        for path in folder.iterdir()
        if path.suffix.lower() in WEIGHT_SUFFIXES
        and not path.name.startswith((".", *TRAINER_STATE))
        and not path.is_dir()
    )
    if unread:
        more = f" and {len(unread) - 1} more" if len(unread) > 1 else ""
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{folder.name} holds its weights only as {unread[0]}{more}, which is not "
            "read; save the model from PyTorch with save_pretrained, which writes "
            "model.safetensors, and its index when there are several files",
        )


def st_modules(folder: Path) -> list[tuple[str, str]]:
    """Each module of a sentence-transformers folder, as its class name and its
    path; empty when the folder is not one."""
    read = read_json(folder / ST_MODULES)
    if not isinstance(read, list):
        return []
    entries = cast("list[object]", read)  # a JSON array: any JSON values
    modules = [cast("dict[str, object]", e) for e in entries if isinstance(e, dict)]
    return [
        (str(module.get("type", "")).rsplit(".", 1)[-1], str(module.get("path", "")))
        for module in modules
    ]


def module_notes(folder: Path, converted: Path) -> list[str]:
    """The note naming ``folder``'s sentence-transformers modules that are lost
    when only the transformer in ``converted`` is kept; empty when none are."""
    lost = [
        f"{kind} ({path})"
        for kind, path in st_modules(folder)
        if kind not in ST_READ and (folder / path).resolve() != converted.resolve()
    ]
    if not lost:
        return []
    return [
        f"{ST_MODULES}'s {', '.join(lost)} dropped: only the transformer is converted, "
        "so embeddings are its own, in its own width"
    ]
