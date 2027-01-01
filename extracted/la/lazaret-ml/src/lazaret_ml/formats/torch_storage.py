"""Weights inside a PyTorch archive that a scanner took for a pickle, read in the worker.

A torch.save archive keeps each weight as raw numbers in its own entry. When those numbers
happen to start with a byte that also starts a pickle, a scanner that guesses by content
reads them as one, cannot make sense of it, and reports an unfinished pickle.
:func:`explain` shows two things about such an entry. The archive's own ``data.pkl`` uses it
only as the numbers of a tensor, and the bytes read as a pickle from the reported positions
stop before anything could be imported.
"""

from __future__ import annotations

import io
import pickle
import zipfile
from pathlib import Path
from typing import Any

from lazaret_ml.formats.tensors import TensorError, storage_members

MAX_STARTS = 64


class _ImportReached(Exception):
    pass


class _Probe(pickle.Unpickler):
    """Python's own reader, so it stops where a real load would. It never imports: the
    first thing it is asked to look up ends the probe."""

    def find_class(self, module: str, name: str) -> Any:  # noqa: ANN401
        raise _ImportReached

    def persistent_load(self, pid: Any) -> Any:  # noqa: ANN401
        raise _ImportReached


def _imports(data: bytes) -> bool:
    try:
        _Probe(io.BytesIO(data)).load()
    except (_ImportReached, MemoryError, RecursionError):
        return True
    except Exception:  # not a pickle: Python stops here too
        return False
    return False


def _explain(path: Path, members: dict[str, list[int]]) -> dict[str, str]:
    numbers = storage_members(path)
    found = {}
    with zipfile.ZipFile(path) as zf:
        for member, starts in members.items():
            if member not in numbers:
                found[member] = "not the numbers of a tensor"
                continue
            data = zf.read(member)
            if len(starts) > MAX_STARTS or not all(0 <= s < len(data) for s in starts):
                found[member] = "too many positions, or one outside the entry"
            elif any(_imports(data[start:]) for start in {0, *starts}):
                found[member] = "reads as a pickle that looks something up"
            else:
                found[member] = ""
    return found


def explain(root: Path, files: dict[str, dict[str, list[int]]]) -> dict[str, dict[str, str]]:
    """For each file and entry, why the finding must stand, or "" when it is explained."""
    result = {}
    for name, members in files.items():
        path = root / name
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise TensorError("not a regular file in the quarantine")
            result[name] = _explain(path, members)
        except (TensorError, OSError, zipfile.BadZipFile, ValueError, RuntimeError) as exc:
            result[name] = dict.fromkeys(members, f"cannot read the checkpoint: {exc}"[:200])
    return result
