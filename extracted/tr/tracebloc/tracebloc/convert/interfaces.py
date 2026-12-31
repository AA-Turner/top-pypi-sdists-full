"""The converter's family interface.

A family recognises one kind of model from what the model declares about
itself, then fills that family's template for the use case's task. Families
live one per module under ``tracebloc.convert.families``; each module binds its
family to ``FAMILY`` and :func:`discover_families` finds it, so adding a family
edits no shared list.

Stdlib and ``tracebloc`` core only, and the same holds for every family
module at import: a family imports its framework inside its functions, so
discovery works on a bare ``pip install tracebloc``.
"""

from __future__ import annotations

import copy
import importlib
import inspect
import pkgutil
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Mapping, Protocol

from tracebloc.exceptions import ModelValidationError, TraceblocError
from tracebloc.utils.constants import Framework, TaskCategory
from tracebloc.utils.constants import _StringEnum  # pyright: ignore[reportPrivateUsage]
from tracebloc.validation.header_rules import SINGLE_OUTPUT

#: The package whose modules are the shipped families.
FAMILIES_PACKAGE = "tracebloc.convert.families"

#: The module-level name each family module binds its family to.
FAMILY_ATTRIBUTE = "FAMILY"

#: The family every package built from the peer's own code records.
OWN_CODE_FAMILY = "own_code"

#: A family's ``name``: the stable id the report records.
_FAMILY_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class ValueSource(_StringEnum):
    """Where a value came from."""

    #: The model's own declarations: its config, its weights' keys and shapes.
    MODEL = "model"
    #: A file in the peer's repo, read without running it.
    REPO_FILE = "repo_file"
    #: The use case's dataset.
    DATASET = "dataset"
    #: The fallback, used when neither the model nor the dataset has the value.
    DEFAULT = "default"


@dataclass(frozen=True)
class Provenance:
    """A value's source, where in it, and whether a check confirmed it.

    ``verified`` records that no value is guessed without a check: true
    once the checkpoint's strict load, a forward pass or the dataset confirmed
    it, false for a value only read, such as dropout.
    """

    source: ValueSource
    detail: str = ""  # e.g. "config.json", "train.py:42", "dataset"
    verified: bool = False


@dataclass(frozen=True)
class SourcedValue:
    """One value the converter determined, with its :class:`Provenance`."""

    value: Any
    provenance: Provenance


def _frozen(mapping: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType(dict(mapping))


@dataclass(frozen=True)
class ConversionInput:
    """What the peer handed in: a path, or a live object.

    A path is a ``.py``, a ``.zip``, a folder or a checkpoint. Exactly one of
    ``path`` and ``live_object`` is set.
    """

    path: Path | None = None
    live_object: Any = None

    def __post_init__(self) -> None:
        if (self.path is None) == (self.live_object is None):
            raise ValueError("a ConversionInput is one path or one live object")


@dataclass(frozen=True)
class Recognition:
    """What a family's recogniser read from the input, before any task.

    ``declared_task`` is the head the checkpoint was saved with. It is only
    the provisional default for an SDK upload without ``dataset_id``; the use
    case's task always wins, and a bare backbone declares none.
    ``values`` holds what the report records and later steps read: the entry
    point, the class names (``id2label``) and normalisation.
    ``state`` is the family's own, read back only by its ``build``.
    """

    family: str
    source: ConversionInput
    framework: Framework
    declared_task: TaskCategory | None = None
    values: Mapping[str, SourcedValue] = field(default_factory=dict[str, SourcedValue])
    state: Mapping[str, Any] = field(default_factory=dict[str, Any])

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", _frozen(self.values))
        object.__setattr__(self, "state", _frozen(self.state))


#: Counts taken from the model first, then regenerated from the dataset at link.
COUNT_NAMES = (
    "output_classes",
    "num_feature_points",
    "sequence_length",
    "vocab_size",
    "forecast_horizon",
)


@dataclass(frozen=True)
class UseCaseTask:
    """The task a package is built for: the use case names it.

    ``from_use_case`` is false only for an SDK upload without ``dataset_id``,
    where ``category`` is the checkpoint's declared head and the package is
    regenerated at link. ``counts`` are keyed by :data:`COUNT_NAMES`;
    ``class_names`` are the dataset's, which the head's rows are aligned to.
    A :data:`SINGLE_OUTPUT` task's ``output_classes`` is 1, whatever is counted.
    """

    category: TaskCategory
    from_use_case: bool
    counts: Mapping[str, int] = field(default_factory=dict[str, int])
    class_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        unknown = sorted(set(self.counts) - set(COUNT_NAMES))
        if unknown:
            raise ValueError(f"unknown counts {unknown}; the counts are {COUNT_NAMES}")
        for name, count in self.counts.items():
            # The annotation is not enforced: a caller can hand in any value.
            if isinstance(count, bool) or not isinstance(count, int) or count < 1:  # pyright: ignore[reportUnnecessaryIsInstance]
                raise ValueError(f"count {name} must be a positive int, got {count!r}")
        if self.category in SINGLE_OUTPUT:
            object.__setattr__(self, "counts", {**self.counts, "output_classes": 1})
        object.__setattr__(self, "counts", _frozen(self.counts))
        object.__setattr__(self, "class_names", tuple(self.class_names))

    def probe(self, output_classes: int) -> UseCaseTask:
        """A copy whose head is ``output_classes`` wide, even for a
        :data:`SINGLE_OUTPUT` task; for building a probe, never a package."""
        # The annotation is not enforced: a caller can hand in any value.
        wrong_type = not isinstance(output_classes, int)  # pyright: ignore[reportUnnecessaryIsInstance]
        if wrong_type or isinstance(output_classes, bool) or output_classes < 1:
            raise ValueError(f"a probe needs a positive width, got {output_classes!r}")
        probed = copy.copy(self)
        counts = {**self.counts, "output_classes": output_classes}
        object.__setattr__(probed, "counts", _frozen(counts))
        return probed


class Proof(_StringEnum):
    """How the generated model is compared with the original."""

    #: Own code with its own weights.
    EXACT = "exact"
    #: A family template, or weights shipped in bf16.
    TOLERANCE = "tolerance"
    #: The original cannot be built where the check runs.
    SHAPE_ONLY = "shape_only"


class ComparedOutput(_StringEnum):
    """Which output the comparison uses."""

    #: The model's output, before any head change.
    MODEL = "model"
    #: The backbone's output, when the task's head starts fresh.
    BACKBONE = "backbone"


@dataclass(frozen=True)
class GeneratedFile:
    """One model file of the package: a root-level ``.py``, no folders."""

    name: str
    source: str

    def __post_init__(self) -> None:
        if Path(self.name).name != self.name or not self.name.endswith(".py"):
            raise ValueError(f"{self.name!r} is not a root-level .py file name")


@dataclass(frozen=True)
class GeneratedPackage:
    """What a family's ``build`` produces for one task.

    The package writer puts ``header`` in today's header format at the top of
    ``entry_file``, the file that defines the zero-argument ``MyModel``.
    ``header`` always names ``framework`` and ``category``; ``values`` are the
    ones the plan and report carry but the header does not (normalisation,
    class names). ``weights`` and ``tokenizer`` sit in the build's work
    directory. ``changed_arguments`` are the downloads switched off and
    ``notes`` the report's other lines, such as the standard attention path.
    """

    family: str
    files: tuple[GeneratedFile, ...]
    entry_file: str
    header: Mapping[str, SourcedValue]
    proof: Proof
    compared_output: ComparedOutput
    values: Mapping[str, SourcedValue] = field(default_factory=dict[str, SourcedValue])
    weights: Path | None = None
    tokenizer: Path | None = None
    changed_arguments: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        names = [generated.name for generated in self.files]
        if not names:
            raise ValueError("a package has at least one model file")
        if len(set(names)) != len(names):
            raise ValueError(
                f"duplicate model file names in {names} (model files are flat)"
            )
        if self.entry_file not in names:
            raise ValueError(f"entry file {self.entry_file!r} is not among {names}")
        missing = [
            name for name in ("framework", "category") if name not in self.header
        ]
        if missing:
            raise ValueError(
                f"the header always declares framework and category; missing {missing}"
            )
        Framework(self.header["framework"].value)
        TaskCategory(self.header["category"].value)
        object.__setattr__(self, "files", tuple(self.files))
        object.__setattr__(self, "header", _frozen(self.header))
        object.__setattr__(self, "values", _frozen(self.values))
        object.__setattr__(self, "changed_arguments", tuple(self.changed_arguments))
        object.__setattr__(self, "notes", tuple(self.notes))


class RefusalCause(_StringEnum):
    """The causes conversion stops for, before anything uploads."""

    #: An image backbone for a text use case, or the reverse.
    MODALITY = "modality"
    #: The library has no class for the task for this backbone.
    NO_TASK_CLASS = "no_task_class"
    #: The task needs a non-head part the checkpoint does not carry.
    MISSING_PART = "missing_part"
    #: An import not on the task family's allowlist.
    IMPORT_NOT_ALLOWED = "import_not_allowed"
    #: A standard-library module outside the admitted set.
    STDLIB_REFUSED = "stdlib_refused"
    #: A compiled extension, or a library that needs compiled GPU code.
    COMPILED_CODE = "compiled_code"
    #: A ``forward`` that needs inputs the task does not give.
    TASK_INPUTS = "task_inputs"
    #: A class that exists only after a registry runs.
    REGISTRY_BUILDER = "registry_builder"
    #: Terms that forbid redistribution.
    LICENCE = "licence"
    #: Nothing to train from: TorchScript, ONNX, a pickled module without its source.
    NO_SOURCE = "no_source"
    #: Over a parameter or weights cap.
    SIZE_CAP = "size_cap"
    #: A family that is blocked.
    BLOCKED_FAMILY = "blocked_family"
    #: Local library versions differ from the training image's.
    VERSIONS = "versions"
    #: The model's own code raises when it is imported, built or read.
    CODE_FAILS = "code_fails"


class ConversionRefusedError(ModelValidationError):
    """A hard stop: one message naming the cause and the way forward.

    Shown without a traceback, as the platform's own refusals are.
    """

    def __init__(self, cause: RefusalCause, message: str):
        message = message.strip()
        if not message or "\n" in message:
            raise ValueError("a refusal is one non-empty line")
        self.cause = RefusalCause(cause)
        self.message = message
        super().__init__(message)

    def _render_traceback_(self) -> list[str]:
        return [self.message]


class Family(Protocol):
    """One known family.

    ``name`` is a class attribute, so discovery reads it without running the
    family. ``recognise`` reads the input's declarations and never imports or
    executes the input's code; it returns ``None`` when the input is not this
    family's. ``build`` fills the template for ``task`` into ``workdir`` (a
    temp directory), and raises :class:`ConversionRefusedError` when the
    backbone cannot serve the task. It runs again at link with the
    dataset's counts, so it reads only ``recognition`` and ``task``.

    The peer's own code takes the same two steps outside discovery: it is
    what runs when no family recognises the input.

    A family may also define ``build_original(recognition, package)``, the
    model the acceptance check compares the package's output with: the
    original; when ``package.compared_output`` is the backbone's, its backbone
    or a model with its head at the same path; ``None`` when it cannot be
    built here. Without it the check is
    shape-only. ``recognition.state["tokenizer_original"]``, when set, names
    the peer's tokenizer file or folder for the token-id check.
    """

    name: str

    def recognise(self, source: ConversionInput) -> Recognition | None: ...

    def build(
        self, recognition: Recognition, task: UseCaseTask, workdir: Path
    ) -> GeneratedPackage: ...


class ConverterWiringError(TraceblocError):
    """A family module or a hook is wired wrongly: a defect, not a refusal."""


def _check_family(module_name: str, family: Any) -> str:
    """The family's name, read statically so no family code runs."""
    name = inspect.getattr_static(family, "name", None)
    if not isinstance(name, str) or not _FAMILY_NAME.match(name):
        raise ConverterWiringError(
            f"{module_name}.{FAMILY_ATTRIBUTE} needs a plain str `name` matching "
            f"{_FAMILY_NAME.pattern}, got {name!r}"
        )
    for method in ("recognise", "build"):
        if not callable(inspect.getattr_static(family, method, None)):
            raise ConverterWiringError(
                f"{module_name}.{FAMILY_ATTRIBUTE} has no {method}()"
            )
    return name


def discover_families(package: str = FAMILIES_PACKAGE) -> tuple[Family, ...]:
    """Import every module of ``package`` and return its families, by module name.

    Runs nothing of a family but its module's import. A module without
    ``FAMILY``, a family missing part of the interface, or two families with
    one name raise :class:`ConverterWiringError`.
    """
    root = importlib.import_module(package)
    module_names = sorted(
        info.name for info in pkgutil.iter_modules(root.__path__, prefix=f"{package}.")
    )
    families: list[Family] = []
    owner_of: dict[str, str] = {}
    for module_name in module_names:
        module = importlib.import_module(module_name)
        if FAMILY_ATTRIBUTE not in vars(module):
            raise ConverterWiringError(f"{module_name} binds no {FAMILY_ATTRIBUTE}")
        family = vars(module)[FAMILY_ATTRIBUTE]
        name = _check_family(module_name, family)
        if name in owner_of:
            raise ConverterWiringError(
                f"family name {name!r} is claimed by both "
                f"{owner_of[name]} and {module_name}"
            )
        owner_of[name] = module_name
        families.append(family)
    return tuple(families)


@dataclass(frozen=True)
class CheckFinding:
    """One check's result, as the report records it."""

    check: str
    passed: bool
    detail: str = ""


class TokenIdCheck(Protocol):
    """A hook checking that the generated ``tokenizer.json`` gives the original's ids.

    ``original`` is the peer's tokenizer file or folder, ``generated`` the
    package's ``tokenizer.json``.
    """

    def __call__(self, original: Path, generated: Path) -> CheckFinding: ...


@dataclass(frozen=True)
class LicenceConfirmation:
    """The peer's confirmation that they may use the weights in a data owner's environment.

    ``at`` is ISO 8601 in UTC; ``via`` is ``argument`` or ``asked``; ``statement``
    is the sentence they confirmed.
    """

    by: str
    at: str
    via: str
    statement: str


@dataclass(frozen=True)
class Licence:
    """A record of a model's licence and gating.

    ``name`` is ``None`` when none was found, which is normal for own code.
    It is an SPDX id when ``spdx`` is true; ``text`` is the declaration as found.
    """

    name: str | None
    gated: bool
    provenance: Provenance
    spdx: bool = False
    text: str = ""
    confirmation: LicenceConfirmation | None = None


class LicenceReader(Protocol):
    """A hook that reads the licence and gating.

    A model whose terms forbid redistribution raises :class:`ConversionRefusedError`.
    """

    def __call__(
        self, source: ConversionInput, recognition: Recognition | None
    ) -> Licence: ...


@dataclass(frozen=True)
class Hook:
    """A function a later module provides, found by name.

    :meth:`load` returns ``None`` until that module exists. A module that
    exists without the agreed callable is a wiring error.
    """

    module: str
    attribute: str

    def load(self) -> Callable[..., Any] | None:
        try:
            module = importlib.import_module(self.module)
        except ModuleNotFoundError as error:
            if error.name == self.module:
                return None
            raise
        hook = vars(module).get(self.attribute)
        if not callable(hook):
            raise ConverterWiringError(
                f"{self.module} defines no callable {self.attribute}"
            )
        return hook


#: The token-id check, a :class:`TokenIdCheck`.
TOKEN_ID_HOOK = Hook("tracebloc.convert.tokenizers", "check_token_ids")

#: The licence reader, a :class:`LicenceReader`.
LICENCE_HOOK = Hook("tracebloc.convert.licence", "read_licence")
