"""The SDK names a program its user never named.

The name is the root module's class and an opaque suffix the SDK derives from the
module's signature hash, such as ``ChainOfThought-17e1f4089a24``. Serve stores it as it
stores any program name, so every generated name must pass serve's program-name
syntax, whatever the class is called. The tests restate that syntax from serve's
``programname`` package instead of reusing the SDK's own validator, so a drift in
either one fails here.
"""

from __future__ import annotations

import re
from unittest import mock

import dspy
import pytest
from dspy.utils import dummies

from cmpnd import identity, program_naming, programs
from tests import _traced_run

# serve/internal/platform/programname: an ASCII letter or digit, then letters, digits,
# '.', '_' or '-', at most 64 characters, and no "p_" prefix in any case.
SERVE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def assert_serve_accepts(name: str) -> None:
    assert SERVE_NAME.fullmatch(name), name
    assert len(name) <= 64, name
    assert not name.lower().startswith("p_"), name
    assert programs.validate_program_name(name) == name


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def _named(class_name: str) -> dspy.Module:
    """A module whose class is called ``class_name``, which ``type`` lets be any string."""
    module_class = type(class_name, (dspy.Module,), {})
    module = module_class()
    module.predict = dspy.Predict(CapitalQA)
    return module


def test_the_name_is_the_class_and_a_suffix_from_the_signature_hash():
    module = dspy.ChainOfThought(CapitalQA)
    unsigned = identity.compute_program_hash(module) & 0xFFFF_FFFF_FFFF_FFFF

    name = program_naming.generated_program_name(module)

    assert name == f"ChainOfThought-{unsigned:016x}"[:27]
    assert_serve_accepts(name)


def test_a_known_module_always_gets_the_same_name():
    """The name must not change between processes or releases: a new name forks the
    program. xxhash is not salted per process, as Python's own hash() is."""
    assert program_naming.generated_program_name(dspy.ChainOfThought("question -> answer")) == (
        "ChainOfThought-17e1f4089a24"
    )


@pytest.mark.parametrize(
    ("signature_hash", "suffix"),
    [
        (0x0123_4567_89AB_CDEF, "0123456789ab"),
        (-1, "ffffffffffff"),
        (-0x8000_0000_0000_0000, "800000000000"),
        (1, "000000000000"),
    ],
)
def test_the_suffix_reads_the_hash_as_unsigned_and_keeps_its_leading_zeros(signature_hash, suffix):
    with mock.patch.object(identity, "compute_program_hash", autospec=True, return_value=signature_hash):
        name = program_naming.generated_program_name(dspy.Predict(CapitalQA))
    assert name == f"Predict-{suffix}"


def test_naming_a_program_reflects_its_module_once():
    """The name is the only use the SDK has for the signature hash, so naming the
    program is the one structure walk the hash costs."""
    module = dspy.ChainOfThought(CapitalQA)

    with mock.patch.object(
        identity, "compute_program_hash", autospec=True, wraps=identity.compute_program_hash
    ) as compute:
        program_naming.generated_program_name(module)

    compute.assert_called_once_with(module)


def test_programs_of_different_shapes_get_different_names():
    names = {
        program_naming.generated_program_name(dspy.Predict(CapitalQA)),
        program_naming.generated_program_name(dspy.ChainOfThought(CapitalQA)),
        program_naming.generated_program_name(dspy.Predict("question, context -> answer")),
        program_naming.generated_program_name(dspy.Predict("question -> answer, confidence: float")),
    }
    assert len(names) == 4


def test_the_signature_name_and_docstring_are_not_the_shape():
    """CapitalQA has the fields of "question -> answer", so the two share a program."""
    assert program_naming.generated_program_name(dspy.Predict(CapitalQA)) == program_naming.generated_program_name(
        dspy.Predict("question -> answer")
    )


def test_new_instructions_or_demos_keep_the_name():
    """An optimizer rewrites instructions and demos. Its candidates' rollouts must stay
    in the program it optimizes."""
    module = dspy.Predict(CapitalQA)
    before = program_naming.generated_program_name(module)

    module.signature = module.signature.with_instructions("Name only the city.")
    module.demos = [dspy.Example(question="Capital of Peru?", answer="Lima")]

    assert program_naming.generated_program_name(module) == before


@pytest.mark.parametrize(
    "class_name",
    [
        "A" * 200,
        "Réponse",
        "日本語",
        "_Private",
        "__dunder__",
        "p_Module",
        "P_Module",
        "p_p_Module",
        "p__Module",
        "my.module",
        "Weird Name!",
        "<lambda>",
        "Generic[int]",
        "___",
        "-",
        "p_",
    ],
)
def test_any_class_name_yields_a_name_serve_accepts(class_name):
    module = _named(class_name)
    unsigned = identity.compute_program_hash(module) & 0xFFFF_FFFF_FFFF_FFFF

    name = program_naming.generated_program_name(module)

    assert_serve_accepts(name)
    assert name.endswith(f"-{unsigned:016x}"[:13])


def test_a_long_class_name_is_cut_to_fit_and_keeps_its_whole_suffix():
    name = program_naming.generated_program_name(_named("A" * 200))
    assert len(name) == 64
    assert re.fullmatch(r"A{51}-[0-9a-f]{12}", name)


def test_letters_outside_ascii_lose_their_accents():
    assert program_naming.generated_program_name(_named("Réponse")).startswith("Reponse-")


def test_a_class_name_with_nothing_usable_reads_as_module():
    for class_name in ("日本語", "___", "p_"):
        assert re.fullmatch(r"Module-[0-9a-f]{12}", program_naming.generated_program_name(_named(class_name)))


class _Loop(dspy.Module):
    """A user's own module: one predictor called once per turn."""

    def __init__(self) -> None:
        super().__init__()
        self.step = dspy.Predict("question, history -> code")

    def forward(self, question: str) -> dspy.Prediction:
        out = self.step(question=question, history="")
        return self.step(question=question, history=out.code)


@pytest.mark.parametrize(
    "build",
    [_Loop, lambda: dspy.ReAct("q -> a", tools=[]), lambda: dspy.RLM("q -> a")],
    ids=["custom", "ReAct", "RLM"],
)
def test_a_dspy_without_program_of_thought_names_every_module_as_before(monkeypatch, build):
    """DSPy 3.5 removed ``ProgramOfThought``. A module's generated name and hash stay the same without it."""
    module = build()
    before = program_naming.generated_program_name(module)
    monkeypatch.delattr(dspy, "ProgramOfThought", raising=False)
    assert program_naming.generated_program_name(module) == before
    assert identity.compute_program_hash(module) is not None


def test_a_custom_root_module_keeps_its_trace_without_program_of_thought(monkeypatch):
    """The root span is created, so every predictor call of the run joins one trace."""
    monkeypatch.delattr(dspy, "ProgramOfThought", raising=False)
    _, exp = _traced_run.run(
        _Loop(), dummies.DummyLM([{"code": "x"}, {"code": "y"}]), dspy.ChatAdapter(), question="Q?"
    )
    wire = exp.wire()
    assert len({span["trace_id"] for span in wire}) == 1
    assert [span["name"] for span in wire if span["parent_span_id"] is None] == ["_Loop.forward"]
