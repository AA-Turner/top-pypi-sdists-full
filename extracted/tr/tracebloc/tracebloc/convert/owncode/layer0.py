"""Which inputs today's path owns, so own code leaves them alone.

A ``.py`` or flat ``.zip`` written in today's template format goes through
today's checks unchanged, whether its header passes or not, so the peer still
sees today's message. It is recognised by what a template file does: it
assigns a header value, or its code reads one it never binds. A file that
cannot be read is today's path's to refuse.
"""

from __future__ import annotations

import ast
import tempfile
import zipfile
from pathlib import Path

#: The lines that mark today's template header: a module of the peer's own may
#: well set ``batch_size`` or ``image_size``, but not these.
MARKERS = frozenset({"framework", "category", "main_class", "main_method"})


def _is_template(tree: ast.Module, header: frozenset[str]) -> bool:
    bound: set[str] = set()
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            targets = [node.target]
        names = {n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)}
        if names & MARKERS:
            return True
        bound |= names
    for child in ast.walk(tree):
        if isinstance(child, (ast.Import, ast.ImportFrom)):
            bound |= {(a.asname or a.name).split(".")[0] for a in child.names}
        elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(child.name)
        elif isinstance(child, ast.arg):
            bound.add(child.arg)
        elif isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            bound.add(child.id)
    read = {
        n.id
        for n in ast.walk(tree)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
    }
    return bool((read - bound) & header)


def owned_by_layer0(path: Path) -> bool:
    """Whether ``path`` is a template file today's path checks and refuses."""
    from tracebloc.convert.gate import resolve_model_file
    from tracebloc.convert.package import HEADER_ORDER, python_sources

    model_file = resolve_model_file(path)
    if model_file is None:
        return False
    if model_file.suffix == ".zip" and not zipfile.is_zipfile(model_file):
        return True
    header = frozenset(HEADER_ORDER) | MARKERS
    with tempfile.TemporaryDirectory(prefix="tracebloc_owncode_") as raw:
        try:
            sources = python_sources(model_file, Path(raw))
            texts = [source.read_text(encoding="utf-8-sig") for source in sources]
        except (OSError, UnicodeDecodeError, zipfile.BadZipFile):
            return True
    for text in texts:
        try:
            if _is_template(ast.parse(text), header):
                return True
        except SyntaxError:
            return True
    return False
