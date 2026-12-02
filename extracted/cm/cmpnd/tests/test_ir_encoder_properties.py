"""Hypothesis properties over IR values (§15b of the design doc).

Strategies build ``Module``/``TyExpr`` values directly. Properties:

- Record field permutation → hash unchanged
- Signature input/output permutation → hash unchanged
- Tuple element permutation → hash *changes* when positions differ
- Field rename → hash changes
- Composite/Parallel child reorder → hash unchanged (sorted by child hash)
- ReAct tool reorder → hash unchanged
- Opaque rename → hash changes
- Determinism (``hash(p) == hash(p)``)
- Signed Int64 range
"""

from __future__ import annotations

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from cmpnd.ir import (
    KNN,
    RLM,
    BestOfN,
    ChainOfThought,
    Composite,
    List_,
    MultiChainComparison,
    Opaque,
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
    Signature,
    Tuple_,
    program_signature_hash,
    types,
)

ASCII_NAME = st.text(
    alphabet=st.characters(min_codepoint=ord("a"), max_codepoint=ord("z")),
    min_size=1,
    max_size=8,
)

prim_st = st.builds(Prim, st.sampled_from(list(PrimKind)))
opaque_ty_st = st.builds(types.Opaque, ASCII_NAME)
leaf_ty_st = st.one_of(prim_st, opaque_ty_st)


def ty_st(max_depth: int = 2) -> st.SearchStrategy:
    if max_depth <= 0:
        return leaf_ty_st
    child = ty_st(max_depth - 1)
    return st.one_of(
        leaf_ty_st,
        st.builds(List_, child),
        st.builds(Opt, child),
        st.lists(child, min_size=1, max_size=3).map(lambda xs: Tuple_(tuple(xs))),
        st.lists(st.tuples(ASCII_NAME, child), min_size=1, max_size=3, unique_by=lambda kv: kv[0]).map(
            lambda fs: Record(tuple(fs))
        ),
    )


def fields_st() -> st.SearchStrategy:
    return st.lists(
        st.tuples(ASCII_NAME, ty_st(2)),
        min_size=1,
        max_size=4,
        unique_by=lambda kv: kv[0],
    )


@st.composite
def signature_st(draw) -> Signature:
    return Signature(
        inputs=tuple(draw(fields_st())),
        outputs=tuple(draw(fields_st())),
    )


predict_st = st.builds(Predict, signature_st())

# 16-char hex string — matches the `compute_metric_hash` /
# `compute_valset_hash` shape that the reflector emits for
# `reward_fn_hash` and `trainset_hash`.
HEX16 = st.text(alphabet="0123456789abcdef", min_size=16, max_size=16)


def _atom_module_st() -> st.SearchStrategy:
    """Leaf module kinds — terminate recursion."""
    return st.one_of(
        st.builds(Predict, signature_st()),
        st.builds(ChainOfThought, signature_st()),
        st.builds(MultiChainComparison, signature_st()),
        st.builds(ProgramOfThought, signature_st()),
        st.builds(RLM, signature_st()),
        st.builds(
            ReAct,
            signature_st(),
            st.lists(ASCII_NAME, min_size=0, max_size=4, unique=True).map(tuple),
        ),
        st.builds(Retrieve),
        st.builds(KNN, HEX16),
        st.builds(Opaque, ASCII_NAME),
    )


def module_st() -> st.SearchStrategy:
    """Any IR Module — atoms + wrapper kinds + composition kinds, recursive."""
    return st.recursive(
        _atom_module_st(),
        lambda children: st.one_of(
            st.builds(BestOfN, children, HEX16),
            st.builds(Refine, children, HEX16),
            st.builds(Retry, children),
            st.lists(children, min_size=1, max_size=3).map(lambda xs: Composite(children=tuple(xs))),
            st.lists(children, min_size=1, max_size=3).map(lambda xs: Parallel(children=tuple(xs))),
        ),
        max_leaves=5,
    )


# ---------------------------------------------------------------------------
# Whole-algebra invariants (run over module_st — every IR kind, recursively).
# ---------------------------------------------------------------------------


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100, deadline=None)
@given(m=module_st())
def test_module_hash_deterministic(m) -> None:
    assert program_signature_hash(m) == program_signature_hash(m)


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100, deadline=None)
@given(m=module_st())
def test_module_hash_in_signed_int64_range(m) -> None:
    h = program_signature_hash(m)
    assert -(2**63) <= h < 2**63


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100, deadline=None)
@given(m=module_st())
def test_module_encoding_nonempty(m) -> None:
    from cmpnd.ir import encode_module

    assert len(encode_module(m)) >= 1


# ---------------------------------------------------------------------------
# Kind-specific invariants
# ---------------------------------------------------------------------------


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100)
@given(sig=signature_st())
def test_determinism(sig: Signature) -> None:
    p = Predict(sig)
    assert program_signature_hash(p) == program_signature_hash(p)


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100)
@given(sig=signature_st())
def test_hash_in_signed_int64_range(sig: Signature) -> None:
    h = program_signature_hash(Predict(sig))
    assert -(2**63) <= h < 2**63


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100)
@given(fields=fields_st(), data=st.data())
def test_signature_input_permutation_preserves_hash(fields, data) -> None:
    perm = data.draw(st.permutations(fields))
    sig1 = Signature(inputs=tuple(fields), outputs=())
    sig2 = Signature(inputs=tuple(perm), outputs=())
    assert program_signature_hash(Predict(sig1)) == program_signature_hash(Predict(sig2))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100)
@given(fields=fields_st(), data=st.data())
def test_record_field_permutation_preserves_hash(fields, data) -> None:
    perm = data.draw(st.permutations(fields))
    rec1 = Record(tuple(fields))
    rec2 = Record(tuple(perm))
    sig1 = Signature(inputs=(("x", rec1),), outputs=())
    sig2 = Signature(inputs=(("x", rec2),), outputs=())
    assert program_signature_hash(Predict(sig1)) == program_signature_hash(Predict(sig2))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(elts=st.lists(prim_st, min_size=2, max_size=4, unique=True))
def test_tuple_position_matters(elts) -> None:
    t1 = Tuple_(tuple(elts))
    t2 = Tuple_(tuple(reversed(elts)))
    sig1 = Signature(inputs=(("x", t1),), outputs=())
    sig2 = Signature(inputs=(("x", t2),), outputs=())
    assert program_signature_hash(Predict(sig1)) != program_signature_hash(Predict(sig2))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(sig=signature_st(), new_name=ASCII_NAME)
def test_field_rename_changes_hash(sig: Signature, new_name: str) -> None:
    assume(bool(sig.inputs))
    old_name, ty = sig.inputs[0]
    assume(new_name != old_name and not any(n == new_name for n, _ in sig.inputs))
    renamed = Signature(
        inputs=((new_name, ty),) + sig.inputs[1:],
        outputs=sig.outputs,
    )
    assert program_signature_hash(Predict(sig)) != program_signature_hash(Predict(renamed))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(
    kids=st.lists(predict_st, min_size=2, max_size=4),
    data=st.data(),
)
def test_composite_child_reorder_preserves_hash(kids, data) -> None:
    perm = data.draw(st.permutations(kids))
    h1 = program_signature_hash(Composite(children=tuple(kids)))
    h2 = program_signature_hash(Composite(children=tuple(perm)))
    assert h1 == h2


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(
    kids=st.lists(predict_st, min_size=2, max_size=4),
    data=st.data(),
)
def test_parallel_child_reorder_preserves_hash(kids, data) -> None:
    perm = data.draw(st.permutations(kids))
    h1 = program_signature_hash(Parallel(children=tuple(kids)))
    h2 = program_signature_hash(Parallel(children=tuple(perm)))
    assert h1 == h2


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(sig=signature_st(), tools=st.lists(ASCII_NAME, min_size=1, max_size=4, unique=True), data=st.data())
def test_react_tool_reorder_preserves_hash(sig, tools, data) -> None:
    perm = data.draw(st.permutations(tools))
    h1 = program_signature_hash(ReAct(signature=sig, tools=tuple(tools)))
    h2 = program_signature_hash(ReAct(signature=sig, tools=tuple(perm)))
    assert h1 == h2


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(
    a=ASCII_NAME.filter(lambda s: len(s) >= 1),
    b=ASCII_NAME.filter(lambda s: len(s) >= 1),
)
def test_opaque_rename_changes_hash(a, b) -> None:
    assume(a != b)
    assert program_signature_hash(Opaque(name=a)) != program_signature_hash(Opaque(name=b))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=20)
@given(sig=signature_st())
def test_predict_and_chain_of_thought_differ(sig: Signature) -> None:
    """Same signature, different class tag — hashes must differ."""
    assert program_signature_hash(Predict(sig)) != program_signature_hash(ChainOfThought(sig))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=20)
@given(sig=signature_st())
def test_signature_kinds_all_distinct(sig: Signature) -> None:
    """All five signature-only kinds must hash distinctly on the same sig —
    the class tag is the discriminator, not the signature."""
    hashes = {
        program_signature_hash(Predict(sig)),
        program_signature_hash(ChainOfThought(sig)),
        program_signature_hash(MultiChainComparison(sig)),
        program_signature_hash(ProgramOfThought(sig)),
        program_signature_hash(RLM(sig)),
    }
    assert len(hashes) == 5


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(inner=predict_st, a=HEX16, b=HEX16)
def test_bestofn_reward_fn_hash_forks(inner, a, b) -> None:
    assume(a != b)
    h1 = program_signature_hash(BestOfN(inner=inner, reward_fn_hash=a))
    h2 = program_signature_hash(BestOfN(inner=inner, reward_fn_hash=b))
    assert h1 != h2


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(inner=predict_st, a=HEX16, b=HEX16)
def test_refine_reward_fn_hash_forks(inner, a, b) -> None:
    assume(a != b)
    h1 = program_signature_hash(Refine(inner=inner, reward_fn_hash=a))
    h2 = program_signature_hash(Refine(inner=inner, reward_fn_hash=b))
    assert h1 != h2


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(a=HEX16, b=HEX16)
def test_knn_trainset_hash_forks(a, b) -> None:
    assume(a != b)
    assert program_signature_hash(KNN(trainset_hash=a)) != program_signature_hash(KNN(trainset_hash=b))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(inner=predict_st)
def test_retry_distinct_from_inner(inner) -> None:
    """Wrapping in Retry must fork identity — Retry's class tag is the
    discriminator from a bare inner module."""
    assert program_signature_hash(Retry(inner=inner)) != program_signature_hash(inner)


def test_retrieve_is_a_singleton_identity() -> None:
    """All `Retrieve()` instances collapse to one program row (per design §6b).
    Verifies the no-field encoding stays a fixed point."""
    assert program_signature_hash(Retrieve()) == program_signature_hash(Retrieve())


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=50)
@given(
    inner_a=predict_st,
    inner_b=predict_st,
    h=HEX16,
)
def test_bestofn_inner_swap_forks(inner_a, inner_b, h) -> None:
    """Wrapping a different inner module must fork BestOfN identity."""
    assume(program_signature_hash(inner_a) != program_signature_hash(inner_b))
    assert program_signature_hash(BestOfN(inner=inner_a, reward_fn_hash=h)) != program_signature_hash(
        BestOfN(inner=inner_b, reward_fn_hash=h)
    )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
