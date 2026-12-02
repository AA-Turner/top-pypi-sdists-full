"""Golden vectors for the program identity IR.

Each ``tests/identity_vectors/*.json`` file pairs a hand-crafted IR
value with an expected signed-int64 hash. The Go reflector in
cmpnd-serve will ship the same corpus.

If ``expected_hash`` is ``null``, the vector is a structural fixture
and only round-tripping + hash range are asserted (commit 1 state).
Commit 2 freezes the values.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from cmpnd.ir import (
    KNN,
    RLM,
    BestOfN,
    ChainOfThought,
    Composite,
    List_,
    Map_,
    MultiChainComparison,
    Opaque,
    OpaqueTy,
    Opt,
    Parallel,
    Predict,
    Prim,
    PrimKind,
    ProgramOfThought,
    ReAct,
    Record,
    Refine,
    Retrieve,
    Retry,
    Set_,
    Signature,
    Tuple_,
    program_signature_hash,
)

VECTORS_DIR = Path(__file__).parent / "identity_vectors"

_PRIM_NAMES = {pk.name.lower(): pk for pk in PrimKind}


def _load_ty(j: dict[str, Any]) -> Any:
    k = j["k"]
    if k == "Prim":
        return Prim(_PRIM_NAMES[j["kind"]])
    if k == "List_":
        return List_(_load_ty(j["elt"]))
    if k == "Set_":
        return Set_(_load_ty(j["elt"]))
    if k == "Tuple_":
        return Tuple_(tuple(_load_ty(e) for e in j["elts"]))
    if k == "Map_":
        return Map_(_load_ty(j["key"]), _load_ty(j["val"]))
    if k == "Record":
        return Record(tuple((name, _load_ty(t)) for name, t in j["fields"]))
    if k == "Opt":
        return Opt(_load_ty(j["inner"]))
    if k == "OpaqueTy":
        return OpaqueTy(j["name"])
    raise ValueError(f"Unknown TyExpr kind: {k!r}")


def _load_sig(j: dict[str, Any]) -> Signature:
    return Signature(
        inputs=tuple((name, _load_ty(t)) for name, t in j["in"]),
        outputs=tuple((name, _load_ty(t)) for name, t in j["out"]),
    )


def _load_ir(j: dict[str, Any]) -> Any:
    k = j["k"]
    if k == "Predict":
        return Predict(_load_sig(j["sig"]))
    if k == "ChainOfThought":
        return ChainOfThought(_load_sig(j["sig"]))
    if k == "MultiChainComparison":
        return MultiChainComparison(_load_sig(j["sig"]))
    if k == "ProgramOfThought":
        return ProgramOfThought(_load_sig(j["sig"]))
    if k == "RLM":
        return RLM(_load_sig(j["sig"]))
    if k == "ReAct":
        return ReAct(signature=_load_sig(j["sig"]), tools=tuple(j["tools"]))
    if k == "BestOfN":
        return BestOfN(inner=_load_ir(j["inner"]), reward_fn_hash=j["reward_fn_hash"])
    if k == "Refine":
        return Refine(inner=_load_ir(j["inner"]), reward_fn_hash=j["reward_fn_hash"])
    if k == "Retry":
        return Retry(inner=_load_ir(j["inner"]))
    if k == "Parallel":
        return Parallel(children=tuple(_load_ir(c) for c in j["children"]))
    if k == "Composite":
        return Composite(children=tuple(_load_ir(c) for c in j["children"]))
    if k == "Retrieve":
        return Retrieve()
    if k == "KNN":
        return KNN(trainset_hash=j["trainset_hash"])
    if k == "Opaque":
        return Opaque(name=j["name"])
    raise ValueError(f"Unknown Module kind: {k!r}")


def _vectors() -> list[tuple[str, dict[str, Any]]]:
    paths = sorted(VECTORS_DIR.glob("*.json"))
    return [(p.name, json.loads(p.read_text())) for p in paths]


@pytest.mark.parametrize("name,vec", _vectors())
def test_golden_vector(name: str, vec: dict[str, Any]) -> None:
    ir = _load_ir(vec["ir"])
    actual = program_signature_hash(ir)

    assert -(2**63) <= actual < 2**63, f"{name}: hash {actual} outside signed int64"

    expected = vec.get("expected_hash")
    if expected is None:
        pytest.skip(f"{name}: expected_hash pending (will freeze in commit 2)")
    assert actual == expected, f"{name}: got {actual}, expected {expected}"


def test_all_vectors_distinct() -> None:
    """Different vectors should produce different hashes (no collisions)."""
    seen: dict[int, str] = {}
    for name, vec in _vectors():
        ir = _load_ir(vec["ir"])
        h = program_signature_hash(ir)
        if h in seen:
            pytest.fail(f"hash collision: {name} and {seen[h]} both → {h}")
        seen[h] = name
