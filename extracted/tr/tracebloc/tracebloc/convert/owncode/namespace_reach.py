"""What can write a module name without spelling it: a builtin, a dunder or the
``builtins`` module that hands out a namespace or runs code. Listed by what is
inert, so an unlisted way fails closed (:func:`~tracebloc.convert.owncode.aliases.rebound`).
"""

from __future__ import annotations

import ast
import builtins

_BUILTINS = frozenset(dir(builtins))

#: Builtins that bind no name and hand out no namespace and no way to run code; any
#: other (``globals``, ``setattr``, ``getattr``, ``exec``, ``__import__``) may.
_INERT_BUILTINS = frozenset(
    {
        "abs", "aiter", "all", "anext", "any", "ascii", "bin", "bool", "bytearray", "bytes",
        "callable", "chr", "classmethod", "compile", "complex", "dict", "dir", "divmod",
        "enumerate", "filter", "float", "format", "frozenset", "hasattr", "hash", "hex", "id",
        "int", "isinstance", "issubclass", "iter", "len", "list", "map", "max", "memoryview",
        "min", "next", "object", "oct", "open", "ord", "pow", "print", "property", "range",
        "repr", "reversed", "round", "set", "slice", "sorted", "staticmethod", "str", "sum",
        "super", "tuple", "type", "zip", "True", "False", "None", "Ellipsis", "NotImplemented",
    }
) | frozenset(
    n for n, v in vars(builtins).items() if isinstance(v, type) and issubclass(v, BaseException)
)  # fmt: skip
#: Dunders that only describe: any other (``__dict__``, ``__globals__``,
#: ``__setattr__``, ``__builtins__``) reaches a namespace.
_INERT_DUNDERS = frozenset(
    {
        "__name__", "__qualname__", "__doc__", "__module__", "__file__", "__class__",
        "__init__", "__all__", "__version__", "__author__",
    }
)  # fmt: skip


def opens_namespace(nodes: list[ast.AST], own: set[str], builtin_modules: set[str]) -> bool:
    """Whether ``nodes`` reach something that can write a name the scan cannot
    spell: a builtin not in :data:`_INERT_BUILTINS` the module does not bind
    itself (``own``), a dunder not in :data:`_INERT_DUNDERS`, or the ``builtins``
    module (``builtin_modules``, the names it is imported as)."""
    for node in nodes:
        name = node.id if isinstance(node, ast.Name) else getattr(node, "attr", None)
        if not isinstance(name, str):
            continue
        if name.startswith("__") and name.endswith("__") and name not in _INERT_DUNDERS:
            return True
        if isinstance(node, ast.Name) and (
            name in builtin_modules
            or name in _BUILTINS
            and name not in own
            and name not in _INERT_BUILTINS
            and not name.startswith("__")
        ):
            return True
    return False
