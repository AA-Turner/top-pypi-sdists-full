"""The classes a ``weights_only`` ``torch.load`` may rebuild beside tensors.

One allowlist for every SDK path that reads a PyTorch checkpoint: upload,
the converter and the vision head matcher. Anything not listed is refused.
"""

from __future__ import annotations

import argparse
import pathlib
from typing import Any

#: The plain-data classes a Lightning checkpoint pickles beside tensors: its
#: hyper-parameters as a ``Namespace`` and the paths in them.
SAFE_GLOBALS: tuple[Any, ...] = (argparse.Namespace,)

#: A pickle names a path class by its module, which Python 3.13 moved from
#: ``pathlib`` to ``pathlib._local``. Both spellings are allowed, so a
#: checkpoint written on one Python version loads on any other.
PATH_CLASSES: tuple[type, ...] = (
    pathlib.PosixPath,
    pathlib.WindowsPath,
    pathlib.PurePosixPath,
    pathlib.PureWindowsPath,
)
PATH_MODULES = ("pathlib", "pathlib._local")

#: Lightning's attribute dictionary, which checkpoints keep hyper-parameters in.
#: It is rebuilt as a plain ``dict``: torch's safe unpickler fills no dict
#: subclass, and no Lightning code runs or needs to be installed.
ATTRIBUTE_DICTS = (
    "lightning.fabric.utilities.data.AttributeDict",
    "lightning_fabric.utilities.data.AttributeDict",
    "pytorch_lightning.utilities.parsing.AttributeDict",
)


def safe_globals() -> list[Any]:
    """The argument for ``torch.serialization.safe_globals``."""
    paths = ((c, name) for c in PATH_CLASSES for name in _path_names(c))
    return [*SAFE_GLOBALS, *paths, *((dict, name) for name in ATTRIBUTE_DICTS)]


def allowed_names() -> set[str]:
    """The pickled global names :func:`safe_globals` lets through."""
    names = {f"{c.__module__}.{c.__qualname__}" for c in SAFE_GLOBALS}
    names |= {n for c in PATH_CLASSES for n in _path_names(c)}
    return names | set(ATTRIBUTE_DICTS)


def _path_names(cls: type) -> list[str]:
    return [f"{module}.{cls.__qualname__}" for module in PATH_MODULES]
