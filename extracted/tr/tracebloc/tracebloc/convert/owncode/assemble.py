"""Build the package for one task from what recognition read.

Shared by the peer's repo, a live object and Hugging Face remote code: shake
the peer's code down to the model, write ``MyModel`` around it, hold every file
to the upload check, and write the weights.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Mapping

from tracebloc.convert.interfaces import (
    OWN_CODE_FAMILY,
    ComparedOutput,
    ConversionRefusedError,
    ConverterWiringError,
    GeneratedFile,
    GeneratedPackage,
    Proof,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    UseCaseTask,
    ValueSource,
)
from tracebloc.convert.heads import head_config
from tracebloc.convert.owncode import generate, head
from tracebloc.convert.owncode.arguments import CLASS_COUNT_PARAMETERS
from tracebloc.convert.owncode.checkpoint import save
from tracebloc.convert.owncode.import_check import Finding, refuse_first, scan
from tracebloc.convert.owncode.shake import Shaken, flat_name, shake
from tracebloc.convert.owncode.source_tree import SourceTree
from tracebloc.utils.constants import TaskCategory

#: The name every own-code package records as its family.
FAMILY = OWN_CODE_FAMILY

#: The class the platform loads from the entry file.
ENTRY_CLASS = "MyModel"


def require_use_case(task: UseCaseTask) -> None:
    if not task.from_use_case:
        raise ConversionRefusedError(
            RefusalCause.NO_TASK_CLASS,
            "a model you built yourself declares no task: pass dataset_id= to "
            "upload_model so the use case names it",
        )


def check_forward(state: Mapping[str, Any], category: TaskCategory) -> None:
    """Refuse a ``forward`` that needs inputs the task does not give."""
    required = state.get("forward_required") or ()
    allowed = generate.forward_inputs(category)
    extra = list(required)[allowed:]
    if extra:
        names = ", ".join(f"`{name}`" for name in extra)
        raise ConversionRefusedError(
            RefusalCause.TASK_INPUTS,
            f"{state['class_name']}.forward needs {names}, which a "
            f"{category.value} use case does not give; give them defaults or "
            f"derive them from the {'inputs' if allowed > 1 else 'input'}",
        )


def construct(
    state: Mapping[str, Any], category: TaskCategory
) -> tuple[str, dict[str, SourcedValue], str | None]:
    """The constructor call's arguments, the values recorded, and the argument
    that sets the class count, if the constructor takes one."""
    arguments: Mapping[str, SourcedValue] = state["arguments"]
    parameters: list[str] = state["parameters"]
    classes = generate.has_output_classes(category)
    # Only a classifier's head is told from the returned Linear: a detector's
    # unique output width is no class count.
    classifier = category in head.CLASSIFICATION_HEADS
    found = state.get("class_count") if classifier else None
    if found not in parameters:
        found = next((p for p in CLASS_COUNT_PARAMETERS if p in parameters), None)
    class_count = found if classes else None
    # Only a conventional name is told from the use case alone; any other has no
    # value to build the original with unless the weights recorded one.
    exempt = class_count if class_count in CLASS_COUNT_PARAMETERS else None
    missing = [p for p in state["required"] if p not in arguments and p != exempt]
    if missing:
        raise ConversionRefusedError(
            RefusalCause.MISSING_PART,
            f"{state['class_name']} needs `{missing[0]}`, and neither the "
            "checkpoint's saved hyper-parameters, a YAML or JSON config nor "
            f"train.py's argparse defaults give it: add `{missing[0]}: <value>` "
            "to a config file next to the model",
        )
    values = {f"argument.{k}": v for k, v in arguments.items()}
    values.update({f"default.{k}": v for k, v in state["defaults"].items()})
    plain = {k: v.value for k, v in arguments.items()}
    text = generate.call_text(plain, class_count)
    return text, values, class_count


def carry_head(
    state: Mapping[str, Any],
    category: TaskCategory,
    task: UseCaseTask,
    class_count: str | None,
) -> tuple[head.Head, dict[str, Any] | None, list[str], list[str]]:
    """The head plan, the weights without the old head, and the report lines."""
    trained = None
    if class_count is not None:
        trained = state["arguments"].get(class_count) or state["defaults"].get(
            class_count
        )
    trained = trained or state.get("trained_classes")
    plan = head.plan(
        state, category, task.counts.get("output_classes"), class_count, trained
    )
    weights = state.get("weights")
    notes: list[str] = []
    changed: list[str] = []
    if plan.dropped and weights:
        weights = {k: v for k, v in weights.items() if k not in plan.dropped}
        layer = plan.dropped[0].rsplit(".", 1)[0]
        notes.append(
            f"the head `{layer}` was trained for {plan.trained} classes and starts "
            f"fresh for {task.counts['output_classes']}, so its weights are left out"
        )
        changed.append(
            f"{layer}: {plan.trained} -> {task.counts['output_classes']} classes"
        )
    return plan, weights, notes, changed


def _gate(files: list[tuple[str, str, list[int]]], local: frozenset[str]) -> None:
    """Refuse the first thing the upload check would, at the peer's line."""
    found: list[tuple[str, Finding]] = []
    for where, text, origin in files:
        for finding in scan(ast.parse(text), local.__contains__):
            line = origin[finding.line - 1] if 0 < finding.line <= len(origin) else 0
            found.append(
                (where, type(finding)(finding.cause, line, finding.what, finding.why))
            )
    refuse_first(found)


def build(
    recognition: Recognition, task: UseCaseTask, workdir: Path
) -> GeneratedPackage:
    state = recognition.state
    require_use_case(task)
    category = TaskCategory(task.category)
    check_forward(state, category)
    shaken = shake(state["tree"], list(state["roots"]))
    call, values, class_count = construct(state, category)
    preamble = ""
    weights = state.get("weights")
    plan, head_notes, head_changes = head.Head(), list[str](), list[str]()
    if state.get("config") is not None:
        call, preamble = remote_call(state, task)
    else:
        plan, weights, head_notes, head_changes = carry_head(
            state, category, task, class_count
        )
    entry = _entry_source(state, category, call, preamble, plan)
    _gate_package(shaken, entry)
    files = [GeneratedFile(f"{f.name}.py", f.text) for f in shaken.modules]
    files.append(GeneratedFile(generate.ENTRY_FILE, entry))
    saved = None
    if weights:
        saved = save(weights, workdir / f"{state['stem']}_weights.safetensors")
    compared = state.get("compared_output", ComparedOutput.MODEL)
    if plan.changed:
        compared = ComparedOutput.BACKBONE
    proof, proof_notes = _proof(state, shaken)
    values.update(recognition.values)
    values["entry_point"] = SourcedValue(
        state["class_name"], Provenance(ValueSource.REPO_FILE, state["entry_detail"])
    )
    return GeneratedPackage(
        family=FAMILY,
        files=tuple(files),
        entry_file=generate.ENTRY_FILE,
        header=generate.header(task, state.get("found", {})),
        proof=proof,
        compared_output=compared,
        values=values,
        weights=saved,
        tokenizer=_padded_tokenizer(state.get("tokenizer"), workdir),
        changed_arguments=(
            *shaken.changed_arguments,
            *state.get("changed", ()),
            *head_changes,
        ),
        notes=(*state.get("notes", ()), *shaken.notes, *head_notes, *proof_notes),
    )


def _entry_source(
    state: Mapping[str, Any],
    category: TaskCategory,
    call: str,
    preamble: str,
    plan: head.Head,
) -> str:
    """The generated entry file, importing the peer class under a free name."""
    resize = (plan.resize, plan.trained) if plan.resize and plan.trained else None
    module = flat_name(state["module"])
    # The entry file defines ``MyModel`` itself, so a peer class of that name is
    # imported under another one.
    peer = state["class_name"]
    alias = f"Peer{peer}" if peer == ENTRY_CLASS else peer
    imports = [
        f"from {module} import {peer}" + (f" as {alias}" if alias != peer else ""),
        *state.get("imports", ()),
    ]
    entry = generate.entry_source(
        imports=imports,
        class_name=alias,
        construct=call,
        adapter=bool(state["adapter"]) and not generate.is_self_supervised(category),
        resize=resize,
        category=category,
        preamble=preamble,
    )
    return entry


def _gate_package(shaken: Shaken, entry: str) -> None:
    """Refuse the peer's modules, then the generated entry file, at the gate."""
    names = frozenset(flat.name for flat in shaken.modules)
    _gate(
        [(f.source.relative, f.text, f.origin) for f in shaken.modules],
        names | {"my_model"},
    )
    try:
        _gate([(f"generated {generate.ENTRY_FILE}", entry, [])], names)
    except ConversionRefusedError as error:
        raise ConverterWiringError(
            f"the generated entry file fails the gate: {error}"
        ) from error


def _proof(state: Mapping[str, Any], shaken: Shaken) -> tuple[Proof, list[str]]:
    """The proof the generated package carries, and its notes."""
    proof: Proof | None = state["proof"]
    proof_notes = list[str]()
    if proof is None:
        tree: SourceTree = state["tree"]
        # Importing a dotted module runs every parent package's __init__ first.
        parents = [
            m.tree
            for m in tree.modules.values()
            if m.is_package
            and any(f.source.name.startswith(f"{m.name}.") for f in shaken.modules)
        ]
        proof, proof_notes = proof_for(
            [*(f.source.tree for f in shaken.modules), *parents],
            tree.local_tops,
        )
    return proof, proof_notes


def _padded_tokenizer(tokenizer: Path | None, workdir: Path) -> Path | None:
    """The folder's ``tokenizer.json`` with the padding its config declares baked in."""
    if tokenizer is None:
        return None
    from tracebloc.convert.padding import declared_padding
    from tracebloc.convert.tokenizers import generate_tokenizer_json
    from tracebloc.convert.tokenizers import read_vocabulary

    try:
        config = read_vocabulary(tokenizer.parent).config
    except ConversionRefusedError:
        return tokenizer  # an unreadable sidecar declares nothing
    if declared_padding(config) is None:
        return tokenizer
    return generate_tokenizer_json(tokenizer.parent, workdir / "tokenizer")


def remote_call(state: Mapping[str, Any], task: UseCaseTask) -> tuple[str, str]:
    """A config-built class: its config inlined, the class count set as
    ``num_labels``, and the head's keys as the task sets them (:func:`head_config`)."""
    category = TaskCategory(task.category)
    config = dict(state["config"])
    call = "**CONFIG"
    if generate.has_output_classes(category):
        for key in ("num_labels", "id2label", "label2id", "problem_type"):
            config.pop(key, None)
        call += ", num_labels=output_classes"
    classes = task.counts.get("output_classes")
    config.update(head_config(category, task.class_names, classes))
    return f"{state['config_class']}({call})", generate.config_literal(config)


def proof_for(
    tree_modules: list[ast.Module], local: frozenset[str]
) -> tuple[Proof, list[str]]:
    """EXACT when every package the peer's original modules import is installed
    here, so the original can be built for the comparison; else SHAPE_ONLY."""
    from importlib.util import find_spec

    missing: set[str] = set()
    for module in tree_modules:
        for node in module.body:
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module]
            for name in names:
                top = name.split(".")[0]
                if top not in local and find_spec(top) is None:
                    missing.add(top)
    if not missing:
        return Proof.EXACT, []
    listed = ", ".join(sorted(missing))
    return Proof.SHAPE_ONLY, [
        f"the original needs {listed}, which is not installed here, so the check "
        "is the strict load and every parameter's name and shape (shape-only)"
    ]
