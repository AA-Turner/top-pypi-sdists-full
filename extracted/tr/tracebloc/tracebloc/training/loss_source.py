"""Import surgery for a serialized custom loss (RFC-0348 A.5).

Moved verbatim from :mod:`tracebloc.training.loss` (RFC-0348 E.4 removed its
re-exports). :class:`~tracebloc.training.loss.LossFunctionConfig` uses these to make
a user's ``loss.py`` self-contained before it ships to the training edge:
which names the loss body references, which of the defining module's
top-level imports it needs, and whether it imports ``tracebloc`` anywhere.
"""

from __future__ import annotations

from collections.abc import Collection

#: The module's API: :mod:`tracebloc.training.loss` imports these.
__all__ = [
    "_extract_top_level_imports",
    "_imported_bindings",
    "_imports_tracebloc",
    "_referenced_names",
]


def _referenced_names(src: str) -> set[str]:
    """Return every bare name referenced in ``src`` (an AST ``Name`` id).

    Used to decide which of the defining module's top-level imports a custom
    loss actually relies on. Attribute access (``torch.nn.functional``) roots
    at a ``Name`` node (``torch``), so collecting all ``Name`` ids captures the
    binding each reference needs without having to model scopes.
    """
    import ast

    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}


def _is_tracebloc(name: str) -> bool:
    """True for ``tracebloc`` and its submodules (``tracebloc.x``)."""
    return name == "tracebloc" or name.startswith("tracebloc.")


def _imports_tracebloc(src: str) -> bool:
    """True if ``src`` imports ``tracebloc`` *anywhere* — top-level OR inside a
    function/class body.

    A custom loss runs on the training edge, which has the tracebloc *client*
    but not the SDK package, so any ``import tracebloc`` in the loss aborts
    training with ``ModuleNotFoundError: No module named 'tracebloc'``. Top-level
    import filtering (:func:`_extract_top_level_imports`) only drops imports
    *carried over* from the defining module's header; an import written inside
    the loss body is part of the serialized source and survives. Walk the whole
    AST so a body-level ``import tracebloc`` is caught and the upload is rejected
    here rather than failing mid-run on the edge.
    """
    import ast

    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(_is_tracebloc(a.name) for a in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            # level>0 is a relative import (no module name to match); skip.
            if node.module and _is_tracebloc(node.module):
                return True
    return False


def _extract_top_level_imports(
    module_src: str, used_names: Collection[str] | None = None
) -> str:
    """Return a module's top-level *absolute* imports needed by a custom loss.

    Used to make a serialized custom-loss ``loss.py`` self-contained.

    - Relative imports (``from .pkg import x``) are skipped: the client loads
      ``loss.py`` as a top-level module, where relative imports cannot resolve
      and would raise ``ImportError`` — copying them only guarantees a runtime
      failure.
    - ``tracebloc`` imports are *always* dropped: the SDK is the upload-side
      client and is never present on the training edge, so a carried-over
      ``from tracebloc import User`` aborts training with ``ModuleNotFoundError``
      (the smoke-train passes in-process where tracebloc *is* importable, so it
      only surfaces on the edge).
    - When ``used_names`` is given (the set of names the loss body references),
      an import is kept only if it binds a name the loss actually uses. The
      common case — defining the loss in the same script that does
      ``from tracebloc import User`` to upload — therefore drops the tracebloc,
      ``os`` and other unrelated imports while keeping the framework imports the
      loss relies on. ``used_names=None`` keeps every non-tracebloc absolute
      import (best-effort, when the loss body could not be parsed).
    """
    import ast

    try:
        tree = ast.parse(module_src)
    except SyntaxError:
        return ""

    def _alias_used(bound: str) -> bool:
        return used_names is None or bound in used_names

    lines: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            kept: list[ast.alias] = []
            for alias in node.names:
                top_pkg = alias.name.split(".")[0]
                if _is_tracebloc(alias.name):
                    continue
                bound = alias.asname or top_pkg
                if _alias_used(bound):
                    kept.append(alias)
            if kept:
                lines.append(ast.unparse(ast.Import(names=kept)))
        elif isinstance(node, ast.ImportFrom) and (node.level or 0) == 0:
            if node.module and _is_tracebloc(node.module):
                continue
            kept = []
            for alias in node.names:
                # ``from x import *`` binds unknown names; keep it whenever the
                # module is non-tracebloc rather than risk dropping a needed one.
                if alias.name == "*":
                    kept.append(alias)
                    continue
                bound = alias.asname or alias.name
                if _alias_used(bound):
                    kept.append(alias)
            if kept:
                lines.append(
                    ast.unparse(
                        ast.ImportFrom(module=node.module, names=kept, level=0)
                    )
                )
    return "\n".join(line for line in lines if line).strip()


def _imported_bindings(import_src: str) -> set[str]:
    """Names bound by a block of import statements.

    Returns the ``asname``, the imported name, or the top-level package for
    each import. Used to tell whether a generated ``loss.py`` header already
    provides a framework name (``torch`` / ``nn`` / ``F``) before
    deciding to append the default framework import — so a recovered header
    that keeps only, say, ``import math`` doesn't suppress the ``torch``
    fallback the loss body still needs.
    """
    import ast

    try:
        tree = ast.parse(import_src)
    except SyntaxError:
        return set()
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name != "*":
                    bound.add(alias.asname or alias.name)
    return bound
