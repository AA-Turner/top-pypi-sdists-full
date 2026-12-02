"""The training images' library versions, and the refusal when this machine's differ.

A package converted under one ``transformers`` can fail under another: the
weights carry the installed version's key names. So a conversion is refused
when a training library the package imports is installed here at a version
other than the training images' exact pin.

The pins are tracebloc-engine's ``use_cases/requirements.txt``, vendored as
``tracebloc/contracts/training_requirements.txt`` under the source pin beside
it. Stdlib and ``tracebloc`` core only.
"""

from __future__ import annotations

import ast
import re
import sys
from importlib import metadata
from pathlib import Path
from typing import Iterable, Mapping

from tracebloc.compat.frameworks import _normalize as _canonical  # pyright: ignore[reportPrivateUsage]
from tracebloc.convert.interfaces import (
    CheckFinding,
    ConversionRefusedError,
    ConverterWiringError,
    RefusalCause,
)
from tracebloc.utils.errors import format_exception

#: The vendored copy of the training images' requirements.
PINS_FILE = (
    Path(__file__).resolve().parent.parent / "contracts" / "training_requirements.txt"
)

#: The libraries whose version decides what a converted package holds, by the
#: module a model file imports, with the distributions that install it, in
#: the order they are looked up. ``xgboost-cpu`` installs ``import xgboost``.
TRAINING_LIBRARIES: Mapping[str, tuple[str, ...]] = {
    "torch": ("torch",),
    "torchvision": ("torchvision",),
    "transformers": ("transformers",),
    "timm": ("timm",),
    "sklearn": ("scikit-learn",),
    "xgboost": ("xgboost-cpu", "xgboost"),
    "lightgbm": ("lightgbm",),
    "catboost": ("catboost",),
    "lifelines": ("lifelines",),
    "sksurv": ("scikit-survival",),
}

#: The SDK extra that installs exactly the pinned versions, generated from the
#: pins file by scripts/sync_training_extra.py.
TRAINING_EXTRA = "training"

#: The first interpreter minor whose wheels the training pins lack. The same boundary
#: as ``NO_WHEELS_FROM`` in scripts/sync_training_extra.py; while that is empty,
#: the first minor past ``requires-python`` (backend#8720).
TRAINING_UNSUPPORTED_FROM = (3, 15)
TRAINING_SUPPORTED_MINORS = "3.11, 3.12, 3.13 and 3.14"

_PIN = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*([^\s;#]+)")
#: The ``(/path/to/file.py)`` an ImportError names: this machine's, not the model's.
_SOURCE_FILE = re.compile(r" \((?:/|[A-Za-z]:\\)[^)]*\)")


def read_pins(path: Path | None = None) -> dict[str, str]:
    """``{distribution: version}`` of every ``name==version`` line of the pins file.

    Floors and comments are not pins. An unreadable file, or one with no pin,
    cannot tell what training runs, and raises.
    """
    path = PINS_FILE if path is None else path
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ConverterWiringError(f"cannot read the training pins {path}: {error}") from error
    pins: dict[str, str] = {}
    for line in text.splitlines():
        match = _PIN.match(line)
        if match:
            pins[_canonical(match.group(1))] = match.group(2)
    if not pins:
        raise ConverterWiringError(f"{path} pins no library")
    return pins


def _release(version: str) -> str:
    """``2.14.1+cpu`` is ``2.14.1``: the build label is not the release."""
    return version.split("+", 1)[0]


def installed_version(module: str) -> tuple[str, str] | None:
    """``(distribution, version)`` installed for ``module``, or ``None``."""
    for distribution in TRAINING_LIBRARIES[module]:
        try:
            return distribution, metadata.version(distribution)
        except metadata.PackageNotFoundError:
            continue
    return None


def pinned_version(module: str, pins: Mapping[str, str]) -> str:
    """The training images' version of ``module``; raises when they pin none."""
    for distribution in TRAINING_LIBRARIES[module]:
        if _canonical(distribution) in pins:
            return pins[_canonical(distribution)]
    raise ConverterWiringError(
        f"the training pins name none of {TRAINING_LIBRARIES[module]}, so the "
        f"version {module} trains under cannot be told"
    )


def imported_libraries(sources: Iterable[str]) -> tuple[str, ...]:
    """The :data:`TRAINING_LIBRARIES` the model files ``sources`` import, sorted."""
    found: set[str] = set()
    for source in sources:
        for node in ast.walk(ast.parse(source)):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module]
            found.update(name.split(".")[0] for name in names)
    return tuple(sorted(found & set(TRAINING_LIBRARIES)))


def version_mismatches(
    modules: Iterable[str], pins: Mapping[str, str] | None = None
) -> list[str]:
    """One clause per library installed here at another version than training's.

    A library not installed here is skipped: the package was not built with it.
    """
    pins = read_pins() if pins is None else pins
    clauses: list[str] = []
    for module in modules:
        installed = installed_version(module)
        if installed is None:
            continue
        distribution, version = installed
        pinned = pinned_version(module, pins)
        if _release(version) != _release(pinned):
            clauses.append(
                f"{distribution} {version} is installed here and training runs "
                f"{distribution} {pinned}"
            )
    return clauses


def refusal_message(clauses: Iterable[str]) -> str:
    """The one-line refusal naming each library and both versions."""
    listed = "; ".join(clauses)
    return (
        f"The model was not converted under the training versions: {listed}. "
        f'Install the training versions: pip install "tracebloc[{TRAINING_EXTRA}]", '
        "then convert again."
    )


def refuse_other_versions(sources: Iterable[str]) -> CheckFinding:
    """The ``versions`` finding for a package's model files ``sources``.

    Raises :class:`ConversionRefusedError` when a training library they import
    is installed here at another version than training's.
    """
    if sys.version_info[:2] >= TRAINING_UNSUPPORTED_FROM:
        raise ConversionRefusedError(
            RefusalCause.VERSIONS,
            f"Python {sys.version_info[0]}.{sys.version_info[1]} cannot install "
            f'the training versions (pip install "tracebloc[{TRAINING_EXTRA}]"). '
            f"Use Python {TRAINING_SUPPORTED_MINORS}, then convert again.",
        )
    libraries = imported_libraries(sources)
    clauses = version_mismatches(libraries)
    if clauses:
        raise ConversionRefusedError(RefusalCause.VERSIONS, refusal_message(clauses))
    shown = ", ".join(libraries) or "no training library"
    return CheckFinding("versions", True, f"{shown} at the training images' versions")


def refuse_code_failure(
    what: str, error: BaseException, sources: Iterable[str] = ()
) -> ConversionRefusedError:
    """The refusal for the model's own code raising ``error`` while ``what`` ran.

    ``sources`` are the model files run. When a training library they import is
    installed here at another version than training's, that is the refusal.
    """
    libraries = imported_libraries(sources) or ("torch",)
    mismatched = version_mismatches(libraries)
    if mismatched:
        return ConversionRefusedError(RefusalCause.VERSIONS, refusal_message(mismatched))
    pins = read_pins()
    named = ", ".join(f"{name} {pinned_version(name, pins)}" for name in libraries)
    detail = " ".join(_SOURCE_FILE.sub("", format_exception(error)).split())[:300]
    advice = "fix the code so it runs under them"
    if "transformers" in libraries:
        advice += ", or bring a checkpoint transformers reads without its own code"
    return ConversionRefusedError(
        RefusalCause.CODE_FAILS,
        f"{what} raised {detail}: the model's own code does not run under the "
        f"training versions ({named}); {advice}",
    )
