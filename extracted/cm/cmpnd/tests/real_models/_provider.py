"""Which provider the real-LM stress tests call, and where the platform is — resolved once.

Every file under ``tests/real_models/`` needs the same four facts (server, server key, LM key,
LM destination) and used to re-derive them, which made the suite runnable in exactly one
place: the nightly lane, against staging, on Bedrock. That is the wrong shape for a
substrate under development — the fast loop is a local worker plus whatever
OpenAI-compatible provider is already to hand, and needing a code edit to point a test
somewhere else is what stops anyone from running it.

So the defaults here ARE the nightly lane's behaviour, unchanged: Bedrock model ids, the
Bedrock bearer token from ``PLATFORM_BEDROCK_KEY`` / ``AWS_BEARER_TOKEN_BEDROCK``, and no
``api_base``. Overriding is additive:

    PLATFORM_LM_KEY            the provider key, if it is not the Bedrock one

    ---- the LM a TEST PROCESS calls, through litellm ----
    PLATFORM_LM_API_BASE       the OpenAI-compatible base URL (see the note below)
    PLATFORM_STUDENT_MODEL     } per-role model ids, each defaulting to the caller's
    PLATFORM_REFLECTION_MODEL  } own constant so a file's documented choice stays its
    PLATFORM_STRESS_MODEL      } own until someone overrides it

    ---- the LM a DEPLOYED PROGRAM gets, resolved by the worker ----
    PLATFORM_DEPLOYED_LM_API_BASE       same four, for programs that `deploy_program()`/`optimize_deployment()`
    PLATFORM_DEPLOYED_STUDENT_MODEL     hand to a worker. Read via `deployed_model()` /
    PLATFORM_DEPLOYED_REFLECTION_MODEL  `DEPLOYED_API_BASE` here, and directly by
    PLATFORM_DEPLOYED_STRESS_MODEL      `tests/e2e/committee_task.py`, which cannot import
                                        this module.

**The two sets exist because a worker constrains only one of them**, and conflating them was
a bug: pointing the deployed side at the wasm broker's models also rewired tests that never
touch a worker. `test_real_provider_twins.py` calls ``dspy.LM(STRESS_MODEL)`` with no
``api_base``, so an OpenAI-surface-only id went to Bedrock's native path and failed on
output-field parsing — read as a weak model, actually a model aimed at the wrong surface.

**Every test that deploys seals the lane's key first.** ``seal_deployed_credential`` seals
the provider key under each model's prefix at ``DEPLOYED_API_BASE`` through
``POST /api/v1/org/credentials`` and makes it the org's default, and a run that names no
credential spends the default; the credential's ``api_base`` decides where it points. Every
prefix holds the same key at the same base, so whichever one is the default spends the
lane's key. The deploy itself carries no key.

One constraint follows. The surface is decided by the credential's ``api_base`` alone,
never by the prefix: credentialed-egress strips the model's first segment before the call
(``WireModel`` in ``credentialed-egress/internal/outbound/outbound.go``) and reads nothing
else from it. So on a lane whose worker cannot infer a destination, ``DEPLOYED_API_BASE``
must name one: Bedrock's endpoint carries its region, and serve refuses to seal a
``bedrock`` credential without it.

**``DEPLOYED_API_BASE`` defaults to ``BEDROCK_CONVERSE_BASE`` when ``PLATFORM_WASM_WORKER``
is set, and stays unset otherwise.** Egress cannot infer a destination, so a deployed run
must carry one. An in-process call keeps no ``api_base``, because litellm resolves a
``bedrock/…`` model against its native runtime itself. Keeping the URL here, next to the
region it is built from, keeps it out of the workflow that runs the lane.

**``PLATFORM_WASM_WORKER`` also decides what the suite can be expected to prove.** Where the
wasm worker's capabilities differ from another worker's, the helpers below name the
difference and skip on it. Their reason strings are the ledger: `-rs` in the stress lanes
prints them on every run, so the substrate's capability boundary is re-checked by CI instead
of asserted in a doc. When a ticket lands, delete its helper.
See ``docs/plans/2026-07-29-wasm-stress-lane.md``.
"""

from __future__ import annotations

import os

import pytest

from tests.e2e.helpers import seal_lm_credential

# --- the platform -----------------------------------------------------------------
API_KEY = os.environ.get("PLATFORM_API_KEY")
ENDPOINT = os.environ.get("PLATFORM_ENDPOINT", "http://localhost:3000")

# --- which worker --------------------------------------------------------------------
# An explicit statement that the target platform provisions onto the wasm worker. It is
# set by the caller, never inferred: which worker answers a deployment is recorded in
# serve's database and reported to no client, so nothing observable from here can tell.
# It is a property of how the target installation is configured, not of the org.
WASM_WORKER = bool(os.environ.get("PLATFORM_WASM_WORKER"))

# --- the provider -----------------------------------------------------------------
# Whether the LM at the end of the wire is a STAND-IN rather than a model. Set by the
# caller for the same reason `PLATFORM_WASM_WORKER` is: nothing observable from here tells
# them apart — a stand-in holds a credential, answers on a base, and fills every field an
# adapter asks for. Only the process that configured the target knows, and
# `serve/ci/hosted_worker_stack.py` is that process.
#
# It gates `requires_a_real_model()` below, and nothing else. A stand-in is the right LM
# for every test whose subject is the platform's wiring, which is most of them.
STAND_IN_LM = bool(os.environ.get("PLATFORM_STAND_IN_LM"))

BEDROCK_KEY = os.environ.get("PLATFORM_BEDROCK_KEY") or os.environ.get("AWS_BEARER_TOKEN_BEDROCK")
LM_KEY = os.environ.get("PLATFORM_LM_KEY") or BEDROCK_KEY

BEDROCK_REGION = os.environ.get("PLATFORM_BEDROCK_REGION") or os.environ.get("AWS_REGION") or "us-east-1"
# Bedrock's OpenAI-compatible Chat Completions surface. Only `openai.gpt-oss-*` is published
# on it, which is why it is no longer what the wasm worker points at.
BEDROCK_OPENAI_BASE = f"https://bedrock-runtime.{BEDROCK_REGION}.amazonaws.com/openai/v1"
# Bedrock's NATIVE surface, which serves the whole catalogue. The bare host is the whole
# difference: a credential sealed here, with no `/openai` path, speaks Converse, which
# credentialed-egress translates to and from (credentialed-egress/internal/outbound/converse.go).
# test_bedrock_converse.py checks that translation against Bedrock.
BEDROCK_CONVERSE_BASE = f"https://bedrock-runtime.{BEDROCK_REGION}.amazonaws.com"

# --- two sides, because a worker constrains only one of them -------------------------
# There are two distinct LM configurations in this suite and conflating them is a bug we
# shipped: the LM **this process** calls through litellm, and the LM a **deployed program**
# uses inside a worker. Only the second is constrained by the worker.
#
# Credentialed-egress, which every deployed call goes through, infers no destination from a
# model name, so a deployed program's credential must be sealed at a base — and WHICH base
# decides which catalogue it can reach. Bedrock's native surface serves the whole catalogue.
# An in-process call has no such constraint: it goes through litellm directly.
#
# When one set of variables served both, pointing the deployed side at gpt-oss also
# rewired tests that never touch a worker — `test_real_provider_twins.py` configures
# `dspy.LM(STRESS_MODEL)` with NO api_base, so it sent an OpenAI-surface-only model id to
# Bedrock's native path and failed on output-field parsing. It read as a weak model; it
# was a model pointed at the wrong surface. Hence: `PLATFORM_*` is in-process,
# `PLATFORM_DEPLOYED_*` is what a deployed program gets, and the wasm-worker default lives
# on the deployed side alone.
API_BASE = os.environ.get("PLATFORM_LM_API_BASE") or None
# Defined after BEDROCK_OPENAI_BASE because it falls back to it: the broker is what cannot
# infer a destination from a model name, so this is where that default belongs.
DEPLOYED_API_BASE = os.environ.get("PLATFORM_DEPLOYED_LM_API_BASE") or (BEDROCK_CONVERSE_BASE if WASM_WORKER else None)

_ROLE_ENV = {
    "student": "PLATFORM_STUDENT_MODEL",
    "reflection": "PLATFORM_REFLECTION_MODEL",
    "stress": "PLATFORM_STRESS_MODEL",
    # A model that must hold a multi-turn PROTOCOL, not merely answer well: dspy's
    # output-field markers on every turn, a fenced code block, a tool called by name.
    #
    # Its own slot because `stress` is the *tiny/cheap* one — `tests/e2e/committee_task.py`
    # reads `PLATFORM_DEPLOYED_STRESS_MODEL` as its `STUDENT_1B`, "tiny/cheap; no lift
    # assertion" — and one variable cannot be both. A lane that pointed that variable at
    # both requirements got the cheap answer: a deployed `dspy.RLM` turn came back as
    # `<reasoning>…</reasoning>` instead of `[[ ## reasoning ## ]]`, so dspy parsed ZERO
    # output fields and the loop died mid-run, one turn after the sandbox had already
    # computed the right number. Truncation cannot produce that — the marker is the first
    # thing on the wire — so it is the model, and the model is what this slot chooses.
    "capable": "PLATFORM_CAPABLE_MODEL",
}
_DEPLOYED_ROLE_ENV = {role: f"PLATFORM_DEPLOYED_{role.upper()}_MODEL" for role in _ROLE_ENV}


def _resolve(table: dict[str, str], role: str, default: str) -> str:
    try:
        return os.environ.get(table[role]) or default
    except KeyError:  # pragma: no cover — a typo in a test, worth failing loudly
        raise ValueError(f"unknown model role {role!r}; expected one of {sorted(table)}") from None


def model(role: str, default: str) -> str:
    """The model id for one role of an IN-PROCESS call, or the caller's default.

    The default belongs to the CALLER, not here: each file picked its model for a
    documented reason (a weak student with headroom, a strong reflector, a tiny model for
    a throughput test) and this must not quietly flatten those into one choice.
    """
    return _resolve(_ROLE_ENV, role, default)


def deployed_model(role: str, default: str) -> str:
    """The model id for one role of a program that will run INSIDE a worker.

    Same contract as `model`, different variable — see the note above. A caller picks
    this one when the id it resolves is handed to `deploy_program()`/`optimize_deployment()` rather than to a
    `dspy.LM` in this process.
    """
    return _resolve(_DEPLOYED_ROLE_ENV, role, default)


def lm_kwargs(**overrides: object) -> dict[str, object]:
    """``dspy.LM`` keyword arguments for an IN-PROCESS call.

    ``api_base`` appears only when one is configured, because an absent key is what tells
    litellm to use its native path for a ``bedrock/…`` model (see the module docstring).
    """
    kwargs: dict[str, object] = {"api_key": LM_KEY or ""}
    if API_BASE:
        kwargs["api_base"] = API_BASE
    kwargs.update(overrides)
    return kwargs


def seal_deployed_credential(*models: str) -> None:
    """Seal the provider key for each model a WORKER will run, before the test deploys.

    This seals ``LM_KEY`` under each distinct model prefix at ``DEPLOYED_API_BASE`` and
    makes each the org's default in turn, so the last one stays the default a run spends.
    Every prefix holds the same key at the same base, which is what makes the order not
    matter. It posts to ``POST /api/v1/org/credentials`` and
    ``PUT /api/v1/org/credentials/default`` as ``PLATFORM_API_KEY``, which must belong to
    an org owner or carry ``credentials:write``. The release lanes' machine tenant carries
    it (``serve/ci/release_serve.py``).

    A deploy carries no key, so this is the only place a stress run puts its key on file.
    The release lanes mint a fresh Bedrock token for every run, and the seal replaces the
    org's credential with it. Each credential is sealed once per process, and a refusal
    raises with serve's reason.
    """
    for model in models:
        seal_lm_credential(
            endpoint=ENDPOINT,
            platform_key=API_KEY or "",
            model=model,
            api_key=LM_KEY or "",
            api_base=DEPLOYED_API_BASE,
        )


def requires_platform(reason: str = "") -> pytest.MarkDecorator:
    """Skip unless a server key and a provider key are both present.

    A stress test that FAILS on an absent credential turns every unrelated PR red, so the
    whole suite skips cleanly instead — the same policy as `_reliability`'s outage
    tolerance, one step earlier.
    """
    return pytest.mark.skipif(
        not API_KEY or not LM_KEY,
        reason=reason or "PLATFORM_API_KEY and a provider key (PLATFORM_BEDROCK_KEY / PLATFORM_LM_KEY) required",
    )


def requires_a_real_model() -> pytest.MarkDecorator:
    """Skip unless the LM is a model rather than a stand-in.

    `requires_platform()` above checks that a provider key is PRESENT, which a stand-in
    satisfies — it is handed a key and ignores it. That is the right gate for a test whose
    subject is the platform, and the wrong one for a test whose subject is what a model
    does, because such a test then runs against a field-filling stand-in and fails on the
    answer rather than skipping on the capability.

    Three files already say in their own docstrings that they need a real one — the
    real-provider twins ("the emergent real-provider behavior the fake can't assert"), the
    RLM pair ("a real model writing Python"), and the Wikipedia ReAct execute ("a fact the
    LLM could only know from Wikipedia"). This is that sentence, enforced.
    """
    return pytest.mark.skipif(
        STAND_IN_LM,
        reason="the LM is a deterministic stand-in; this test's subject is what a real model does",
    )


def requires_code_interpreter() -> pytest.MarkDecorator:
    """Skip everywhere EXCEPT the wasm worker, which is the only one that can run
    model-written code.

    The inverse direction from every other gate in this file, and the first capability the
    wasm worker has that the others do not. `dspy.RLM` (and, before DSPy 3.5, `ProgramOfThought` and
    `CodeAct`) works by having the model write Python and running it, and upstream's default
    interpreter spawns Deno as a subprocess. No worker's image has Deno on `PATH`, so the
    Lambda and on-prem workers fail at `_ensure_deno_process`; the wasm worker substitutes a
    brokered interpreter running in a second component.

    So this is not a "not yet" skip that will age into a bug. It is a statement that these
    tests are about a capability one worker has, and the day another worker grows one they
    should run there too.
    """
    return pytest.mark.skipif(
        not WASM_WORKER,
        reason="a code interpreter for dspy.RLM exists only on the wasm worker; "
        "elsewhere upstream's default needs a Deno subprocess no image provides",
    )


# GEPA's budget on the wasm worker. dspy's rule is exactly one of `auto`, `max_metric_calls`
# or `max_full_evals`; `max_metric_calls` is the one that bounds spend directly rather than
# evaluations, which is why the worker-native test picked it too.
_WASM_GEPA_METRIC_CALLS = 30


def gepa_config(*, max_metric_calls: int = _WASM_GEPA_METRIC_CALLS) -> dict[str, object] | None:
    """The ``config`` for ``optimize_deployment``: a GEPA budget, always.

    A budget is not a per-worker question any more. Of the three mutually-exclusive forms
    dspy accepts, silently preferring one would run a budget the caller did not ask for —
    and that budget is real money — so nothing defaults one: the wasm worker refuses a
    request naming none, and ``optimize_deployment`` refuses the call before it is even sent.
    This helper therefore names one unconditionally. It previously returned ``None`` off
    the wasm worker, to keep the retired Lambda worker's own defaulting under test; that
    worker is gone, and against the refusal above the ``None`` branch could only ever
    produce it.

    ``max_metric_calls`` is a caller's override for a lane that spends the budget more than
    once — a fan-out of concurrent runs pays it per run, so its ceiling is this times the
    fan-out.
    """
    return {"max_metric_calls": max_metric_calls}
