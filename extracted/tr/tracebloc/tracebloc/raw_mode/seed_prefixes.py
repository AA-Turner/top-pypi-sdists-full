"""The seed head prefixes a raw-mode PyTorch model is reloaded with at link
time (backend#5679): the ``SEED_EXCLUDED_PREFIXES`` upload applied to the same
weights (``Model.check_weights``), read from the file upload ran."""

from __future__ import annotations

import ast
import os
import zipfile


def _declares_framework(source: str) -> bool:
    """Whether ``source`` assigns ``framework`` at module level: the member
    upload treats as the model's main file (``ModelFileRewriter``)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return False
    return any(
        isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "framework" for t in node.targets)
        for node in tree.body
    )


def seed_excluded_prefixes(model_file_path: str | None) -> tuple[str, ...]:
    """The head prefixes the model file declares (``SEED_EXCLUDED_PREFIXES``),
    read as upload reads them (``read_seed_excluded_prefixes``, on the file it
    ran). For a ``.zip`` that is the main member, the one assigning
    ``framework``; when several do and their prefixes differ, which one upload
    ran is not knowable here, so ``()``. ``()`` -- the strict load -- also when
    nothing declares them or the file cannot be read."""
    import tempfile

    from ..utils.weight_loaders import read_seed_excluded_prefixes

    if not model_file_path or not os.path.isfile(model_file_path):
        return ()
    try:
        if not zipfile.is_zipfile(model_file_path):
            return read_seed_excluded_prefixes(model_file_path)
        found: set[tuple[str, ...]] = set()
        with zipfile.ZipFile(model_file_path) as archive, tempfile.TemporaryDirectory() as tmp:
            for info in archive.infolist():
                if info.is_dir() or not info.filename.endswith(".py"):
                    continue
                data = archive.read(info)
                if not _declares_framework(data.decode("utf-8-sig", "replace")):
                    continue
                member = os.path.join(tmp, "member.py")
                with open(member, "wb") as file:
                    file.write(data)
                found.add(tuple(read_seed_excluded_prefixes(member)))
    except (OSError, zipfile.BadZipFile):
        return ()
    return found.pop() if len(found) == 1 else ()
