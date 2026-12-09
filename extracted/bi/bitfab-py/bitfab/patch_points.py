from __future__ import annotations

import platform
import sys
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from importlib import metadata
from typing import Any


@dataclass(frozen=True)
class PatchPoint:
    module: str
    owner: str
    attribute: str
    needed_by: PatchPoint | None = field(default=None, compare=False)


def _present(point: PatchPoint) -> bool:
    module = sys.modules.get(point.module)
    if module is None:
        return True
    return hasattr(getattr(module, point.owner, None), point.attribute)


def _required(point: PatchPoint) -> bool:
    return point.needed_by is None or _present(point.needed_by)


class SandboxPatchMissingError(RuntimeError):
    """Raised when a replay starts with a sandbox on that cannot hold its calls back.

    A library the sandbox watches is loaded, but the method Bitfab hooks to
    keep that library's calls off the real service is missing, usually after
    the library renamed it in a new release. No replay item runs.
    """


_lock = threading.Lock()
_wrapped: dict[PatchPoint, bool] = {}
_expected: dict[str, tuple[PatchPoint, ...]] = {}


def expect(sandbox: str, points: Iterable[PatchPoint]) -> None:
    with _lock:
        known = _expected.get(sandbox, ())
        _expected[sandbox] = (*known, *(p for p in points if p not in known))


def record(point: PatchPoint, wrapped: bool) -> None:
    with _lock:
        _wrapped[point] = wrapped


def patch_attribute(
    point: PatchPoint, owner: Any, marker: str, wrap: Callable[[Any], Any]
) -> None:
    original = getattr(owner, point.attribute, None)
    if original is not None and not getattr(original, marker, False):
        setattr(owner, point.attribute, wrap(original))
    record(
        point,
        owner is not None
        and bool(getattr(getattr(owner, point.attribute, None), marker, False)),
    )


def _library(module: str) -> tuple[str, str]:
    top = module.split(".", 1)[0]
    if top in sys.stdlib_module_names:
        return module, f"(Python {platform.python_version()})"
    names = metadata.packages_distributions().get(top) or [top]
    try:
        return names[0], metadata.version(names[0])
    except metadata.PackageNotFoundError:
        return names[0], "(version unknown)"


def _missing(sandbox: str) -> PatchPoint | None:
    with _lock:
        points = _expected.get(sandbox, ())
        wrapped = dict(_wrapped)
    return next(
        (
            point
            for point in points
            if sys.modules.get(point.module) is not None
            and not wrapped.get(point)
            and _required(point)
        ),
        None,
    )


def check_sandboxes(sandboxes: Iterable[str], run: str = "replay") -> None:
    for sandbox in sandboxes:
        point = _missing(sandbox)
        if point is None:
            continue
        library, version = _library(point.module)
        raise SandboxPatchMissingError(
            f"Bitfab did not start this {run}: the {sandbox} sandbox is on, but "
            f"{library} {version} has no {point.owner}.{point.attribute} in "
            f"{point.module} for Bitfab to hook, so calls made with it would "
            f"reach the real service. Install a version of {library} that has "
            "it, or upgrade Bitfab."
        )
