"""Source packaging for deploying DSPy modules.

Generates source ZIPs and Markdown documents from live DSPy modules,
suitable for upload to a Cmpnd worker. The worker's parser reads these to
reconstruct the program server-side, so this module is the artifact's
specification — read it first when two workers stop agreeing about a program.

Ported from the retired ``deploy/local_cmpnd.py`` — uses only stock DSPy 3.x+ APIs.
"""

from __future__ import annotations

import ast
import builtins
import dis
import functools
import inspect
import io
import json
import math
import platform
import re
import sys
import textwrap
import types
import typing
import zipfile
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import typing_extensions

from . import field_types, helpers
from ._runtime_tools import is_react_final_tool, is_runtime_tool

if TYPE_CHECKING:
    import dspy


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


def get_callable_source(fn: typing.Callable[..., Any]) -> CallableSource | None:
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
    co_names = set(getattr(getattr(fn, "__code__", None), "co_names", ()))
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


def _signature_to_string(sig: dspy.Signature) -> str:
    """Reconstruct the short string form of a Signature."""
    inputs = list(sig.input_fields.keys())
    outputs = list(sig.output_fields.keys())
    return ", ".join(inputs) + " -> " + ", ".join(outputs)


def _get_module_signature(module: dspy.Module) -> dspy.Signature | None:
    """Get the signature from any built-in dspy module."""
    if hasattr(module, "signature"):
        return module.signature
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


def _collect_annotation_types(sig: dspy.Signature) -> list[type]:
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


def _has_rich_metadata(sig: dspy.Signature) -> bool:
    """True if the signature has metadata worth preserving as a class.

    Returns True when the signature has a user-written docstring or any
    field with a ``desc`` that isn't just the ``${field_name}`` default
    placeholder.  Auto-generated docstrings like ``"Given the fields
    `x`, produce the fields `y`."`` are ignored.
    """
    instructions = getattr(sig, "__doc__", "") or ""
    if instructions.strip() and not instructions.startswith("Given the fields"):
        return True
    for name, field in sig.fields.items():
        if field_types.stated_description(name, field):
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


def _collect_annotation_imports(sig: dspy.Signature, imports: set[ImportEntry]) -> None:
    """Record the imports every field annotation needs. Used for the
    inspect.getsource() path, where we keep the user's class text verbatim
    but still have to supply the typing imports it references."""
    for field in sig.fields.values():
        _render_annotation(field.annotation, imports)


def _generate_signature_class(sig: dspy.Signature, module_class_name: str, imports: set[ImportEntry]) -> str:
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


#: The module-level list a generated program declares its MCP-backed tools in. The
#: worker reads it to know which of a program's tools it must answer itself, and serve
#: forwards each entry's `parameters` verbatim. Same shape of marker as
#: `__cmpnd_metric__` in :func:`_generate_metric_source`, and for the same reason: a
#: consumer should read a declaration rather than guess from a name.
MCP_TOOLS_DECLARATION = "__cmpnd_mcp_tools__"


def _resolve_an_mcp_tool(
    name: str,
    tool: typing.Any,
    pinned: Mapping[tuple[str, str], typing.Any],
) -> typing.Any | None:
    """The pinned registry entry for `tool`, or None when `tool` is not an MCP tool.

    A packaged tool is source, and an MCP tool has none: DSPy's conversion returns a
    closure over a live client session. The trap is that `inspect.getsource` on that
    closure SUCCEEDS — it returns DSPy's own three-line body — so without this check a
    deploy ships a program whose tool does nothing the user wrote, and says nothing.

    Two shapes reach here and they part ways on one fact, because the users are in
    different positions. Someone who used `cmpnd.mcp_tools` has a tool carrying the
    server and the credential's name, so the deploy resolves it against the org's
    tool-server registry and the bundle carries a declaration in place of a body.
    Someone who called `dspy.Tool.from_mcp_tool` themselves has a tool carrying neither,
    which no resolution can rescue — and they can fix it in one line, so the message
    shows the line.
    """
    from . import mcp_servers

    reference = mcp_servers.mcp_tool_reference(tool)
    if reference is not None:
        entry = pinned.get((reference.server_url, reference.tool_name))
        if entry is None:
            raise ValueError(
                f"tool {name!r} is backed by the MCP server {reference.server_url}, and nothing here has "
                f"resolved {reference.tool_name!r} against your org's tool-server registry. Packaging an "
                "MCP tool needs the registry's PINNED schema — the document the platform will validate "
                "every call against — because that is what the tool's deployed signature is synthesized "
                "from. cmpnd.Client.deploy_program() reads it and passes it in; generate_program_source() "
                "dials nothing and cannot. Deploy the program with cmpnd.Client.deploy_program() rather than "
                "packaging it here."
            )
        return entry

    if mcp_servers.is_bare_mcp_tool(tool):
        raise ValueError(
            f"tool {name!r} was built with dspy.Tool.from_mcp_tool, which closes over a live MCP session: "
            "the server it came from and the credential it was reached with are not recoverable from it, "
            "so a deploy cannot register the server or resolve the tool. Build the tools with "
            "cmpnd.mcp_tools instead, which records both:\n"
            '    tools = cmpnd.mcp_tools("https://your-server/mcp", auth=cmpnd.Bearer(key))\n'
            "    react = dspy.ReAct(MySignature, tools=tools)"
        )

    return None


def _generate_mcp_tool_stub(pinned: typing.Any, signature: typing.Any) -> str:
    """Generate a callable declaration with the registered tool's pinned signature."""
    body_lines = [f"def {signature.name}({signature.rendered}) -> dict:"]
    body_lines.extend(_docstring_lines(pinned.description))
    body_lines.append("    raise RuntimeError('this MCP tool requires a worker with registered tool support')")
    body_lines.append(f"{signature.name} = __import__('cmpnd')._mcp_tool({signature.name})")
    return "\n".join(body_lines)


def _docstring_lines(description: str) -> list[str]:
    """The stub's docstring: the server's description, then what is always true.

    The description is a tenant's server's text, so it is escaped rather than trusted to
    be docstring-safe — a `\"\"\"` or a trailing backslash in it would otherwise end the
    string early and turn a bad description into a program that does not parse.
    """
    text = textwrap.dedent(description or "").strip().replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    lines = ['    """']
    for line in text.splitlines() or [""]:
        lines.append(f"    {line}".rstrip())
    lines.append("")
    lines.append("    Served by an MCP tool server registered to this org. The worker answers this call")
    lines.append("    through a scoped capability without exposing a credential to the program.")
    lines.append("")
    lines.append('    Returns an MCP tool result: {"content": [{"type": "text", "text": ...}, ...],')
    lines.append('    "isError": bool}. Read the text parts.')
    lines.append('    """')
    # The description's first line joins the opening quotes, which is what a Python
    # reader and every docstring convention expect; an empty description leaves them.
    if lines[1].strip():
        lines[0] = '    """' + lines[1].strip()
        del lines[1]
    else:
        del lines[1]
    return lines


def module_tools(module: dspy.Module) -> dict[str, typing.Any]:
    """The tools a module carries, keyed by name, or an empty dict for a module with none.

    Two DSPy modules keep tools and they keep them in different places. `dspy.ReAct`
    holds a `tools` dict. `dspy.RLM` holds the user's in `_user_tools` and exposes a
    `tools` property over it — so the public name is the right one to read first, and
    the private one is a backstop against a DSPy release that drops the property. Silence
    is the failure worth guarding: a tool-using program that packages with no tools
    deploys and *answers*, badly, rather than failing.

    One implementation because two callers need the same answer: this module's source
    generation, and `cmpnd.deployment`, which collects the MCP references to resolve
    before it packages anything.
    """
    tools = getattr(module, "tools", None)
    if not isinstance(tools, dict):
        tools = getattr(module, "_user_tools", None)
    return dict(tools) if isinstance(tools, dict) else {}


def declared_module_tools(module: dspy.Module) -> dict[str, typing.Any]:
    """Collect tools throughout a module and refuse ambiguous worker routing names."""
    import dspy

    from .mcp_servers import is_bare_mcp_tool, mcp_tool_reference

    collected: dict[str, typing.Any] = {}
    pending: list[typing.Any] = [module]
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
        if not isinstance(member, dspy.Module):
            continue
        pending.extend(vars(member).values())
        for name, tool in module_tools(member).items():
            if name.startswith("cmpnd_") and is_runtime_tool(tool):
                continue
            if name.startswith("cmpnd_"):
                raise ValueError(
                    f"tool name {name!r} uses the reserved cmpnd_ prefix; rename the tool before deploying"
                )
            if is_bare_mcp_tool(tool):
                _resolve_an_mcp_tool(name, tool, {})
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


def generate_program_source(
    module: dspy.Module,
    mcp_tools: Mapping[tuple[str, str], typing.Any] | None = None,
    *,
    _declarations: list[dict[str, typing.Any]] | None = None,
) -> str:
    """Return raw Python source for module.

    `mcp_tools` is the org registry's pinned entry for every MCP-backed tool the program
    declares, keyed by `(server_url, tool_name)` — what `cmpnd.Client.deploy_program` resolved before
    calling here. A program with no MCP tools passes none. A program with one and no
    entry for it is refused rather than packaged, because this function dials nothing and
    the pinned schema is the only honest source for the tool's deployed signature.
    """
    lines: list[str] = []
    lines.append("import dspy")

    lm_state = _extract_lm_state(module)
    if lm_state is not None:
        model = lm_state.get("model", "")
        # dump_state() keeps every constructor kwarg but api_key, including
        # cloud credentials, the destination (api_base), and dspy-internal
        # markers such as `_dspy_lm_class` that litellm rejects as unknown
        # arguments. The deployed LM names only what helpers.SAFE_LM_KWARGS
        # allows. The worker supplies the credential and the destination. A `model_type`
        # that is this DSPy's default stays out, so the kernel line's DSPy applies its own
        # default, as it does to a program written by hand.
        kwargs = helpers.safe_lm_kwargs(lm_state)
        if kwargs.get("model_type") == _default_model_type():
            del kwargs["model_type"]
        kwargs_parts = [f"{key}={value!r}" for key, value in kwargs.items()]
        kwargs_str = ", ".join(kwargs_parts)
        if kwargs_str:
            lines.append(f'lm = dspy.LM("{model}", {kwargs_str})')
        else:
            lines.append(f'lm = dspy.LM("{model}")')
        lines.append("dspy.configure(lm=lm)")

    from . import named_programs

    if isinstance(module, named_programs.Program):
        raise ValueError(
            f"{type(module).__name__} is a cmpnd.Program, and packaging reads only the module inside it. "
            "cmpnd.Client.deploy_program(program) packages that module, under the program's name and on its LM."
        )
    cls = type(module)
    is_user_module = cls.__module__ == "__main__" or not cls.__module__.startswith("dspy")

    sig = _get_module_signature(module)
    # Imports needed by the signature's field annotations (typing.*). Merged
    # into dep_imports before emission so Literal/Optional/… resolve in the
    # rebuilt program.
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

    sig_is_user_defined = (
        sig is not None
        and isinstance(sig, type)
        and ((sig.__module__ or "") == "__main__" or not (sig.__module__ or "").startswith(("dspy", "builtins")))
    )
    if sig_is_user_defined and sig is not None:
        try:
            sig_source = textwrap.dedent(inspect.getsource(sig)).rstrip()  # pyright: ignore[reportArgumentType]
            for old_name, new_name in type_replacements.items():
                sig_source = sig_source.replace(f": {old_name}", f": {new_name}")
            lines.append(sig_source)
            # The recovered class text keeps the user's typing names but not
            # their imports. We can't tell from the class body alone whether
            # they wrote them bare (`Optional[int]`, via `from typing import
            # Optional`) or qualified (`typing.Optional[int]`), so cover both:
            # the collector supplies `from typing import X` for the bare form,
            # and a bare `import typing` backstops the qualified form.
            _collect_annotation_imports(sig, sig_imports)
            if any(e.module == "typing" for e in sig_imports):
                sig_imports.add(ImportEntry("typing"))
        except (OSError, TypeError):
            sig_is_user_defined = False

    if is_user_module:
        try:
            scope = vars(sys.modules[cls.__module__]) if cls.__module__ in sys.modules else {}
            # A class @cmpnd.program decorated was renamed then, so its source was read
            # first. It still carries the decorator line, which the worker cannot run.
            declared = named_programs.declared_source(cls)
            source = textwrap.dedent(declared if declared is not None else inspect.getsource(cls)).rstrip()
            lines.append(_without_program_decorator(source, scope, decorated=declared is not None))
        except (OSError, TypeError):
            pass

    # Collect functions that need to be included in the generated source,
    # following local_dependencies transitively. Used for both ReAct tool
    # functions and functions referenced from user-defined Module methods.
    dep_imports: list[ImportEntry] = []
    emitted_sources: set[str] = set()

    def _extract_callable_tree(func: typing.Callable[..., typing.Any]) -> None:
        """Extract func and all its local dependencies into lines/dep_imports."""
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

    # For user-defined Module subclasses, scan methods for functions
    # they reference (e.g. tools passed in __init__, helpers called
    # in forward). These need their definitions included in the source.
    if is_user_module:
        for method_name in ("__init__", "forward"):
            method = getattr(cls, method_name, None)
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

    # Extract the tools a tool-using module carries, of both kinds.
    tool_names: list[str] = []
    mcp_declarations: list[dict[str, typing.Any]] = []
    pinned_mcp_tools = mcp_tools or {}
    tools_dict = declared_module_tools(module)
    if tools_dict:
        from dspy import Tool

        from . import mcp_servers

        mcp_bindings: list[tuple[Any, str]] = []

        def mcp_tool_expression(route: str, alias: str, *, wrap: bool = False) -> str:
            if wrap or alias != route:
                return f"dspy.Tool({route}, name={alias!r})"
            return route

        for name, tool in tools_dict.items():
            if is_react_final_tool(name, tool):
                continue
            pinned = _resolve_an_mcp_tool(name, tool, pinned_mcp_tools)
            if pinned is not None:
                # An MCP-backed tool carries a declaration and a synthesized signature
                # instead of a body — see [_generate_mcp_tool_stub]. The `def`'s name is
                # the MCP tool's own, because the declaration names the tool and the
                # worker maps that name to the token it holds.
                reference = mcp_servers.mcp_tool_reference(tool)
                route = next((route for declared, route in mcp_bindings if declared == reference), None)
                if route is None:
                    signature = mcp_servers.synthesized_signature(pinned)
                    route = signature.name
                    lines.append(_generate_mcp_tool_stub(pinned, signature))
                    mcp_bindings.append((reference, route))
                    mcp_declarations.append(
                        {
                            "tool": route,
                            "server": pinned.server_url,
                            "schema_hash": pinned.schema_hash,
                            "parameters": signature.parameter_names,
                        }
                    )
                tool_names.append(mcp_tool_expression(route, name))
                continue
            func = getattr(tool, "func", None)
            if func is not None:
                _extract_callable_tree(func)
                tool_names.append(name)

        # A composed constructor refers to its Python bindings, which need not share
        # the registered routing name. Rebuild those bindings from pinned declarations
        # without carrying the live MCP session or credential into generated source.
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
                    for declared, route in mcp_bindings:
                        if reference == declared:
                            alias = str(getattr(value, "name", route))
                            return mcp_tool_expression(route, alias, wrap=True)
                    raise ValueError(
                        "MCP tool binding is not declared by this program; deploy the authored source file"
                    )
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

            for method_name in ("__init__", "forward"):
                method = getattr(cls, method_name, None)
                if not inspect.isfunction(method):
                    continue
                closure = inspect.getclosurevars(method)
                for name, value in {**closure.globals, **closure.nonlocals}.items():
                    if not contains_mcp(value, set()):
                        continue
                    rendered = binding_source(value, frozenset())
                    if name in bindings and bindings[name] != rendered:
                        raise ValueError(
                            f"MCP tool binding {name!r} has conflicting values; deploy the authored source file"
                        )
                    bindings[name] = rendered
            if bindings:
                # Evaluate every declaration before rebinding any name: an author's
                # alias can itself be another registered tool's routing name.
                names = ", ".join(bindings)
                values = ", ".join(bindings.values())
                lines.append(f"({names},) = ({values},)")

    # Reconstruct the synthetic ProgramSignature class up-front (when that
    # path applies) so its annotation imports land in sig_imports *before*
    # we emit the import block below. The class text itself is appended
    # later, in instantiation order.
    program_signature_src: str | None = None
    if sig is not None and not sig_is_user_defined and not is_user_module and _has_rich_metadata(sig):
        program_signature_src = _generate_signature_class(sig, cls.__name__, sig_imports)

    # Fold the signature-annotation imports (typing.*) into the dependency
    # imports so they flow through the same dedup/sort/emit path.
    dep_imports.extend(sig_imports)

    # Emit import statements for dependencies (after 'import dspy').
    # Filter out dspy itself since we always emit 'import dspy' first.
    dep_imports = [e for e in dep_imports if e.module.split(".")[0] != "dspy"]
    if dep_imports:
        seen: set[ImportEntry] = set()
        import_lines: list[str] = []
        for entry in sorted(dep_imports):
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
        lines.insert(1, "\n".join(import_lines))

    # Build extra kwargs for the instantiation line (e.g. tools=[...])
    extra_kwargs = ""
    if tool_names:
        extra_kwargs = f", tools=[{', '.join(tool_names)}]"
        max_iters = getattr(module, "max_iters", None)
        if not is_user_module and isinstance(max_iters, int):
            extra_kwargs += f", max_iters={max_iters!r}"

    module_assigned = False
    if sig is not None:
        mod_class = cls.__name__
        if sig_is_user_defined:
            sig_name = sig.__name__
            lines.append(f"module = dspy.{mod_class}({sig_name}{extra_kwargs})")
            module_assigned = True
        elif program_signature_src is not None:
            lines.append(program_signature_src)
            lines.append(f"module = dspy.{mod_class}(ProgramSignature{extra_kwargs})")
            module_assigned = True
        elif not is_user_module:
            sig_str = _signature_to_string(sig)
            lines.append(f'module = dspy.{mod_class}("{sig_str}"{extra_kwargs})')
            module_assigned = True

    # Carry the program's optimized *state* (per-predictor instructions and
    # few-shot demos), not just its structural shape. The structural
    # reconstruction above rebuilds the module's field contract; load_state
    # overlays the runtime state dspy's optimizers produced. Without
    # this, source introspection silently drops demos and can serve a
    # pre-optimization program. The deploy parser execs this source and then
    # `module.save()`s the result, so the state lands in the served artifact.
    if module_assigned:
        state = module.dump_state()
        if not _is_literal_constant(state):
            raise ValueError(
                "Program state from module.dump_state() is not serializable into "
                f"generated source (got {type(state).__name__}); packaging cannot "
                "faithfully carry this program's demos/instructions."
            )
        lines.append(f"module.load_state({state!r})")
    elif is_user_module:
        # Composed / user-defined Module subclass: the deploy parser decomposes it
        # into its direct predictor children (`<ClassName>.<attr>`), rebuilding
        # each structurally from `__init__` and serving them individually — so the
        # single top-level `module.load_state(...)` above never fires, and each
        # child predictor would deploy *without* its optimized demos/instructions
        # (the same source-introspection gap fixed for the single-module
        # path). Emit each direct child's own `dump_state()` keyed by the same
        # `<ClassName>.<attr>` name the parser uses, so the parser can overlay it
        # onto the matching extracted program.
        import dspy

        class_name = cls.__name__
        for attr_name, child in module.__dict__.items():
            if not isinstance(child, dspy.Module):
                continue
            child_state = child.dump_state()
            if not _is_literal_constant(child_state):
                raise ValueError(
                    f"Program state from {class_name}.{attr_name}.dump_state() is not "
                    f"serializable into generated source (got {type(child_state).__name__}); "
                    "packaging cannot faithfully carry this program's demos/instructions."
                )
            lines.append(f"{class_name}.{attr_name}.load_state({child_state!r})")

    # Last, so the declaration reads as a statement about the finished program rather
    # than as configuration the rest of the file depends on — and absent entirely when
    # the program has no MCP tools, so a reader of a source-only program never has to
    # decide whether an empty list means "none" or "not resolved".
    if mcp_declarations:
        lines.append(f"{MCP_TOOLS_DECLARATION} = {mcp_declarations!r}")
        if _declarations is not None:
            _declarations.extend(mcp_declarations)

    return "\n\n".join(lines)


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


def generate_source_markdown(
    module: dspy.Module,
    metric: typing.Callable[..., Any] | None = None,
    mcp_tools: Mapping[tuple[str, str], typing.Any] | None = None,
) -> str:
    """Build a Markdown document with a fenced Python code block."""
    parts = [generate_program_source(module, mcp_tools=mcp_tools)]
    if metric is not None:
        metric_source = _generate_metric_source(metric)
        if metric_source is not None:
            parts.append(metric_source)
    return "```python\n" + "\n\n".join(parts) + "\n```\n"


def manifest_dependency_versions() -> dict[str, str]:
    """The versions a packaged module's manifest states it was written against.

    A deploy sends the same mapping, so the platform reads the DSPy the bundle states.
    ``labels.installed_dspy_version`` says which DSPy that is.
    """
    from . import labels

    versions = {"python": platform.python_version()}
    dspy_version = labels.installed_dspy_version()
    if dspy_version:
        versions["dspy"] = dspy_version
    return versions


def generate_source_zip(
    module: dspy.Module,
    metric: typing.Callable[..., Any] | None = None,
    mcp_tools: Mapping[tuple[str, str], typing.Any] | None = None,
) -> bytes:
    """Build a ZIP archive with program source, optional metric, and manifest.

    The ZIP is the body the deploy API's source upload takes.
    """

    tool_declarations: list[dict[str, typing.Any]] = []
    program_source = generate_program_source(
        module,
        mcp_tools=mcp_tools,
        _declarations=tool_declarations,
    )

    metric_filename = None
    metric_source = None
    if metric is not None:
        metric_source = _generate_metric_source(metric)
        if metric_source is not None:
            metric_filename = "metric_source.py"

    from . import lm_configuration

    lm = _extract_lm_object(module)
    declarations = lm_configuration.resolve({"default-lm": lm} if lm is not None else {}, require_all=False)
    manifest: dict[str, typing.Any] = {
        "source_format": "notebook",
        "lm_capabilities": declarations,
        "dependency_versions": manifest_dependency_versions(),
        "program": "program_source.py",
        "metric": metric_filename,
    }
    if tool_declarations:
        manifest["tools"] = tool_declarations

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, indent=2))
        zf.writestr("program_source.py", program_source)
        if metric_source is not None:
            zf.writestr("metric_source.py", metric_source)
    return buf.getvalue()
