"""``optimize(proposer=…)`` — the run's own instruction proposer.

GEPA improves a program by rewriting each component's instruction from the traces and the
metric's feedback. That step is ours by default and this argument hands it over: the
function travels in the optimization bundle as ``proposer.py`` and runs in a sandbox, from
its own recovered source, exactly as the metric does.

Two subjects here. The refusals, which happen before any network call — an established run
is an expensive way to learn that a signature is wrong. And the packaging, which is what
makes a proposer with no filesystem workable: its helpers and its module-level constants
travel with it, so reference material a proposer wants at hand can be a string in the file.

Nothing here reaches the network: every check runs before
``configuration.require_config()``, which is the whole point of refusing here.
"""

from __future__ import annotations

import importlib.util
import inspect
import io
import json
import pathlib
import sys
import zipfile
from typing import Any

import pytest

import cmpnd
from cmpnd import optimization, packaging
from tests.dspy_features import needs_instruction_proposer

# What a proposer wants at hand and cannot open: reference material as a module constant.
# Declared at module scope on purpose — the packaging walk is what has to find it.
STYLE_GUIDE = "Write instructions in the imperative. Name the failure mode, not the fix."


def _sdk() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")


def _shorten(text: str, cap: int = 200) -> str:
    """A local helper, so the transitive walk has something to follow."""
    return text if len(text) <= cap else text[: cap - 1] + "…"


def a_proposer(candidate, reflective_dataset, components, lms=None):
    rewritten = {}
    for component in components:
        failures = [record.get("Feedback", "") for record in reflective_dataset.get(component, [])]
        rewritten[component] = _shorten(f"{candidate[component]}\n{STYLE_GUIDE}\n" + " ".join(failures))
    return rewritten


def a_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return 1.0


def _worked_example():
    """``examples/generalizing_proposer.py``, imported the way a user imports their own.

    Registered in ``sys.modules`` rather than merely exec'd, because that is what an
    ordinary import does and what ``inspect.getsource`` on a CLASS needs: it resolves the
    file through ``sys.modules[cls.__module__]``, so an unregistered module cannot have
    its ``dspy.Signature`` recovered — and the test would then be measuring its own loader
    instead of the packaging walk.
    """
    if "generalizing_proposer" in sys.modules:
        return sys.modules["generalizing_proposer"]
    path = pathlib.Path(__file__).resolve().parents[1] / "examples" / "generalizing_proposer.py"
    spec = importlib.util.spec_from_file_location("generalizing_proposer", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["generalizing_proposer"] = module
    spec.loader.exec_module(module)
    return module


def _bundle(proposer=None):
    rows = [{"inputs": {"question": "2+2"}, "labels": {"answer": "4"}}]
    return zipfile.ZipFile(io.BytesIO(optimization._build_optimization_bundle(rows, rows, a_metric, proposer)))


def test_a_run_that_names_no_proposer_builds_the_bundle_it_always_did():
    """The member is optional, and the default is the platform's proposer — so a run that
    does not ask for one must produce a byte-identical bundle to what it produced before
    this argument existed."""
    assert sorted(_bundle().namelist()) == ["metric.py", "trainset.ndjson", "valset.ndjson"]


def test_a_declared_proposer_travels_as_its_own_member_naming_its_entrypoint():
    """The marker is what removes the guess: the generated file holds the proposer plus its
    helpers, and a worker must not have to pick the entrypoint by name or position."""
    source = _bundle(a_proposer).read("proposer.py").decode()

    assert "__cmpnd_proposer__ = 'a_proposer'" in source
    assert "def a_proposer(candidate, reflective_dataset, components, lms=None):" in source


def test_a_declared_proposer_states_its_entrypoint_beside_its_source():
    """The optimizer runs no Python, so it reads the entrypoint from this member rather than
    from the source, for the run record's `proposer`."""
    bundle = _bundle(a_proposer)

    assert json.loads(bundle.read(optimization.PROPOSER_ENTRYPOINT_MEMBER)) == {"proposer_entrypoint": "a_proposer"}


def test_a_proposers_helpers_and_constants_travel_with_it():
    """The property that makes a proposer with no filesystem workable.

    A proposer runs in a sandbox with no mount, so reference material has to be a
    module-level constant in the file rather than a path it opens — and a helper it calls
    has to be in the file rather than importable. Both are the recovery walk's job, and
    without them the proposer raises ``NameError`` on its first turn, in the sandbox, one
    hop from the author.
    """
    source = _bundle(a_proposer).read("proposer.py").decode()

    assert "STYLE_GUIDE = " in source, "the constant the proposer reads did not travel"
    assert "Name the failure mode" in source, "the constant's VALUE did not travel"
    assert "def _shorten(" in source, "the helper the proposer calls did not travel"


def test_a_lambda_is_refused_because_the_sandbox_could_not_find_it():
    """A lambda's text IS recoverable — `inspect.getsource` hands back the line it was
    written on — which is exactly why this refusal is about the NAME rather than the source.
    The packaged file declares its entrypoint by name so the sandbox does not have to guess
    among the helpers beside it, and ``<lambda>`` names nothing a module can bind.
    """
    with pytest.raises(ValueError, match="module-level function with a name"):
        optimization._check_proposer(lambda candidate, reflective_dataset, components: {})


def test_a_proposer_that_could_not_be_called_is_refused_before_the_network():
    """Arity is what a signature can tell, so arity is what is checked. A proposal turn
    hands over three arguments, and a proposer declaring fewer raises on its first turn —
    after a deploy, an upload and a round of rollouts."""

    def too_few(candidate, components):
        return {}

    with pytest.raises(ValueError, match="positional parameter"):
        optimization._check_proposer(too_few)


def test_a_parameter_the_sandbox_cannot_fill_is_refused_naming_it():
    """`lms` is the one extra name a proposal turn knows how to supply. Anything else with
    no default would be a ``TypeError`` on the first turn, which is a wrong answer to a
    question the signature already answered."""

    def wants_something_else(candidate, reflective_dataset, components, retriever):
        return {}

    with pytest.raises(ValueError, match="retriever"):
        optimization._check_proposer(wants_something_else)


def test_a_proposer_that_wants_a_model_declares_lms_and_is_accepted():
    """The mechanism the metric's own ``lms`` parameter uses: a proposer that wants a model
    of its own asks for the run's named LMs by name, and one that does not never sees them.
    """
    optimization._check_proposer(a_proposer)

    def no_model(candidate, reflective_dataset, components):
        return {}

    optimization._check_proposer(no_model)


def test_extra_optional_parameters_are_accepted():
    """A default means the sandbox's three-argument call works, so there is nothing to
    refuse — and a proposer with tunables of its own is an ordinary thing to write."""

    def tunable(candidate, reflective_dataset, components, lms=None, cap=200):
        return {}

    optimization._check_proposer(tunable)


def test_a_required_keyword_only_parameter_is_refused_naming_it():
    """The same unfillable parameter as the one above, declared past a `*`. The sandbox
    fills three arguments positionally and `lms` by name, so a keyword-only parameter with
    no default is a ``TypeError`` on the first turn exactly as a positional one is — and
    reaching it costs a deploy and a turn's rollouts first, which is what preflight exists
    to save."""

    def wants_a_budget(candidate, reflective_dataset, components, *, budget):
        return {}

    with pytest.raises(ValueError, match="budget"):
        optimization._check_proposer(wants_a_budget)


def test_a_keyword_only_lms_is_accepted_because_the_sandbox_fills_it_by_name():
    """The kernel tests `"lms" in parameters` and passes it as a keyword, so which side of
    the `*` the author declared it on is not something the call can tell apart."""

    def keyword_only_model(candidate, reflective_dataset, components, *, lms):
        return {}

    optimization._check_proposer(keyword_only_model)


def test_varargs_does_not_excuse_a_required_keyword_only_parameter():
    """`*args` absorbs the three positional arguments, which is why the arity check does not
    apply to it — but nothing after the bare `*` is supplied by absorbing anything."""

    def absorbs_then_demands(*args, budget):
        return {}

    with pytest.raises(ValueError, match="budget"):
        optimization._check_proposer(absorbs_then_demands)


def test_varargs_does_not_excuse_a_required_parameter_in_front_of_it():
    """`*args` absorbs what is left over, not what is declared before it: a fourth required
    positional parameter is still unfilled by a three-argument call."""

    def required_before_varargs(candidate, reflective_dataset, components, retriever, *args):
        return {}

    with pytest.raises(ValueError, match="retriever"):
        optimization._check_proposer(required_before_varargs)


@pytest.mark.parametrize(
    "proposer",
    [
        pytest.param(
            "def p(candidate, reflective_dataset, components, lms, /): return {}",
            id="positional-only",
        ),
        pytest.param(
            "def p(candidate, reflective_dataset, components, lms=None, /): return {}",
            id="positional-only-with-a-default",
        ),
        pytest.param("def p(candidate, lms, components): return {}", id="inside-the-three"),
    ],
)
def test_an_lms_the_sandbox_cannot_reach_by_name_is_refused(proposer):
    """`lms` is exempt from needing a default because the sandbox fills it — BY NAME. A
    positional-only one cannot be passed by keyword at all, and one declared inside the
    three collides with the positional argument already going there. A default does not
    save the first: the kernel passes `lms` whenever the name appears, so it is a
    `TypeError` either way rather than a proposer quietly running without its models.
    """
    namespace = {}
    exec(proposer, namespace)  # noqa: S102 - the parametrization is the signature under test

    with pytest.raises(ValueError, match="lms"):
        optimization._check_proposer(namespace["p"])


# Every signature the kernel can and cannot call, checked against the kernel's own call
# rather than against a restatement of it — `worker-wasm/guest/app/kernel_app.py` passes
# three positional arguments plus `lms=` when the name is in the signature. Preflight
# exists to give that answer before a deploy, so the two must never disagree.
KERNEL_CALLABLE = [
    "def p(candidate, reflective_dataset, components): return {}",
    "def p(candidate, reflective_dataset, components, lms=None): return {}",
    "def p(candidate, reflective_dataset, components, *, lms): return {}",
    "def p(candidate, reflective_dataset, components, lms=None, cap=200): return {}",
    "def p(*args, **kwargs): return {}",
    "def p(*args): return {}",
]
KERNEL_UNCALLABLE = [
    "def p(candidate, components): return {}",
    "def p(candidate, reflective_dataset, components, retriever): return {}",
    "def p(candidate, reflective_dataset, components, retriever, *args): return {}",
    "def p(candidate, reflective_dataset, components, *, budget): return {}",
    "def p(*args, budget): return {}",
    "def p(candidate, reflective_dataset, components, lms, /): return {}",
    "def p(candidate, reflective_dataset, components, lms=None, /): return {}",
    "def p(candidate, lms, components): return {}",
]


def _call_as_the_kernel_does(proposer):
    """`kernel_app.py`'s `_propose`, reduced to the part that decides arity."""
    kwargs = {"lms": {}} if "lms" in inspect.signature(proposer).parameters else {}
    return proposer({}, {}, [], **kwargs)


@pytest.mark.parametrize("source", KERNEL_CALLABLE + KERNEL_UNCALLABLE)
def test_preflight_accepts_exactly_what_the_kernel_can_call(source):
    """The property, not a list of rules about parameter kinds: preflight refuses a
    signature if and only if the kernel's call would raise on it. Restating the call as
    rules is what let a required parameter before `*args`, a keyword-only one behind it and
    three shapes of misplaced `lms` all through in turn.
    """
    namespace = {}
    exec(source, namespace)  # noqa: S102 - the parametrization is the signature under test
    proposer = namespace["p"]

    try:
        _call_as_the_kernel_does(proposer)
    except TypeError:
        kernel_can_call = False
    else:
        kernel_can_call = True

    try:
        optimization._check_proposer(proposer)
    except ValueError:
        preflight_accepts = False
    else:
        preflight_accepts = True

    assert preflight_accepts == kernel_can_call, (
        f"preflight {'accepts' if preflight_accepts else 'refuses'} a signature the kernel "
        f"{'can' if kernel_can_call else 'cannot'} call: {source}"
    )


def test_a_varargs_proposer_is_accepted_because_its_signature_says_nothing():
    """The same line the metric's arity check draws: a signature that states nothing cannot
    be judged, so refusing it would refuse every correct ``*args`` proposer along with the
    incorrect ones. It needs no warning either — a proposer that mishandles its arguments
    raises in the sandbox, and a run whose proposals all fail stops and says so.
    """

    def whatever_gepa_sends(*args, **kwargs):
        return {}

    optimization._check_proposer(whatever_gepa_sends)


def test_something_that_is_not_a_callable_says_so():
    with pytest.raises(ValueError, match="callable"):
        optimization._check_proposer("propose_please")  # pyright: ignore[reportArgumentType]


def test_the_worked_example_packages_into_a_file_the_sandbox_can_run():
    """``examples/generalizing_proposer.py`` is the proposer the documentation teaches, so
    what it packages into is a claim this repo makes to its users.

    Everything it needs has to travel — its ``dspy.Signature`` (whose docstring IS the
    meta-prompt), both helpers, all four constants, and the ``import dspy`` those
    references need — and the file has to exec into a namespace where the marker resolves,
    because that is exactly what the sandbox does with it. Nothing it does NOT need should
    travel: the dry-run block at the bottom is for a reader, not for a proposal turn.

    The hosted lane drives this same proposer against a real kernel; this is the cheap half
    of the same guarantee, and it is the half that fails in a second when the recovery walk
    stops finding something.
    """
    source = packaging.generate_proposer_source(_worked_example().propose)
    assert source is not None

    for needed in (
        "import dspy",
        "class RewriteInstruction",
        "def _render(",
        "def _trim(",
        "SKILL = ",
        "GUIDANCE = ",
        "MAX_WORDS = ",
        "MAX_RECORDS = ",
        "__cmpnd_proposer__ = 'propose'",
    ):
        assert needed in source, f"the packaged proposer is missing {needed!r}"
    assert "SAMPLE_DATASET" not in source, "the dry-run fixture travelled into the sandbox"

    namespace: dict[str, object] = {}
    exec(compile(source, "proposer.py", "exec"), namespace)  # noqa: S102 - what the sandbox does
    entrypoint = namespace[str(namespace["__cmpnd_proposer__"])]
    assert callable(entrypoint)


def test_the_refusal_happens_before_anything_is_asked_of_the_environment():
    """Where the check sits is half of what it is worth. A proposer this platform cannot run
    should cost a corrected line, not a deploy, an upload and a round of rollouts — so the
    judgement lands ahead of the configuration lookup, which is the first thing in
    ``optimize`` that can fail for a reason unrelated to the arguments.
    """

    def too_few(candidate, components):
        return {}

    rows = [{"question": "2+2", "answer": "4"}]
    with pytest.raises(ValueError, match="positional parameter"):
        _sdk().optimize_deployment(
            "d_depA",
            optimizer="gepa",
            trainset=rows,
            valset=rows,
            metric=a_metric,
            proposer=too_few,
            max_metric_calls=8,
        )


# A DSPy InstructionProposer travels as its settings. The kernel builds its own from them,
# so the instance, and anything it holds that is code, never leaves the laptop.


@needs_instruction_proposer
def test_an_instruction_proposer_travels_as_its_settings_and_no_source():
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer

    proposer = InstructionProposer(
        skills=["---\nname: grading\ndescription: how we grade\n---\nCheck the sum."],
        additional_instructions="Write in imperative voice.",
        base_instructions="Improve the instruction.",
        max_chars=300,
        truncate_history_outputs=True,
    )
    optimization._check_proposer(proposer)
    bundle = _bundle(proposer)

    assert sorted(bundle.namelist()) == ["instruction_proposer.json", "metric.py", "trainset.ndjson", "valset.ndjson"]
    assert json.loads(bundle.read("instruction_proposer.json")) == {
        "additional_instructions": "Write in imperative voice.",
        "base_instructions": "Improve the instruction.",
        "max_chars": 300,
        "truncate_history_outputs": True,
        "skills": [{"name": "grading", "description": "how we grade", "content": "Check the sum."}],
    }


@needs_instruction_proposer
def test_a_default_instruction_proposer_sends_every_setting_unset():
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer

    assert json.loads(_bundle(InstructionProposer()).read("instruction_proposer.json")) == {
        "truncate_history_outputs": False,
        "skills": [],
    }


def _settings_schema():
    """`InstructionProposerSettings` out of the worker contract, the schema the optimizer
    forwards these settings under and the worker refuses an unknown member against."""
    import yaml

    spec = pathlib.Path(__file__).parents[2] / "docs" / "worker-api.yaml"
    return yaml.safe_load(spec.read_text())["components"]["schemas"]["InstructionProposerSettings"]


@needs_instruction_proposer
@pytest.mark.parametrize(
    "build",
    [
        lambda proposer: proposer(),
        lambda proposer: proposer(
            skills=["# House style\nBe terse.", "---\nname: grading\ndescription: how we grade\n---\nCheck the sum."],
            additional_instructions="Write in imperative voice.",
            base_instructions="Improve the instruction.",
            max_chars=300,
            truncate_history_outputs=True,
        ),
    ],
    ids=["default", "every-setting"],
)
def test_the_settings_the_sdk_writes_match_the_worker_contract(build):
    import jsonschema
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer

    settings = json.loads(_bundle(build(InstructionProposer)).read("instruction_proposer.json"))
    jsonschema.Draft202012Validator(_settings_schema()).validate(settings)


@needs_instruction_proposer
def test_a_skill_given_as_a_path_is_read_here_where_the_file_is(tmp_path):
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer

    skill = tmp_path / "house-style" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nname: house-style\ndescription: our voice\n---\nBe terse.\n")

    settings = optimization.instruction_proposer_settings(InstructionProposer(skills=skill))

    assert settings is not None
    assert settings["skills"] == [{"name": "house-style", "description": "our voice", "content": "Be terse."}]


@needs_instruction_proposer
def test_an_instruction_proposer_with_its_own_adapter_is_refused_before_the_network():
    import dspy
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer

    # Typed as Any: dspy's own annotation reads `Adapter | None` through a path the type
    # checker cannot resolve, so it rejects every adapter.
    chat: Any = dspy.ChatAdapter()
    tuned: Any = dspy.JSONAdapter(use_native_function_calling=False)
    default: Any = dspy.JSONAdapter()
    with pytest.raises(ValueError, match="adapter"):
        optimization._check_proposer(InstructionProposer(adapter=chat))
    with pytest.raises(ValueError, match="adapter"):
        optimization._check_proposer(InstructionProposer(adapter=tuned))
    optimization._check_proposer(InstructionProposer(adapter=default))


def test_a_function_proposer_has_no_settings():
    assert optimization.instruction_proposer_settings(a_proposer) is None
    assert optimization.instruction_proposer_settings(None) is None
