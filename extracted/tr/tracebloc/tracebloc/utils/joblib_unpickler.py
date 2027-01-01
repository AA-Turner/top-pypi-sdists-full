"""``safe_unpickle`` for a ``.joblib`` file, whose arrays lie outside the pickle stream."""

from __future__ import annotations

import pickle
import threading
from typing import Any

import numpy as np

from tracebloc.utils.native_state import NativeState
from tracebloc.utils.safe_unpickle import RestrictedUnpickler

_JOBLIB_LOCK = threading.Lock()
_ARRAY_WRAPPER = ("joblib.numpy_pickle", "NumpyArrayWrapper")
#: The first bytes of the format joblib wrote before 0.10.
_OLD_JOBLIB = b"ZF"


class OldJoblibError(pickle.UnpicklingError):
    """joblib reads this format with another unpickler, which checks nothing."""


def load_joblib(path: str) -> Any:
    """The object ``joblib.dump`` wrote to ``path``, under ``RestrictedUnpickler``'s list."""
    import joblib  # pyright: ignore[reportMissingTypeStubs]
    from joblib import numpy_pickle  # pyright: ignore[reportMissingTypeStubs]

    with open(path, "rb") as handle:
        if handle.read(len(_OLD_JOBLIB)) == _OLD_JOBLIB:
            raise OldJoblibError("was written by a joblib older than 0.10: save it again")
        handle.seek(0)
        # joblib builds its unpickler by this module-level name, so the restricted one
        # stands in for it during this load. An open file keeps joblib from its reader
        # for the old format, which takes a path and has an unpickler of its own.
        with _JOBLIB_LOCK:
            original: Any = numpy_pickle.NumpyUnpickler
            numpy_pickle.NumpyUnpickler = _joblib_unpickler(numpy_pickle)
            try:
                return joblib.load(handle)  # pyright: ignore[reportUnknownMemberType]
            finally:
                numpy_pickle.NumpyUnpickler = original


def _joblib_unpickler(numpy_pickle: Any) -> Any:
    """``RestrictedUnpickler`` over joblib's own, which reads arrays stored beside the
    pickle stream."""
    original: Any = numpy_pickle.NumpyUnpickler

    class ArrayWrapper(numpy_pickle.NumpyArrayWrapper):
        def read_array(self, unpickler: Any, *args: Any) -> Any:
            if self.dtype.hasobject:  # a pickle of its own, inside the file
                return unpickler.load_nested()
            return numpy_pickle.NumpyArrayWrapper.read_array(self, unpickler, *args)

    class JoblibUnpickler(RestrictedUnpickler, original):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            original.__init__(self, *args, **kwargs)
            self._rebuilt = []
            self._named = {}
            self._native = NativeState()

        def load_nested(self) -> Any:
            nested = RestrictedUnpickler(self.file_handle)
            nested._named = self._named
            return nested.load()

        def load_build(self) -> None:
            if isinstance(self.stack[-2], ArrayWrapper):
                _refuse_odd_wrapper(self.stack[-1])
            super().load_build()

        dispatch = {**RestrictedUnpickler.dispatch, pickle.BUILD[0]: load_build}

        def _resolve(self, module: str, name: str) -> Any:
            if (module, name) == _ARRAY_WRAPPER:
                return ArrayWrapper
            return super()._resolve(module, name)

    return JoblibUnpickler


def _refuse_odd_wrapper(state: Any) -> None:
    """joblib calls methods of the wrapper, which its state could replace."""
    kinds: dict[str, Any] = {
        "subclass": type, "shape": tuple, "order": str, "dtype": np.dtype,
        "allow_mmap": bool, "numpy_array_alignment_bytes": (int, type(None)),
    }
    fields: Any = state
    items: Any = fields.items() if type(state) is dict else [("", None)]
    if not all(isinstance(value, kinds.get(key, ())) for key, value in items):
        raise pickle.UnpicklingError("Damaged model payload")
