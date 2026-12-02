"""What the trace path is allowed to import.

Defining a trace should not drag in the machinery for shipping one. That is an
ordinary tidiness argument on any platform, and a hard requirement on one: the
wasm guest (`worker-wasm/guest/`) runs the SDK's own ``CmpndCallback`` behind an
in-memory collector so its traces are identical to a local run's *by
construction*, and its CPython is built without ``zlib``, ``_ssl`` or any
third-party package the SDK does not put there. A single top-level ``import
gzip`` or ``import httpx`` anywhere in the closure turns "the guest produces
SDK-shaped traces" back into "the guest hand-rolls a reduction".

So the assertion here is not about import *time*, it is about the closure: with
nothing but the standard library available, ``import cmpnd.callback`` has to
work. Each check reconstructs the guest's arrangement — the package's modules
behind an **empty** ``__init__.py``, since the real one is the SDK's front door
and imports fastapi, litellm, requests and IPython on purpose — and runs in a
fresh ``-S`` interpreter, which has no site-packages at all. An accidental
third-party import therefore fails as an ``ImportError`` naming the module,
which is a better failure than a set difference.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

_PACKAGE = pathlib.Path(__file__).resolve().parents[1] / "cmpnd"

# What the guest cannot import, named module by module so a failure says which
# one came back rather than merely that a count went up. The `-S` interpreter
# below already rules out every third-party package; these are the ones that
# would otherwise slip through, because on a normal build they look like
# harmless standard library:
#
#   gzip / zlib          no zlib in the guest's CPython
#   httpx and friends    third-party, and reach `_ssl`, which is also absent
#   ctypes / _ctypes     no libffi for wasi, so `_ctypes` was never compiled
#   xxhash               cross-compiles and then hard-traps; see cmpnd/ir/xxh64.py
_ABSENT_FROM_THE_GUEST = frozenset(
    {
        "httpx",
        "httpcore",
        "anyio",
        "gzip",
        "zlib",
        "ssl",
        "_ssl",
        "ctypes",
        "_ctypes",
        "xxhash",
    }
)


def _stdlib_only_package(root: pathlib.Path) -> pathlib.Path:
    """Stage ``cmpnd`` the way the guest does: real modules, empty ``__init__``.

    Returns the directory to put on ``sys.path`` (the package's *parent*).
    Symlinks rather than copies, so the staged tree cannot drift from the source
    it is asserting about between one test run and the next.
    """
    staged = root / "cmpnd"
    staged.mkdir()
    for entry in _PACKAGE.iterdir():
        if entry.name in ("__init__.py", "__pycache__"):
            continue
        (staged / entry.name).symlink_to(entry)
    (staged / "__init__.py").write_text("")
    (root / "cmpnd_ingest").symlink_to(_PACKAGE.parent / "cmpnd_ingest", target_is_directory=True)
    return root


def _import_with_stdlib_only(module: str, staged_root: pathlib.Path) -> set[str]:
    """Import ``module`` in an interpreter with no site-packages, and report
    everything that ended up in ``sys.modules``.

    ``-S`` is what makes this a real check: it skips ``site``, so neither
    site-packages nor the editable install's finder is on the path and the only
    importable code is the standard library plus the staged tree.
    """
    code = (
        "import json, sys; "
        f"sys.path.insert(0, {str(staged_root)!r}); "
        f"import {module}; "
        "print(json.dumps(sorted(sys.modules)))"
    )
    out = subprocess.run(
        [sys.executable, "-S", "-c", code],
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        raise AssertionError(f"`import {module}` needs more than the standard library:\n{out.stderr}")
    return set(json.loads(out.stdout))


def test_callback_imports_on_the_standard_library_alone(tmp_path):
    """The property the guest depends on, stated as a test."""
    loaded = _import_with_stdlib_only("cmpnd.callback", _stdlib_only_package(tmp_path))
    assert not loaded & _ABSENT_FROM_THE_GUEST


def test_callback_does_not_import_dspy(tmp_path):
    """``callback.py`` imports dspy lazily inside ``_get_dspy``; keep it that way.

    The guest depends on this from the other direction too: it imports dspy
    itself, and must not have the SDK decide when that happens.
    """
    loaded = _import_with_stdlib_only("cmpnd.callback", _stdlib_only_package(tmp_path))
    assert "dspy" not in loaded


def test_exporter_registry_does_not_import_the_transport(tmp_path):
    """The registry is what the callback reaches for; the transport is not."""
    loaded = _import_with_stdlib_only("cmpnd.exporter", _stdlib_only_package(tmp_path))
    assert not loaded & _ABSENT_FROM_THE_GUEST


def test_batch_exporter_is_still_importable_from_the_registry():
    """The split moved the implementation, not the name (PEP 562 re-export)."""
    from cmpnd.exporter import BatchExporter, ExportItem
    from cmpnd.exporter_http import BatchExporter as Impl
    from cmpnd.exporter_http import ExportItem as ImplItem

    assert BatchExporter is Impl
    assert ExportItem is ImplItem


def test_unknown_attribute_still_raises_attribute_error():
    """The re-export shim must not turn a typo into an import error."""
    import cmpnd.exporter

    try:
        _ = cmpnd.exporter.NoSuchThing  # pyright: ignore[reportAttributeAccessIssue]
    except AttributeError:
        return
    raise AssertionError("expected AttributeError")


def test_the_transport_names_are_one_module_not_two():
    """``cmpnd.exporter_http`` IS ``cmpnd_ingest.exporter_http``, and likewise for retry.

    The transport is its own top-level package (``python-sdk/cmpnd_ingest/``) in
    the same wheel. `cmpnd` keeps the old names, and it keeps them by rebinding
    ``sys.modules`` rather than by re-binding the public names — because two callers reach past those names into
    the module: ``scripts/capture_review_run.py`` replaces ``_encode_text`` to
    capture every ingest call, and ``cmpnd.exporter.__getattr__`` forwards
    arbitrary attribute reads. Against a copy, both would patch one object while
    the transport kept using another, and nothing would say so. Identity is the
    property that makes that impossible, so it is the property asserted.
    """
    import cmpnd.exporter_http
    import cmpnd.retry
    import cmpnd_ingest.exporter_http
    import cmpnd_ingest.retry

    assert cmpnd.exporter_http is cmpnd_ingest.exporter_http
    assert cmpnd.retry is cmpnd_ingest.retry


def test_the_transport_reaches_nothing_in_the_sdk():
    """The transport package does not import its way back into `cmpnd`.

    `cmpnd` builds on `cmpnd_ingest`; the reverse would make the layering
    decorative, and would drag the SDK into the closure
    `worker-wasm/scripts/vendor-cmpnd.py` vendors into the kernel.
    Module scope only, which is the same definition
    `worker-wasm/scripts/vendor-cmpnd.py` uses and for the same reason: importing
    a module runs its module scope and nothing else.
    """
    import ast
    import pathlib

    package = pathlib.Path(__file__).resolve().parents[1] / "cmpnd_ingest"
    offenders: list[str] = []
    for source in sorted(package.glob("*.py")):
        for node in ast.parse(source.read_text()).body:
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            offenders += [f"{source.name}: {name}" for name in names if name.split(".")[0] == "cmpnd"]
    assert not offenders, offenders
