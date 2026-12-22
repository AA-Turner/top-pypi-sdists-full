"""Source packaging for deploying live DSPy modules.

A deploy from Python writes an authored bundle, the format ``cmpnd deploy <file>``
writes: ``program.py`` holds the source ``inspect.getsource`` recovers from the live
program, ``program.json`` its state as ``Module.save`` writes it, and ``entrypoint.py`` joins them with
DSPy alone and binds ``program``. :func:`prepare_module` hands the members to
``authored._prepare``, which runs the isolated import check and writes the manifest.

Ported from the retired ``deploy/local_cmpnd.py`` — uses only stock DSPy 3.x+ APIs.
"""

from __future__ import annotations

import ast
import builtins
import dis
import functools
import inspect
import json
import math
import re
import sys
import tempfile
import textwrap
import types
import typing
import urllib.parse
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import typing_extensions

from cmpnd_ingest.endpoints import Endpoints

from . import authored, field_types, helpers, preview
from ._runtime_tools import is_react_final_tool, is_runtime_tool

if TYPE_CHECKING:
    import dspy

    from .mcp_servers import McpToolReference


def _extract_lm_object(module: dspy.Module) -> dspy.LM | None:
    """Find the program's LM object without losing its identity.

    Walk the module tree for a non-None ``.lm`` attribute, then fall back to
    ``dspy.settings.lm`` if no module-level LM exists. Inside a ``cmpnd.Program``
    that applied its LM, a nested program's LM is skipped, because the outermost
    program's LM is the one that runs.
    """
    import dspy

    from . import named_programs

    seen: set[int] = set()
    outer_program_lm = dspy.settings.get(named_programs.PROGRAM_LM_SETTING) is not None

    def _find_lm(obj: typing.Any) -> dspy.LM | None:
        obj_id = id(obj)
        if obj_id in seen:
            return None
        seen.add(obj_id)
        skipped = outer_program_lm and isinstance(obj, named_programs.Program)
        if not skipped and hasattr(obj, "lm") and obj.lm is not None:
            return obj.lm
        for val in vars(obj).values():
            if hasattr(val, "__dict__"):
                result = _find_lm(val)
                if result is not None:
                    return result
        return None

    lm = _find_lm(module)
    if lm is None:
        lm = dspy.settings.lm
    return lm


def _default_model_type() -> str | None:
    """The ``model_type`` this DSPy's ``dspy.LM`` takes when a program states none."""
    import dspy

    parameter = inspect.signature(dspy.LM.__init__).parameters.get("model_type")
    if parameter is None or parameter.default is inspect.Parameter.empty:
        return None
    return parameter.default


def _extract_lm_state(module: dspy.Module) -> dict[str, typing.Any] | None:
    lm = _extract_lm_object(module)
    return lm.dump_state() if lm is not None and hasattr(lm, "dump_state") else None


class ImportEntry(typing.NamedTuple):
    """A single import dependency for a callable.

    - ``ImportEntry('urllib.parse', None, None)``        → ``import urllib.parse``
    - ``ImportEntry('urllib.parse', None, 'up')``        → ``import urllib.parse as up``
    - ``ImportEntry('urllib.request', 'urlopen', None)``  → ``from urllib.request import urlopen``
    - ``ImportEntry('urllib.parse', 'quote', 'q')``      → ``from urllib.parse import quote as q``
    """

    module: str
    name: str | None = None
    alias: str | None = None

    def __lt__(self, other: object) -> bool:
        """Sort safely when name/alias may be None."""
        if not isinstance(other, ImportEntry):
            return NotImplemented
        return (self.module, self.name or "", self.alias or "") < (
            other.module,
            other.name or "",
            other.alias or "",
        )


class CallableSource(typing.NamedTuple):
    """Source code and dependencies recovered from a live callable."""

    source: str
    """The function definition source code."""

    imports: list[ImportEntry]
    """Import dependencies. See :class:`ImportEntry` for the four patterns."""

    local_dependencies: list[str]
    """Names of same-module callables this function references.

    These are locally-defined functions whose source must be included
    transitively (e.g. a tool that calls a helper function).
    """

    local_constants: list[str]
    """Names of module-level non-callables this function references.

    Constants, lookup dicts/sets, thresholds, compiled regexes — the values
    a normal metric keeps at module scope. Their definitions must be
    serialized into the generated source (see :func:`_serialize_constant`),
    or the function will ``NameError`` once packaged.
    """

    comments: list[str]
    """Extra context lines (partial args, closure values)."""


# The third-party packages a deployed program can import, beyond the stdlib: the ones
# the wasm worker's kernel ships. worker-wasm/docs/guest-modules.md lists the
# kernel's contents. numpy and pandas are native extensions built for the kernel, so a
# program, tool or metric that uses one is deployable.
_DEPLOY_SAFE_MODULES: set[str] = {"dspy", "cmpnd", "pydantic", "requests", "numpy", "pandas"}


def get_callable_source(
    fn: typing.Callable[..., Any], *, route_scope: Mapping[str, Any] | None = None
) -> CallableSource | None:
    """Best-effort source and import recovery from a live callable.

    Returns a :class:`CallableSource` with the function source, a list
    of module names it depends on, and any comments about closures or
    partial application.  Returns ``None`` if the source is not
    recoverable.
    """
    comments: list[str] = []

    if isinstance(fn, functools.partial):
        if fn.args:
            comments.append(f"# partial positional args: {fn.args!r}")
        if fn.keywords:
            comments.append(f"# partial keyword args: {fn.keywords!r}")
        fn = fn.func

    fn = inspect.unwrap(fn)

    if hasattr(fn, "__closure__") and fn.__closure__:
        for name, cell in zip(fn.__code__.co_freevars, fn.__closure__):
            try:
                comments.append(f"# closure: {name} = {cell.cell_contents!r}")
            except ValueError:
                pass

    # Detect module-level imports the function depends on.
    # co_names lists every name referenced in the bytecode; for a call
    # like urllib.parse.quote(), it contains ('urllib', 'parse', 'quote').
    # Cross-reference with __globals__ and sys.modules to find the right
    # submodule import path.
    imports: list[ImportEntry] = []
    local_deps: list[str] = []
    local_constants: list[str] = []
    fn_globals = getattr(fn, "__globals__", {})
    fn_module = getattr(fn, "__module__", None)
    co_names: set[str] = set(getattr(getattr(fn, "__code__", None), "co_names", ()))
    source = None
    if route_scope is not None:
        # Parameter defaults and annotations are evaluated outside the function body.
        try:
            source = textwrap.dedent(inspect.getsource(fn))
        except (OSError, TypeError):
            return None
        fn_globals = route_scope
        co_names = {
            n.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
        }
        if not inspect.isclass(fn):
            co_names.difference_update(fn.__code__.co_varnames)
    for local_name in sorted(co_names):
        if local_name not in fn_globals:
            # Name in co_names but absent from globals — it may be a module
            # reference never imported in this scope (e.g. urllib.parse.quote()
            # when only "from urllib.request import urlopen" was done). Check
            # sys.modules for submodule paths built from other co_names. This is
            # distinct from a name present with value None (handled below as a
            # constant) — testing membership, not the value, keeps the two
            # apart so a `THRESHOLD = None` module constant isn't dropped.
            for other_name in sorted(co_names):
                submod = f"{local_name}.{other_name}"
                if submod in sys.modules:
                    imports.append(ImportEntry(submod))
                    break
            continue
        val = fn_globals[local_name]
        if isinstance(val, types.ModuleType):
            # "import urllib.parse" or "import urllib.parse as up"
            # val.__name__ is the real module name; local_name is
            # how the function references it.
            real_module = val.__name__
            alias = local_name if local_name != real_module else None
            # Check for submodule references via other co_names entries.
            emitted_submodule = False
            for other_name in sorted(co_names):
                submod = f"{real_module}.{other_name}"
                if submod in sys.modules:
                    imports.append(ImportEntry(submod, None, alias))
                    emitted_submodule = True
            if not emitted_submodule:
                imports.append(ImportEntry(real_module, None, alias))
        elif callable(val) and getattr(val, "__module__", None) == fn_module:
            # Same-module callable — a local helper function whose
            # source needs to be included transitively.
            local_deps.append(local_name)
        elif callable(val) and hasattr(val, "__module__") and hasattr(val, "__name__"):
            # "from urllib.request import urlopen" or "... as fetch"
            # val.__name__ is the original name; local_name is
            # how the function references it. Gated on callable + __name__:
            # a non-callable like a compiled regex also carries __module__
            # (its type's) but no importable name, and must be serialized as
            # a constant below — not mis-emitted as "from re import _TAG_RE".
            mod = val.__module__ or ""
            if mod and not mod.startswith(("builtins", "__")):
                original_name = val.__name__
                alias = local_name if local_name != original_name else None
                imports.append(ImportEntry(mod, original_name, alias))
        else:
            # A module-level non-callable the function references: a constant,
            # lookup dict/set, threshold, or compiled regex — including a literal
            # `None` (e.g. `THRESHOLD = None`), which is present in globals and so
            # reaches here rather than the absent-name branch above. Its
            # definition must be serialized into the generated source, or the
            # packaged function NameErrors.
            local_constants.append(local_name)

    # Check for unresolved global references — names the function tries
    # to LOAD_GLOBAL that aren't in globals, builtins, or local deps.
    # This catches typos like "wookiepedia.search()" where the module
    # was never imported.
    builtin_names = set(dir(builtins))
    code = getattr(fn, "__code__", None)
    resolved_names = set(local_deps) | {e.module.split(".")[0] for e in imports}
    if code is not None:
        for instr in dis.get_instructions(code):
            if instr.opname in ("LOAD_GLOBAL", "LOAD_GLOBAL_AND_PUSH_NULL"):
                name = instr.argval
                if name not in fn_globals and name not in builtin_names and name not in resolved_names:
                    raise ValueError(
                        f"Function {getattr(fn, '__name__', '?')}() references "
                        f"'{name}' which is not defined or imported. "
                        f"Did you forget to import it?"
                    )

    # Validate that all imports are deployable (stdlib or whitelisted).
    for entry in imports:
        root = entry.module.split(".")[0]
        if root not in sys.stdlib_module_names and root not in _DEPLOY_SAFE_MODULES:
            raise ValueError(
                f"Function {getattr(fn, '__name__', '?')}() depends on "
                f"'{entry.module}' which is not available in the deploy runtime. "
                f"Only standard library and pre-installed packages "
                f"({', '.join(sorted(_DEPLOY_SAFE_MODULES))}) are supported."
            )

    if source is None:
        try:
            source = textwrap.dedent(inspect.getsource(fn))
        except (OSError, TypeError):
            return None

    return CallableSource(
        source=source,
        imports=imports,
        local_dependencies=local_deps,
        local_constants=local_constants,
        comments=comments,
    )


def _serialize_constant(name: str, value: Any, *, referenced_by: str) -> tuple[str, list[ImportEntry]]:
    """Render a module-level constant as a top-level assignment for the
    generated metric source, plus any imports the assignment needs.

    Supports JSON-able literals (None/bool/int/float/complex/str/bytes and
    arbitrarily nested list/tuple/set/frozenset/dict of those) via ``repr``,
    and compiled regexes via ``re.compile``. Anything else fails loudly at
    package time rather than deferring to a deploy-stack NameError.
    """
    if isinstance(value, re.Pattern):
        # Drop the implicit UNICODE flag str patterns carry so simple cases
        # render cleanly; re.compile re-applies it. Remaining flags (e.g. re.I)
        # are passed through as the int the deploy runtime resolves. repr() of
        # the raw pattern preserves its type — a bytes pattern emits b'...', so
        # re.compile recompiles it as bytes, not str (a str pattern would
        # TypeError when matched against bytes).
        flags = int(value.flags) & ~int(re.UNICODE)
        call = f"re.compile({value.pattern!r}, {flags})" if flags else f"re.compile({value.pattern!r})"
        return f"{name} = {call}", [ImportEntry("re", None, None)]
    if _is_literal_constant(value):
        return f"{name} = {value!r}", []
    raise ValueError(
        f"Metric {referenced_by}() references module-level '{name}' of type "
        f"{type(value).__name__!r}, which packaging cannot serialize. Define it "
        f"inside the metric function body, or use only JSON-able literals and "
        f"compiled regexes at module scope."
    )


def _is_literal_constant(value: Any) -> bool:
    """True if ``repr(value)`` round-trips to an equal value — the literal
    types safe to emit verbatim into generated source."""
    if value is None or isinstance(value, (bool, int, str, bytes, bytearray)):
        return True
    # Non-finite floats repr to bare ``inf`` / ``nan`` / ``-inf`` — not valid
    # Python literals, so they'd NameError on the deploy stack. Reject them here
    # so packaging fails loudly at package time instead.
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, complex):
        return math.isfinite(value.real) and math.isfinite(value.imag)
    if isinstance(value, (list, tuple, set, frozenset)):
        return all(_is_literal_constant(item) for item in value)
    if isinstance(value, dict):
        return all(_is_literal_constant(k) and _is_literal_constant(v) for k, v in value.items())
    return False


def _signature_to_string(sig: type[dspy.Signature]) -> str:
    """Reconstruct the short string form of a Signature."""
    inputs = list(sig.input_fields.keys())
    outputs = list(sig.output_fields.keys())
    return ", ".join(inputs) + " -> " + ", ".join(outputs)


def _get_module_signature(module: dspy.Module) -> type[dspy.Signature] | None:
    """Get the signature from any built-in dspy module."""
    if hasattr(module, "signature"):
        # DSPy annotates this as an instance but stores the signature class.
        return typing.cast("type[dspy.Signature] | None", module.signature)
    if hasattr(module, "predict") and hasattr(module.predict, "signature"):  # pyright: ignore[reportAttributeAccessIssue]
        return module.predict.signature  # pyright: ignore[reportAttributeAccessIssue]
    return None


def _is_user_type(cls: type) -> bool:
    """True if cls is defined by user code, not stdlib/dspy/third-party."""
    mod = getattr(cls, "__module__", "") or ""
    if mod == "__main__":
        return True
    if mod.startswith(("dspy", "builtins", "typing", "pydantic", "enum")):
        return False
    try:
        source_file = inspect.getfile(cls)
        return "site-packages" not in source_file
    except (TypeError, OSError):
        return False


_STDLIB_BASES: tuple[type, ...] = (dict, list, tuple, set, frozenset, str, int, float, bytes)


def _collect_annotation_types(sig: type[dspy.Signature]) -> list[type]:
    """Walk a signature's field annotations and return the user-defined types
    the generated source has to carry, each one listed after everything its own
    definition names.

    A type's own base class counts: a base the user wrote lives in a module the
    worker never receives, so the only way it reaches the rebuilt program is by
    being inlined ahead of the subclass. A base from an installed library is
    reached by an import instead — see :func:`_collect_inlined_base_imports`.
    """
    seen: set[int] = set()
    result: list[type] = []

    def _visit(ann: typing.Any) -> None:
        args = typing.get_args(ann)
        for arg in args:
            _visit(arg)

        if not isinstance(ann, type):
            return
        if id(ann) in seen:
            return
        if not _is_user_type(ann):
            return
        seen.add(id(ann))

        for base in getattr(ann, "__bases__", ()):
            _visit(base)

        for child_ann in typing.get_type_hints(ann).values():
            _visit(child_ann)

        result.append(ann)

    for field in sig.fields.values():
        _visit(field.annotation)

    return result


def _public_module_for(cls: type) -> str:
    """The shortest module path that exposes ``cls`` under its own name.

    A base class is often defined in a private submodule and re-exported from the
    package people import it from: ``pydantic.main.BaseModel`` is written ``from
    pydantic import BaseModel``. Emitting the defining module would still resolve,
    but naming the public one keeps the generated import readable and matches the
    source text inlined beside it.
    """
    module = getattr(cls, "__module__", "") or ""
    name = getattr(cls, "__name__", "")
    parts = module.split(".")
    for depth in range(1, len(parts)):
        candidate = ".".join(parts[:depth])
        if getattr(sys.modules.get(candidate), name, None) is cls:
            return candidate
    return module


def _base_root_name(expr: ast.expr) -> str | None:
    """The leftmost name a base-class expression stands on: ``pd`` in ``pd.BaseModel``.

    That name, and not the base class's own, is what the generated program has to
    bind — which is why the expression is read rather than the runtime class.
    """
    while True:
        if isinstance(expr, ast.Name):
            return expr.id
        if isinstance(expr, (ast.Attribute, ast.Subscript)):
            expr = expr.value
            continue
        return None


def _collect_inlined_base_imports(
    ann_type: type, source: str, inlined_as_source: set[int], imports: set[ImportEntry]
) -> None:
    """Record the imports the BASE CLASSES of an inlined type need.

    An inlined type keeps the user's class text verbatim — ``class Genre(TypedDict):``
    and all — but the annotation walk that supplies imports sees field annotations
    only, and a base class is not an annotation. Left alone, the deployed program
    raises ``NameError: name 'TypedDict' is not defined`` on its first call, which
    is well after deploy reported the program ready.

    The base is read out of ``source`` rather than off ``ann_type.__bases__``,
    because the two carry different facts. ``__bases__`` names the class; the text
    names the *binding* the class body reaches it through, and only that binding
    has to exist in the generated program. ``class Summary(pd.BaseModel)`` needs
    ``import pydantic as pd``; the runtime class knows nothing of ``pd``. So each
    base expression is reduced to its root name, the root is resolved in the module
    that declares ``ann_type``, and the import is written to bind that same name.

    ``inlined_as_source`` holds the ids of the types already emitted as source, and
    a base among them needs no import. A base that is user-written and *not* among
    them reaches the program as nothing at all, so packaging refuses rather than
    shipping a program that fails on its first call.
    """
    if typing_extensions.is_typeddict(ann_type):
        # A TypedDict subclass reports `dict` as its base — the name its source
        # actually spells survives only in the text. Use typing_extensions for
        # the bare spelling because Pydantic requires it on Python 3.11.
        # Import both modules to cover either qualified spelling.
        imports.add(ImportEntry("typing_extensions", "TypedDict"))
        imports.add(ImportEntry("typing_extensions"))
        imports.add(ImportEntry("typing"))

    class_def = next((node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)), None)
    if class_def is None:
        return

    declaring_module = sys.modules.get(getattr(ann_type, "__module__", "") or "")
    module_globals = getattr(declaring_module, "__dict__", {})
    runtime_bases = list(getattr(ann_type, "__bases__", ()))

    for position, expr in enumerate(class_def.bases):
        root = _base_root_name(expr)
        if root is None:
            continue  # a computed base: no name for an import to bind
        if root in module_globals:
            target = module_globals[root]
        elif hasattr(builtins, root):
            continue
        elif isinstance(expr, ast.Name) and position < len(runtime_bases):
            # A base defined inside a function is in no module's globals. Its
            # own name is the binding, so the runtime class answers for it.
            target = runtime_bases[position]
        else:
            raise ValueError(
                f"the class {ann_type.__qualname__} is deployed as source, and the base it names — "
                f"{ast.unparse(expr)} — stands on {root!r}, which is not defined in the module that "
                f"declares it ({getattr(ann_type, '__module__', '?')}). Every name the class text "
                "spells has to be bound in the generated program, and cmpnd writes that import by "
                f"resolving the name where the class was written. Import {root!r} at module scope in "
                "that file, or spell the base as a name the module already carries."
            )

        if isinstance(target, types.ModuleType):
            module_name = target.__name__
            imports.add(ImportEntry(module_name, None, None if module_name == root else root))
            continue

        if isinstance(target, type):
            if id(target) in inlined_as_source:
                continue  # reaches the program as source of its own
            if _is_user_type(target):
                raise ValueError(
                    f"the class {ann_type.__qualname__} is deployed as source and its base "
                    f"{target.__qualname__} has none: Python cannot recover the text of a class built "
                    "at runtime, or declared where inspect cannot read it back (a REPL, an exec'd "
                    "string). The worker receives the generated program, not your files, so a base "
                    f"that cannot be copied cannot be reached from it. Declare {target.__name__} in a "
                    f"Python file the program imports, or give {ann_type.__name__} a base from the "
                    "standard library, pydantic or dspy instead."
                )
            name = target.__name__
            base_module = getattr(target, "__module__", "") or ""
            if not base_module or base_module == "builtins":
                continue
            public_module = _public_module_for(target)
            imports.add(ImportEntry(public_module, name, None if name == root else root))
            continue

        # Neither a module nor a class: typing's TypedDict, NamedTuple and their
        # kin are callables. TypedDict is spoken for above, on the spelling the
        # generated program needs rather than the one the user wrote.
        name = getattr(target, "__name__", "")
        base_module = getattr(target, "__module__", "") or ""
        if name and base_module and not typing_extensions.is_typeddict(ann_type):
            imports.add(ImportEntry(base_module, name, None if name == root else root))


def _has_rich_metadata(sig: type[dspy.Signature]) -> bool:
    """True if the signature has metadata worth preserving as a class.

    Returns True when the signature has output metadata, a user-written docstring or any
    field with a ``desc`` that isn't just the ``${field_name}`` default
    placeholder.  Auto-generated docstrings like ``"Given the fields
    `x`, produce the fields `y`."`` are ignored.
    """
    instructions = getattr(sig, "__doc__", "") or ""
    if instructions.strip() and not instructions.startswith("Given the fields"):
        return True
    for name, field in sig.fields.items():
        if field_types.stated_description(name, field) or field_types.output_metadata(field):
            return True
    return False


# Fields injected by built-in module wrappers — these should be excluded
# when reconstructing the original user-defined Signature class.
_INJECTED_FIELDS: dict[str, set[str]] = {
    "ChainOfThought": {"reasoning"},
}


def _render_annotation(ann: typing.Any, imports: set[ImportEntry]) -> str:
    """Render a Signature field annotation as source text, recording any
    import the text needs (e.g. ``from typing import Literal``) into
    ``imports``.

    The generated program only emits ``import dspy`` plus imports
    recovered from callables' bytecode — it never saw the typing names a
    field annotation references, so ``Literal``/``Optional``/… used to
    decay to a bare, unimported name and the rebuilt program raised
    "class-not-fully-defined". Here we both rebuild the
    annotation faithfully (so the deployed program keeps the same field
    contract) and register the import that makes it resolve.

    Plain classes (``str``, a user model, an ``Enum``) render as their
    bare ``__name__``: builtins need no import, and user/enum classes are
    inlined separately by :func:`_collect_annotation_types`.
    """
    origin = typing.get_origin(ann)
    args = typing.get_args(ann)

    # Literal["a", "b"] — the args are values, not types; emit their reprs.
    if origin is typing.Literal:
        imports.add(ImportEntry("typing", "Literal"))
        return "Literal[" + ", ".join(repr(a) for a in args) + "]"

    # Optional[X] and Union[...] both carry origin typing.Union. We compare
    # against the `typing.Union` sentinel as a value (what get_origin returns
    # for the typing-spelled forms); there is no `X | Y` value to compare
    # against, so the reportDeprecated "use |" hint doesn't apply here.
    if origin is typing.Union:  # pyright: ignore[reportDeprecated]
        non_none = [a for a in args if a is not type(None)]
        if len(args) == 2 and len(non_none) == 1:
            imports.add(ImportEntry("typing", "Optional"))
            return f"Optional[{_render_annotation(non_none[0], imports)}]"
        imports.add(ImportEntry("typing", "Union"))
        return "Union[" + ", ".join(_render_annotation(a, imports) for a in args) + "]"

    # Subscripted generic: list[int], dict[str, X], typing.Sequence[int], …
    # In 3.9+ get_origin collapses typing.List→list etc., so most render
    # against a builtin (no import); a still-typing origin gets imported.
    if origin is not None:
        origin_name = getattr(origin, "__name__", None) or getattr(origin, "_name", None) or str(origin)
        if getattr(origin, "__module__", "") == "typing":
            imports.add(ImportEntry("typing", origin_name))
        if args:
            inner = ", ".join(_render_annotation(a, imports) for a in args)
            return f"{origin_name}[{inner}]"
        return origin_name

    # NoneType is spelled "None" in annotation position.
    if ann is type(None):
        return "None"

    # Plain class (or anything exposing a usable name).
    name = getattr(ann, "__name__", None)
    if name:
        return name

    # Last resort: a typing special form with no name (e.g. typing.Any on
    # older pythons). Keep it resolvable with a bare `import typing`.
    text = str(ann)
    if text.startswith("typing."):
        imports.add(ImportEntry("typing"))
    return text


def _collect_annotation_imports(sig: type[dspy.Signature], source: str, imports: set[ImportEntry]) -> None:
    """Record the imports every field annotation needs. Used for the
    inspect.getsource() path, where we keep the user's class text verbatim
    but still have to supply the typing imports it references."""
    for field in sig.fields.values():
        _render_annotation(field.annotation, imports)

    # Pydantic strips Annotated from field.annotation. The copied text still
    # names its metadata, possibly through a module alias such as pd.Field.
    scope = vars(sys.modules[sig.__module__]) if sig.__module__ in sys.modules else {}
    modules = {"typing", "typing_extensions", "cmpnd", "cmpnd.preview", "pydantic"}
    symbols = {"Annotated": "typing", "Durable": "cmpnd.preview", "Field": "pydantic"}
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load):
            continue
        target = scope.get(node.id)
        if isinstance(target, types.ModuleType) and target.__name__ in modules:
            imports.add(ImportEntry(target.__name__, None, node.id if node.id != target.__name__ else None))
        elif target is None and node.id in modules:
            imports.add(ImportEntry(node.id))
        else:
            name = getattr(target, "__name__", node.id)
            if name in symbols and (target is None or target is getattr(sys.modules.get(symbols[name]), name, None)):
                imports.add(ImportEntry(symbols[name], name, node.id if node.id != name else None))


def _generate_signature_class(sig: type[dspy.Signature], module_class_name: str, imports: set[ImportEntry]) -> str:
    """Generate a class-based Signature definition from field metadata.

    Used when the original user-defined Signature class is not recoverable
    (e.g. after ChainOfThought extends it) but the field metadata is worth
    preserving. Annotation imports are recorded into ``imports``.
    """
    injected = _INJECTED_FIELDS.get(module_class_name, set())
    class_lines = ["class ProgramSignature(dspy.Signature):"]

    instructions = getattr(sig, "__doc__", "") or ""
    if instructions.strip():
        class_lines.append(f'    """{instructions.strip()}"""')

    for name, field in sig.fields.items():
        if name in injected:
            continue
        extra = field.json_schema_extra or {}
        field_type = extra.get("__dspy_field_type", "input")
        desc = field_types.stated_description(name, field)
        has_desc = desc is not None

        ann_name = _render_annotation(field.annotation, imports)

        if field_type == "output" and (metadata := field_types.output_metadata(field)):
            imports.add(ImportEntry("typing", "Annotated"))
            parts = [ann_name]
            if metadata.get("x-cmpnd-durable"):
                imports.add(ImportEntry("cmpnd.preview"))
                parts.append("cmpnd.preview.Durable")
            if "contentMediaType" in metadata:
                imports.add(ImportEntry("pydantic", "Field"))
                parts.append(f"Field(json_schema_extra={{'contentMediaType': {metadata['contentMediaType']!r}}})")
            ann_name = f"Annotated[{', '.join(parts)}]"

        if field_type == "input":
            if has_desc:
                class_lines.append(f"    {name}: {ann_name} = dspy.InputField(desc={desc!r})")
            else:
                class_lines.append(f"    {name}: {ann_name} = dspy.InputField()")
        else:
            if has_desc:
                class_lines.append(f"    {name}: {ann_name} = dspy.OutputField(desc={desc!r})")
            else:
                class_lines.append(f"    {name}: {ann_name} = dspy.OutputField()")

    return "\n".join(class_lines)


def _refuse_a_bare_mcp_tool(name: str, tool: typing.Any) -> None:
    """Refuse a tool built with bare `dspy.Tool.from_mcp_tool`.

    A packaged tool is source, and an MCP tool has none: DSPy's conversion returns a
    closure over a live client session. The trap is that `inspect.getsource` on that
    closure SUCCEEDS, returning DSPy's own three-line body, so without this check a
    deploy ships a program whose tool does nothing the user wrote.

    A tool `cmpnd.mcp_tools` built records its server, so the bundle states
    `cmpnd.mcp_tools(url)` again. A bare `from_mcp_tool` tool records nothing a bundle
    could state, and the user can fix that in one line, so the message shows the line.
    """
    from . import mcp_servers

    if mcp_servers.is_bare_mcp_tool(tool):
        raise ValueError(
            f"tool {name!r} was built with dspy.Tool.from_mcp_tool, which closes over a live MCP session: "
            "the server it came from and the credential it was reached with are not recoverable from it, "
            "so a deploy cannot register the server or resolve the tool. Build the tools with "
            "cmpnd.mcp_tools instead, which records both:\n"
            '    tools = cmpnd.mcp_tools("https://your-server/mcp")\n'
            "    react = dspy.ReAct(MySignature, tools=tools)"
        )


class _McpServers:
    """The `cmpnd.mcp_tools(url)` calls a generated `program.py` makes, one per server and mode.

    Each call binds a module-level dict from tool name to tool, and a tool reads as that
    dict indexed by the tool's name. The call names no credential value: the registry
    states which credential each server spends.
    """

    def __init__(self) -> None:
        self._names: dict[tuple[str, str, str | None], str] = {}

    def expression(self, reference: typing.Any, live_name: str) -> str:
        """The expression that selects the tool `reference` names, as the program calls it."""
        if live_name != reference.tool_name:
            raise ValueError(
                f"the MCP tool {reference.tool_name!r} is renamed to {live_name!r} in this program, and a "
                "program deployed from Python can only use an MCP tool under its own name. Write a file that "
                "builds the program and deploy it with `cmpnd deploy FILE PROGRAM_NAME`."
            )
        key = (reference.server_url, reference.result_mode, reference.credential_name)
        name = self._names.get(key)
        if name is None:
            host = re.sub(r"\W", "_", urllib.parse.urlsplit(reference.server_url).netloc).strip("_") or "server"
            name = f"_tools_at_{host}"
            while name in self._names.values():
                name += "_"
            self._names[key] = name
        return f"{name}[{reference.tool_name!r}]"

    def lines(self) -> list[str]:
        """Emit calls in the order the program first needs them."""
        lines: list[str] = []
        for (url, mode, credential), name in self._names.items():
            arguments = repr(url) if credential is None else f"{url!r}, credential_name={credential!r}"
            if mode != "text":
                arguments += f", result_mode={mode!r}"
            lines.append(f"{name} = {{tool.name: tool for tool in cmpnd.mcp_tools({arguments})}}")
        return lines

    def names(self) -> list[str]:
        """The module-level names the calls bind."""
        return list(self._names.values())

    def __bool__(self) -> bool:
        return bool(self._names)


def module_tools(module: dspy.Module) -> dict[str, typing.Any]:
    """The tools a module carries, keyed by name, or an empty dict for a module with none.

    Two DSPy modules keep tools and they keep them in different places. `dspy.ReAct`
    holds a `tools` dict. `dspy.RLM` holds the user's in `_user_tools` and exposes a
    `tools` property over it — so the public name is the right one to read first, and
    the private one is a backstop against a DSPy release that drops the property. Silence
    is the failure worth guarding: a tool-using program that packages with no tools
    deploys and *answers*, badly, rather than failing.

    One implementation because two callers need the same answer: this module's source
    generation, and `cmpnd.deployment`, which collects the MCP references the import
    check resolves.
    """
    tools = getattr(module, "tools", None)
    if not isinstance(tools, dict):
        tools = getattr(module, "_user_tools", None)
    return dict(tools) if isinstance(tools, dict) else {}


def _program_bindings(cls: type) -> Iterator[tuple[str, Any]]:
    """Names the constructor, forward or their local helpers read directly."""
    pending = [getattr(cls, name, None) for name in ("__init__", "forward")]
    seen = set()
    while pending:
        method = pending.pop()
        if not inspect.isfunction(method) or method in seen:
            continue
        seen.add(method)
        closure = inspect.getclosurevars(method)
        yield from closure.nonlocals.items()
        for instruction in dis.get_instructions(method):
            if instruction.opname not in ("LOAD_GLOBAL", "LOAD_GLOBAL_AND_PUSH_NULL"):
                continue
            name = instruction.argval
            value = closure.globals.get(name)
            if inspect.isfunction(value) and value.__module__ == cls.__module__:
                pending.append(value)
            else:
                yield name, value


def _program_tool_reference(tool: dspy.Tool) -> McpToolReference:
    from .mcp_servers import mcp_tool_reference

    reference = mcp_tool_reference(tool)
    if reference is None:
        raise ValueError("Program tools must come from cmpnd.mcp_tool or cmpnd.mcp_tools.")
    return reference


def declared_module_tools(module: dspy.Module, extra_tools: Sequence[dspy.Tool] = ()) -> dict[str, typing.Any]:
    """Collect tools throughout a module and refuse ambiguous worker routing names."""
    import dspy

    from . import named_programs
    from .mcp_servers import mcp_tool_reference

    collected: dict[str, typing.Any] = {}
    pending: list[typing.Any] = [module, *extra_tools]
    visited: set[int] = set()
    while pending:
        member = pending.pop()
        if id(member) in visited:
            continue
        visited.add(id(member))
        if isinstance(member, dict):
            pending.extend(member.values())
            continue
        if isinstance(member, (list, tuple)):
            pending.extend(member)
            continue
        if isinstance(member, dspy.Tool) and mcp_tool_reference(member) is not None:
            tools = {str(member.name): member}
        elif isinstance(member, dspy.Module):
            if isinstance(member, named_programs.Program):
                for tool in member.tools:
                    _program_tool_reference(tool)
            pending.extend(vars(member).values())
            if not type(member).__module__.startswith("dspy"):
                pending.extend(value for _, value in _program_bindings(type(member)))
            tools = module_tools(member)
        else:
            continue
        for name, tool in tools.items():
            if name.startswith("cmpnd_") and is_runtime_tool(tool):
                continue
            if name.startswith("cmpnd_"):
                raise ValueError(
                    f"tool name {name!r} uses the reserved cmpnd_ prefix; rename the tool before deploying"
                )
            _refuse_a_bare_mcp_tool(name, tool)
            previous = collected.get(name)
            if previous is not None and previous is not tool:
                old_ref = mcp_tool_reference(previous)
                new_ref = mcp_tool_reference(tool)
                if old_ref is not None or new_ref is not None:
                    if old_ref != new_ref:
                        raise ValueError(f"tool name {name!r} refers to different tools in this program")
            collected[name] = tool
    return collected


def _resolve_decorator(target: ast.expr, scope: Mapping[str, typing.Any]) -> typing.Any:
    """The object a decorator's name or dotted name refers to in ``scope``, or None."""
    if isinstance(target, ast.Name):
        return scope.get(target.id, getattr(builtins, target.id, None))
    if isinstance(target, ast.Attribute):
        owner = _resolve_decorator(target.value, scope)
        return getattr(owner, target.attr, None) if owner is not None else None
    return None


def _without_program_decorator(class_source: str, scope: Mapping[str, typing.Any], *, decorated: bool = False) -> str:
    """Drop the ``@cmpnd.program(...)`` lines above a class's source.

    A worker runs deployed source without ``cmpnd.program``, and the deployment
    already names its program, so the decorator has nothing to do there. A
    decorator is dropped when its callee, resolved in ``scope`` (the class's
    module globals), is ``cmpnd.program`` under any name, such as an alias.

    A class defined inside a function can bind the decorator locally, where module
    globals cannot see it. So for a class ``@cmpnd.program`` is known to have
    decorated (``decorated``), a decorator that does not resolve is also dropped
    when it is spelled ``program`` or ``<anything>.program``. Other decorators stay.
    Source that does not parse is returned unchanged.
    """
    try:
        tree = ast.parse(class_source)
    except SyntaxError:
        return class_source
    node = tree.body[0] if tree.body else None
    if not isinstance(node, ast.ClassDef):
        return class_source
    from . import named_programs

    drop: set[int] = set()
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        resolved = _resolve_decorator(target, scope)
        spelled = (isinstance(target, ast.Attribute) and target.attr == "program") or (
            isinstance(target, ast.Name) and target.id == "program"
        )
        if resolved is named_programs.program or (decorated and resolved is None and spelled):
            drop.update(range(decorator.lineno, (decorator.end_lineno or decorator.lineno) + 1))
    if not drop:
        return class_source
    kept = [line for number, line in enumerate(class_source.splitlines(), start=1) if number not in drop]
    return "\n".join(kept)


#: The members a deploy from Python writes. ``program.py`` is the source recovered from
#: the live program, ``program.json`` its state as ``Module.save`` writes it, and
#: ``entrypoint.py`` joins the two with DSPy alone and binds ``program``.
PROGRAM_MEMBER = "program.py"
STATE_MEMBER = "program.json"
ENTRYPOINT_MEMBER = "entrypoint.py"
METRIC_MEMBER = "metric.py"
ENTRYPOINT_NAME = "program"


@dataclass(frozen=True)
class ProgramFiles:
    """The files a deploy from Python writes for one live program."""

    program: str
    """``program.py``: the classes, signatures, types and tool functions the program uses."""

    entrypoint: str
    """``entrypoint.py``: configures the LM, builds the program and loads ``program.json``."""

    state: str
    """``program.json``: the program's state, the document ``Module.save`` writes."""

    def members(self) -> dict[str, bytes]:
        return {
            PROGRAM_MEMBER: self.program.encode(),
            ENTRYPOINT_MEMBER: self.entrypoint.encode(),
            STATE_MEMBER: self.state.encode(),
        }


def _refuse_constructor_arguments(cls: type) -> None:
    """Refuse a class whose constructor needs arguments, before anything is uploaded.

    ``entrypoint.py`` builds the program by calling the class with no arguments, as the
    platform does for a file whose entrypoint is a class. The arguments the live program
    was built with are not recoverable from it.
    """
    try:
        signature = inspect.signature(cls.__init__)
    except (TypeError, ValueError):
        return
    try:
        signature.bind(None)
    except TypeError:
        required = [
            name
            for name, parameter in list(signature.parameters.items())[1:]
            if parameter.default is inspect.Parameter.empty
            and parameter.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
        ]
        raise ValueError(
            f"Cmpnd can't deploy {cls.__name__} from Python, because its constructor needs "
            f"{', '.join(required)}. A program deployed from Python is rebuilt as {cls.__name__}(), "
            f"with no arguments. Write a file that builds the program, such as "
            f"`program = {cls.__name__}(...)`, and deploy it with `cmpnd deploy FILE PROGRAM_NAME`."
        ) from None


def predictor_mismatch(rebuilt: list[str], saved: list[str]) -> str | None:
    """The refusal for a program rebuilt with other predictors than its state was saved from, or None.

    ``rebuilt`` and ``saved`` are the parameter names ``named_parameters()`` gives, such as
    ``middle.inner.answer``. DSPy's ``load_state`` raises ``KeyError`` for a predictor the
    saved state lacks and drops one the rebuilt program lacks without a word, so both
    directions are named here.
    """
    missing = next((name for name in rebuilt if name not in saved), None)
    extra = next((name for name in saved if name not in rebuilt), None)
    if missing is not None:
        detail = f"The rebuilt program has the predictor {missing!r}, and the saved state has none."
    elif extra is not None:
        detail = f"The saved state has the predictor {extra!r}, and the rebuilt program has none."
    else:
        return None
    return (
        "Cmpnd can't load the program's saved state, because the program the file rebuilds has "
        f"different predictors than the program the state was saved from. {detail} Write a file "
        "that builds the program as you ran it, and deploy it with `cmpnd deploy FILE PROGRAM_NAME`."
    )


def _refuse_other_predictors(cls: type, module: dspy.Module) -> None:
    """Refuse a class whose constructor builds other predictors than the live program has.

    ``entrypoint.py`` builds the program as ``cls()`` and loads the live state into it, so
    the two must name the same predictors. A live program built with other arguments, or
    changed after it was built, may not.
    """
    rebuilt = [name for name, _ in cls().named_parameters()]
    refusal = predictor_mismatch(rebuilt, [name for name, _ in module.named_parameters()])
    if refusal is not None:
        raise ValueError(refusal)


def _program_state(module: dspy.Module) -> str:
    """The program's state as ``program.json`` holds it: the document ``Module.save`` writes.

    DSPy writes it, so the file is DSPy's own format, its ``metadata`` block included,
    and ``Module.load`` reads it back. A deployment's download ships the same document.
    """
    with tempfile.TemporaryDirectory(prefix="cmpnd-program-state-") as directory:
        path = Path(directory) / STATE_MEMBER
        try:
            module.save(str(path))  # pyright: ignore[reportAttributeAccessIssue]  # dspy defines save on BaseModule, untyped
        except RuntimeError as exc:
            raise ValueError(
                f"Cmpnd can't save the state of {type(module).__name__} as JSON, so it can't deploy its "
                "instructions and demos. Keep demo values to text, numbers, lists and dicts."
            ) from exc
        return path.read_text()


def _lm_configuration(module: dspy.Module) -> str | None:
    """The ``dspy.configure(lm=...)`` line for the program's LM, or None when it names none.

    ``dump_state()`` keeps every constructor kwarg but ``api_key``, including cloud
    credentials, the destination (``api_base``), and DSPy-internal markers such as
    ``_dspy_lm_class`` that litellm rejects as unknown arguments. The deployed LM names
    only what ``helpers.SAFE_LM_KWARGS`` allows, and the worker supplies the credential
    and the destination. A ``model_type`` that is this DSPy's default stays out, so the
    kernel line's DSPy applies its own default, as it does to a program written by hand.
    """
    lm_state = _extract_lm_state(module)
    if lm_state is None:
        return None
    model = lm_state.get("model", "")
    kwargs = helpers.safe_lm_kwargs(lm_state)
    if kwargs.get("model_type") == _default_model_type():
        del kwargs["model_type"]
    arguments = ", ".join([json.dumps(model), *(f"{key}={value!r}" for key, value in kwargs.items())])
    return f"dspy.configure(lm=dspy.LM({arguments}))"


def _render_imports(entries: Iterable[ImportEntry]) -> list[str]:
    seen: set[ImportEntry] = set()
    rendered: list[str] = []
    for entry in sorted(entries):
        if entry in seen:
            continue
        seen.add(entry)
        if entry.name is None:
            stmt = f"import {entry.module}"
        else:
            stmt = f"from {entry.module} import {entry.name}"
        if entry.alias is not None:
            stmt += f" as {entry.alias}"
        rendered.append(stmt)
    return rendered


def generate_program_files(
    module: dspy.Module, *, routes: Sequence[preview.Route] = (), tools: Sequence[dspy.Tool] = ()
) -> ProgramFiles:
    """The files a deploy from Python writes for ``module``.

    ``program.py`` holds the source ``inspect.getsource`` recovers: the program's class,
    its signature and the types it names, and the functions its tools and methods call.
    ``program.json`` holds the live program's state. ``entrypoint.py`` imports from
    ``program.py``, configures the program's LM, builds the program with no arguments
    and loads ``program.json``, using DSPy alone. A program whose tools came from
    ``cmpnd.mcp_tools`` states that call again in ``program.py``, with the server's URL
    and no credential.
    """
    from . import mcp_servers, named_programs

    if isinstance(module, named_programs.Program):
        raise ValueError(
            f"{type(module).__name__} is a cmpnd.Program, and packaging reads only the module inside it. "
            "cmpnd.Client.deploy_program(program) packages that module, under the program's name and on its LM."
        )
    cls = type(module)
    is_user_module = cls.__module__ == "__main__" or not cls.__module__.startswith("dspy")
    if is_user_module:
        _refuse_constructor_arguments(cls)
        _refuse_other_predictors(cls, module)

    lines: list[str] = []
    # The names entrypoint.py imports from program.py, in the order it first needs them.
    entry_names: list[str] = []

    sig = _get_module_signature(module)
    if is_user_module:
        import dspy

        # A return annotation does not appear in forward's bytecode. Package
        # the explicit outer signature before the class that refers to it.
        try:
            returned = typing.get_type_hints(getattr(cls, "forward", None)).get("return")
        except (NameError, TypeError, AttributeError):
            returned = None
        if isinstance(returned, type) and issubclass(returned, dspy.Signature):
            sig = returned
    # Imports needed by the signature's field annotations (typing.*).
    sig_imports: set[ImportEntry] = set()
    type_replacements: dict[str, str] = {}
    if sig is not None:
        inlined_as_source: set[int] = set()
        for ann_type in _collect_annotation_types(sig):
            try:
                type_source = textwrap.dedent(inspect.getsource(ann_type)).rstrip()
            except (OSError, TypeError):
                stdlib_name = "dict"
                for base in ann_type.__mro__:
                    if base in _STDLIB_BASES:
                        stdlib_name = base.__name__
                        break
                type_replacements[ann_type.__name__] = stdlib_name
                continue
            lines.append(type_source)
            # Bases are collected only for a type whose source we actually kept: the
            # fallback above replaces the type with a stdlib name that needs no import.
            # The walk yields a base before the subclass that names it, so by the time
            # a subclass asks, `inlined_as_source` already holds every base of its own.
            inlined_as_source.add(id(ann_type))
            _collect_inlined_base_imports(ann_type, type_source, inlined_as_source, sig_imports)

    sig_is_user_defined = sig is not None and (
        (sig.__module__ or "") == "__main__" or not (sig.__module__ or "").startswith(("dspy", "builtins"))
    )
    if sig_is_user_defined and sig is not None:
        try:
            sig_source = textwrap.dedent(inspect.getsource(sig)).rstrip()
            for old_name, new_name in type_replacements.items():
                sig_source = sig_source.replace(f": {old_name}", f": {new_name}")
            lines.append(sig_source)
            # The recovered class text keeps the user's typing names but not
            # their imports. We can't tell from the class body alone whether
            # they wrote them bare (`Optional[int]`, via `from typing import
            # Optional`) or qualified (`typing.Optional[int]`), so cover both:
            # the collector supplies `from typing import X` for the bare form,
            # and a bare `import typing` backstops the qualified form.
            _collect_annotation_imports(sig, sig_source, sig_imports)
            if any(e.module == "typing" for e in sig_imports):
                sig_imports.add(ImportEntry("typing"))
        except (OSError, TypeError):
            sig_is_user_defined = False

    module_source = None
    if is_user_module:
        scope = vars(sys.modules[cls.__module__]) if cls.__module__ in sys.modules else {}
        # A class @cmpnd.program decorated was renamed then, so its source was read
        # first. It still carries the decorator line, which the worker cannot run.
        declared = named_programs.declared_source(cls)
        try:
            source = textwrap.dedent(declared if declared is not None else inspect.getsource(cls)).rstrip()
        except (OSError, TypeError) as exc:
            raise ValueError(
                f"Cmpnd can't read the source of {cls.__name__}, so it can't deploy it from Python. "
                "Define the class in a file or a notebook cell, or write a file that builds the program "
                "and deploy it with `cmpnd deploy FILE PROGRAM_NAME`."
            ) from exc
        module_source = _without_program_decorator(source, scope, decorated=declared is not None)

    # Collect functions and classes that need to be included in the generated source,
    # following local_dependencies transitively. Used for both ReAct tool functions and
    # what a user-defined Module's methods reference, such as a nested Module class.
    dep_imports: list[ImportEntry] = []
    emitted_sources: set[str] = {cls.__name__} if is_user_module else set()
    if sig_is_user_defined and sig is not None:
        emitted_sources.add(sig.__name__)

    route_expressions: list[str] = []
    route_sources: dict[str, Any] = {}
    module_bindings: set[str] = set()
    servers = _McpServers()
    route_tools = {id(tool): servers.expression(_program_tool_reference(tool), str(tool.name)) for tool in tools}

    def collect_route_source(fn: Any, *, method: bool = False) -> None:
        if not (inspect.isclass(fn) or inspect.isfunction(fn)):
            raise ValueError("Cmpnd can't rebuild a route dependency. Deploy the source file instead.")
        name = fn.__name__
        if not method:
            if route_sources.get(name) is fn:
                return
            if name in emitted_sources:
                if fn is sig or fn is cls:
                    return
                raise ValueError(f"Two definitions share the name {name!r}. Deploy the source file instead.")
            emitted_sources.add(name)
            route_sources[name] = fn
        if inspect.isclass(fn):
            namespace = vars(sys.modules[fn.__module__])
        else:
            namespace = {**fn.__globals__, **inspect.getclosurevars(fn).nonlocals}
        result = get_callable_source(fn, route_scope=namespace)
        if result is None or not name.isidentifier():
            raise ValueError(f"Cmpnd can't read route source for {name!r}. Deploy the source file instead.")
        dep_imports.extend(result.imports)
        for key in [*result.local_dependencies, *result.local_constants]:
            if namespace[key] is module:
                module_bindings.add(key)
                continue
            dependency = namespace[key]
            binding = route_tools.get(id(dependency))
            if key in result.local_dependencies and binding is None:
                collect_route_source(dependency)
                if key == dependency.__name__:
                    continue
                # The definition uses its own name, but the caller kept its alias.
                binding = dependency.__name__
            if key in route_sources:
                if route_sources[key] is not dependency:
                    raise ValueError(f"Routes use different values for {key!r}. Deploy the source file instead.")
                continue
            route_sources[key] = dependency
            if binding is not None:
                lines.append(f"{key} = {binding}")
                continue
            assignment, imports = _serialize_constant(key, dependency, referenced_by=name)
            dep_imports.extend(imports)
            lines.append(assignment)
        if not method:
            lines.append(result.source.rstrip())

    for route in routes:
        handler = route.handler
        if isinstance(handler, preview.Selection):
            expression = f"cmpnd.preview.Selection({handler.field!r}, {handler.limit!r})"
        elif isinstance(handler, preview._Asset):
            expression = f"cmpnd.preview.asset({handler.file!r})"
        elif handler is module:
            if is_user_module:
                collect_route_source(getattr(cls, "forward", None), method=True)
            expression = ENTRYPOINT_NAME
        elif inspect.ismethod(handler) and handler.__self__ is module:
            collect_route_source(handler.__func__, method=True)
            expression = f"{ENTRYPOINT_NAME}.{handler.__name__}"
        elif inspect.isfunction(handler):
            collect_route_source(handler)
            expression = f"_route_source.{handler.__name__}"
        else:
            raise ValueError(f"Cmpnd can't rebuild the handler for {route.path}. Deploy the source file instead.")
        route_expressions.append(f"cmpnd.preview.Route({route.method!r}, {route.path!r}, {expression})")

    if module_source is not None:
        lines.append(module_source)

    def _extract_method_dependencies(owner: type) -> None:
        for method_name in ("__init__", "forward"):
            method = vars(owner).get(method_name)
            if method is None:
                continue
            result = get_callable_source(method)
            if result is None:
                continue
            dep_imports.extend(result.imports)
            method_globals = getattr(method, "__globals__", {})
            for dep_name in result.local_dependencies:
                dep_fn = method_globals.get(dep_name)
                if callable(dep_fn):
                    _extract_callable_tree(dep_fn)

    def _extract_callable_tree(func: typing.Callable[..., typing.Any]) -> None:
        """Extract func and all its local dependencies into lines/dep_imports."""
        import dspy

        pending = [func]
        while pending:
            current = pending.pop()
            current_name: str = getattr(current, "__name__", "")
            if current_name in emitted_sources:
                continue
            result = get_callable_source(current)
            if result is None:
                continue
            emitted_sources.add(current_name)
            dep_imports.extend(result.imports)
            current_globals = getattr(current, "__globals__", {})
            for dep_name in result.local_dependencies:
                dep_fn = current_globals.get(dep_name)
                if callable(dep_fn) and dep_name not in emitted_sources:
                    pending.append(dep_fn)
            if result.comments:
                lines.append("\n".join(result.comments))
            lines.append(result.source.rstrip())
            if inspect.isclass(current):
                # A class the program builds, such as a nested module or a signature:
                # what its own methods call, and the imports its annotations name.
                if issubclass(current, dspy.Signature):
                    _collect_annotation_imports(current, result.source, sig_imports)
                _extract_method_dependencies(current)

    # For user-defined Module subclasses, scan methods for functions
    # they reference (e.g. tools passed in __init__, helpers called
    # in forward). These need their definitions included in the source.
    if is_user_module:
        _extract_method_dependencies(cls)

    # Extract the tools a tool-using module carries, of both kinds.
    tool_expressions: list[str] = []
    tools_dict = declared_module_tools(module)
    if tools_dict:
        from dspy import Tool

        for name, tool in tools_dict.items():
            if is_react_final_tool(name, tool):
                continue
            reference = mcp_servers.mcp_tool_reference(tool)
            if reference is not None:
                tool_expressions.append(servers.expression(reference, name))
                continue
            func = getattr(tool, "func", None)
            if func is not None:
                _extract_callable_tree(func)
                func_name = getattr(func, "__name__", name)
                if not is_user_module:
                    entry_names.append(func_name)
                if func_name == name:
                    tool_expressions.append(name)
                else:
                    tool_expressions.append(f"dspy.Tool({func_name}, name={name!r}, desc={tool.desc!r})")

        # A composed constructor refers to its Python bindings, which need not share
        # the tool's name. Rebuild those bindings, selecting each MCP tool from its
        # server's `cmpnd.mcp_tools(url)` call.
        if is_user_module:
            bindings: dict[str, str] = {}

            def function_binding(func: Any) -> str:
                if not inspect.isfunction(func) or not func.__name__.isidentifier():
                    raise ValueError("Cannot reconstruct this tool callable; deploy the authored source file")
                _extract_callable_tree(func)
                if func.__name__ not in emitted_sources:
                    raise ValueError("Cannot recover tool source; deploy the authored source file")
                return func.__name__

            def contains_mcp(value: Any, seen: set[int]) -> bool:
                if id(value) in seen:
                    return False
                seen.add(id(value))
                if mcp_servers.mcp_tool_reference(value) is not None:
                    return True
                members = value.values() if isinstance(value, dict) else value
                return isinstance(value, (list, tuple, dict)) and any(contains_mcp(item, seen) for item in members)

            def binding_source(value: Any, ancestors: frozenset[int]) -> str:
                if id(value) in ancestors:
                    raise ValueError("Cannot reconstruct cyclic MCP tool bindings; deploy the authored source file")
                ancestors = ancestors | {id(value)}
                reference = mcp_servers.mcp_tool_reference(value)
                if reference is not None:
                    return servers.expression(reference, str(getattr(value, "name", reference.tool_name)))
                if isinstance(value, list):
                    return "[" + ", ".join(binding_source(item, ancestors) for item in value) + "]"
                if isinstance(value, tuple):
                    return "(" + "".join(binding_source(item, ancestors) + ", " for item in value) + ")"
                if isinstance(value, dict):
                    if not all(isinstance(key, str) for key in value):
                        raise ValueError("MCP tool dictionaries require string keys; deploy the authored source file")
                    return (
                        "{"
                        + ", ".join(f"{key!r}: {binding_source(item, ancestors)}" for key, item in value.items())
                        + "}"
                    )
                if isinstance(value, Tool):
                    name = function_binding(value.func)
                    if not _is_literal_constant(value.args):
                        raise ValueError("Cannot reconstruct tool arguments; deploy the authored source file")
                    return f"dspy.Tool({name}, name={value.name!r}, desc={value.desc!r}, args={value.args!r})"
                if callable(value):
                    return function_binding(value)
                if _is_literal_constant(value):
                    return repr(value)
                raise ValueError("Cannot reconstruct a binding containing MCP tools; deploy the authored source file")

            for name, value in _program_bindings(cls):
                if not contains_mcp(value, set()):
                    continue
                rendered = binding_source(value, frozenset())
                if name in bindings and bindings[name] != rendered:
                    raise ValueError(
                        f"MCP tool binding {name!r} has conflicting values; deploy the authored source file"
                    )
                bindings[name] = rendered
            if bindings:
                lines.extend(f"{name} = {value}" for name, value in bindings.items())

    # Reconstruct the synthetic ProgramSignature class up-front (when that
    # path applies) so its annotation imports land in sig_imports *before*
    # we emit the import block below.
    program_signature_src: str | None = None
    if sig is not None and not sig_is_user_defined and not is_user_module and _has_rich_metadata(sig):
        program_signature_src = _generate_signature_class(sig, cls.__name__, sig_imports)
        lines.append(program_signature_src)

    # Build extra kwargs for the instantiation line (e.g. tools=[...])
    extra_kwargs = ""
    if tool_expressions:
        extra_kwargs = f", tools=[{', '.join(tool_expressions)}]"
        max_iters = getattr(module, "max_iters", None)
        if not is_user_module and isinstance(max_iters, int):
            extra_kwargs += f", max_iters={max_iters!r}"

    if is_user_module:
        construction = f"{cls.__name__}()"
        entry_names.insert(0, cls.__name__)
    elif sig is not None:
        if sig_is_user_defined:
            sig_expression = sig.__name__
            entry_names.insert(0, sig.__name__)
        elif program_signature_src is not None:
            sig_expression = "ProgramSignature"
            entry_names.insert(0, "ProgramSignature")
        else:
            sig_expression = repr(_signature_to_string(sig))
        construction = f"dspy.{cls.__name__}({sig_expression}{extra_kwargs})"
    else:
        raise ValueError(
            f"Cmpnd can't rebuild a {cls.__name__} from Python, because it has no signature to build it from. "
            "Write a file that builds the program and deploy it with `cmpnd deploy FILE PROGRAM_NAME`."
        )

    dep_imports.extend(sig_imports)
    if servers:
        dep_imports.append(ImportEntry("cmpnd"))
    # Every generated program.py starts with `import dspy`, so a recovered `import dspy`
    # would repeat it.
    imports = _render_imports(e for e in dep_imports if e.module.split(".")[0] != "dspy")
    header = "\n".join(["import dspy", *imports])
    program_source = "\n\n".join([header, *servers.lines(), *lines]) + "\n"

    if not is_user_module or route_tools:
        entry_names.extend(servers.names())
    names = list(dict.fromkeys(entry_names))
    entry_lines = [
        "from pathlib import Path\n\nimport dspy",
        f"from {PROGRAM_MEMBER.removesuffix('.py')} import {', '.join(names)}" if names else "",
    ]
    lm_line = _lm_configuration(module)
    if lm_line is not None:
        entry_lines.append(lm_line)
    entry_lines.append(
        f"{ENTRYPOINT_NAME} = {construction}\n"
        f"{ENTRYPOINT_NAME}.load(Path(__file__).with_name({json.dumps(STATE_MEMBER)}))"
    )
    if route_tools:
        entry_lines.append(f"{ENTRYPOINT_NAME}._cmpnd_tools = ({', '.join(route_tools.values())},)")
    if route_expressions:
        entry_lines.insert(1, "import cmpnd.preview\nimport program as _route_source")
        for name in sorted(module_bindings):
            entry_lines.append(f"_route_source.{name} = {ENTRYPOINT_NAME}")
        entry_lines.append(f"{ENTRYPOINT_NAME}._cmpnd_routes = (\n    " + ",\n    ".join(route_expressions) + ",\n)")
    entrypoint = "\n\n".join(line for line in entry_lines if line) + "\n"

    return ProgramFiles(program=program_source, entrypoint=entrypoint, state=_program_state(module))


def _generate_metric_source(metric: typing.Callable[..., Any]) -> str | None:
    """Return Python source for metric with import statements, or None.

    The metric goes into a separate file (metric_source.py) so it needs
    its own import block and any local helper functions it calls —
    unlike tool functions whose imports are merged into the program source.
    """
    return _generate_standalone_source(metric, marker="__cmpnd_metric__", default_name="metric")


def generate_proposer_source(proposer: typing.Callable[..., Any]) -> str | None:
    """Return Python source for a run's own GEPA proposer, or None.

    Public where the metric's generator is private, because nothing in this module calls
    it: a proposer is never part of a program bundle, only of an optimization bundle, so
    its one caller is the optimization loop.

    The metric's machinery, pointed at the other file the optimization bundle may carry
    (``proposer.py``), and deliberately not a variant of it: a proposer is packaged the way
    a metric is because it is the same KIND of thing — one module-level function, its local
    helpers, its constants, and a marker naming the entrypoint — and it runs where the
    metric runs, in a fresh kernel.

    **A proposer's constants are load-bearing in a way a metric's rarely are.** A proposer
    has no filesystem: it runs in a kernel with no mount, so reference material a proposer
    wants at hand — a style guide, a prompting rubric, an example rewrite — has to be a
    module-level string in the file rather than a path it opens. That the constants a
    recovered function references travel with it is what makes such a proposer packageable
    at all.
    """
    return _generate_standalone_source(proposer, marker="__cmpnd_proposer__", default_name="propose")


def _generate_standalone_source(entrypoint: typing.Callable[..., Any], *, marker: str, default_name: str) -> str | None:
    """One recovered function as a whole file: its imports, its constants, its local
    helpers, and a marker naming which of them is the entrypoint.

    Shared by the two members of the optimization bundle that carry user code, because
    everything about the recovery is the same — what differs is only which name a consumer
    reads the entrypoint out of, and a second copy would be a second place for the
    transitive-helper walk to drift.
    """
    result = get_callable_source(entrypoint)
    if result is None:
        return None

    all_imports: list[ImportEntry] = list(result.imports)
    source_parts: list[str] = [result.source.rstrip()]
    name = getattr(entrypoint, "__name__", default_name)

    # Collect module-level constants the entrypoint (and its helpers) reference,
    # keyed by name and preserving discovery order. Resolved from the owning
    # function's globals so values are the live objects.
    constants: dict[str, Any] = {}

    def _collect_constants(src: CallableSource, fn_globals: dict[str, Any]) -> None:
        for const_name in src.local_constants:
            if const_name not in constants:
                constants[const_name] = fn_globals.get(const_name)

    owning_globals = getattr(entrypoint, "__globals__", {})
    _collect_constants(result, owning_globals)

    # Follow local dependencies transitively — a metric like
    # haiku_score() that calls _count_syllables() needs the helper
    # definition included in the generated file.
    emitted: set[str] = {name}
    pending = list(result.local_dependencies)
    while pending:
        dep_name = pending.pop()
        if dep_name in emitted:
            continue
        dep_fn = owning_globals.get(dep_name)
        if not callable(dep_fn):
            continue
        dep_result = get_callable_source(dep_fn)
        if dep_result is None:
            continue
        emitted.add(dep_name)
        all_imports.extend(dep_result.imports)
        source_parts.append(dep_result.source.rstrip())
        pending.extend(dep_result.local_dependencies)
        _collect_constants(dep_result, getattr(dep_fn, "__globals__", owning_globals))

    # Serialize the collected constants into top-level assignments. Fails
    # loudly here (package time) for anything non-serializable rather than
    # shipping a file that NameErrors per example on the worker.
    constant_lines: list[str] = []
    for const_name, const_value in constants.items():
        line, const_imports = _serialize_constant(const_name, const_value, referenced_by=name)
        constant_lines.append(line)
        all_imports.extend(const_imports)

    # Emit the imports — dspy's included, and that is a correction rather than a
    # preference. This file is EXEC'd into a namespace of its own on the worker, so
    # "dspy is available there" does not bind the name `dspy` in it: a function
    # referencing `dspy.Predict` raises `NameError` at its first call, in the sandbox,
    # one hop from the author. The workaround was an `import dspy` inside the function
    # body, which every author had to know to write; emitting the import they already
    # wrote is the answer, and it costs a loaded module the worker has loaded anyway.
    import_lines: list[str] = []
    seen: set[ImportEntry] = set()
    for entry in sorted(all_imports):
        if entry in seen:
            continue
        seen.add(entry)
        if entry.name is None:
            stmt = f"import {entry.module}"
            if entry.alias is not None:
                stmt += f" as {entry.alias}"
        else:
            stmt = f"from {entry.module} import {entry.name}"
            if entry.alias is not None:
                stmt += f" as {entry.alias}"
        import_lines.append(stmt)

    parts: list[str] = []
    if import_lines:
        parts.extend(import_lines)
        parts.append("")  # blank line between imports and constants/functions
    if constant_lines:
        parts.extend(constant_lines)
        parts.append("")  # blank line between constants and functions
    # One blank line between definitions. The generated file is a file somebody reads —
    # it is what the sandbox raised in, so it is what a traceback names — and definitions
    # jammed together make a helper look like part of the function above it.
    for index, part in enumerate(source_parts):
        if index:
            parts.append("")
        parts.append(part)
    # Name the entrypoint explicitly. The generated file holds the entrypoint plus
    # its helpers — some of which may also be named like it (..._metric, ..._score,
    # ..._propose) — so a worker can't reliably pick the entrypoint by
    # name/position. This marker removes the guess.
    parts.append("")
    parts.append(f"{marker} = {name!r}")
    return "\n".join(parts)


def generate_source_zip(
    module: dspy.Module,
    metric: typing.Callable[..., Any] | None = None,
    *,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> bytes:
    """Build the bundle a deploy from Python uploads, checked as :func:`prepare_module` checks it."""
    return prepare_module(module, metric, api_key=api_key, endpoint=endpoint).bundle


def prepare_module(
    module: dspy.Module,
    metric: typing.Callable[..., Any] | None = None,
    *,
    routes: Sequence[preview.Route] = (),
    tools: Sequence[dspy.Tool] = (),
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> authored.PreparedSource:
    """Write ``module``'s files as an authored bundle, and check it as ``cmpnd deploy <file>`` does.

    The bundle goes through the same isolated import as an authored file, so the facts
    the deploy sends are the ones the child reads off the program ``entrypoint.py``
    builds. ``api_key`` and ``endpoint`` configure that child, which reads the tool-server
    registry for a program with MCP tools. A ``metric`` whose source is recoverable rides
    along as ``metric.py``.

    The manifest states the live LM's capability declarations, because a declaration
    made with ``cmpnd.configure_lm`` lives on the LM object and ``entrypoint.py`` builds a
    new one. It states ``"state": "program.json"``, the member that is the version's
    state: serve answers the state it records for the version under that name, in
    ``/source`` and the download alike. An authored file deploy states no ``state``, so
    a ``program.json`` there is the user's own file.
    """
    from . import lm_configuration

    members = generate_program_files(module, routes=routes, tools=tools).members()
    # The manifest states which member is the version's state, so serve answers the state
    # it records for the version under that name and entrypoint.py loads it.
    manifest: dict[str, typing.Any] = {"state": STATE_MEMBER}
    if metric is not None:
        metric_source = _generate_metric_source(metric)
        if metric_source is not None:
            members[METRIC_MEMBER] = metric_source.encode()
            manifest["metric"] = METRIC_MEMBER
            manifest["metric_entrypoint"] = getattr(metric, "__name__", "metric")
    lm = _extract_lm_object(module)
    declarations = lm_configuration.resolve({"default-lm": lm} if lm is not None else {}, require_all=False)
    return authored._prepare(
        members,
        ENTRYPOINT_MEMBER,
        ENTRYPOINT_NAME,
        api_key=api_key,
        endpoint=endpoint,
        manifest_extra=manifest,
        lm_capabilities=declarations,
    )
