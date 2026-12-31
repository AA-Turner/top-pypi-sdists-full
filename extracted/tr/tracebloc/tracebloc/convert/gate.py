"""The conversion order: Layer 0, then the known families, then the peer's own code.

* **Layer 0.** A ``.py`` or ``.zip`` whose header passes today's checks is
  uploaded unchanged: nothing is generated or written.
* **A known family.** The families of ``tracebloc.convert.families`` are asked
  in discovery order; the first that recognises the input builds the package.
  A folder that holds the peer's own model (:mod:`.owncode.claim`) is not theirs.
* **The peer's own code.** When no family recognises the input, the own-code
  converter is asked, once its module exists (:data:`OWN_CODE_HOOK`).

What none of them takes stops with one message, except a ``.py`` or ``.zip``
whose header today's checks refuse: it goes down today's path unchanged, so
the peer reads today's message about their header.

A converted package is written next to the input with its report, and is
uploaded only once the acceptance check has passed (:func:`upload_file_for`).
"""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Sequence, cast

from tracebloc.console.logger import say
from tracebloc.convert.interfaces import (
    CheckFinding,
    ConversionInput,
    ConversionRefusedError,
    ConverterWiringError,
    Family,
    GeneratedPackage,
    Hook,
    LICENCE_HOOK,
    Licence,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    UseCaseTask,
    ValueSource,
    _check_family,  # pyright: ignore[reportPrivateUsage]
    discover_families,
)
from tracebloc.convert import acceptance, model_counts
from tracebloc.convert.licence import (
    Confirmation,
    confirm_licence,
    licence_line,
    require_confirmation,
)
from tracebloc.convert.package import (
    PROBE_CLASSES,
    SEED_EXCLUDED_PREFIXES,
    WrittenPackage,
    as_path,
    derive_seed_excluded_prefixes,
    python_sources,
    ship_within_weights_cap,
    write_package,
)
from tracebloc.convert.report import report_document, write_report
from tracebloc.convert.package_folder import (
    output_directory,
    earlier_conversion,
    publish_staged,
    remove_superseded,
)
from tracebloc.convert.zip_sources import no_task_message
from tracebloc.exceptions import ModelValidationError
from tracebloc.utils.constants import PYTORCH_FRAMEWORK
from tracebloc.utils.constants import _StringEnum  # pyright: ignore[reportPrivateUsage]
from tracebloc.utils.errors import format_exception
from tracebloc.validation.header_rules import missing_framework_message, required_values
from tracebloc.validation.rewriter import ModelFileRewriter

#: The own-code converter: a zero-argument callable returning its
#: :class:`~tracebloc.convert.interfaces.Family`.
OWN_CODE_HOOK = Hook("tracebloc.convert.owncode", "own_code_family")

#: Today's refusal of a file that loads a ``torch.hub`` model.
TORCH_HUB_REFUSAL = (
    "We don't support torch hub models, please provide torchvision models"
)

#: ``batch_size`` is not a model property; the header carries this default.
DEFAULT_BATCH_SIZE = 16

#: Model files today's upload takes, in the order it looks for them.
_MODEL_SUFFIXES = (".zip", ".py")


class Layer(_StringEnum):
    """Which step of the conversion order produced the upload."""

    #: The input itself, unchanged.
    LAYER_0 = "layer_0"
    #: A known family's template.
    FAMILY = "family"
    #: The peer's own code, wrapped.
    OWN_CODE = "own_code"


class CheckStatus(_StringEnum):
    """What the acceptance check found."""

    NOT_RUN = "not_run"
    PASSED = "passed"
    FAILED = "failed"


@dataclass(frozen=True)
class Acceptance:
    """The acceptance check's findings; ``None`` until the check has run.

    Passed only when it ran, found something, and every finding passed: a
    check that ran and found nothing has proved nothing.
    """

    findings: tuple[CheckFinding, ...] | None = None

    @property
    def status(self) -> CheckStatus:
        if self.findings is None:
            return CheckStatus.NOT_RUN
        if self.findings and all(finding.passed for finding in self.findings):
            return CheckStatus.PASSED
        return CheckStatus.FAILED


@dataclass(frozen=True)
class ConversionOutcome:
    """What the gate decided, and the model file the upload sends.

    For Layer 0, ``model_file`` is the input itself and nothing was written;
    ``header_refusal`` is today's message when its header was refused and no
    converter took it. Otherwise ``model_file`` is the generated one, beside
    its weights, tokenizer and ``report``.
    """

    layer: Layer
    source: ConversionInput
    model_file: Path
    header_refusal: str | None = None
    recognition: Recognition | None = None
    task: UseCaseTask | None = None
    package: GeneratedPackage | None = None
    written: WrittenPackage | None = None
    licence: Licence | None = None
    acceptance: Acceptance = Acceptance()
    report: Path | None = None

    @property
    def converted(self) -> bool:
        return self.layer is not Layer.LAYER_0

    @property
    def model_name(self) -> str:
        """The path today's ``upload_model`` takes: the model file without its suffix."""
        return str(self.model_file.with_suffix(""))


def resolve_model_file(path: str | os.PathLike[str]) -> Path | None:
    """The ``.py`` or ``.zip`` today's upload resolves ``path`` to, or ``None``.

    ``model`` resolves to ``model.zip``, then ``model.py``, as today, even when
    a folder ``model/`` sits beside them.
    """
    path = as_path(path, "model path")
    if path.suffix in _MODEL_SUFFIXES:
        return path if path.is_file() else None
    for suffix in _MODEL_SUFFIXES:
        candidate = path.parent / f"{path.name}{suffix}"
        if candidate.is_file():
            return candidate
    return None


def header_refusal(model_file: str | os.PathLike[str]) -> str | None:
    """Today's refusal of ``model_file``'s header, or ``None`` when it passes.

    Reads the header with the upload's own rewriter, as today's checks do,
    and runs no model code.
    """
    model_file = as_path(model_file, "model file")
    rewriter = ModelFileRewriter()
    with tempfile.TemporaryDirectory(prefix="tracebloc_layer0_") as raw:
        try:
            sources = python_sources(model_file, Path(raw))
            for source in sources:
                rewriter.get_variables(str(source))  # pyright: ignore[reportUnknownMemberType]
            if not rewriter.framework:
                return missing_framework_message([str(s) for s in sources])
        except (OSError, UnicodeDecodeError, zipfile.BadZipFile) as error:
            return f"{model_file.name} cannot be read: {format_exception(error)}"
        except Exception as error:  # noqa: BLE001 - the header check refuses with a bare Exception
            return str(error).strip() or type(error).__name__
    if rewriter.file_not_allowed:
        return TORCH_HUB_REFUSAL
    return None


def own_code_family() -> Family | None:
    """The own-code converter, once its module exists."""
    factory = OWN_CODE_HOOK.load()
    if factory is None:
        return None
    family = factory()
    _check_family(f"{OWN_CODE_HOOK.module}.{OWN_CODE_HOOK.attribute}()", family)
    return family


def check_acceptance(
    source: ConversionInput,
    recognition: Recognition,
    task: UseCaseTask,
    package: GeneratedPackage,
    written: WrittenPackage,
    *,
    family: Family | None = None,
) -> Acceptance:
    """The acceptance check on a written package: :func:`acceptance.findings`.

    ``family`` defaults to the one ``package.family`` names.
    """
    if family is None:
        named = (*discover_families(), own_code_family())
        family = next((f for f in named if f and f.name == package.family), None)
    return Acceptance(acceptance.findings(recognition, package, written, family))


def _task_for(recognition: Recognition, task: UseCaseTask | None) -> UseCaseTask:
    if task is not None:
        return task
    if recognition.declared_task is None:
        raise ModelValidationError(no_task_message(recognition.source.path))
    return UseCaseTask(recognition.declared_task, from_use_case=False)


def _tokenizer_beside(recognition: Recognition | None) -> Path | None:
    """The ``tokenizer.json`` beside the peer's code: in the folder they brought,
    the one a ``.zip`` unpacked to, or the one a lone ``.py`` sits in. A live
    object brought no folder, so none is looked in (not the working directory)."""
    path = recognition.source.path if recognition is not None else None
    if recognition is None or path is None:
        return None
    tree = recognition.state.get("tree")
    root: Path | None = getattr(tree, "root", None)
    if root is None or root == Path("."):
        root = Path(path) if Path(path).is_dir() else Path(path).parent
    found = root / "tokenizer.json"
    return found if found.is_file() else None


def _header_with_defaults(
    family: Family,
    recognition: Recognition,
    task: UseCaseTask,
    package: GeneratedPackage,
) -> dict[str, SourcedValue]:
    """The package's header plus what the converter adds: the batch size and the head."""
    if SEED_EXCLUDED_PREFIXES in package.header:
        raise ConverterWiringError(
            f"family {family.name!r} declares {SEED_EXCLUDED_PREFIXES}; it is derived"
        )
    header = dict(package.header)
    framework = str(header["framework"].value)
    category = str(header["category"].value)
    needed = required_values(framework, category)
    if "batch_size" in needed and "batch_size" not in header:
        header["batch_size"] = SourcedValue(
            DEFAULT_BATCH_SIZE, Provenance(ValueSource.DEFAULT, "default")
        )
    missing = [name for name in needed if name not in header]
    if framework == PYTORCH_FRAMEWORK and model_counts.wanted(category, missing):
        tokenizer = package.tokenizer or _tokenizer_beside(recognition)
        header.update(model_counts.from_model(package, missing, tokenizer))
    if framework == PYTORCH_FRAMEWORK and "output_classes" in needed:

        def build_for_classes(count: int, workdir: Path) -> GeneratedPackage:
            return family.build(recognition, task.probe(count), workdir)

        prefixes = derive_seed_excluded_prefixes(build_for_classes)
        if prefixes:
            header[SEED_EXCLUDED_PREFIXES] = SourcedValue(
                prefixes,
                Provenance(
                    ValueSource.MODEL,
                    "built with output_classes {} and {}".format(*PROBE_CLASSES),
                    verified=True,
                ),
            )
    return header


def _tracebloc_version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("tracebloc")
    except PackageNotFoundError:
        return "unknown"


def _build(
    layer: Layer,
    family: Family,
    source: ConversionInput,
    recognition: Recognition,
    task: UseCaseTask | None,
    out_dir: Path | None,
    licence_confirmed: Confirmation,
    confirmed_by: str | None,
) -> ConversionOutcome:
    task = _task_for(recognition, task)
    reader = LICENCE_HOOK.load()
    licence = reader(source, recognition) if reader is not None else None
    licence = confirm_licence(licence, licence_confirmed, confirmed_by)
    directory, stem = output_directory(source, out_dir)
    earlier = earlier_conversion(directory)
    with tempfile.TemporaryDirectory(prefix="tracebloc_build_") as raw:
        built = family.build(recognition, task, Path(raw))
        package = replace(
            built, header=_header_with_defaults(family, recognition, task, built)
        )
        created = not directory.exists()
        directory.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".tracebloc_stage_", dir=directory))
        try:
            staged = write_package(package, stage, stem)
            package = ship_within_weights_cap(package, staged)
            accepted = check_acceptance(
                source, recognition, task, package, staged, family=family
            )
            files = {
                "model_file": staged.model_file.name,
                "weights": staged.weights.name if staged.weights else None,
                "tokenizer": staged.tokenizer.name if staged.tokenizer else None,
            }
            document = report_document(
                source=source,
                layer=layer.value,
                package=package,
                task=task,
                recognition=recognition,
                files=files,
                acceptance=accepted.status.value,
                findings=accepted.findings or (),
                licence=licence,
                tracebloc_version=_tracebloc_version(),
            )
            staged_report = write_report(stage, document)
            written, report_path = publish_staged(directory, stage, staged, staged_report)
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            if created and not any(directory.iterdir()):
                directory.rmdir()  # a refusal leaves no empty package folder
            raise
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    remove_superseded(earlier, written, report_path)
    return ConversionOutcome(
        layer=layer,
        source=source,
        model_file=written.model_file,
        recognition=recognition,
        task=task,
        package=package,
        written=written,
        licence=licence,
        acceptance=accepted,
        report=report_path,
    )


def convert(
    model: Any,
    *,
    task: UseCaseTask | None = None,
    out_dir: str | os.PathLike[str] | None = None,
    families: Sequence[Family] | None = None,
    licence_confirmed: Confirmation = False,
    confirmed_by: str | None = None,
) -> ConversionOutcome:
    """:func:`convert_here`, in a new Python process where it runs the peer's code
    (:func:`~tracebloc.convert.isolated.runs_code`)."""
    from tracebloc.convert import isolated

    if families is None and isolated.runs_code(model):
        return isolated.convert_path(
            model,
            task=task,
            out_dir=out_dir,
            licence_confirmed=licence_confirmed,
            confirmed_by=confirmed_by,
        )
    return convert_here(
        model,
        task=task,
        out_dir=out_dir,
        families=families,
        licence_confirmed=licence_confirmed,
        confirmed_by=confirmed_by,
    )


def convert_here(
    model: Any,
    *,
    task: UseCaseTask | None = None,
    out_dir: str | os.PathLike[str] | None = None,
    families: Sequence[Family] | None = None,
    licence_confirmed: Confirmation = False,
    confirmed_by: str | None = None,
) -> ConversionOutcome:
    """Run the conversion order on ``model``: a path (``str`` or ``Path``) or a live object.

    ``task`` is the use case's; without it the head the model declares is the
    provisional task. ``families`` defaults to the discovered ones. Raises
    :class:`ConversionRefusedError` for a hard stop. ``licence_confirmed`` is
    ``True`` when the peer confirms they may use the weights in a data owner's
    environment, or a callable asking them; a converted model is not uploaded
    without it (:func:`~tracebloc.convert.licence.confirm_licence`).
    """
    model_file = refusal = None
    if out_dir is not None:
        out_dir = as_path(out_dir, "output directory (out_dir)")
    if isinstance(model, (str, os.PathLike)):
        if not os.fspath(model):
            raise ModelValidationError(
                "No model path was given. Pass the path to a .py or .zip model "
                "file, or a model folder."
            )
        path = Path(cast("str | os.PathLike[str]", model))
        model_file = resolve_model_file(path)
        if model_file is not None:
            refusal = header_refusal(model_file)
            if refusal is None:
                source = ConversionInput(path=model_file)
                return ConversionOutcome(Layer.LAYER_0, source, model_file)
        elif not path.exists():
            raise FileNotFoundError(f"Model file not found: {model}")
        source = ConversionInput(path=model_file or path)
    else:
        source = ConversionInput(live_object=model)

    settings = (out_dir, licence_confirmed, confirmed_by)
    for family in discover_families() if families is None else families:
        recognition = family.recognise(source)
        if recognition is not None:
            return _build(Layer.FAMILY, family, source, recognition, task, *settings)
    own_code = own_code_family()
    recognition = own_code.recognise(source) if own_code is not None else None
    if own_code is not None and recognition is not None:
        return _build(Layer.OWN_CODE, own_code, source, recognition, task, *settings)
    if model_file is not None:
        return ConversionOutcome(
            Layer.LAYER_0, source, model_file, header_refusal=refusal
        )
    shown = source.path.name if source.path is not None else type(cast(object, model)).__name__
    raise ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"tracebloc found nothing it can convert in {shown}: no known model family "
        f"recognises it. Upload a .py or .zip model file with its header instead.",
    )


def upload_file_for(model_path: str, conversion: ConversionOutcome | None) -> str:
    """The model file the upload sends: ``model_path``, checked against ``conversion``.

    Without a conversion, or for Layer 0, it is the file as given, byte for
    byte. A converted package is sent only when it is the generated file, the
    acceptance check passed and the peer confirmed the licence; anything else
    raises. Prints the licence line for a converted package it sends.
    """
    if conversion is None:
        return model_path
    if Path(model_path).resolve() != conversion.model_file.resolve():
        raise ConverterWiringError(
            f"the upload names {model_path}, but the conversion produced "
            f"{conversion.model_file}"
        )
    status = conversion.acceptance.status
    if conversion.converted and status is not CheckStatus.PASSED:
        raise ModelValidationError(
            f"The converted model was not uploaded: its acceptance check "
            f"{'did not run' if status is CheckStatus.NOT_RUN else 'failed'}. "
            f"See {conversion.report}."
        )
    if conversion.converted:
        require_confirmation(conversion.licence, conversion.report)
        # require_confirmation has raised unless a licence was found.
        say(licence_line(cast(Licence, conversion.licence)))
    return model_path
