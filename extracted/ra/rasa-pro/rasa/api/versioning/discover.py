"""Path-based discovery for ``rasa.api.<component>.vN`` packages.

Stage owners publish a contract by placing classes under the right package.
There is no manual registration step.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from dataclasses import dataclass
from types import ModuleType
from typing import Any, Callable

from rasa.api.versioning.exceptions import ApiRegistryError, MissingApiAdapterError

# rasa.api.knowledge.v1.base → knowledge / v1
# rasa.api.voice.asr.v1.base → voice.asr / v1
_API_MODULE_RE = re.compile(
    r"^rasa\.api\.([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*)\.(v\d+)\b"
)
_VERSION_RE = re.compile(r"^v\d+$")

# At most the current version and the previous one.
MAX_PUBLISHED_VERSIONS = 2

AdapterFactory = Callable[[Any], Any]


@dataclass(frozen=True)
class ApiModuleRef:
    """A published API module location."""

    component: str
    version: str

    @property
    def version_number(self) -> int:
        return int(self.version[1:])


def parse_api_module(module_name: str | None) -> ApiModuleRef | None:
    """Parse ``rasa.api.<component>.vN...`` from a class ``__module__``."""
    if not module_name:
        return None
    match = _API_MODULE_RE.match(module_name)
    if match is None:
        return None
    return ApiModuleRef(component=match.group(1), version=match.group(2))


def api_versions_in_mro(cls: type, component: str) -> dict[str, type]:
    """Map version label → representative base from ``cls`` MRO for ``component``.

    Multiple classes from the same version package (base + builtins) count as
    one version. The first matching base in MRO order is kept as the
    representative.
    """
    found: dict[str, type] = {}
    for base in cls.__mro__:
        if base is object:
            continue
        ref = parse_api_module(getattr(base, "__module__", None))
        if ref is None or ref.component != component:
            continue
        found.setdefault(ref.version, base)
    return found


def installed_versions(component: str) -> list[str]:
    """Return sorted version labels present under ``rasa.api.<component>``."""
    package_name = f"rasa.api.{component}"
    try:
        package = importlib.import_module(package_name)
    except ModuleNotFoundError as error:
        raise ApiRegistryError(
            f"No package rasa.api.{component}. Stage owners publish by adding "
            f"rasa/api/{component}/vN/."
        ) from error

    paths = getattr(package, "__path__", None)
    if paths is None:
        raise ApiRegistryError(
            f"rasa.api.{component} is not a package; expected rasa/api/{component}/."
        )

    versions = [
        module_info.name
        for module_info in pkgutil.iter_modules(paths)
        if _VERSION_RE.fullmatch(module_info.name)
    ]
    return sorted(versions, key=lambda label: int(label[1:]))


def current_version(component: str) -> str:
    """Highest installed ``vN`` for ``component`` (the runtime contract)."""
    versions = installed_versions(component)
    if not versions:
        raise ApiRegistryError(
            f"No rasa.api.{component}.vN packages found. Add "
            f"rasa/api/{component}/v1/ with the published base class."
        )
    return versions[-1]


def previous_version(component: str) -> str | None:
    """Immediate numeric predecessor of current (``vN-1``), if published.

    Non-adjacent installs (e.g. ``v1`` + ``v3`` with no ``v2``) are a registry
    error: previous must be the label immediately below current.
    """
    versions = installed_versions(component)
    if len(versions) < 2:
        return None

    current = versions[-1]
    expected_previous = f"v{int(current[1:]) - 1}"
    previous = versions[-2]
    if previous != expected_previous:
        raise ApiRegistryError(
            f"Component '{component}' publishes {versions}, but the version "
            f"below current ({current}) must be {expected_previous}; found "
            f"{previous}. Publish adjacent versions only (current + previous)."
        )
    return previous


def ensure_previous_adapter(component: str) -> None:
    """Fail if a previous version is published without ``adapt_previous``.

    Call at factory/startup when loading a component. ``prepare_instance``
    also invokes this so a broken publish cannot silently serve current-only.
    """
    if previous_version(component) is None:
        return
    load_adapt_previous(component, current_version(component))


def load_adapt_previous(component: str, current: str) -> AdapterFactory:
    """Load ``adapt_previous`` from the current version package.

    Convention: define ``adapt_previous`` in
    ``rasa.api.<component>.<current>`` (usually ``__init__.py``) or in
    ``rasa.api.<component>.<current>.adapter``.
    """
    package_name = f"rasa.api.{component}.{current}"
    module = importlib.import_module(package_name)
    adapt = _adapt_from_module(module)
    if adapt is not None:
        return adapt

    try:
        adapter_module = importlib.import_module(f"{package_name}.adapter")
    except ModuleNotFoundError as error:
        raise MissingApiAdapterError(
            f"Component '{component}' has a previous version but "
            f"{package_name} does not export adapt_previous (and has no "
            f"adapter submodule). Add a Rasa-owned adapter so the runtime "
            f"only sees the current interface."
        ) from error

    adapt = _adapt_from_module(adapter_module)
    if adapt is None:
        raise MissingApiAdapterError(
            f"Component '{component}' has a previous version but "
            f"{package_name}.adapter does not export adapt_previous."
        )
    return adapt


def _adapt_from_module(module: ModuleType) -> AdapterFactory | None:
    adapt = getattr(module, "adapt_previous", None)
    if adapt is None or not callable(adapt):
        return None
    return adapt
