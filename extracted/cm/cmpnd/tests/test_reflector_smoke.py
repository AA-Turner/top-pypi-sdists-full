"""Binary-compatibility smoke tests for the DSPy ↔ IR reflector.

The reflector at ``python-sdk/cmpnd/ir/reflection.py`` reads internal
attributes off live ``dspy.Module`` instances — ``m.signature``,
``m.predict.signature``, ``m.tools``, ``m.module``, ``m.trainset``,
etc. Any DSPy point release that renames or removes one of those
attributes (or drops/renames a class) breaks the reflector — and with
it, every trace and optimization run — with an unhandled
``AttributeError`` at customer hash-computation time.

This module is the contract that pins down what the reflector reads
from each kind. The fixture table below is the single source of truth;
the parametrized tests assert each piece independently so a regression
points at exactly what broke.

**If you change the reflector** — adding a kind, switching the attribute
it reads, dropping a kind — update ``KIND_FIXTURES`` in the same PR.
The meta-tests at the bottom of this file fail loudly when the fixture
table drifts out of sync with either ``cmpnd.ir.program`` (new IR kind
without coverage) or ``cmpnd.ir.reflection`` (new ``isinstance`` branch
without coverage).

Layers covered:

- ``test_dspy_class_exists`` — does ``getattr(dspy, name)`` still
  resolve? Catches DSPy renames / removals.
- ``test_constructor_succeeds`` — can we still build an instance from
  the fixture's builder? Catches breaking ``__init__`` changes.
- ``test_required_attrs_present`` — do the dotted attribute paths the
  reflector navigates still exist on the constructed instance? Catches
  internal-attribute renames.
- ``test_reflect_yields_expected_kind`` — does ``reflect(instance)``
  return the right IR class (not silently fall through to ``Opaque``)?
- ``test_extra_shape_assertions`` — per-fixture IR-shape check (e.g.
  ReAct's tools are extracted, BestOfN's inner is reflected, etc.).
- ``test_hash_is_stable`` — calling reflect+hash twice on the same
  instance returns the same value.
- ``test_every_ir_module_kind_has_a_fixture`` — new kind in
  ``cmpnd.ir.program`` without a fixture fails the suite.
- ``test_every_reflector_isinstance_branch_is_covered`` — new
  ``isinstance(m, dspy.X)`` branch in ``reflection.py`` without a fixture
  fails the suite.
"""

from __future__ import annotations

import ast
import inspect
import re
from dataclasses import dataclass
from typing import Any, Callable

import dspy
import numpy as np
import pytest

from cmpnd._runtime_tools import mark_runtime_tool
from cmpnd.ir import (
    KNN as IR_KNN,
)
from cmpnd.ir import (
    RLM as IR_RLM,
)
from cmpnd.ir import (
    BestOfN as IR_BestOfN,
)
from cmpnd.ir import (
    ChainOfThought as IR_ChainOfThought,
)
from cmpnd.ir import (
    Composite as IR_Composite,
)
from cmpnd.ir import (
    MultiChainComparison as IR_MultiChainComparison,
)
from cmpnd.ir import (
    Parallel as IR_Parallel,
)
from cmpnd.ir import (
    Predict as IR_Predict,
)
from cmpnd.ir import (
    ProgramOfThought as IR_ProgramOfThought,
)
from cmpnd.ir import (
    ReAct as IR_ReAct,
)
from cmpnd.ir import (
    Refine as IR_Refine,
)
from cmpnd.ir import (
    Retrieve as IR_Retrieve,
)
from cmpnd.ir import (
    Retry as IR_Retry,
)
from cmpnd.ir import (
    program,
    program_signature_hash,
    reflect,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _FakeEmbedder:
    """Minimal Embedder stand-in for KNN construction. Returns zero vectors
    so KNN doesn't reach for a network model at fixture-build time."""

    def __call__(self, texts: list[str]) -> np.ndarray:
        return np.zeros((len(texts), 4), dtype=np.float32)


def _unit_reward(_inputs: dict, _pred: Any) -> float:
    return 1.0


def _sample_tool(query: str) -> str:
    """A throwaway tool used for ReAct fixtures."""
    return query


def _inspect_tool_schema(tool: str) -> str:
    return tool


def _build_react() -> dspy.ReAct:
    react = dspy.ReAct("q -> a", tools=[_sample_tool])
    inspector = mark_runtime_tool(dspy.Tool(_inspect_tool_schema, name="cmpnd_inspect_tool_schema"))
    react.tools[inspector.name] = inspector
    return react


def _build_user_composite() -> dspy.Module:
    class _TwoPredictApp(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.qa = dspy.Predict("q -> a")
            self.summarize = dspy.Predict("a -> summary")

        def forward(self, q: str) -> Any:  # pragma: no cover - not invoked
            return self.summarize(a=self.qa(q=q).a)

    return _TwoPredictApp()


def _attr_path(obj: Any, path: str) -> Any:
    """Navigate dotted attribute path. Raises AttributeError on the first
    missing segment, with a message that says exactly which segment is gone."""
    current = obj
    consumed: list[str] = []
    for segment in path.split("."):
        if not hasattr(current, segment):
            raise AttributeError(
                f"attribute path {'.'.join(consumed) or '<root>'}.{segment} missing on {type(obj).__name__}"
            )
        current = getattr(current, segment)
        consumed.append(segment)
    return current


# ---------------------------------------------------------------------------
# Fixture table — single source of truth for reflector coverage
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class KindFixture:
    name: str
    dspy_attr: str
    ir_cls: type
    build: Callable[[], Any]
    required_attrs: tuple[str, ...]
    extra: Callable[[Any], None] | None = None
    # Some IR kinds map to DSPy classes that aren't shipped in every DSPy
    # release (e.g. ``dspy.Retry`` was commented out at some point). The
    # fixture is still registered so the meta-test sees coverage; per-kind
    # tests skip cleanly when the class is absent rather than failing.
    optional: bool = False


def _check_predict(ir: Any) -> None:
    assert isinstance(ir, IR_Predict)
    assert {n for n, _ in ir.signature.inputs} == {"q"}
    assert {n for n, _ in ir.signature.outputs} == {"a"}


def _check_chain_of_thought(ir: Any) -> None:
    assert isinstance(ir, IR_ChainOfThought)
    # User-sig output — `reasoning` must have been stripped.
    out_names = {n for n, _ in ir.signature.outputs}
    assert "reasoning" not in out_names
    assert out_names == {"a"}


def _check_multi_chain(ir: Any) -> None:
    assert isinstance(ir, IR_MultiChainComparison)


def _check_program_of_thought(ir: Any) -> None:
    assert isinstance(ir, IR_ProgramOfThought)


def _check_rlm(ir: Any) -> None:
    assert isinstance(ir, IR_RLM)


def _check_react(ir: Any) -> None:
    assert isinstance(ir, IR_ReAct)
    # User-supplied tool must appear; DSPy's auto-injected `finish` (`submit` from 3.5) must not.
    assert "_sample_tool" in ir.tools or "sample_tool" in ir.tools or any("tool" in name for name in ir.tools), (
        f"expected user tool in {ir.tools}"
    )
    assert "finish" not in ir.tools, "auto-injected finish sentinel leaked into identity"
    assert "submit" not in ir.tools, "auto-injected submit tool leaked into identity"
    assert "cmpnd_inspect_tool_schema" not in ir.tools, "ambient platform tool leaked into identity"


def _check_best_of_n(ir: Any) -> None:
    assert isinstance(ir, IR_BestOfN)
    assert isinstance(ir.inner, IR_Predict)
    assert isinstance(ir.reward_fn_hash, str) and len(ir.reward_fn_hash) == 16


def _check_refine(ir: Any) -> None:
    assert isinstance(ir, IR_Refine)
    assert isinstance(ir.inner, IR_Predict)
    assert isinstance(ir.reward_fn_hash, str) and len(ir.reward_fn_hash) == 16


def _check_parallel(ir: Any) -> None:
    assert isinstance(ir, IR_Parallel)
    # dspy.Parallel does not carry its children at construction time
    # (they're passed into forward()); a bare Parallel reflects to empty.
    # Documented here so the test catches a future DSPy change that does
    # start carrying them.
    assert ir.children == ()


def _check_retrieve(ir: Any) -> None:
    assert isinstance(ir, IR_Retrieve)


def _check_knn(ir: Any) -> None:
    assert isinstance(ir, IR_KNN)
    assert isinstance(ir.trainset_hash, str) and len(ir.trainset_hash) == 16


def _check_composite(ir: Any) -> None:
    assert isinstance(ir, IR_Composite)
    assert len(ir.children) == 2, f"expected 2 children, got {len(ir.children)}"
    assert all(isinstance(c, IR_Predict) for c in ir.children)


KIND_FIXTURES: tuple[KindFixture, ...] = (
    KindFixture(
        name="Predict",
        dspy_attr="Predict",
        ir_cls=IR_Predict,
        build=lambda: dspy.Predict("q -> a"),
        required_attrs=("signature",),
        extra=_check_predict,
    ),
    KindFixture(
        name="ChainOfThought",
        dspy_attr="ChainOfThought",
        ir_cls=IR_ChainOfThought,
        build=lambda: dspy.ChainOfThought("q -> a"),
        required_attrs=("predict.signature",),
        extra=_check_chain_of_thought,
    ),
    KindFixture(
        name="MultiChainComparison",
        dspy_attr="MultiChainComparison",
        ir_cls=IR_MultiChainComparison,
        build=lambda: dspy.MultiChainComparison("q -> a"),
        required_attrs=("predict.signature",),
        extra=_check_multi_chain,
    ),
    KindFixture(
        name="ProgramOfThought",
        dspy_attr="ProgramOfThought",
        ir_cls=IR_ProgramOfThought,
        build=lambda: dspy.ProgramOfThought("q -> a"),
        required_attrs=("signature",),
        extra=_check_program_of_thought,
        # DSPy 3.5 removed ProgramOfThought.
        optional=True,
    ),
    KindFixture(
        name="RLM",
        dspy_attr="RLM",
        ir_cls=IR_RLM,
        build=lambda: dspy.RLM("q -> a"),
        required_attrs=("signature",),
        extra=_check_rlm,
    ),
    KindFixture(
        name="ReAct",
        dspy_attr="ReAct",
        ir_cls=IR_ReAct,
        build=_build_react,
        required_attrs=("signature", "tools"),
        extra=_check_react,
    ),
    KindFixture(
        name="BestOfN",
        dspy_attr="BestOfN",
        ir_cls=IR_BestOfN,
        build=lambda: dspy.BestOfN(module=dspy.Predict("q -> a"), N=3, reward_fn=_unit_reward, threshold=0.5),
        required_attrs=("module", "reward_fn"),
        extra=_check_best_of_n,
    ),
    KindFixture(
        name="Refine",
        dspy_attr="Refine",
        ir_cls=IR_Refine,
        build=lambda: dspy.Refine(module=dspy.Predict("q -> a"), N=3, reward_fn=_unit_reward, threshold=0.5),
        required_attrs=("module", "reward_fn"),
        extra=_check_refine,
    ),
    KindFixture(
        name="Parallel",
        dspy_attr="Parallel",
        ir_cls=IR_Parallel,
        build=lambda: dspy.Parallel(),
        # `modules` is intentionally optional — the reflector handles its
        # absence by emitting empty children. Listing nothing here means
        # the contract is "no attributes required."
        required_attrs=(),
        extra=_check_parallel,
    ),
    KindFixture(
        name="Retrieve",
        dspy_attr="Retrieve",
        ir_cls=IR_Retrieve,
        build=lambda: dspy.Retrieve(k=3),
        required_attrs=(),
        extra=_check_retrieve,
    ),
    KindFixture(
        name="KNN",
        dspy_attr="KNN",
        ir_cls=IR_KNN,
        build=lambda: dspy.KNN(
            k=2,
            trainset=[dspy.Example(q="x", a="y").with_inputs("q")],
            vectorizer=_FakeEmbedder(),
        ),
        required_attrs=("trainset",),
        extra=_check_knn,
    ),
    KindFixture(
        name="Retry",
        dspy_attr="Retry",
        ir_cls=IR_Retry,
        build=lambda: dspy.Retry(module=dspy.Predict("q -> a")),
        required_attrs=("module",),
        extra=lambda ir: isinstance(ir, IR_Retry) and isinstance(ir.inner, IR_Predict),
        optional=True,
    ),
    KindFixture(
        name="Composite (user dspy.Module subclass)",
        dspy_attr="Module",  # the base — composites are any user subclass
        ir_cls=IR_Composite,
        build=_build_user_composite,
        required_attrs=("named_predictors",),
        extra=_check_composite,
    ),
)


_FIXTURE_IDS = [f.name for f in KIND_FIXTURES]


# ---------------------------------------------------------------------------
# Per-fixture parametrized tests
# ---------------------------------------------------------------------------


def _skip_if_optional_absent(fix: KindFixture) -> None:
    if fix.optional and getattr(dspy, fix.dspy_attr, None) is None:
        pytest.skip(f"dspy.{fix.dspy_attr} not present in this DSPy release (optional)")


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_dspy_class_exists(fix: KindFixture) -> None:
    cls = getattr(dspy, fix.dspy_attr, None)
    if fix.optional and cls is None:
        pytest.skip(f"dspy.{fix.dspy_attr} not present (optional fixture)")
    assert cls is not None, (
        f"dspy.{fix.dspy_attr} is missing — DSPy renamed or removed the class. "
        f"Update KIND_FIXTURES (and the reflector if the new name is different)."
    )


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_constructor_succeeds(fix: KindFixture) -> None:
    _skip_if_optional_absent(fix)
    try:
        instance = fix.build()
    except Exception as e:  # noqa: BLE001 — we want any ctor failure surfaced
        pytest.fail(
            f"dspy.{fix.dspy_attr} constructor raised {type(e).__name__}: {e}. "
            f"DSPy's __init__ signature likely changed; update the fixture's `build`."
        )
    assert instance is not None


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_required_attrs_present(fix: KindFixture) -> None:
    _skip_if_optional_absent(fix)
    instance = fix.build()
    for path in fix.required_attrs:
        try:
            _attr_path(instance, path)
        except AttributeError as e:
            pytest.fail(
                f"dspy.{fix.dspy_attr} no longer exposes `{path}`: {e}. "
                f"The reflector reads this path — update both reflector and fixture."
            )


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_reflect_yields_expected_kind(fix: KindFixture) -> None:
    _skip_if_optional_absent(fix)
    instance = fix.build()
    ir = reflect(instance)
    assert isinstance(ir, fix.ir_cls), (
        f"reflect(dspy.{fix.dspy_attr}(...)) yielded "
        f"{type(ir).__name__}, expected {fix.ir_cls.__name__}. "
        f"Reflector may be silently falling through to Opaque."
    )


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_extra_shape_assertions(fix: KindFixture) -> None:
    _skip_if_optional_absent(fix)
    if fix.extra is None:
        pytest.skip("no extra assertions defined for this fixture")
    instance = fix.build()
    ir = reflect(instance)
    fix.extra(ir)


@pytest.mark.parametrize("fix", KIND_FIXTURES, ids=_FIXTURE_IDS)
def test_hash_is_stable(fix: KindFixture) -> None:
    _skip_if_optional_absent(fix)
    instance = fix.build()
    h1 = program_signature_hash(reflect(instance))
    h2 = program_signature_hash(reflect(instance))
    assert h1 == h2
    assert -(2**63) <= h1 < 2**63


# ---------------------------------------------------------------------------
# Meta-tests — the fixture table itself must stay in sync with the reflector
# ---------------------------------------------------------------------------


def _ir_module_kinds() -> set[type]:
    """Every concrete Module kind exported from cmpnd.ir.program, minus
    Opaque (the fallback)."""
    kinds: set[type] = set()
    for value in vars(program).values():
        if isinstance(value, type) and value.__module__ == program.__name__ and value is not program.Opaque:
            kinds.add(value)
    return kinds


def test_every_ir_module_kind_has_a_fixture() -> None:
    covered = {f.ir_cls for f in KIND_FIXTURES}
    declared = _ir_module_kinds()
    missing = declared - covered
    assert not missing, (
        f"IR Module kinds without a reflector smoke fixture: "
        f"{sorted(k.__name__ for k in missing)}. "
        f"Add a KindFixture to test_reflector_smoke.py so we catch DSPy-side breakage."
    )
    extra = covered - declared
    assert not extra, (
        f"Smoke fixtures reference IR kinds that don't exist in cmpnd.ir.program: "
        f"{sorted(k.__name__ for k in extra)}. "
        f"Stale fixture entry — remove it or fix the import."
    )


def _reflector_isinstance_dspy_attrs() -> set[str]:
    """Scan ``cmpnd.ir.reflection`` source for ``isinstance(m, dspy.X)`` and for
    ``getattr(dspy, "X", ...)`` patterns. Returns the set of DSPy class names
    the reflector dispatches on."""
    from cmpnd.ir import reflection

    src = inspect.getsource(reflection)
    tree = ast.parse(src)
    names: set[str] = set()

    class _Visitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            # isinstance(m, dspy.X)
            if isinstance(node.func, ast.Name) and node.func.id == "isinstance" and len(node.args) == 2:
                target = node.args[1]
                if (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "dspy"
                ):
                    names.add(target.attr)
            self.generic_visit(node)

    _Visitor().visit(tree)
    # Also capture the deferred-opt names (_opt("ReAct") etc.) and the
    # `_is_v1_opaque_builtin`-style tuples — for safety, grep for any
    # `_opt("X")` or `getattr(dspy, "X", ...)` literal.
    for m in re.finditer(r'_opt\(\s*["\'](\w+)["\']\s*\)', src):
        names.add(m.group(1))
    for m in re.finditer(r'getattr\(\s*dspy\s*,\s*["\'](\w+)["\']', src):
        names.add(m.group(1))
    return names


def test_every_reflector_isinstance_branch_is_covered() -> None:
    reflected_classes = _reflector_isinstance_dspy_attrs()
    # Filter to classes that are actually present on the installed DSPy —
    # the reflector tolerates absent classes (e.g. dspy.Retry doesn't exist
    # in current DSPy) and we shouldn't fail tests for those.
    present = {n for n in reflected_classes if getattr(dspy, n, None) is not None}
    # `Module` is the generic fallback branch (Composite path) — covered by
    # the user-composite fixture, which uses `dspy_attr="Module"`.
    covered = {f.dspy_attr for f in KIND_FIXTURES}
    missing = present - covered
    assert not missing, (
        f"Reflector dispatches on dspy classes without a smoke fixture: "
        f"{sorted(missing)}. Every isinstance/_opt branch in reflection.py must "
        f"have a KindFixture so DSPy-side renames break loudly."
    )
