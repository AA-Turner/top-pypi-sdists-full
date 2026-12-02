"""Raw mode's declaration: ``DATA_PREPARATION = "model"`` in the model file,
read as the platform reads it (parsed, never imported)."""

from __future__ import annotations

import ast
import os
import zipfile

from ..exceptions import RawModeCheckError
from ..utils.errors import format_exception


#: The module-level constant a model file declares its data preparation with.
DATA_PREPARATION = "DATA_PREPARATION"


#: The declared value meaning "the model brings its own preparation".
MODEL_PREPARES = "model"


#: The first line of every printed input contract.
CONTRACT_HEADER = (
    'Raw mode (DATA_PREPARATION = "model"): the model prepares its own data.'
)



def _declared(source: str) -> str | None:
    """The string ``source`` assigns to ``DATA_PREPARATION`` at module level
    (the last assignment wins, as the platform reads it), or ``None``.
    Parsed, never imported."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    value = None
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == DATA_PREPARATION
            and isinstance(node.value, ast.Constant)
        ):
            value = node.value.value
    if not isinstance(value, str):
        return None
    return MODEL_PREPARES if value.strip().lower() == MODEL_PREPARES else "tracebloc"



def declares_raw_mode(model_file_path: str | None) -> bool:
    """Whether the model file (a ``.py``, or a ``.zip`` of them) declares
    ``DATA_PREPARATION = "model"``, as the platform reads it.

    Raises :class:`RawModeCheckError` when the members of a zip disagree: the
    platform refuses such a model, since it cannot tell which one runs.
    """
    if not model_file_path or not os.path.isfile(model_file_path):
        return False
    found: dict[str, str] = {}
    try:
        if zipfile.is_zipfile(model_file_path):
            with zipfile.ZipFile(model_file_path) as archive:
                for info in archive.infolist():
                    if info.is_dir() or not info.filename.endswith(".py"):
                        continue
                    value = _declared(archive.read(info).decode("utf-8-sig", "replace"))
                    if value is not None:
                        found[info.filename] = value
        else:
            with open(model_file_path, encoding="utf-8-sig", errors="replace") as file:
                value = _declared(file.read())
            if value is not None:
                found[os.path.basename(model_file_path)] = value
    except (OSError, zipfile.BadZipFile) as error:
        raise RawModeCheckError(
            "The model file could not be read to find its data preparation "
            f"declaration: {format_exception(error)}"
        ) from error
    if len(set(found.values())) > 1:
        listed = ", ".join(f"{name}: {found[name]}" for name in sorted(found))
        raise RawModeCheckError(
            f"The model's files disagree on its data preparation ({listed}): "
            f'declare DATA_PREPARATION = "model" in one file of the zip, or in none.'
        )
    return MODEL_PREPARES in found.values()

