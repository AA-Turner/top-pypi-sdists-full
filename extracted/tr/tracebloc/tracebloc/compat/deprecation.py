"""Helpers for the SDK's deprecation and retirement warnings.

The camelCase-rename aliases below date from the 0.7.0 rename.

Usage in a module that wants to expose old camelCase class names as
deprecated aliases for the new snake-case or Pascal-cleaned versions::

    from tracebloc.compat.deprecation import deprecated_aliases

    class LinkModelDataset:
        ...

    __getattr__, __dir__ = deprecated_aliases({
        "LinkModelDataSet": "LinkModelDataset",
    })

Old-name imports still work but emit ``DeprecationWarning`` on access.
Removed in :data:`REMOVED_IN`.
"""

from __future__ import annotations

import warnings
from typing import Callable, Dict, Tuple

#: The major that removes every deprecated name, which each warning names.
#: tests/test_deprecated_names_removal.py goes red once the SDK reaches it.
REMOVED_IN = "8.0.0"


def deprecated_aliases(
    mapping: Dict[str, str],
) -> Tuple[Callable[[str], object], Callable[[], list[str]]]:
    """Build ``__getattr__`` / ``__dir__`` functions exposing deprecated aliases.

    Call like::

        __getattr__, __dir__ = deprecated_aliases({"OldName": "NewName"})

    at module scope. ``OldName`` resolves to the module attribute ``NewName``,
    emitting :class:`DeprecationWarning` on first access, and shows up in
    ``dir(module)``.
    """
    import sys

    # The caller's module, the one the aliases live on. ``sys._getframe`` is
    # CPython's documented way to read it; its leading underscore is not privacy.
    module_name = sys._getframe(1).f_globals["__name__"]  # pyright: ignore[reportPrivateUsage]

    def __getattr__(name: str) -> object:
        target = mapping.get(name)
        if target is None:
            raise AttributeError(
                f"module {module_name!r} has no attribute {name!r}"
            )
        module = sys.modules[module_name]
        attr = getattr(module, target)
        warnings.warn(
            f"{name!r} is deprecated; use {target!r} instead. "
            f"The old name will be removed in {REMOVED_IN}.",
            DeprecationWarning,
            stacklevel=2,
        )
        return attr

    def __dir__() -> list[str]:
        return sorted(set(vars(sys.modules[module_name])) | set(mapping))

    return __getattr__, __dir__


def discard_removed_kwarg(kwargs: dict[str, object], name: str, reason: str) -> None:
    """Drop ``name`` from ``kwargs`` if present, warning that it is ignored.

    For a keyword argument whose feature has been removed from the platform
    (first use: ``hf_token``). The caller keeps working — a
    notebook written against an older SDK must not break — but the value is
    popped *before* anything can store or send it, so it never leaves the
    process. Emits nothing when the key is absent.

    ``stacklevel=3`` points the warning at the user's call site: this helper
    (1) is called from the constructor (2) that the user called (3).
    """
    if name not in kwargs:
        return
    kwargs.pop(name)
    warnings.warn(
        f"{name} is ignored: {reason}. Drop the argument; it will become an "
        f"error in a future release.",
        DeprecationWarning,
        stacklevel=3,
    )


class _Sentinel:
    """A single sentinel meaning "this argument was not supplied".

    Needed where ``None`` is itself a value a caller might legitimately
    pass, so it cannot double as the "omitted" marker. The fixed
    ``__repr__`` is load-bearing: ``str(inspect.signature(...))`` is
    pinned byte-for-byte by ``tests/public_api_snapshot.json``, and a bare
    ``object()`` would render its memory address and drift every process.
    """

    __slots__ = ()

    def __repr__(self) -> str:
        return "<unset>"


#: Default for the *new* name of a renamed keyword: lets a constructor
#: tell "caller passed nothing" apart from an explicit value (including
#: ``None``). See :func:`resolve_renamed_kwarg`.
UNSET = _Sentinel()


def resolve_renamed_kwarg(
    *,
    new_name: str,
    new_value: object,
    old_name: str,
    old_value: object,
    default: object,
    remove_in: str = REMOVED_IN,
) -> object:
    """Resolve a keyword argument that was renamed, keeping the old name working.

    A deprecation-*alias*, not a breaking rename: both spellings are
    accepted (first use: ``User(environment=)`` -> ``stage=``). Each of
    ``new_value`` / ``old_value`` is :data:`UNSET` when the
    caller omitted that name — so both spellings default to :data:`UNSET`
    in the signature, and an explicit ``None`` under either name is a real
    value that flows through unchanged (it is symmetric: ``stage=None``
    and ``environment=None`` behave identically). Precedence:

    * neither supplied -> ``default``;
    * only ``new_name`` -> its value, silently — the preferred spelling;
    * ``old_name`` supplied -> one :class:`DeprecationWarning`; ``new_name``
      still wins when both are given, otherwise the old value is used.

    Only *which name* carried the value matters — the value itself is
    never inspected or transformed, so no accepted value changes meaning.

    ``stacklevel=3`` points the warning at the caller's own call site:
    user code (1) -> the constructor that calls this (2) -> here (3).
    """
    if old_value is UNSET:
        return default if new_value is UNSET else new_value

    if new_value is UNSET:
        resolved = old_value
        both = ""
    else:
        resolved = new_value
        both = f" Both were given; {new_name}= wins."
    warnings.warn(
        f"{old_name}= is deprecated; use {new_name}= instead.{both} "
        f"The old name will be removed in {remove_in}.",
        DeprecationWarning,
        stacklevel=3,
    )
    return resolved
