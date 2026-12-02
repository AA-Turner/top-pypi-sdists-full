"""Unit coverage for the model-role resolver (no staging, no provider needed).

`_provider` is what decides which model each stress test gets and, on the deployed side,
which provider surface and which stored credential it is aimed at. Every answer comes from
environment a workflow sets, so nothing in the stress lanes themselves can check them: a
wrong answer surfaces as a model that 404s or a model that cannot hold a protocol, ten
minutes into a merge-queue run against real providers. These reconstruct the two lanes'
environments and assert the resolution here instead, in the lane that runs on every PR.

The properties worth locking, each of which has been broken in a released lane:

- **the deployed side moves alone.** A worker constrains what a *deployed* program may call;
  a test that calls a model in-process through litellm is unconstrained. When one set of
  variables served both, aiming the deployed side at an OpenAI-surface model also aimed
  in-process tests there and they failed on output-field parsing.
- **`stress` and `capable` are different slots.** `stress` is the committee's tiny/cheap
  student; `capable` has to hold dspy's output-field markers across a multi-turn loop. One
  variable serving both means one of the two lanes gets the wrong model, and the lane that
  set it for the committee handed a deployed `dspy.RLM` a model that answered a turn in its
  own invented format.
- **the prefix picks the credential, and an invented one reaches the provider.** A deployed
  id's litellm prefix selects which of the org's sealed credentials a run resolves. The
  broker strips a prefix it knows and passes anything else through verbatim, so a prefix
  invented in order to name a credential asks the provider for `made_up/us.anthropic.…` and
  fails as a missing model.
"""

from __future__ import annotations

import importlib
import os
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest import mock

import pytest

from tests._credential_route import credential_route
from tests.real_models import _provider

# The wasm stress lane's env, verbatim from `.github/workflows/release-staging.yml`
# (release-staging-real-models). Duplicated on purpose: this asserts what those values resolve
# to, so reading them from the workflow would assert nothing.
#
# The real Bedrock catalogue, reached through the NATIVE Converse surface the base names —
# which is what lets this lane run the SAME models as any other worker's lane, so a
# per-worker failure is attributable to the worker rather than to the model. The student is
# the committee task's own.
#
# The reflector is deliberately NOT the task's llama3-3-70b: a reflection turn asks for a
# 16384-token ceiling and that model caps at 8192, refusing the call outright rather than
# clamping it, which surfaces as GEPA having nothing to propose.
WASM_LANE = {
    "PLATFORM_WASM_WORKER": "1",
    "PLATFORM_DEPLOYED_LM_API_BASE": "https://bedrock-runtime.us-east-1.amazonaws.com",
    "PLATFORM_DEPLOYED_STUDENT_MODEL": "bedrock/google.gemma-3-4b-it",
    "PLATFORM_DEPLOYED_REFLECTION_MODEL": "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0",
    "PLATFORM_DEPLOYED_STRESS_MODEL": "bedrock/us.amazon.nova-micro-v1:0",
    "PLATFORM_DEPLOYED_CAPABLE_MODEL": "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0",
}

#: The litellm prefixes ``worker-wasm/provider-client/src/provider.rs`` strips before putting a model on the
#: wire (its ``DEFAULT_HOSTS`` keys plus ``API_BASE_PREFIXES``). Duplicated for the same
#: reason as the lane env above. An id whose prefix is absent here is passed through verbatim
#: and reaches the provider as ``prefix/model``, which every real provider answers with a
#: missing-model error.
BROKER_KNOWN_PREFIXES = frozenset(
    {
        "openai",
        "anthropic",
        "openrouter",
        "gemini",
        "groq",
        "deepseek",
        "xai",
        "mistral",
        "together_ai",
        "fireworks_ai",
        "bedrock",
        "hosted_vllm",
        "openai_like",
        "litellm_proxy",
        "ollama",
        "ollama_chat",
        "azure",
    }
)

# A lane that sets no PLATFORM_* variables at all, so every default belongs to its
# caller. That is the case a change to this resolver is most likely to break silently,
# and it is what a laptop with nothing exported gets — which is why it outlives any one
# workflow that happens to be shaped like it.
NO_OVERRIDES_LANE: dict[str, str] = {}

#: Stands in for whatever default a calling test file passes.
CALLER_DEFAULT = "bedrock/us.meta.llama3-3-70b-instruct-v1:0"


def sealing(env: dict[str, str], endpoint: str) -> dict[str, str]:
    """``env`` with a platform and a provider key, aimed at a local credentials route.

    A fresh provider key per call, because a credential is sealed once per process and a
    test that reused one would see no request.
    """
    return {
        **env,
        "PLATFORM_ENDPOINT": endpoint,
        "PLATFORM_API_KEY": "platform-key",
        "PLATFORM_LM_KEY": f"lm-key-{uuid.uuid4().hex}",
    }


@contextmanager
def lane(env: dict[str, str]) -> Generator[Any]:
    """`_provider` as a given lane's environment resolves it.

    Module-level reads mean the environment has to be in place at import, which is exactly
    how a workflow supplies it — so the module is reloaded rather than monkeypatched, and
    reloaded again on the way out so the ambient process keeps whatever it had.
    """
    cleared = {k: v for k, v in os.environ.items() if not k.startswith("PLATFORM_")}
    with mock.patch.dict(os.environ, {**cleared, **env}, clear=True):
        yield importlib.reload(_provider)
    importlib.reload(_provider)


class TestTheDeployedSideMovesAlone:
    def test_wasm_lane_aims_only_the_deployed_side_at_its_surface(self):
        with lane(WASM_LANE) as provider:
            assert provider.DEPLOYED_API_BASE == WASM_LANE["PLATFORM_DEPLOYED_LM_API_BASE"]
            assert provider.API_BASE is None, "an in-process call goes through litellm and needs no base"
            assert provider.deployed_model("capable", CALLER_DEFAULT) == WASM_LANE["PLATFORM_DEPLOYED_CAPABLE_MODEL"]
            assert provider.model("capable", CALLER_DEFAULT) == CALLER_DEFAULT, (
                "the in-process side of a role is not moved by a deployed-side override"
            )

    def test_in_process_kwargs_carry_no_host_on_the_wasm_lane(self):
        with lane(WASM_LANE) as provider:
            assert "api_base" not in provider.lm_kwargs()

    def test_a_lane_that_names_no_host_forwards_none(self):
        """Absent, not empty or None: an unset host is how litellm is told to resolve a
        ``bedrock/…`` id against its own native runtime, and these kwargs are handed
        straight to `dspy.LM`.

        Reachable only from a lane that does not claim the wasm worker — the wasm default
        supplies a host precisely because that worker's broker cannot infer one — so this
        is the resolver's other branch, asserted where no worker has to be running.
        """
        with lane(NO_OVERRIDES_LANE) as provider:
            assert provider.DEPLOYED_API_BASE is None
            assert "api_base" not in provider.lm_kwargs()


class TestTheDeployedCredentialIsSealedBeforeTheDeploy:
    """A deploy carries no key, so `seal_deployed_credential` is where a stress run puts its
    provider key on file. It seals under the prefix a run resolves, at the base
    the deployed side names, with the run's key, as the lane's own platform key."""

    def test_the_wasm_lane_seals_its_key_under_each_prefix_at_the_deployed_base(self):
        with credential_route() as route, lane(env := sealing(WASM_LANE, route.endpoint)) as provider:
            provider.seal_deployed_credential(
                provider.deployed_model("student", CALLER_DEFAULT),
                provider.deployed_model("reflection", CALLER_DEFAULT),
                "fireworks_ai/accounts/fireworks/models/gpt-oss-120b",
            )

        assert [(r.method, r.path, r.api_key) for r in route.requests] == [
            ("POST", "/api/v1/org/credentials", "platform-key"),
            ("PUT", "/api/v1/org/credentials/default", "platform-key"),
            ("POST", "/api/v1/org/credentials", "platform-key"),
            ("PUT", "/api/v1/org/credentials/default", "platform-key"),
        ], "one seal per prefix: the student and the reflector share `bedrock`"
        assert [r.body for r in route.requests if r.method == "POST"] == [
            {
                "target": prefix,
                "api_base": WASM_LANE["PLATFORM_DEPLOYED_LM_API_BASE"],
                "api_key": env["PLATFORM_LM_KEY"],
            }
            for prefix in ("bedrock", "fireworks_ai")
        ]
        assert [r.body for r in route.requests if r.method == "PUT"] == [
            {"name": "bedrock"},
            {"name": "fireworks_ai"},
        ]

    def test_a_lane_that_names_no_host_seals_without_one(self):
        with credential_route() as route, lane(env := sealing(NO_OVERRIDES_LANE, route.endpoint)) as provider:
            provider.seal_deployed_credential("openai/gpt-4o")

        assert [r.body for r in route.requests if r.method == "POST"] == [
            {"target": "openai", "api_key": env["PLATFORM_LM_KEY"]}
        ]

    def test_a_refused_seal_fails_the_test_that_deploys(self):
        """A seal the platform refused leaves the previous run's expired token on file, so
        the test must stop here rather than deploy and read as a bad provider."""
        with credential_route(status=403) as route, lane(sealing(WASM_LANE, route.endpoint)) as provider:
            with pytest.raises(RuntimeError, match="403"):
                provider.seal_deployed_credential("bedrock/us.amazon.nova-micro-v1:0")


class TestTheWasmLaneNamesAModelForEveryRole:
    """A lane that aims the deployed side at one surface owes every role an id published on
    it. A role it forgets does not fail loudly: it falls through to whatever default the
    calling test passed, so the run proceeds against a model the lane never chose — and the
    first sign of it is a refusal from inside a deployed program, attributed to the model
    rather than to the variable nobody set."""

    def test_no_deployed_role_falls_back_to_a_callers_default(self):
        with lane(WASM_LANE) as provider:
            forgotten = [
                role for role in provider._ROLE_ENV if provider.deployed_model(role, CALLER_DEFAULT) == CALLER_DEFAULT
            ]
            assert not forgotten, (
                f"the wasm lane names no deployed model for {forgotten}, so a test using "
                f"that role gets the caller's default and the credential it resolves"
            )

    def test_every_deployed_model_is_published_on_the_surface_the_lane_points_at(self):
        """Bedrock's OpenAI-compatible surface publishes only `openai.*`; its native
        Converse surface serves the whole catalogue. So the base and the ids have to agree,
        and nothing but this checks that they do.

        It has something to check only when the lane names the COMPATIBILITY surface, which
        the lane above does not — the whole catalogue needs no narrowing. So it skips rather
        than returning: a guard that reports green while asserting nothing is the failure
        this file exists to catch, and `-rs` in the stress lanes prints the reason, which is
        this module's convention for a check that did not run.

        Worth keeping despite that: it is what catches a base repointed at the
        compatibility surface without the ids moving with it.
        """
        with lane(WASM_LANE) as provider:
            base = provider.DEPLOYED_API_BASE or ""
            if "/openai" not in base:
                pytest.skip(
                    f"the lane points at Bedrock's native Converse surface ({base!r}), which serves the "
                    "whole catalogue, so there is no `openai.*`-only narrowing for the ids to satisfy"
                )
            wrong = {
                role: provider.deployed_model(role, CALLER_DEFAULT)
                for role in provider._ROLE_ENV
                if "openai." not in provider.deployed_model(role, CALLER_DEFAULT)
            }
            assert not wrong, f"{base} serves only `openai.*` models, but the lane asks for {wrong}"

    def test_every_deployed_prefix_is_one_the_broker_strips(self):
        """The other half of the prefix choice: the broker puts an UNKNOWN prefix on the wire.

        `wire_model` strips a prefix it knows and passes anything else through verbatim, so an
        invented prefix — the obvious way to mint a fresh credential row — would ask Bedrock
        for `made_up/us.anthropic.…` and fail as a missing model.
        """
        with lane(WASM_LANE) as provider:
            unknown = {
                role: model
                for role in provider._ROLE_ENV
                if (model := provider.deployed_model(role, CALLER_DEFAULT)).split("/", 1)[0]
                not in BROKER_KNOWN_PREFIXES
            }
            assert not unknown, f"the broker strips no prefix for {unknown}, so it reaches the provider attached"

    def test_stress_and_capable_are_different_slots(self):
        with lane(WASM_LANE) as provider:
            tiny = provider.deployed_model("stress", CALLER_DEFAULT)
            capable = provider.deployed_model("capable", CALLER_DEFAULT)
            assert tiny != capable, (
                "the committee's tiny student and the model that must hold a multi-turn "
                "protocol cannot be one value; a lane that sets one variable for both "
                "gives one of its tests the wrong model"
            )

    def test_every_role_has_both_an_in_process_and_a_deployed_variable(self):
        """The two tables are derived from one list, so a role added to only one side is
        the failure this asserts against."""
        with lane(NO_OVERRIDES_LANE) as provider:
            assert set(provider._ROLE_ENV) == set(provider._DEPLOYED_ROLE_ENV)
            for role in provider._ROLE_ENV:
                assert provider._DEPLOYED_ROLE_ENV[role] == f"PLATFORM_DEPLOYED_{role.upper()}_MODEL"
                assert provider.model(role, CALLER_DEFAULT) == CALLER_DEFAULT
                assert provider.deployed_model(role, CALLER_DEFAULT) == CALLER_DEFAULT
