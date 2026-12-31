"""Hugging Face transformers: the use case names the task, any checkpoint fine-tunes.

A folder is recognised by its ``config.json`` ``model_type``, read without
running anything; a config saved without one names it through its
``architectures``, which transformers' own mappings resolve. A config with an
``auto_map`` ships its own model code, so
the folder is the own-code converter's, not this family's. A sentence-transformers
folder is the transformer its ``modules.json`` names. A folder saved for
EvolutionaryScale's ``esm`` package is refused, naming ESM C's transformers checkpoint.

``build`` makes ``AutoModelFor<the use case's task>`` from the checkpoint's own
config and loads the checkpoint into it with transformers' own loader, which
moves the keys under the task class's ``base_model_prefix``. The backbone keeps
its weights, the checkpoint's own head is dropped, and the task's head starts
fresh. Stdlib and ``tracebloc`` core at import.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path
from typing import Any, Mapping, cast

from tracebloc.convert.families.hf._build import head_prefixes, load, model_source
from tracebloc.convert.families.hf._build import with_pad_token_id, write_weights
from tracebloc.convert.families.hf._model_type import AUTO_PACKAGE, CONFIG_FILE, auto_mapping
from tracebloc.convert.families.hf._model_type import mapping_names, model_type_of
from tracebloc.convert.families.hf._original import original_model
from tracebloc.convert.families.vision import read_normalisation
from tracebloc.convert.heads import head_config
from tracebloc.convert.hub_folder import ST_MODULES, module_notes, read_json
from tracebloc.convert.hub_folder import refuse_unread_weights, st_modules
from tracebloc.convert.interfaces import ComparedOutput, ConversionInput, Proof
from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.owncode.claim import leaves_to_own_code
from tracebloc.convert.interfaces import GeneratedFile, GeneratedPackage, Recognition
from tracebloc.convert.interfaces import Provenance, SourcedValue, ValueSource
from tracebloc.convert.interfaces import UseCaseTask
from tracebloc.utils.constants import Framework, TaskCategory
from tracebloc.validation.header_rules import NO_OUTPUT_CLASSES, SELF_SUPERVISED_NLP
from tracebloc.validation.header_rules import SHAPE_VALUES

#: What transformers loads a folder's PyTorch weights from, shards included.
WEIGHT_FILES = (
    "model.safetensors",
    "model.safetensors.index.json",
    "pytorch_model.bin",
    "pytorch_model.bin.index.json",
)
#: Where EvolutionaryScale's ``esm`` package keeps a model's weights
#: (``esmc-300m-2024-12``'s ``data/weights/esmc_300m_2024_12_v0.pth``).
ESM_PACKAGE_WEIGHTS = "data/weights/esm*.pth"
#: ESM C as transformers reads it (``model_type`` ``esmc``).
ESMC_CHECKPOINTS = "biohub/ESMC-300M-hf, ESMC-600M-hf or ESMC-6B-hf"

#: The Auto class each task is built with, and the mapping in
#: ``transformers.models.auto.modeling_auto`` naming its class per
#: ``model_type``. Earlier rows win as a checkpoint's declared head.
TASK_CLASSES: dict[TaskCategory, tuple[str, str]] = {
    TaskCategory.IMAGE_CLASSIFICATION: (
        "AutoModelForImageClassification",
        "MODEL_FOR_IMAGE_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.SEMANTIC_SEGMENTATION: (
        "AutoModelForSemanticSegmentation",
        "MODEL_FOR_SEMANTIC_SEGMENTATION_MAPPING_NAMES",
    ),
    TaskCategory.OBJECT_DETECTION: (
        "AutoModelForObjectDetection",
        "MODEL_FOR_OBJECT_DETECTION_MAPPING_NAMES",
    ),
    TaskCategory.TEXT_CLASSIFICATION: (
        "AutoModelForSequenceClassification",
        "MODEL_FOR_SEQUENCE_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.SENTENCE_PAIR_CLASSIFICATION: (
        "AutoModelForSequenceClassification",
        "MODEL_FOR_SEQUENCE_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION: (
        "AutoModelForSequenceClassification",
        "MODEL_FOR_SEQUENCE_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.TEXT_REGRESSION: (
        "AutoModelForSequenceClassification",
        "MODEL_FOR_SEQUENCE_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.TOKEN_CLASSIFICATION: (
        "AutoModelForTokenClassification",
        "MODEL_FOR_TOKEN_CLASSIFICATION_MAPPING_NAMES",
    ),
    TaskCategory.MASKED_LANGUAGE_MODELING: (
        "AutoModelForMaskedLM",
        "MODEL_FOR_MASKED_LM_MAPPING_NAMES",
    ),
    TaskCategory.CAUSAL_LANGUAGE_MODELING: (
        "AutoModelForCausalLM",
        "MODEL_FOR_CAUSAL_LM_MAPPING_NAMES",
    ),
    TaskCategory.SEQ2SEQ: (
        "AutoModelForSeq2SeqLM",
        "MODEL_FOR_SEQ_TO_SEQ_CAUSAL_LM_MAPPING_NAMES",
    ),
    TaskCategory.EMBEDDINGS: ("AutoModel", "MODEL_MAPPING_NAMES"),
}
#: An encoder-only backbone that is not its model type's ``AutoModel``
#: (``T5EncoderModel``) serves embeddings as itself.
TEXT_ENCODER = ("AutoModelForTextEncoding", "MODEL_FOR_TEXT_ENCODING_MAPPING_NAMES")

#: Config keys that are the hub's bookkeeping or the saved head's, not the
#: backbone's shape: the use case sets the head. ``_named_class`` puts
#: ``architectures`` back for a model type with several classes for the task.
DROPPED_CONFIG_KEYS = frozenset(
    {
        "architectures",
        "auto_map",
        "transformers_version",
        "dtype",
        "torch_dtype",
        "id2label",
        "label2id",
        "num_labels",
        "problem_type",
    }
)

IMAGE_TASKS = frozenset(SHAPE_VALUES["image_size"])
#: The tasks whose input is text: those reading a sequence length, not features.
TEXT_TASKS = frozenset(SHAPE_VALUES["sequence_length"]) - frozenset(
    SHAPE_VALUES["num_feature_points"]
)
DEFAULT_BATCH_SIZE = 16
_DEFAULT = Provenance(ValueSource.DEFAULT, "default")


def _sourced(value: Any, detail: str, verified: bool = False) -> SourcedValue:
    return SourcedValue(value, Provenance(ValueSource.MODEL, detail, verified))


def _modality(model_type: str) -> str | None:
    """``"text"`` or ``"images"``, from transformers' tokenizer and image-processor
    mappings; ``None`` for a model with both or neither."""
    text = (
        model_type
        in importlib.import_module(f"{AUTO_PACKAGE}.tokenization_auto").TOKENIZER_MAPPING_NAMES
    )
    images = (
        model_type
        in importlib.import_module(
            f"{AUTO_PACKAGE}.image_processing_auto"
        ).IMAGE_PROCESSOR_MAPPING_NAMES
    )
    return "text" if text and not images else "images" if images and not text else None


def _sentence_transformer(folder: Path) -> tuple[Path, tuple[str, ...] | None]:
    """The folder holding the transformer, and a sentence-transformers folder's
    pooling modes (``None`` when it is not one)."""
    inside = {
        kind: folder / path
        for kind, path in dict(st_modules(folder)).items()
        if (folder / path).resolve().is_relative_to(folder.resolve())
    }
    if "Transformer" not in inside:
        return folder, None
    pooling: dict[str, object] | None = (
        read_json(inside["Pooling"] / CONFIG_FILE) if "Pooling" in inside else None
    )
    modes = tuple(
        sorted(
            re.sub(r"^pooling_mode_|_tokens?$", "", key)
            for key, on in (pooling or {}).items()
            if key.startswith("pooling_mode_") and on is True
        )
    )
    return inside["Transformer"], modes


def _refuse_esm_package_layout(folder: Path) -> None:
    """Refuse a folder saved for EvolutionaryScale's ``esm`` package (ESM C, ESM3):
    weights under ``ESM_PACKAGE_WEIGHTS`` and no ``model_type``. That package is
    not on the training images; transformers reads ESM C's own checkpoint."""
    found = sorted(folder.glob(ESM_PACKAGE_WEIGHTS))
    if found:
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{folder.name} holds {found[0].name}, saved for EvolutionaryScale's "
            "esm package, which the training images do not carry; for ESM C, bring "
            f"its transformers checkpoint instead ({ESMC_CHECKPOINTS})",
        )


def _has_weights(folder: Path) -> bool:
    if any((folder / name).is_file() for name in WEIGHT_FILES):
        return True
    refuse_unread_weights(folder)
    return False


def _class_names(config: Mapping[str, Any]) -> tuple[str, ...]:
    """The saved head's class names, in index order; empty when none are declared."""
    id2label = config.get("id2label")
    if not isinstance(id2label, dict):
        return ()
    try:
        labels = cast("dict[str, object]", id2label)  # a parsed config.json: str keys
        ordered = sorted((int(index), str(name)) for index, name in labels.items())
    except (TypeError, ValueError):
        return ()
    return tuple(name for _, name in ordered)


def _declared_task(model_type: str, architecture: str | None) -> TaskCategory | None:
    """The head the checkpoint was saved with; a bare backbone declares none."""
    for category, (_, mapping) in TASK_CLASSES.items():
        if category is TaskCategory.EMBEDDINGS:
            continue
        if architecture in mapping_names(auto_mapping(mapping).get(model_type)):
            return category
    return None


def _image_values(folder: Path, config: Mapping[str, Any]) -> dict[str, SourcedValue]:
    """Normalisation from ``preprocessor_config.json``; the side from ``config.json``."""
    values = read_normalisation(folder)
    side: object = config.get("image_size")
    if isinstance(side, (list, tuple)) and side:
        side = cast("list[object] | tuple[object, ...]", side)[-1]
    if isinstance(side, int) and not isinstance(side, bool) and side > 0:
        values["image_size"] = _sourced(side, f"{CONFIG_FILE} image_size")
    return values


def task_class(state: Mapping[str, Any], category: TaskCategory, label: str) -> str:
    """The class built for ``category``; refuse, in one message, a task the
    backbone cannot serve."""
    model_type, reads = state["model_type"], _modality(state["model_type"])
    gives = "images" if category in IMAGE_TASKS else None
    gives = "text" if category in TEXT_TASKS else gives
    if gives is None or reads not in (None, gives):
        raise ConversionRefusedError(
            RefusalCause.MODALITY,
            f"{label} takes {reads or 'text or images'}, and a {category} use case "
            f"gives {gives or 'neither'}; bring a model built for {category}",
        )
    if category is TaskCategory.OBJECT_DETECTION:
        raise ConversionRefusedError(
            RefusalCause.BLOCKED_FAMILY,
            f"{label} is a Hugging Face model, and object_detection trains only "
            "torchvision detectors and YOLO; bring one of those",
        )
    auto_class, mapping = TASK_CLASSES.get(category, ("", ""))
    encoder, encoders = TEXT_ENCODER
    architecture = state["architecture"]
    if (
        category is TaskCategory.EMBEDDINGS
        and architecture in mapping_names(auto_mapping(encoders).get(model_type))
        and architecture not in mapping_names(auto_mapping(mapping).get(model_type))
    ):
        return encoder
    if not mapping or not mapping_names(auto_mapping(mapping).get(model_type)):
        import transformers

        raise ConversionRefusedError(
            RefusalCause.NO_TASK_CLASS,
            f"transformers {transformers.__version__} has no {category} class for "
            f"model_type {model_type!r}, so {label} cannot serve a {category} use "
            f"case; bring a model built for {category}",
        )
    return auto_class


def _named_class(state: Mapping[str, Any], auto_class: str) -> dict[str, list[str]]:
    """The config key that names the class ``auto_class`` builds, for a model type
    with several (``deit``): transformers reads it to pick one, and raises without
    it. The checkpoint's own class when it is one of them, else transformers'
    default, the first. Empty for a model type with one class."""
    mapping = dict([*TASK_CLASSES.values(), TEXT_ENCODER])[auto_class]
    names = mapping_names(auto_mapping(mapping).get(state["model_type"]))
    if len(names) < 2:
        return {}
    own = state["architecture"]
    return {"architectures": [own if own in names else names[0]]}


def _classes(
    task: UseCaseTask, values: Mapping[str, SourcedValue], label: str
) -> SourcedValue | None:
    if task.category in NO_OUTPUT_CLASSES:
        return None
    if "output_classes" in task.counts:
        dataset = Provenance(ValueSource.DATASET, "dataset", verified=True)
        return SourcedValue(task.counts["output_classes"], dataset)
    if "output_classes" in values:
        return values["output_classes"]
    raise ConversionRefusedError(
        RefusalCause.NO_TASK_CLASS,
        f"{label} declares no classes for {task.category}; upload it with "
        "dataset_id so the use case names them",
    )


def _text_values(
    model: Any,
    state: Mapping[str, Any],
    task: UseCaseTask,
    workdir: Path,
    header: dict[str, SourcedValue],
    values: dict[str, SourcedValue],
) -> Path:
    """Generate the ``tokenizer.json``; add the sequence length and vocabulary."""
    from tracebloc.convert.tokenizers import TOKENIZER_FILE, generate_tokenizer_json
    from tracebloc.convert.tokenizers import read_vocabulary
    from tracebloc.convert.families.hf._length import sourced_sequence_length
    from tracebloc.utils.sequence_length import choose_sequence_length
    from tracebloc.utils.sequence_length import resolve_sequence_limit

    folder = Path(state["folder"])
    vocabulary = read_vocabulary(folder)
    files = ", ".join(sorted(path.name for path in vocabulary.files.values()))
    values["tokenizer_source"] = _sourced(str(vocabulary.kind), files or folder.name)
    tokenizer = generate_tokenizer_json(folder, workdir)
    limit = resolve_sequence_limit(
        model,
        category=str(task.category),
        batch_size=DEFAULT_BATCH_SIZE,
        tokenizer_path=folder / TOKENIZER_FILE,
    )
    length = choose_sequence_length(limit, task.counts.get("sequence_length"))
    header["sequence_length"] = sourced_sequence_length(length)
    vocab_size = state["config"].get("vocab_size")
    if task.category in SELF_SUPERVISED_NLP and isinstance(vocab_size, int):
        header["vocab_size"] = _sourced(vocab_size, f"{CONFIG_FILE} vocab_size")
    return tokenizer


class HuggingFaceFamily:
    name = "hf"

    def recognise(self, source: ConversionInput) -> Recognition | None:
        path = source.path
        if path is None or not path.is_dir():
            return None
        folder, pooling = _sentence_transformer(path)
        config = read_json(folder / CONFIG_FILE)
        model_type = model_type_of(folder, config)
        if model_type is None:
            _refuse_esm_package_layout(folder)
            return None
        if "auto_map" in config:
            return None  # the model ships its own code: the own-code converter's
        saved = next((folder / n for n in WEIGHT_FILES if (folder / n).is_file()), None)
        if leaves_to_own_code(path, saved):
            return None  # so does a model class config.json does not name
        from tracebloc.compat.frameworks import require_module

        transformers = require_module("transformers", "converting a Hugging Face model")
        read_from = CONFIG_FILE
        if config.get("model_type") != model_type:
            read_from = f"{CONFIG_FILE} architectures"
            config = {**config, "model_type": model_type}
        known = importlib.import_module(f"{AUTO_PACKAGE}.configuration_auto")
        if model_type not in known.CONFIG_MAPPING_NAMES:
            raise ConversionRefusedError(
                RefusalCause.NO_TASK_CLASS,
                f"transformers {transformers.__version__} knows no model_type "
                f"{model_type!r}, so {folder.name} cannot be built; install the "
                "transformers version the model was saved with",
            )
        weights = _has_weights(folder)
        architectures = mapping_names(config.get("architectures"))
        architecture = architectures[0] if architectures else None
        declared = _declared_task(model_type, architecture)
        if pooling is not None:
            declared = TaskCategory.EMBEDDINGS
        label = architecture or model_type
        values = {
            "entry_point": _sourced(label, CONFIG_FILE, weights),
            "model_type": _sourced(model_type, read_from),
        }
        names = _class_names(config)
        if names:
            values["id2label"] = _sourced(names, f"{CONFIG_FILE} id2label")
        count: Any = len(names)
        read = "id2label"
        if not count:
            count, read = config.get("num_labels"), "num_labels"
        has_classes = declared is not None and declared not in NO_OUTPUT_CLASSES
        if has_classes and isinstance(count, int) and count > 0:
            values["output_classes"] = _sourced(count, f"{CONFIG_FILE} {read}")
        if _modality(model_type) != "text":
            values.update(_image_values(folder, config))
        if pooling is not None:
            values["pooling"] = _sourced(pooling, f"{ST_MODULES} Pooling")
        state = {
            "folder": str(folder),
            "model_type": model_type,
            "architecture": architecture,
            "config": {
                key: value
                for key, value in config.items()
                if key not in DROPPED_CONFIG_KEYS and not key.startswith("_")
            },
            "weights": weights,
            "pooling": pooling,
            "notes": module_notes(path, folder),
        }
        return Recognition(
            family=self.name,
            source=source,
            framework=Framework.PYTORCH,
            declared_task=declared,
            values=values,
            state=state,
        )

    def build(
        self, recognition: Recognition, task: UseCaseTask, workdir: Path
    ) -> GeneratedPackage:
        state, values = recognition.state, recognition.values
        category = task.category
        label = values["entry_point"].value
        auto_class = task_class(state, category, label)
        classes = _classes(task, values, label)
        count = classes.value if classes is not None else None
        head = head_config(category, task.class_names, count)
        named = _named_class(state, auto_class)
        state = {**state, "config": {**state["config"], **head, **named}}
        model, fresh, dropped = load(state, auto_class, classes, category, label)
        wrapper = None
        if category is TaskCategory.IMAGE_CLASSIFICATION:
            wrapper = model.base_model_prefix or "model"
        stem = re.sub(r"\W", "_", f"{state['model_type']}_{category}")
        weights = None
        if state["weights"]:
            weights = workdir / f"{stem}_weights.safetensors"
            write_weights(model, wrapper, weights)
        provenance = Provenance(ValueSource.DATASET, "use case")
        if not task.from_use_case:
            provenance = Provenance(ValueSource.MODEL, "the checkpoint's head")
        header = {
            "framework": _sourced(Framework.PYTORCH, label),
            "category": SourcedValue(category, provenance),
            "batch_size": SourcedValue(DEFAULT_BATCH_SIZE, _DEFAULT),
        }
        if classes is not None:
            header["output_classes"] = classes
        if category in IMAGE_TASKS:
            header["image_size"] = values["image_size"]
        package_values = {k: v for k, v in values.items() if k not in header}
        tokenizer = None
        if category in TEXT_TASKS:
            tokenizer = _text_values(
                model, state, task, workdir, header, package_values
            )
        prefix = f"{wrapper}." if wrapper else ""
        keys = [prefix + key for key in model.state_dict()]
        heads = head_prefixes((prefix + key for key in fresh), keys)
        if heads:
            fresh_keys = _sourced(heads, "the keys the checkpoint lacks", verified=True)
            package_values["head_prefixes"] = fresh_keys
        notes = [f"the checkpoint's {', '.join(dropped)} dropped"] if dropped else []
        notes.extend(state["notes"])
        if heads:
            notes.append(f"{', '.join(heads)} starts fresh for {category}")
        pooling = state["pooling"]
        if pooling and pooling != ("mean",):
            notes.append(f"declares {', '.join(pooling)} pooling; training mean-pools")
        config = with_pad_token_id(state["config"], model, tokenizer)
        source = model_source(auto_class, config, classes is not None, wrapper)
        return GeneratedPackage(
            family=self.name,
            files=(GeneratedFile(f"{stem}.py", source),),
            entry_file=f"{stem}.py",
            header=header,
            proof=Proof.TOLERANCE,
            compared_output=ComparedOutput.BACKBONE if heads else ComparedOutput.MODEL,
            values=package_values,
            weights=weights,
            tokenizer=tokenizer,
            notes=tuple(notes),
        )

    def build_original(self, recognition: Recognition, package: GeneratedPackage) -> Any:
        """The folder loaded by transformers into the package's task class, from
        the folder's own config; ``None`` when it has no output to compare."""
        state, category = recognition.state, package.header["category"].value
        auto_class = task_class(state, category, recognition.values["entry_point"].value)
        return original_model(state, auto_class, package)


FAMILY = HuggingFaceFamily()
