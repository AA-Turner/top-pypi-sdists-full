"""Building a Hugging Face task model from a checkpoint, and writing its package.

The checkpoint is loaded by transformers' own loader into the task's class,
which moves its keys under the class's ``base_model_prefix`` and applies the
installed version's renames. What the checkpoint lacks is either the task's
head, which starts fresh, or a part of the backbone, which refuses.
"""

from __future__ import annotations

import contextlib
import re
from collections import Counter
from pathlib import Path
from typing import Any, Generator, Iterable, Mapping, cast

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.interfaces import SourcedValue
# Re-exported: hf's __init__ and its tests read it here.
from tracebloc.convert.heads import collapse as head_prefixes  # pyright: ignore[reportUnusedImport]
from tracebloc.convert.heads import head_key
from tracebloc.convert.literals import as_source
from tracebloc.utils.constants import TaskCategory


@contextlib.contextmanager
def quiet() -> Generator[None, None, None]:
    """transformers' load report and progress bars off; the report records the load."""
    from transformers.utils import logging

    verbosity, bars = logging.get_verbosity(), logging.is_progress_bar_enabled()
    logging.set_verbosity_error()
    logging.disable_progress_bar()
    try:
        yield
    finally:
        logging.set_verbosity(verbosity)
        if bars:
            logging.enable_progress_bar()


def _part(key: str, depth: int = 1) -> str:
    return ".".join(key.split(".")[:depth]) + "."


def split_head(
    model: Any, keys: Iterable[str]
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """``keys`` the checkpoint lacks, split into the task's head and the parts
    of the backbone that are missing.

    The head is what the task class adds outside its ``base_model_prefix``,
    and the backbone's ``pooler``, which only a head reads. A class with no
    separate backbone (``T5ForConditionalGeneration``) has no head to start
    fresh. A missing buffer is computed, not loaded, so it is neither.
    """
    prefix = model.base_model_prefix
    inner = bool(prefix) and getattr(model, prefix, None) is not None
    params = {name for name, _ in model.named_parameters(remove_duplicate=False)}

    def is_head(key: str) -> bool:
        return inner and head_key(key, prefix)

    keys = list(keys)
    head = tuple(sorted(key for key in keys if is_head(key)))
    lacking = {
        _part(key, 2 if inner else 1)
        for key in keys
        if key in params and not is_head(key)
    }
    return head, tuple(sorted(lacking))


def checkpoint_keys(folder: Path) -> tuple[str, ...]:
    """The tensor names a folder's weights hold, read without loading a tensor;
    empty when they cannot be read, which leaves the load to report it."""
    import json

    from safetensors import safe_open

    try:
        if (folder / "model.safetensors").is_file():
            # safetensors types safe_open's handle as unknown.
            with safe_open(str(folder / "model.safetensors"), framework="pt") as file:  # pyright: ignore[reportUnknownVariableType]
                return tuple(file.keys())  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        for index in ("model.safetensors.index.json", "pytorch_model.bin.index.json"):
            if (folder / index).is_file():
                text = (folder / index).read_text(encoding="utf-8")
                return tuple(json.loads(text)["weight_map"])
        if (folder / "pytorch_model.bin").is_file():
            import torch

            bin_file = folder / "pytorch_model.bin"
            state = torch.load(bin_file, map_location="meta", weights_only=True)
            return tuple(state)
    except Exception:  # noqa: BLE001 - unreadable keys: the loader reports the file
        return ()
    return ()


def saved_prefix(keys: Iterable[str], backbone: set[str]) -> str | None:
    """The prefix a checkpoint keeps its backbone under: the one before the most
    of ``backbone``'s own keys, ``""`` for none, ``None`` when no key is one."""
    counts: Counter[str] = Counter()
    for key in keys:
        if key in backbone:
            counts[""] += 1
        for index, char in enumerate(key):
            if char == "." and key[index + 1 :] in backbone:
                counts[key[:index]] += 1
    return counts.most_common(1)[0][0] if counts else None


def backbone_renames(
    task_model: Any, config: Any, keys: Iterable[str]
) -> dict[str, str] | None:
    """Move the checkpoint's backbone, under whichever prefix its ``keys`` keep it,
    to the task class's ``base_model_prefix``; transformers' loader moves only a
    backbone saved with no prefix. ESM C's classes disagree on the prefix in
    transformers 5.16 (``EsmcForTokenClassification`` reads ``model.``, the rest
    ``esmc.``), so a checkpoint saved from one does not load into another."""
    import torch

    try:
        with torch.device("meta"):
            built_model = task_model.from_config(config)
    except Exception:  # noqa: BLE001 - no class to read: the load reports it
        return None
    built = built_model.base_model_prefix
    inner = getattr(built_model, built, None) if built else None
    backbone = set((inner if inner is not None else built_model).state_dict())
    saved = saved_prefix(keys, backbone)
    if not built or not saved or saved == built:
        return None
    return {rf"^{re.escape(saved)}\.": f"{built}."}


def load(
    state: Mapping[str, Any],
    auto_class: str,
    classes: SourcedValue | None,
    category: TaskCategory,
    label: str,
) -> tuple[Any, tuple[str, ...], tuple[str, ...]]:
    """The task's model with the checkpoint loaded, its fresh keys, and the
    checkpoint's parts it dropped. The fresh head is seeded, so it is the same
    on every build."""
    import torch
    import transformers

    task_model = getattr(transformers, auto_class)
    labels = {} if classes is None else {"num_labels": classes.value}
    # transformers leaves for_model's **kwargs untyped.
    config = transformers.AutoConfig.for_model(**state["config"], **labels)  # pyright: ignore[reportUnknownMemberType]
    renames = None
    if state["weights"]:
        keys = checkpoint_keys(Path(state["folder"]))
        with quiet():
            renames = backbone_renames(task_model, config, keys)
    # torch leaves fork_rng's devices and manual_seed's seed untyped.
    with quiet(), torch.random.fork_rng(devices=[]):  # pyright: ignore[reportUnknownMemberType]
        torch.manual_seed(0)  # pyright: ignore[reportUnknownMemberType]
        if not state["weights"]:
            return task_model.from_config(config).eval(), (), ()
        model, info = task_model.from_pretrained(
            state["folder"],
            config=config,
            dtype=torch.float32,
            local_files_only=True,
            trust_remote_code=False,
            weights_only=True,
            ignore_mismatched_sizes=True,
            output_loading_info=True,
            key_mapping=renames,
        )
    reset = [*info["missing_keys"], *(entry[0] for entry in info["mismatched_keys"])]
    fresh, lacking = split_head(model, reset)
    if lacking:
        raise ConversionRefusedError(
            RefusalCause.MISSING_PART,
            f"{label} carries no {', '.join(lacking)}, which {auto_class} needs for "
            f"{category}, and only the task's head may start fresh; bring a "
            f"checkpoint that has it, or a model built for {category}",
        )
    dropped = sorted({_part(key) for key in info["unexpected_keys"]})
    return model.eval(), fresh, tuple(dropped)


def write_weights(model: Any, wrapper: str | None, target: Path) -> tuple[str, ...]:
    """Write the model's state as SafeTensors; return the keys written.

    Every key goes under ``wrapper.`` when the generated file wraps the task
    model. A tied tensor is written once per key, as a strict load needs.
    """
    # safetensors leaves save_file's PathLike untyped.
    from safetensors.torch import save_file  # pyright: ignore[reportUnknownVariableType]

    seen: set[int] = set()
    out: dict[str, Any] = {}
    for key, tensor in model.state_dict().items():
        tensor = tensor.detach()
        storage = tensor.untyped_storage().data_ptr()
        if storage in seen:
            tensor = tensor.clone()
        seen.add(storage)
        out[f"{wrapper}.{key}" if wrapper else key] = tensor.contiguous()
    save_file(out, str(target))
    return tuple(out)


def with_pad_token_id(
    config: Mapping[str, Any], model: Any, tokenizer: Path | None
) -> Mapping[str, Any]:
    """``config`` with the tokenizer's pad id, when the task class reads
    ``config.pad_token_id`` and the checkpoint set none.

    A decoder classifier with no pad id raises on any batch over 1.
    """
    import inspect

    if config.get("pad_token_id") is not None or tokenizer is None:
        return config
    try:
        # Any transformers task class: its forward, and tokenizers' padding dict, are untyped.
        reads = "pad_token_id" in inspect.getsource(type(model).forward)  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        from tokenizers import Tokenizer

        tokenizer_file = Tokenizer.from_file(str(tokenizer))
        padding = cast("dict[str, Any] | None", tokenizer_file.padding)  # pyright: ignore[reportUnknownMemberType]
    except (OSError, TypeError, ValueError, ImportError):
        return config
    if not reads or not padding or padding.get("pad_id") is None:
        return config
    return {**config, "pad_token_id": padding["pad_id"]}


def render_config(config: Mapping[str, Any]) -> str:
    """``CONFIG`` as a Python literal, one key per line."""
    lines = [f"    {key!r}: {as_source(value)!r},\n" for key, value in config.items()]
    return "{\n" + "".join(lines) + "}"


def model_source(
    auto_class: str, config: Mapping[str, Any], classes: bool, wrapper: str | None
) -> str:
    """The model file: the task class from the inlined ``CONFIG``, offline.

    An image classifier is wrapped to return ``.logits``; any other task model
    is returned itself, which the platform reads as a Hugging Face model.
    """
    labels = ", num_labels=output_classes" if classes else ""
    build = f"AutoConfig.for_model(**CONFIG{labels})"
    imports = f"from transformers import AutoConfig, {auto_class}\n"
    if wrapper is None:
        body = (
            "def MyModel():\n"
            f"    config = {build}\n"
            f"    return {auto_class}.from_config(config)\n"
        )
    else:
        imports = "from torch import nn\n" + imports
        body = (
            "class MyModel(nn.Module):\n"
            "    def __init__(self):\n"
            "        super().__init__()\n"
            f"        config = {build}\n"
            f"        self.{wrapper} = {auto_class}.from_config(config)\n"
            "\n"
            "    def forward(self, pixel_values):\n"
            f"        return self.{wrapper}(pixel_values=pixel_values).logits\n"
        )
    return f"{imports}\nCONFIG = {render_config(config)}\n\n\n{body}"
