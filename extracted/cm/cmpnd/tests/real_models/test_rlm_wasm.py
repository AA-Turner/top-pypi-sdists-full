"""A real model writing Python, and the sandbox running it.

Every other gate on the brokered interpreter fakes the provider: a scripted broker writes
the code the sandbox executes, which is what makes those tests deterministic and is also
their ceiling. They prove the worker runs *code*; they cannot prove it runs code a **model**
wrote. The gap is not academic — the shapes a live model produces are exactly where this
seam is thin: markdown fences, `SUBMIT` arity, a stdlib module the declared set does not
carry, a tool called positionally rather than by keyword.

So these two are the lane's only tests where the code under execution was not written by us.
They are varied on purpose, because the two halves of the design fail differently:

  1. `TestRLMComputesOverItsInput` — the model must COMPUTE. The answer is a number over
     data handed to the program, chosen so that reading it off is not available.
  2. `TestRLMCallsAUserToolFromTheSandbox` — the model must CALL BACK OUT. The answer needs
     values only a tool on the live program instance knows, so it exercises the parked-fiber
     round trip: the submission suspends mid-Python-stack, the outer guest runs the real
     tool, and the submission resumes on the stack it left.

**The assertion shape both share.** Each answer is a number this file computes in plain
Python and the model cannot arrive at any other way. That is the same discipline the
component suite uses (`SUBMIT(str(sum(range(1, 101))))` against an expected 5050): an
assertion that can only pass if the mechanism is real. A test that accepted "looks
plausible" would pass against a worker that ran no code at all.

**What a live model did the first time it was asked**, recorded because the list above was
a set of predictions and this is the outcome. `gpt-oss-120b` fenced its code the way the
prompt asks and `_strip_code_fences` handled it; it reached for nothing outside the guest's
declared stdlib set; it called the user tool **positionally** — `rate_for(code)`, which is
the case `_bind_positionally` in the adapter exists for and which would otherwise have
failed as "takes 0 positional arguments"; and it passed `SUBMIT` a bare `int` and a bare
`float` rather than the `str` the output field declares, which RLM coerced. It also used
the loop as a loop: turn 1 computed `total`, turn 2 submitted the *name*, so the promise
that state persists between iterations is exercised by the model rather than by us.

**Two dspy versions are in play, and nothing here may assume they agree.** This process
runs the SDK's pinned dspy; the code that actually executes runs the guest's, which is a
different release with a different `RLM.__init__` — `max_iters` / `interpreter_factory`
in the guest against `max_iterations` / `interpreter` here. So a keyword this file passes
may not exist on the other side, and a keyword that exists on both is still dropped in
transit: `cmpnd.Client.deploy_program` ships a program as *reconstructed source*, and for a built-in
module that source is `dspy.<Class>(<Signature>)` plus `tools=[…]` and nothing else. What
survives the crossing is the program's field contract, its tools, and its LM — which is
why the shapes below look the way they do rather than the way one would write them for a
laptop.

Run against a local worker. The worker, serve and the flag first (`stress-local`'s own
comment block has the order and why it matters), then:

    just worker-wasm stress-local tests/real_models/test_rlm_wasm.py
"""

from __future__ import annotations

import random
from typing import Any

import dspy
import pytest
import requests

# Imported by path rather than as `dspy.RLM`: it is exported dynamically, so a type checker
# cannot see the attribute even though it resolves at run time.
from dspy.predict.rlm import RLM

import cmpnd
from cmpnd_ingest.endpoints import Endpoints
from tests.e2e.helpers import named_program, platform_client
from tests.real_models import _provider
from tests.real_models._reliability import (
    MODEL_FORMAT_OR_PROVIDER_FAILURE,
    soft_content_check,
    tolerate_external_outage,
)

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT

# The deployed side, not the in-process one: these programs run inside a worker, so the
# model id is whatever that worker's broker can reach. See `_provider`'s module docstring for
# why the two are separate variables.
#
# The default wants a model that writes correct short Python reliably. That is a lower bar
# than it sounds — `sum(n for n in nums if n % 7 == 0)` is not hard — but it is a real bar,
# and a model that cannot follow the fenced-code protocol will burn its iterations. Override
# with PLATFORM_DEPLOYED_CAPABLE_MODEL.
#
# The `capable` role and not `stress`, and the difference is not cosmetic: `stress` is the
# tiny/cheap deployed slot that `tests/e2e/committee_task.py` reads as its weakest student,
# so a lane setting it to something that could pass here would inflate every committee run
# — and a lane setting it for the committee handed this file a model that answered a turn
# in its own invented format and killed the loop. `_provider`'s table carries the full note.
MODEL = _provider.deployed_model("capable", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")

pytestmark = [
    # Carried so the wasm stress lane's `-m forall_workers` selects this file.
    pytest.mark.forall_workers,
    _provider.requires_platform(),
    _provider.requires_code_interpreter(),
    # "A real model writing Python", per the module docstring: the code under execution is
    # the one thing here we do not write, so a stand-in has nothing to contribute.
    _provider.requires_a_real_model(),
]

#: An execute that runs an RLM loop is many model round trips, not one, and the number is
#: not ours to choose: `cmpnd.Client.deploy_program` reconstructs a non-user module as
#: `dspy.RLM(<Signature>)` and carries no constructor keyword but `tools`, so the deployed
#: loop runs at upstream's `max_iters=20` however this file builds the object. So the bound
#: has to cover a model that spends every turn, and it is set to the worker's own execute
#: deadline rather than under it: a client that gives up first turns a worker-side timeout
#: into a skip, and a skipped stress test is the failure this file exists to avoid.
EXECUTE_TIMEOUT = 600

#: Both execute tests below retry two failures the platform identifies without reading
#: error prose: DSPy's typed adapter parse failure and a provider failure that
#: credentialed-egress marked retryable. The shared marker matters because a test-level
#: `only_rerun` replaces the workflow filter rather than extending it.
#:
#: dspy reads a turn by finding the signature's output-field markers in the response, and
#: the deployed loop asks for `[reasoning, code]` on every one of those up-to-twenty turns.
#: The model holds that protocol most of the time and drops it occasionally: it answers in
#: its own prose-plus-fenced-code shape, or emits a degenerate token. dspy then raises
#: `AdapterParseError` inside the guest and it reaches this process as an execute 500.
#:
#: That is model-format nondeterminism — the class `soft_content_check` exists for — but it
#: arrives as a worker-side *error* rather than as well-formed output with the wrong content,
#: so neither of `_reliability`'s two primitives can classify it, and neither should be
#: widened to: an executor 500 is also how a genuine sandbox refusal surfaces, and tolerating
#: the shape wholesale would blind this lane to the regressions it exists to catch.
#:
#: A retry is the lever that is left, because the model is already the best one reachable.
#: The broker builds a single request shape against Bedrock's OpenAI-compatible surface,
#: only the `openai.gpt-oss-*` ids answer there at all, and `capable` is already the larger
#: of the two — so there is no stronger model to promote this to.
#:
#: That it is nondeterminism and not a regression is checkable rather than asserted: two
#: release runs twenty minutes apart executed byte-identical trees (`e62ffd72` by dispatch,
#: `513d9647` through the merge queue) and one was green on this file while the other was
#: red. Since the tests landed the split is roughly even, always with this signature.
#:
#: Reruns are affordable here because `deployment` is class-scoped — a retry re-executes the
#: program, it does not re-deploy it — but they are not free against the merge queue's
#: wall-clock, which is why the count is 2 and not higher.
#:
#: **`only_rerun` is the whole point, not a refinement.** A bare `reruns=2` would retry every
#: way these tests can fail — a wrong total, a turn that never called `rate_for`, a sandbox
#: refusal naming a missing module — and a regression that is intermittent rather than
#: constant would come back green. That is the same mistake as widening `_reliability`, just
#: spelled locally, and it would be the worse one: these two assertions are the file's whole
#: claim, so a retry that covers them retries away the reason the file exists. Every other
#: failure, including an unclassified execute 500, fails on the first attempt.
#:
#: A parse failure that is *our* fault — a broker that truncates a response, say — is retried
#: too, and that is accepted: it would be constant rather than occasional, so it fails all
#: three attempts and reds the lane anyway.
# ---------------------------------------------------------------------------
# the data, and the answers we know without asking a model
# ---------------------------------------------------------------------------


def _numbers() -> list[int]:
    """Two hundred four-digit numbers, fixed.

    Seeded rather than literal so the fixture stays readable, and seeded rather than random
    so a failure is reproducible: a flaky assertion whose input changed per run would be
    indistinguishable from a flaky model.
    """
    rng = random.Random(605)
    return [rng.randrange(1000, 10000) for _ in range(200)]


NUMBERS = _numbers()

#: The answer, in plain Python. Two hundred numbers is past what a model can filter and sum
#: by inspection, so this value is reachable only by executing code — which is the property
#: the whole test rests on.
DIVISIBLE_BY_SEVEN_SUM = sum(n for n in NUMBERS if n % 7 == 0)


class Portfolio(dspy.Module):
    """Total a holdings list using a rate only the deployed instance knows.

    At module scope, and every detail of the shape below is a constraint `cmpnd.Client.deploy_program`
    imposes rather than a preference — a program is deployed as *reconstructed source*
    (`cmpnd.packaging.generate_program_files`), and for a user-defined `dspy.Module`
    that source is `inspect.getsource(cls)` verbatim plus nothing. So:

    - **the rates are a class attribute**, not the module-level constant they would
      naturally be. Packaging emits the class text and the imports its methods need; it
      does not walk out to module-level *constants*, so a `dict(RATES)` here is a
      `NameError` at import inside the guest. `RATES` below is read back off the class so
      the literal still exists once.
    - **`dspy.RLM`, not the `RLM` this file imported.** The emitted source's only import
      is `import dspy`, so a bare `RLM(...)` is the same `NameError` one line down.
    - **no iteration keyword**, per `EXECUTE_TIMEOUT`'s note.
    - **no `assert`**. pytest rewrites asserts in a collected module, which puts
      `_pytest.assertion.rewrite` in this class's globals, and packaging then refuses to
      deploy a program referencing a module the runtime will not have.
    """

    #: Arbitrary and unguessable on purpose. A model asked to convert without calling the
    #: tool has nothing to fall back on: these are not real currencies and not round
    #: numbers, so a plausible guess is still a wrong answer.
    RATES = {"QRX": 3.71, "ZPL": 0.4325, "MVN": 11.06, "KDT": 0.0875}

    def __init__(self) -> None:
        super().__init__()
        # On the INSTANCE, so a tool that reads it proves it ran on the real deployed
        # program rather than on a fresh copy constructed to serve the call.
        self.rates = dict(self.RATES)
        self.solve = dspy.RLM("holdings -> total", tools=[self.rate_for])

    def rate_for(self, code: str) -> float:
        """Return the exchange rate for a three-letter holding code."""
        return self.rates[code.strip().upper()]

    def forward(self, holdings: str) -> dspy.Prediction:
        return self.solve(holdings=holdings)


#: The rates, read off the class that carries them — see `Portfolio`'s docstring for why
#: that is where they live.
RATES: dict[str, float] = dict(Portfolio.RATES)

#: What the program is asked to total, and the total, computed here.
HOLDINGS = [("QRX", 140), ("ZPL", 2000), ("MVN", 33), ("KDT", 12500)]
PORTFOLIO_TOTAL = sum(RATES[code] * units for code, units in HOLDINGS)


def _deployment_is_ready(deployment: str) -> None:
    resp = requests.get(
        Endpoints(PLATFORM_ENDPOINT, PLATFORM_API_KEY).url("GET", f"/api/v1/deployments/{deployment}"),
        headers={"X-API-Key": PLATFORM_API_KEY or ""},
        timeout=30,
    )
    resp.raise_for_status()
    assert resp.json()["status"] == "ready"


def _configure() -> None:
    """The platform, the credential the DEPLOYED program spends, and the LM it names.

    `cmpnd.Client.deploy_program` has no `llm_model=` argument: the model a deployed program runs on is
    read off the program's own LM, falling back to `dspy.settings.lm`
    (`cmpnd.packaging._extract_lm_state`). So configuring dspy here is how the model
    reaches the worker at all. Where the worker sends it is the credential's: the worker's
    broker infers no destination from a model name, so the credential is sealed at
    `_provider.DEPLOYED_API_BASE`, which names Bedrock's native surface whenever
    PLATFORM_WASM_WORKER is set, as this file's pytestmark requires. The LM itself carries
    no key.

    `cache=False` because a cached completion is not a brokered egress call, and every
    claim in this file is about what crossed the sandbox boundary.
    """
    cmpnd.configure(api_key=PLATFORM_API_KEY or "", endpoint=PLATFORM_ENDPOINT, flush_interval_seconds=1)
    _provider.seal_deployed_credential(MODEL)
    dspy.configure(
        lm=dspy.LM(
            MODEL,
            # No `temperature`: RLM's turn reasons in a `dspy.Reasoning` field, so DSPy 3.5 turns
            # on native reasoning for a model that supports it, and Claude refuses any
            # temperature but 1 while it thinks.
            #
            # A turn is `reasoning` plus a code block, and a truncated code block is a
            # syntax error the model then has to spend another turn repairing.
            max_tokens=4000,
            cache=False,
        )
    )


def _as_number(raw: Any) -> float:
    """A model's answer as a number, tolerating the ways one writes one.

    RLM type-coerces `SUBMIT`'s payload into the program's output fields, and a `str` field
    holding "5050" is a correct answer. Commas, currency symbols and surrounding prose are
    the model's own formatting rather than a platform behaviour, so they are stripped here
    instead of being asserted against — the number is what this file is testing.
    """
    text = str(raw).strip().replace(",", "").replace("$", "")
    for token in text.replace("\n", " ").split():
        try:
            return float(token)
        except ValueError:
            continue
    raise AssertionError(f"no number anywhere in the answer: {raw!r}")


# ---------------------------------------------------------------------------
# 1. the model computes
# ---------------------------------------------------------------------------


class TestRLMComputesOverItsInput:
    """The paper's own use case: the model writes code about data the program was handed.

    Two hundred numbers arrive as an input field. The answer is the sum of those divisible
    by seven — trivial as code, and not available by reading. A worker that returned the
    model's first guess, or that silently ran nothing, produces a wrong number rather than a
    plausible one.
    """

    @pytest.fixture(scope="class")
    def deployment(self) -> str:
        _configure()

        class Aggregate(dspy.Signature):
            """Compute the requested total over the numbers, exactly."""

            numbers: str = dspy.InputField(desc="whitespace-separated integers")
            question: str = dspy.InputField(desc="what to compute over them")
            answer: str = dspy.OutputField(desc="the number, digits only")

        # No `max_iters=`: the SDK's dspy and the guest's disagree on its name (see the
        # module docstring), and packaging drops it either way.
        program = RLM(Aggregate)
        deployment = platform_client().deploy_program(named_program("test_rlm_wasm", program), timeout=180)
        assert deployment is not None
        # `deploy_program` hands back a `DeployedProgram`; the id is what both tests here want.
        return deployment.deployment_id

    def test_deploy_succeeds(self, deployment: str) -> None:
        _deployment_is_ready(deployment)

    @MODEL_FORMAT_OR_PROVIDER_FAILURE
    def test_the_answer_could_only_have_been_computed(self, deployment: str) -> None:
        with tolerate_external_outage("a deployed dspy.RLM execute"):
            result = platform_client().run_deployment(
                deployment,
                numbers=" ".join(str(n) for n in NUMBERS),
                question="the sum of the numbers that are divisible by 7",
                timeout=EXECUTE_TIMEOUT,
            )

        # Platform invariants first: the program ran and answered in its own declared field.
        assert hasattr(result, "answer"), f"no `answer` field on the result: {result}"
        # And RLM's own record of its loop, which only exists if the loop ran.
        trajectory = getattr(result, "trajectory", None)
        assert trajectory, "an RLM prediction carries the trajectory of its turns"

        got = _as_number(result.answer)
        assert got == pytest.approx(DIVISIBLE_BY_SEVEN_SUM), (
            f"answer {got} is not the computed total {DIVISIBLE_BY_SEVEN_SUM}; "
            f"the model cannot reach this number without executing code, so a wrong one "
            f"means the sandbox did not run what it wrote. Turns: "
            f"{[entry.get('code') for entry in trajectory]}"
        )

        # A submission that printed nothing and submitted on turn one would still be
        # correct, so this is a warning rather than a gate: it is about whether the model
        # used the loop the way the prompt describes, not about whether the worker works.
        soft_content_check(
            any("print" in (entry.get("code") or "") for entry in trajectory),
            f"the model never printed anything across {len(trajectory)} turns — an iterative REPL used as a one-shot",
        )


# ---------------------------------------------------------------------------
# 2. the model calls back out
# ---------------------------------------------------------------------------


class TestRLMCallsAUserToolFromTheSandbox:
    """The tool round trip, with a real model driving it.

    This is the mechanism that cannot be a callback: while a submission runs, the outer
    component is on the stack inside the interpreter call, and a component instance on the
    stack cannot be reentered. So the inner guest's fiber parks, the outer guest runs the
    real tool with itself off the stack, and the submission resumes on the stack it left.
    Everything else that exercises that path uses a scripted model; this one does not.

    The rates are arbitrary, unguessable and known only to a method on the live program
    instance — so the total is reachable only by calling the tool, once per holding, from
    inside the sandbox. A run that faked it gets a wrong number.
    """

    @pytest.fixture(scope="class")
    def deployment(self) -> str:
        _configure()
        deployment = platform_client().deploy_program(named_program("test_rlm_wasm", Portfolio()), timeout=180)
        assert deployment is not None
        return deployment.deployment_id

    def test_deploy_succeeds(self, deployment: str) -> None:
        _deployment_is_ready(deployment)

    @MODEL_FORMAT_OR_PROVIDER_FAILURE
    def test_the_total_needed_the_tool(self, deployment: str) -> None:
        holdings = ", ".join(f"{units} {code}" for code, units in HOLDINGS)
        with tolerate_external_outage("a deployed dspy.RLM execute with a user tool"):
            result = platform_client().run_deployment(
                deployment,
                holdings=f"{holdings} — total the value using the rate_for tool",
                timeout=EXECUTE_TIMEOUT,
            )

        assert hasattr(result, "total"), f"no `total` field on the result: {result}"
        trajectory = getattr(result, "trajectory", None)
        assert trajectory, "an RLM prediction carries the trajectory of its turns"

        got = _as_number(result.total)
        assert got == pytest.approx(PORTFOLIO_TOTAL, rel=1e-3), (
            f"total {got} is not {PORTFOLIO_TOTAL}; these rates are arbitrary and live only "
            f"on the deployed program instance, so a wrong total means the tool call did not "
            f"reach it. Turns: {[entry.get('code') for entry in trajectory]}"
        )

        # The tool name has to appear in code the model wrote, which is the direct evidence
        # that the round trip is what produced the number. A hard assertion, because unlike
        # the `print` check above there is no correct way to reach this total without it.
        assert any("rate_for" in (entry.get("code") or "") for entry in trajectory), (
            f"no turn called `rate_for`, yet the total was right — which should be "
            f"impossible: {[entry.get('code') for entry in trajectory]}"
        )
