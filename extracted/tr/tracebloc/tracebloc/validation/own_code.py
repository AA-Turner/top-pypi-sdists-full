"""Whether a trained statistical model still needs the model file to load.

A scikit-learn, lifelines or scikit-survival model travels as a pickle, which
names every class and function it holds. Training and averaging load it with a
loader that admits the libraries' own classes only, so a name from the model
file is refused there. What counts is what the pickle names, not what the file
defines: a class whose ``__reduce_ex__`` pickles it as a library object is fine.
"""

import os
import pickle
import sys
from types import FunctionType
from typing import Any


class _OwnCodeFoundError(Exception):
    """Ends the search at the first name the model file defines."""


class _Discard:
    """A file that keeps nothing: only the names pickled are of interest."""

    def write(self, data: Any) -> int:
        return len(data)


def _defined_under(obj: Any, folder: str) -> bool:
    module = sys.modules.get(str(getattr(obj, "__module__", None)))
    file = getattr(module, "__file__", None)
    if not isinstance(file, str):
        return False
    return os.path.realpath(file).startswith(os.path.realpath(folder) + os.sep)


class _OwnCodeFinder(pickle.Pickler):
    def __init__(self, folder: str) -> None:
        super().__init__(_Discard())
        self._folder = folder

    def reducer_override(self, obj: Any) -> Any:
        if isinstance(obj, (type, FunctionType)) and _defined_under(obj, self._folder):
            kind = "class" if isinstance(obj, type) else "function"
            raise _OwnCodeFoundError(f"{obj.__qualname__!r}, a {kind}")
        return NotImplemented


def own_code_in(model: Any, folder: str) -> str | None:
    """The first class or function defined under ``folder`` that ``model``'s
    pickle names, as ``"'add', a function"``; ``None`` when it names none, or
    does not pickle for another reason, which the real dump then reports."""
    try:
        _OwnCodeFinder(folder).dump(model)
    except _OwnCodeFoundError as found:
        return str(found)
    except Exception:  # noqa: BLE001 - runs the user's own __reduce__; the real dump reports its error
        return None
    return None
