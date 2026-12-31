"""Guarded imports for optional ML framework dependencies.

Since 0.6.33 the SDK ships without any ML framework bundled by
default — users pick the extra that matches their setup (see
MIGRATION.md). If a user tries to upload a PyTorch model without
installing ``tracebloc[pytorch]`` they otherwise hit a raw
``ModuleNotFoundError: No module named 'torch'`` with no guidance on
how to fix it.

Use :func:`require_module` at the chokepoints where an optional
framework is about to be imported. If the framework is missing, it
raises :class:`FrameworkNotInstalledError` with a message that names
the exact ``pip install`` command to run. A framework that is there but
fails while importing (a missing shared library, an incompatible
dependency) is reported as that, with its own error in the message.
"""

from __future__ import annotations

import importlib
import re
from collections.abc import Mapping
from functools import lru_cache
from importlib import metadata
from pathlib import Path
from types import ModuleType
from typing import Iterable, Iterator, Optional

from tracebloc.console.exception_text import format_exception
from tracebloc.exceptions import FrameworkNotInstalledError

_PYPI_EXTRAS_URL = "https://pypi.org/project/tracebloc/"

_DISTRIBUTION = "tracebloc"

# Extras that are not "the framework a model needs": ``all`` bundles every
# framework extra, ``training`` pins them all at the training images'
# versions, ``dev`` is the test/lint toolchain.
_META_EXTRAS = frozenset({"all", "training", "dev"})

# Top-level import names whose distribution name is not the import name
# with ``_`` → ``-``. This is import-name knowledge only; WHICH extra ships
# each distribution is read from the package's own extras (pyproject.toml's
# ``[project.optional-dependencies]``), never listed here.
# tests/test_missing_extra_hint.py holds every target to a distribution some
# extra actually declares.
_IMPORT_TO_DISTRIBUTION: dict[str, str] = {
    "sklearn": "scikit-learn",
    "sksurv": "scikit-survival",
    "PIL": "pillow",
    "interpret": "interpret-core",
}

_EXTRA_MARKER = re.compile(r"""\bextra\s*==\s*["']([^"']+)["']""")
_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def _normalize(name: str) -> str:
    """PEP 503 name normalisation (``Scikit_Learn`` → ``scikit-learn``)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _declared_requirements() -> list[str]:
    """The package's requirement strings, ``Requires-Dist`` style.

    Read from the installed distribution's metadata (built from
    pyproject.toml). A source checkout that was never installed falls back
    to pyproject.toml itself. Neither available → no requirements, so the
    callers degrade to "no hint" rather than crashing an error path.
    """
    try:
        return list(metadata.distribution(_DISTRIBUTION).requires or [])
    except metadata.PackageNotFoundError:
        pass
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    try:
        import tomllib

        with open(pyproject, "rb") as fh:
            project = tomllib.load(fh).get("project", {})
    except (OSError, ValueError):
        return []
    requirements = list(project.get("dependencies", []))
    for extra, reqs in project.get("optional-dependencies", {}).items():
        requirements += [f'{req}; extra == "{extra}"' for req in reqs]
    return requirements


def build_module_extras(requirements: Iterable[str]) -> dict[str, str]:
    """Map each normalised distribution name to the extra that ships it.

    ``requirements`` are ``Requires-Dist`` strings (``"lifelines>=0.30;
    extra == \"lifelines\""``). Core dependencies (no ``extra`` marker)
    map to nothing: they are always installed. A distribution several
    extras declare maps to the one with the most requirements -- the
    framework group (``catboost`` → ``sklearn``), so the hint installs the
    template's whole stack. Ties break alphabetically, for a stable hint.
    """
    members: dict[str, set[str]] = {}
    core: set[str] = set()
    for requirement in requirements:
        name_match = _REQUIREMENT_NAME.match(requirement)
        if not name_match:
            continue
        name = _normalize(name_match.group(1))
        extra_match = _EXTRA_MARKER.search(requirement)
        if extra_match is None:
            core.add(name)
            continue
        extra = extra_match.group(1)
        if extra in _META_EXTRAS or name == _DISTRIBUTION:
            continue
        members.setdefault(extra, set()).add(name)
    mapping: dict[str, str] = {}
    for extra in sorted(members, key=lambda e: (-len(members[e]), e)):
        for name in members[extra]:
            if name not in core:
                mapping.setdefault(name, extra)
    return mapping


@lru_cache(maxsize=1)
def _distribution_extras() -> dict[str, str]:
    return build_module_extras(_declared_requirements())


class _ModuleExtras(Mapping[str, str]):
    """Read-only ``{import name: extra}`` view of the package's extras.

    Derived (lazily, on first read) from the extras -- there is no second
    hand-kept list to drift from pyproject.toml.
    """

    def _view(self) -> dict[str, str]:
        to_import = {_normalize(d): m for m, d in _IMPORT_TO_DISTRIBUTION.items()}
        return {
            to_import.get(dist, dist.replace("-", "_")): extra
            for dist, extra in _distribution_extras().items()
        }

    def __getitem__(self, module_name: str) -> str:
        return self._view()[module_name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._view())

    def __len__(self) -> int:
        return len(self._view())


_MODULE_TO_EXTRA: Mapping[str, str] = _ModuleExtras()


def extra_for_module(module_name: str) -> Optional[str]:
    """The tracebloc extra that installs ``module_name``, or ``None``.

    ``module_name`` may be dotted (``lifelines.fitters``); only its
    top-level package counts. ``None`` for a core dependency or a module
    no extra ships.
    """
    top = module_name.split(".", 1)[0]
    distribution = _IMPORT_TO_DISTRIBUTION.get(top, top)
    return _distribution_extras().get(_normalize(distribution))


def missing_extra_hint(error: BaseException) -> str:
    """Install hint for a model whose framework import failed, else ``""``.

    Walks ``error``'s cause/context chain for a ``ModuleNotFoundError``
    naming a module one of the package's extras ships (e.g. a lifelines
    zoo template run without ``tracebloc[lifelines]``, #778), and returns
    a line naming the ``pip install`` command.
    """
    seen: set[int] = set()
    current: Optional[BaseException] = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, ModuleNotFoundError) and current.name:
            extra = extra_for_module(current.name)
            if extra:
                return (
                    f"\nThis model needs '{current.name.split('.', 1)[0]}': "
                    f"pip install 'tracebloc[{extra}]'"
                )
        current = current.__cause__ or current.__context__
    return ""


def extras_for(module_name: str) -> str:
    """Return the extras marker string (e.g. ``pytorch`` or
    ``scikit-survival``) that ships ``module_name``.

    Falls back to the module name itself if the module isn't
    recognised — which shouldn't happen for a supported framework
    but keeps errors informative rather than crashing.
    """
    return extra_for_module(module_name) or module_name


def is_missing(module_name: str, error: ImportError) -> bool:
    """Whether ``error`` says ``module_name`` itself (or its parent package) is not there.

    False when the module was found and failed while importing: a shared
    library or one of its own dependencies is missing, or a name is gone.
    """
    if not isinstance(error, ModuleNotFoundError) or not error.name:
        return False
    return module_name == error.name or module_name.startswith(f"{error.name}.")


def import_failure(
    module_name: str,
    error: ImportError,
    purpose: str | None = None,
    extra: str | None = None,
) -> FrameworkNotInstalledError:
    """The error to raise when importing ``module_name`` raised ``error``.

    "Not installed" only when the module is missing; otherwise the message
    says the import failed and carries the original error. ``extra`` is the
    extra to name, by default the one that ships ``module_name``.
    """
    install = f"    pip install 'tracebloc[{extra or extras_for(module_name)}]'"
    purpose_line = f" (required for {purpose})" if purpose else ""
    if is_missing(module_name, error):
        problem = f"'{module_name}' is not installed{purpose_line}."
        fix = f"Install it with:\n{install}"
    else:
        problem = (
            f"'{module_name}' is installed but failed to import{purpose_line}:\n"
            f"    {format_exception(error)}"
        )
        fix = (
            "Fix the error above. If the installation is broken, reinstall it with:\n"
            f"{install} --force-reinstall"
        )
    return FrameworkNotInstalledError(
        f"{problem}\n\n{fix}\n\nSee all available extras: {_PYPI_EXTRAS_URL}"
    )


def require_module(
    module_name: str, purpose: Optional[str] = None
) -> ModuleType:
    """Import ``module_name`` or raise :class:`FrameworkNotInstalledError`.

    Args:
        module_name: top-level import name (e.g. ``"torch"``).
        purpose: optional short human-readable description of what the
            caller is about to do — used in the error message so users
            see *why* the framework is needed (e.g. ``"uploading a
            PyTorch image classifier"``).

    Returns:
        The imported module on success.

    Raises:
        FrameworkNotInstalledError: if the module cannot be imported.
            Message names the exact ``pip install`` command to run, and the
            original error when the module is installed but fails to import.
    """
    try:
        return importlib.import_module(module_name)
    except ImportError as error:
        cause = None if is_missing(module_name, error) else error
        raise import_failure(module_name, error, purpose) from cause


# Logical framework names (as used in constants.py / task registry) mapped
# to their canonical top-level import names. Keeps the registry lookup
# one-liner below readable.
_LOGICAL_TO_MODULE: dict[str, str] = {
    "pytorch": "torch",
    "sklearn": "sklearn",
    "lifelines": "lifelines",
    "scikit_survival": "sksurv",
}


def require_framework(
    logical_name: str, purpose: Optional[str] = None
) -> ModuleType:
    """Import the module for a logical framework name.

    Accepts the logical names used elsewhere in the codebase
    (e.g. ``"pytorch"`` rather than ``"torch"``) and delegates to
    :func:`require_module`.
    """
    module_name = _LOGICAL_TO_MODULE.get(logical_name, logical_name)
    return require_module(module_name, purpose=purpose)
