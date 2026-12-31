"""A Hugging Face model that ships its own code (``trust_remote_code``).

Its ``config.json`` maps each Auto class to a class in the repo's own
``modeling_*.py`` (``auto_map``). That code is vendored as the peer's own code,
shaken and flattened like any other, and held to the same upload check; it is
never imported to be trusted at runtime. The class for the use case's task is
picked from ``auto_map``, built from the inlined config, and the checkpoint's
weights are moved onto it.
"""

from __future__ import annotations

import ast
import dataclasses
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from tracebloc.convert.hub_folder import module_notes, refuse_unread_weights
from tracebloc.convert.interfaces import (
    ComparedOutput,
    ConversionInput,
    ConversionRefusedError,
    GeneratedPackage,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    UseCaseTask,
    ValueSource,
)
from tracebloc.convert.owncode import assemble
from tracebloc.convert.owncode.checkpoint import load, refuse_no_source
from tracebloc.convert.owncode.generate import has_output_classes
from tracebloc.convert.owncode.shake import flat_name
from tracebloc.convert.heads import BACKBONE_PREFIX
from tracebloc.convert.owncode.source_tree import SourceTree
from tracebloc.utils.constants import Framework, TaskCategory

#: The Auto class that builds each task's model.
AUTO_CLASS = {
    TaskCategory.IMAGE_CLASSIFICATION: "AutoModelForImageClassification",
    TaskCategory.SEMANTIC_SEGMENTATION: "AutoModelForSemanticSegmentation",
    TaskCategory.OBJECT_DETECTION: "AutoModelForObjectDetection",
    TaskCategory.TEXT_CLASSIFICATION: "AutoModelForSequenceClassification",
    TaskCategory.SENTENCE_PAIR_CLASSIFICATION: "AutoModelForSequenceClassification",
    TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION: "AutoModelForSequenceClassification",
    TaskCategory.TEXT_REGRESSION: "AutoModelForSequenceClassification",
    TaskCategory.TOKEN_CLASSIFICATION: "AutoModelForTokenClassification",
    TaskCategory.MASKED_LANGUAGE_MODELING: "AutoModelForMaskedLM",
    TaskCategory.CAUSAL_LANGUAGE_MODELING: "AutoModelForCausalLM",
    TaskCategory.SEQ2SEQ: "AutoModelForSeq2SeqLM",
    TaskCategory.EMBEDDINGS: "AutoModel",
}

#: Config keys that are the hub's bookkeeping, not the model's shape.
HUB_KEYS = ("auto_map", "architectures", "transformers_version", "_name_or_path")

#: Weight files, in the order read.
WEIGHT_FILES = ("model.safetensors", "pytorch_model.bin")
SHARD_INDEXES = ("model.safetensors.index.json", "pytorch_model.bin.index.json")

NO_WEIGHTS_NOTE = "the folder holds no weights; the model starts untrained"


def model_key(key: str) -> bool:
    """An auto_map key naming the model's own code. A tokenizer's or processor's
    (transformers keeps those as ``[slow, fast]`` lists, maybe in another repo)
    is never read here, so it cannot block the model."""
    return key == "AutoConfig" or key.startswith("AutoModel")


def _code(root: Path, entry: Any, key: str) -> tuple[str, str]:
    if isinstance(entry, (list, tuple)) and entry and isinstance(entry[0], str):
        entry = entry[0]
    if not isinstance(entry, str):
        raise refuse_no_source(
            f"config.json's auto_map {key}",
            "does not name a `<file>.<Class>` string",
        )
    reference = entry.split("--")[-1]
    module, _, name = reference.rpartition(".")
    if "." in module:
        raise refuse_no_source(
            f"config.json's auto_map {key}",
            f"names {entry}, a module in a subfolder, which transformers itself "
            "cannot load (it reads `<file>.<Class>`); move the file to the folder",
        )
    if not (root / f"{module}.py").is_file():
        raise refuse_no_source(
            f"config.json's auto_map {key}",
            f"names {entry}, whose {module}.py is not in the folder; download the "
            "model with its .py files",
        )
    return module, name


def contained(root: Path, name: str) -> bool:
    """Whether ``name``, read from the peer's files, stays inside ``root``."""
    return (root / name).resolve().is_relative_to(root.resolve())


def _weights(root: Path) -> dict[str, Any] | None:
    for index_name in SHARD_INDEXES:
        index = root / index_name
        if index.is_file():
            try:
                weight_map = json.loads(index.read_text(encoding="utf-8"))["weight_map"]
                shards = sorted(set(weight_map.values()))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise refuse_no_source(
                    index_name, "is not a readable shard index"
                ) from error
            merged: dict[str, Any] = {}
            for shard in shards:
                if not contained(root, shard):
                    raise refuse_no_source(
                        index_name,
                        f"names a weights shard outside the folder ({shard})",
                    )
                merged.update(load(root / shard, shard).weights)
            return merged
    for name in WEIGHT_FILES:
        if (root / name).is_file():
            return dict(load(root / name, name).weights)
    refuse_unread_weights(root)
    return None


def _base_prefix(tree: SourceTree, module: str) -> str | None:
    source = tree.modules.get(module)
    if source is None:
        return None
    for node in ast.walk(source.tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == "base_model_prefix":
                if isinstance(node.value, ast.Constant):
                    return str(node.value.value)
    return None


def _standard_attention(config: dict[str, Any]) -> list[str]:
    changed: list[str] = []
    for key, value in list(config.items()):
        if "flash" in key.lower() and value is True:
            config[key] = False
            changed.append(f"config.json {key}=True -> False")
        elif "attn_implementation" in key and value not in (None, "eager"):
            config[key] = "eager"
            changed.append(f"config.json {key}={value} -> eager")
    return changed


def recognise(source: ConversionInput, root: Path) -> Recognition:
    config = json.loads((root / "config.json").read_text(encoding="utf-8"))
    tokenizer = root / "tokenizer.json"
    return recognise_parts(
        source,
        root,
        config,
        _weights(root),
        tokenizer if tokenizer.is_file() else None,
        module_notes(root, root),
    )


def recognise_parts(
    source: ConversionInput,
    root: Path,
    config: dict[str, Any],
    weights: dict[str, Any] | None,
    tokenizer: Path | None,
    notes: Iterable[str] = (),
) -> Recognition:
    """Remote code in ``root``, with its config and weights already read."""
    if not isinstance(config.get("auto_map"), dict):
        raise refuse_no_source("the model's config", "has no auto_map naming its code")
    auto_map = {
        key: _code(root, entry, key)
        for key, entry in config["auto_map"].items()
        if model_key(str(key))
    }
    tree = SourceTree(root, recursive=False)
    detail = Provenance(ValueSource.MODEL, "config.json")
    values = {"auto_map": SourcedValue(sorted(auto_map), detail)}
    if isinstance(config.get("id2label"), dict):
        labels = config["id2label"]
        if not all(str(k).isdecimal() for k in labels):
            raise ConversionRefusedError(
                RefusalCause.NO_SOURCE,
                'config.json id2label must be keyed by class index ("0", "1", ...), '
                f"not {sorted(map(str, labels))[:3]}: fix the labels and upload again",
            )
        names = [labels[k] for k in sorted(labels, key=int)]
        values["class_names"] = SourcedValue(names, detail)
    return Recognition(
        family=assemble.FAMILY,
        source=source,
        framework=Framework.PYTORCH,
        values=values,
        state={
            "remote": True,
            "tree": tree,
            "config": config,
            "auto_map": auto_map,
            "weights": weights,
            "tokenizer": tokenizer,
            "notes": [*([] if weights else [NO_WEIGHTS_NOTE]), *notes],
        },
    )


def _move_weights(
    weights: dict[str, Any], prefix: str | None, bare: bool, same_class: bool
) -> dict[str, Any]:
    """The checkpoint's keys as the task's class names them."""
    if not prefix:
        return weights
    lead = prefix + "."
    carries = any(k.startswith(lead) for k in weights)
    if bare:
        return (
            {k[len(lead) :]: v for k, v in weights.items() if k.startswith(lead)}
            if carries
            else weights
        )
    if not carries:
        return {lead + k: v for k, v in weights.items()}
    return (
        weights
        if same_class
        else {k: v for k, v in weights.items() if k.startswith(lead)}
    )


def build(
    recognition: Recognition, task: UseCaseTask, workdir: Path
) -> GeneratedPackage:
    state = recognition.state
    assemble.require_use_case(task)
    category = TaskCategory(task.category)
    auto_map = state["auto_map"]
    wanted = AUTO_CLASS.get(category)
    if wanted not in auto_map:
        offered = ", ".join(sorted(auto_map)) or "nothing"
        raise ConversionRefusedError(
            RefusalCause.NO_TASK_CLASS,
            f"the model's own code builds no {category.value} model: its config.json "
            f"auto_map offers {offered}",
        )
    module, class_name = auto_map[wanted]
    config = {k: v for k, v in state["config"].items() if k not in HUB_KEYS}
    changed = _standard_attention(config)
    roots = [(module, class_name)]
    if "AutoConfig" in auto_map:
        config_module, config_class = auto_map["AutoConfig"]
        roots.append((config_module, config_class))
        imports = [f"from {flat_name(config_module)} import {config_class}"]
    else:
        config_class, imports = "AutoConfig.for_model", [
            "from transformers import AutoConfig"
        ]
    architecture = (state["config"].get("architectures") or [None])[0]
    bare = class_name == auto_map.get("AutoModel", (None, None))[1]
    same = architecture == class_name
    trained = len(state["config"].get("id2label") or {}) or state["config"].get(
        "num_labels"
    )
    unchanged = not has_output_classes(category) or trained == task.counts.get(
        "output_classes"
    )
    weights = state["weights"]
    prefix = _base_prefix(state["tree"], module)
    if weights is not None:
        weights = _move_weights(weights, prefix, bare, same and unchanged)
    values = dict(recognition.values)
    if prefix and not bare:
        where = Provenance(ValueSource.REPO_FILE, f"{module}.py base_model_prefix")
        values[BACKBONE_PREFIX] = SourcedValue(prefix, where)
    found = {}
    if isinstance(config.get("vocab_size"), int):
        found["vocab_size"] = SourcedValue(
            config["vocab_size"], Provenance(ValueSource.MODEL, "config.json")
        )
    built = {
        **state,
        "roots": tuple(roots),
        "module": module,
        "class_name": class_name,
        "parameters": ["config"],
        "required": [],
        "arguments": {},
        "defaults": {},
        "adapter": True,
        "resizable": False,
        "weights": weights,
        "found": found,
        "stem": class_name.lower(),
        "proof": state.get("proof"),
        "config": config,
        "config_class": config_class,
        "imports": imports,
        "changed": changed,
        "entry_detail": f"{module}.py (config.json auto_map {wanted})",
        "compared_output": (
            ComparedOutput.MODEL if same and unchanged else ComparedOutput.BACKBONE
        ),
    }
    built_from = dataclasses.replace(recognition, state=built, values=values)
    return assemble.build(built_from, task, workdir)
