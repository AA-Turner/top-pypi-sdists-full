"""Unpickles a saved model, resolving only what ``pickle_allowlist`` admits.

The training environment's own loader. tests/test_safe_unpickle_contract.py holds this
module equal to its source: change neither here first. Callers go through
``pickled_weights``, which also reads ``.joblib`` files.
"""

# The source has no types, and its base class is private to Python.
# pyright: basic, reportAttributeAccessIssue=false, reportAssignmentType=false
from __future__ import annotations

import enum
import io
import os
import pickle
import struct
import sys
import types
from typing import Any, NoReturn

from tracebloc.utils.native_state import NativeState
from tracebloc.utils.pickle_allowlist import (
    ALLOWED_AUX_MODULES,
    ALLOWED_FUNCTIONS,
    ALLOWED_GLOBALS,
    ALLOWED_ROOTS,
    MODULE_REMAP,
    SAFE_BUILTINS,
    class_origin_refused,
    in_denied_class_subtree,
    is_cython_reconstruction_helper,
    is_denied,
)


class UnlistedGlobalError(pickle.UnpicklingError):
    """The file names something the list does not admit; it was not imported or run."""

    def __init__(self, module: str, name: str):
        self.held = f"{module}.{name}"
        super().__init__(f"Refusing to unpickle disallowed global '{self.held}' from model payload")


# A formula can hold Python source that formulaic evaluates. These classes, and every
# lifelines class, are rebuilt from saved state only, and that state is then checked.
_FACTOR = ("formulaic.parser.types.factor", "Factor")
_TERM = ("formulaic.parser.types.term", "Term")
_SIMPLE_FORMULA = ("formulaic.formula", "SimpleFormula")
_MODEL_SPEC = ("formulaic.model_spec", "ModelSpec")
_COVARIATE_MAPPINGS = ("lifelines.utils", "CovariateParameterMappings")
_NO_CLASS = object()
_CHUNK = 1024 * 1024


def _is_exactly(obj: Any, key: tuple[str, str]) -> bool:
    module, qualname = key
    return type(obj) is getattr(sys.modules.get(module), qualname, _NO_CLASS)


def _holds_only(items: Any, container: type, key: tuple[str, str]) -> bool:
    return type(items) is container and all(_is_exactly(i, key) for i in items)


def _is_state_only(cls: type) -> bool:
    key = (cls.__module__, cls.__qualname__)
    formula_classes = (_FACTOR, _TERM, _SIMPLE_FORMULA, _MODEL_SPEC)
    return key[0].split(".", 1)[0] == "lifelines" or key in formula_classes


def _state_only(cls: type, rebuilt: list[Any]) -> type:
    """A stand-in for ``cls`` whose constructor refuses arguments."""

    class StateOnly:
        def __new__(_stand_in, *args: Any, **kwargs: Any) -> Any:
            if args or kwargs:
                raise pickle.UnpicklingError(
                    f"Refusing to construct '{cls.__qualname__}' from model payload"
                )
            rebuilt.append(object.__new__(cls))
            return rebuilt[-1]

    return StateOnly


def _by_value(enum_class: Any) -> Any:
    """A stand-in for ``enum_class``, which a file could otherwise add members to."""
    return lambda value: enum_class(value)


def _refuse_shared_write(target: Any, named: dict[int, Any]) -> None:
    """Refuse to write state onto what the whole process shares."""
    if isinstance(target, (type, enum.Enum)) or id(target) in named:
        raise pickle.UnpicklingError(
            "Refusing a model payload that writes onto a shared object "
            f"('{type(target).__qualname__}')"
        )


def _formula_is_inert(obj: Any) -> bool:
    """True if nothing ``obj`` holds can reach formulaic's ``eval``."""
    if _is_exactly(obj, _FACTOR):
        method = obj.eval_method
        if type(obj.expr) is not str or type(method) is not type(obj).EvalMethod:
            return False
        if method.value == "python":
            return obj.expr.isidentifier()
        return method.value in ("literal", "lookup")
    if _is_exactly(obj, _TERM):
        return _holds_only(obj.factors, tuple, _FACTOR)
    if _is_exactly(obj, _SIMPLE_FORMULA):
        return _holds_only(obj._SimpleFormula__terms, list, _TERM)
    if _is_exactly(obj, _MODEL_SPEC):
        return _is_exactly(obj.formula, _SIMPLE_FORMULA)
    regressors = dict.get(vars(obj), "regressors")
    return regressors is None or _is_exactly(regressors, _COVARIATE_MAPPINGS)


def _refuse_formula_code(rebuilt: list[Any]) -> None:
    for obj in rebuilt:
        try:
            inert = _formula_is_inert(obj)
        except (AttributeError, TypeError):
            inert = False
        if not inert:
            raise pickle.UnpicklingError(
                "Refusing a model payload whose formula could run Python code "
                f"('{type(obj).__qualname__}')"
            )


def _noting_tuple(load: Any) -> Any:
    def load_and_note(self: Any) -> None:
        load(self)
        self._native.made(self.stack[-1])

    return load_and_note


class RestrictedUnpickler(pickle._Unpickler):
    """Python's own unpickler, because the C one cannot refuse a call."""

    def __init__(self, file: Any) -> None:
        super().__init__(file)
        self._rebuilt: list[Any] = []
        self._named: dict[int, Any] = {}
        self._native = NativeState()

    def load(self) -> Any:
        try:
            obj = super().load()
        except (EOFError, LookupError, struct.error) as error:
            raise pickle.UnpicklingError("Damaged model payload") from error
        self._native.finish()
        _refuse_formula_code(self._rebuilt)
        return obj

    def load_build(self) -> None:
        _refuse_shared_write(self.stack[-2], self._named)
        self.stack[-1] = self._native.before_build(*self.stack[-2:])
        super().load_build()
        self._native.after_build(self.stack[-1])

    def load_bytearray8(self) -> None:
        left = int.from_bytes(self.read(8), "little")
        array = bytearray()
        while left:
            chunk = self.read(min(left, _CHUNK))
            if not chunk:
                raise EOFError
            array += chunk
            left -= len(chunk)
        self.append(array)

    def load_reduce(self) -> None:
        self._before_call(*self.stack[-2:])
        super().load_reduce()
        self._native.made(self.stack[-1])

    def load_newobj(self) -> None:
        self._before_call(*self.stack[-2:])
        super().load_newobj()
        self._native.made(self.stack[-1])

    def load_newobj_ex(self) -> None:
        cls, args, kwargs = self.stack[-3:]
        self._before_call(cls, (*args, *kwargs.values()))
        super().load_newobj_ex()
        self._native.made(self.stack[-1])

    def _before_call(self, function: Any, args: Any) -> None:
        self._native.before_call(function, args)

    # INST and OBJ are calls only Python 2 wrote; a file that holds one is refused.
    dispatch = {
        **pickle._Unpickler.dispatch,
        pickle.BUILD[0]: load_build,
        pickle.BYTEARRAY8[0]: load_bytearray8,
        pickle.REDUCE[0]: load_reduce,
        pickle.NEWOBJ[0]: load_newobj,
        pickle.NEWOBJ_EX[0]: load_newobj_ex,
        **{
            opcode[0]: _noting_tuple(pickle._Unpickler.dispatch[opcode[0]])
            for opcode in (pickle.TUPLE, pickle.TUPLE1, pickle.TUPLE2, pickle.TUPLE3)
        },
    }
    del dispatch[pickle.INST[0]], dispatch[pickle.OBJ[0]]

    def find_class(self, module: str, name: str) -> Any:
        obj = self._resolve(module, name)
        if isinstance(obj, type) and issubclass(obj, enum.Enum):
            obj = _by_value(obj)
        elif isinstance(obj, type) and _is_state_only(obj):
            obj = _state_only(obj, self._rebuilt)
        self._named[id(obj)] = obj
        return obj

    def _resolve(self, module: str, name: str) -> Any:
        module = MODULE_REMAP.get((module, name), module)
        root = module.split(".", 1)[0]
        pair = (module, name)
        exactly_allowed = pair in ALLOWED_FUNCTIONS or pair in ALLOWED_GLOBALS
        if is_denied(module, name, exactly_allowed=exactly_allowed):
            self._refuse(module, name)

        # Decided before the module is imported.
        allowable = (
            pair in ALLOWED_FUNCTIONS
            or pair in ALLOWED_GLOBALS
            or module in ALLOWED_AUX_MODULES
            or (module == "builtins" and name in SAFE_BUILTINS)
            or root in ALLOWED_ROOTS
        )
        if not allowable:
            self._refuse(module, name)

        obj = super().find_class(module, name)

        if pair in ALLOWED_FUNCTIONS or pair in ALLOWED_GLOBALS:
            return obj
        if module == "builtins" and name in SAFE_BUILTINS:
            return obj
        if isinstance(obj, type) and root in ALLOWED_ROOTS:
            if class_origin_refused(obj):
                return self._refuse(module, name)
            return obj
        if root in ALLOWED_ROOTS and is_cython_reconstruction_helper(name):
            helper_origin = getattr(obj, "__module__", None)
            if in_denied_class_subtree(module) or (
                isinstance(helper_origin, str)
                and in_denied_class_subtree(helper_origin)
            ):
                return self._refuse(module, name)
            return obj
        return self._refuse(module, name)

    @staticmethod
    def _refuse(module: str, name: str) -> NoReturn:
        raise UnlistedGlobalError(module, name)


def _require_refusals(unpickler: type[RestrictedUnpickler]) -> bool:
    """The methods above are private to Python: if a version stops calling them, this
    import fails, so that no file is loaded unchecked."""
    write, call = b"ccollections\nOrderedDict\n}b.", b"cbuiltins\nbytearray\n(I1\ntR."
    for payload in (write, call):
        try:
            unpickler(io.BytesIO(payload)).load()
        except pickle.UnpicklingError:
            continue
        raise RuntimeError("This Python cannot refuse an unsafe model payload")
    return True


_UNSAFE_PAYLOADS_ARE_REFUSED = _require_refusals(RestrictedUnpickler)


def safe_ml_load(file_path: str) -> Any:
    """The model pickled in ``file_path``, or ``pickle.UnpicklingError``."""
    with open(file_path, "rb") as f:
        size = os.fstat(f.fileno()).st_size

        def read(count: int) -> bytes:
            return f.read(count if count < _CHUNK else min(count, size - f.tell()))

        source = types.SimpleNamespace(read=read, readline=f.readline)
        return RestrictedUnpickler(source).load()


def safe_ml_loads(data: bytes) -> Any:
    """``safe_ml_load`` for bytes in memory."""
    return RestrictedUnpickler(io.BytesIO(data)).load()
