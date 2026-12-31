"""Which weights file is used when an input holds several.

One order for a folder, its subfolders, a ``.zip`` and a lone ``.py``, whichever
converter reads them: the same files give the same weights however they are packed.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

#: The weights files a hub or Trainer folder names, preferred in this order.
FOLDER_WEIGHTS = ("model.safetensors", "pytorch_model.bin")

#: How the files a trainer saves beside the weights start: its own state, which
#: holds tensors too but no model.
TRAINING_STATE = ("rng_state", "optimizer", "scheduler", "training_args")


def modified(path: Path) -> float:
    """Modification time; a file that cannot be statted sorts last, so reading
    it fails like any unreadable candidate."""
    try:
        return path.stat().st_mtime
    except OSError:
        return float("-inf")


def ranked(files: Iterable[Path]) -> list[Path]:
    """Every candidate in the order tried: one that cannot be read gives way to
    the next.

    A :data:`FOLDER_WEIGHTS` name comes first when no candidate is shallower than
    it, so a nested checkpoint never outranks the top folder's own weights; then
    ``best*``, then ``last*``, then the newest. Training state is left out unless
    nothing else is there, so an input that holds only that is refused with its
    reason rather than taken for one without weights.
    """
    found = list(files)
    found = [p for p in found if not p.name.startswith(TRAINING_STATE)] or found
    top = min((len(p.parts) for p in found), default=0)
    named = sorted(
        (p for p in found if p.name in FOLDER_WEIGHTS and len(p.parts) == top),
        key=lambda p: (FOLDER_WEIGHTS.index(p.name), -modified(p)),
    )
    best = [p for p in found if p.name.startswith("best")]
    last = [p for p in found if p.name.startswith("last")]
    first = [*named, *best, *last]
    rest = sorted((p for p in found if p not in first), key=modified, reverse=True)
    return [*first, *rest]


def choice_note(chosen: Path, files: Iterable[Path], root: Path) -> list[str]:
    """The note that names the file used and those passed over, if any."""
    others = [p.relative_to(root).as_posix() for p in files if p != chosen]
    if not others:
        return []
    return [f"weights read from {chosen.relative_to(root).as_posix()}, not {', '.join(others)}"]
