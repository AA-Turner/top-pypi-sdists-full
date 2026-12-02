"""Live ``dspy.Module`` → IR ``Module``.

ChainOfThought uses the *user* signature — the class tag is what
distinguishes CoT from Predict. ReAct, BestOfN, Refine, Retry, Parallel,
Retrieve, KNN, and RLM each emit their proper IR kind with the
identity-relevant projection from §6b/§10 of the design.
"""

from __future__ import annotations

import types as _stdtypes
import typing
from typing import Any

import dspy

from .._runtime_tools import is_react_final_tool, is_runtime_tool
from . import program, types

_PRIM_BY_PYTYPE: dict[Any, types.PrimKind] = {
    str: types.PrimKind.STR,
    int: types.PrimKind.INT,
    float: types.PrimKind.FLOAT,
    bool: types.PrimKind.BOOL,
    bytes: types.PrimKind.BYTES,
    type(None): types.PrimKind.NONE,
}


def project_type(annotation: Any) -> types.TyExpr:
    """Project a Python type annotation onto a ``TyExpr``."""
    if annotation is None:
        return types.Prim(types.PrimKind.STR)  # untyped → str (DSPy convention)

    if annotation in _PRIM_BY_PYTYPE:
        return types.Prim(_PRIM_BY_PYTYPE[annotation])

    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    if origin is None:
        return types.Opaque(getattr(annotation, "__name__", str(annotation)))

    if origin is typing.Union or origin is _stdtypes.UnionType:  # pyright: ignore[reportDeprecated]
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) == 1 and len(args) == 2:
            return types.Opt(project_type(non_none[0]))
        return types.Opaque(getattr(annotation, "__name__", "Union"))

    if origin is list:
        return types.List_(project_type(args[0]) if args else types.Prim(types.PrimKind.STR))
    if origin in (set, frozenset):
        return types.Set_(project_type(args[0]) if args else types.Prim(types.PrimKind.STR))
    if origin is tuple:
        # Reject homogeneous tuple[T, ...] (variadic) — project as Opaque since
        # the Tuple_ kind in our algebra is positional/fixed-arity.
        if len(args) == 2 and args[1] is Ellipsis:
            return types.Opaque("tuple")
        return types.Tuple_(tuple(project_type(a) for a in args))
    if origin is dict:
        if len(args) == 2:
            return types.Map_(project_type(args[0]), project_type(args[1]))
        return types.Opaque("dict")

    return types.Opaque(getattr(origin, "__name__", str(origin)))


def project_sig(sig: Any) -> types.Signature:
    """Project a DSPy signature into our canonical ``Signature``."""
    inputs: list[tuple[str, types.TyExpr]] = []
    outputs: list[tuple[str, types.TyExpr]] = []

    in_fields = getattr(sig, "input_fields", {}) or {}
    out_fields = getattr(sig, "output_fields", {}) or {}

    for name, field in in_fields.items():
        inputs.append((name, project_type(getattr(field, "annotation", None))))
    for name, field in out_fields.items():
        outputs.append((name, project_type(getattr(field, "annotation", None))))

    return types.Signature(inputs=tuple(inputs), outputs=tuple(outputs))


def _user_sig_of_cot(cot: Any) -> Any:
    """Recover the user's signature from a ChainOfThought by stripping
    the prepended ``reasoning`` output field that CoT's ``__init__`` adds.

    DSPy prepends ``reasoning`` as the first output field of the extended
    signature. We strip only that first occurrence — a user who explicitly
    declares a ``reasoning`` output keeps it.
    """
    ext = cot.predict.signature
    out_items = list(ext.output_fields.items())
    if out_items and out_items[0][0] == "reasoning":
        out_items = out_items[1:]

    class _UserSig:
        input_fields = ext.input_fields
        output_fields = dict(out_items)

    return _UserSig


def _opt(name: str) -> Any:
    return getattr(dspy, name, None)


def reflect(m: Any) -> program.Module:
    """Project a live ``dspy.Module`` onto its IR kind."""

    if isinstance(m, dspy.Predict):
        return program.Predict(project_sig(m.signature))
    if isinstance(m, dspy.ChainOfThought):
        return program.ChainOfThought(project_sig(_user_sig_of_cot(m)))
    if isinstance(m, dspy.MultiChainComparison):
        return program.MultiChainComparison(project_sig(m.predict.signature))  # pyright: ignore[reportAttributeAccessIssue]
    # DSPy main removed ProgramOfThought after 3.4, so it is looked up like the
    # kinds a release may lack.
    pot_cls = _opt("ProgramOfThought")
    if pot_cls is not None and isinstance(m, pot_cls):
        return program.ProgramOfThought(project_sig(m.signature))

    rlm_cls = _opt("RLM")
    if rlm_cls is not None and isinstance(m, rlm_cls):
        return program.RLM(project_sig(m.signature))

    react_cls = _opt("ReAct")
    if react_cls is not None and isinstance(m, react_cls):
        tools = getattr(m, "tools", None) or {}
        # Exclude runtime control tools. DSPy supplies `finish` (`submit` from 3.5); a hosted worker may
        # add marked platform tools that are absent from the authored program. Check
        # the explicit marker rather than a name, so a user's similarly named tool
        # remains part of the program's identity.
        names = tuple(
            sorted(
                name
                for name, tool in tools.items()
                if not is_react_final_tool(name, tool) and not (name.startswith("cmpnd_") and is_runtime_tool(tool))
            )
        )
        return program.ReAct(signature=project_sig(m.signature), tools=names)

    bestofn_cls = _opt("BestOfN")
    if bestofn_cls is not None and isinstance(m, bestofn_cls):
        from .. import identity

        return program.BestOfN(inner=reflect(m.module), reward_fn_hash=identity.compute_metric_hash(m.reward_fn))

    refine_cls = _opt("Refine")
    if refine_cls is not None and isinstance(m, refine_cls):
        from .. import identity

        return program.Refine(inner=reflect(m.module), reward_fn_hash=identity.compute_metric_hash(m.reward_fn))

    retry_cls = _opt("Retry")
    if retry_cls is not None and isinstance(m, retry_cls):
        return program.Retry(inner=reflect(m.module))

    parallel_cls = _opt("Parallel")
    if parallel_cls is not None and isinstance(m, parallel_cls):
        modules = getattr(m, "modules", None) or ()
        return program.Parallel(children=tuple(reflect(c) for c in modules))

    retrieve_cls = _opt("Retrieve")
    if retrieve_cls is not None and isinstance(m, retrieve_cls):
        return program.Retrieve()

    knn_cls = _opt("KNN")
    if knn_cls is not None and isinstance(m, knn_cls):
        from .. import identity

        return program.KNN(trainset_hash=identity.compute_valset_hash(getattr(m, "trainset", []) or []))

    if isinstance(m, dspy.Module):
        named = list(m.named_predictors())
        if named:
            return program.Composite(children=tuple(reflect(pred) for _, pred in named))

    return program.Opaque(name=m.__class__.__name__)
