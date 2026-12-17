"""Package exports and submodules that are imported on first access."""

import sys
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from importlib import import_module
from importlib.util import find_spec, resolve_name
from types import ModuleType
from typing import Any


def lazy_exports(
    package: str,
    exports: Mapping[str, Sequence[str]],
    namespace: dict[str, Any],
) -> tuple[Callable[[str], Any], Callable[[], list[str]]]:
    """Return a package's module `__getattr__` and `__dir__` for names imported on first access.

    `exports` maps each module, relative to `package`, to the names the package exports from
    it. The first access to a name imports its module and stores the name in `namespace`, the
    package's globals, so later accesses skip `__getattr__` and get the same object. Any other
    name is read as a submodule, as `submodules_on_first_access` does. `__dir__` leaves out the
    names `namespace` already holds when this is called (the package's own imports and tables),
    except dunders. Inside a Temporal workflow sandbox, the import resolves to the process's own
    module, as `_import_outside_the_sandbox` describes.
    """
    modules_by_name = {name: module for module, names in exports.items() for name in names}
    implementation = {name for name in namespace if not name.startswith("__")}
    submodule = submodules_on_first_access(package)

    def module_getattr(name: str) -> Any:
        module = modules_by_name.get(name)
        if module is None:
            return submodule(name)
        value = getattr(_import_outside_the_sandbox(resolve_name(module, package)), name)
        namespace[name] = value
        return value

    def module_dir() -> list[str]:
        return sorted({*namespace.keys() - implementation, *modules_by_name})

    return module_getattr, module_dir


def submodules_on_first_access(package: str) -> Callable[[str], ModuleType]:
    """Return a package's module `__getattr__` that imports a submodule read as an attribute.

    `package.submodule` then works whether or not something imported the submodule before, and
    the import stores it on the package. A name that is no submodule raises `AttributeError`; a
    submodule that fails to import raises its import error, as `import package.submodule` does.
    """

    def module_getattr(name: str) -> ModuleType:
        if name.startswith("__") or "." in name or not _is_module(f"{package}.{name}"):
            raise AttributeError(f"module {package!r} has no attribute {name!r}")
        return _import_outside_the_sandbox(f"{package}.{name}")

    return module_getattr


def _is_module(name: str) -> bool:
    """Whether the module `name` exists, its parent imported as `_import_outside_the_sandbox` does.

    Finding a submodule imports its parent package, and in a workflow sandbox that import would
    load a copy of a parent the sandbox has not seen yet.
    """
    sandbox = _workflow_sandbox()
    if sandbox is None:
        return find_spec(name) is not None
    with sandbox.imports_passed_through():
        return find_spec(name) is not None


def _import_outside_the_sandbox(name: str) -> ModuleType:
    """Import the module `name` as the process outside any Temporal workflow sandbox sees it.

    A workflow sandbox gives each workflow its own `sys.modules`, and a plain import there of a
    module it does not pass through loads a second copy of that module. A package that code in
    the sandbox reads lives outside it and keeps what it resolves for every later reader, so a
    copy would leave it with classes that `isinstance` does not match. In the sandbox, the import
    is therefore passed through to the process's modules. The sandbox passes through only a
    module its own `sys.modules` lacks, so a copy that workflow code imported before is set aside
    while the import runs, then put back for that workflow's own imports.
    """
    sandbox = _workflow_sandbox()
    if sandbox is None:
        return import_module(name)
    sandbox_copy = sys.modules.pop(name, None)
    try:
        with sandbox.imports_passed_through():
            __import__(name)
        return sys.modules[name]
    finally:
        if sandbox_copy is not None:
            sys.modules[name] = sandbox_copy


def _workflow_sandbox() -> Any:
    """Temporal's `workflow.unsafe` when this runs in a workflow sandbox, otherwise `None`.

    This module never imports temporalio, so an unloaded `temporalio.workflow` reads as "not in
    one"; another thread may still be importing it, so its attributes may not be there yet.
    """
    workflow = sys.modules.get("temporalio.workflow")
    unsafe = getattr(workflow, "unsafe", None)
    in_sandbox = getattr(unsafe, "in_sandbox", None)
    return unsafe if in_sandbox is not None and in_sandbox() else None


def _load_cryptography_outside_the_sandbox() -> None:
    """Load the PyO3 extension of `cryptography` now, unless this runs in a workflow sandbox.

    A workflow sandbox keeps `sys.modules` bound to a mapping that is no `dict`, even for an
    import it passes through, and the extension fails to load there with "SystemError: bad
    argument to internal function". An export read inside a workflow may import it for the first
    time, so it is loaded when a lazy package is imported outside any sandbox.
    """
    if _workflow_sandbox() is not None:
        return
    with suppress(ImportError):
        import cryptography.hazmat.bindings._rust  # noqa: F401


_load_cryptography_outside_the_sandbox()
