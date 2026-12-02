"""A deployed program calls Bedrock through credentialed-egress's Converse translation.

A credential sealed at Bedrock's own host, with no `/openai` path, selects the Converse
protocol. Credentialed-egress then turns each chat-completions request into a Converse
request and turns Bedrock's answer back (`credentialed-egress/internal/outbound/converse.go`).
That mapping is our code. Its unit tests in `converse_test.go` check it against request and
answer shapes written from Bedrock's reference. These tests check it against Bedrock itself:

- An execute answers with the declared output field. The request was accepted, and the
  answer came back in a shape DSPy's adapter parses.
- The run's `lm_call` span carries prompt and completion tokens whose sum is the total.
  Converse names these counters `inputTokens`, `outputTokens` and `totalTokens`.
- A model id Bedrock does not know fails the execute with Bedrock's own status and reason.
  The error mapping carried the provider's answer to the caller.

The release stress lanes run this file against staging and production, which seal their
minted Bedrock token at the Converse host (`PLATFORM_DEPLOYED_LM_API_BASE`).

    PLATFORM_API_KEY=... PLATFORM_BEDROCK_KEY=... PLATFORM_ENDPOINT=... \\
    PLATFORM_DEPLOYED_LM_API_BASE=https://bedrock-runtime.us-east-1.amazonaws.com \\
        python -m pytest tests/real_models/test_bedrock_converse.py -v
"""

from __future__ import annotations

import re
import time
from typing import Any

import dspy
import httpx
import pytest

import cmpnd
from tests.e2e import helpers
from tests.real_models import _provider, _reliability

# The cheap model the stress lanes' `stress` role names, so a failure here and one there
# share a provider, a model and a protocol.
MODEL = _provider.deployed_model("stress", "bedrock/us.amazon.nova-micro-v1:0")

# A model id in Bedrock's own form that names no model, so Bedrock refuses the call.
UNKNOWN_MODEL = "bedrock/us.amazon.nova-unknown-v9:0"

pytestmark = [
    pytest.mark.forall_workers,
    _provider.requires_platform(),
    _provider.requires_a_real_model(),
    pytest.mark.skipif(
        _provider.DEPLOYED_API_BASE != _provider.BEDROCK_CONVERSE_BASE,
        reason="the deployed side's credential is not sealed at Bedrock's Converse host "
        f"({_provider.BEDROCK_CONVERSE_BASE}), so egress would not speak Converse",
    ),
]


class ShortAnswer(dspy.Signature):
    """Answer the question with a single word."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def deploy(model: str) -> str:
    """Deploy a one-predictor program on `model` under a fresh program name; return the deployment id."""
    cmpnd.configure(api_key=_provider.API_KEY or "", endpoint=_provider.ENDPOINT)
    _provider.seal_deployed_credential(model)
    with dspy.context(lm=dspy.LM(model, max_tokens=64, cache=False)):
        named = helpers.named_program("test_bedrock_converse", dspy.Predict(ShortAnswer))
        return str(helpers.platform_client().deploy_program(named, timeout=180))


@pytest.fixture(scope="module")
def platform():
    with httpx.Client(
        base_url=_provider.ENDPOINT, headers={"X-API-Key": _provider.API_KEY or ""}, timeout=30.0
    ) as client:
        yield client


def lm_call_spans(platform: httpx.Client, deployment_id: str, since: float) -> list[dict[str, Any]]:
    """The `lm_call` spans of the deployment's first trace newer than `since`, once its tokens land."""
    start = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(since))

    def read() -> list[dict[str, Any]]:
        found = platform.post("/api/v1/traces/search", json={"deployment_id": deployment_id, "start_time_from": start})
        found.raise_for_status()
        traces = found.json().get("traces", [])
        if not traces:
            return []
        detail = platform.get(f"/api/v1/traces/{traces[0]['trace_id']}")
        if detail.status_code == 404:
            return []
        detail.raise_for_status()
        spans = [s for s in detail.json().get("spans", []) if s.get("span_type") == "lm_call"]
        return spans if spans and all(s.get("total_tokens") for s in spans) else []

    return helpers.poll_until(read, timeout=90.0, interval=3.0)


def test_an_execute_answers_and_records_converse_usage(platform):
    deployment_id = deploy(MODEL)
    since = time.time()

    with _reliability.tolerate_external_outage("Bedrock Converse execute"):
        result = helpers.platform_client().run_deployment(deployment_id, question="What colour is a clear sky?")

    assert str(getattr(result, "answer", "")).strip(), f"the execute returned no answer: {result!r}"
    spans = lm_call_spans(platform, deployment_id, since)
    assert spans, f"no lm_call span with token counts arrived for deployment {deployment_id}"
    for span in spans:
        prompt, completion, total = span.get("prompt_tokens", 0), span.get("completion_tokens", 0), span["total_tokens"]
        assert prompt > 0, f"prompt_tokens is {prompt}, so Converse's inputTokens did not map"
        assert completion > 0, f"completion_tokens is {completion}, so Converse's outputTokens did not map"
        assert total == prompt + completion, f"total_tokens {total} != {prompt} + {completion}"


def test_an_unknown_model_fails_with_bedrocks_own_reason():
    deployment_id = deploy(UNKNOWN_MODEL)

    with pytest.raises(cmpnd.RunFailed) as failed:
        helpers.platform_client().run_deployment(deployment_id, question="What colour is a clear sky?")

    failure = failed.value
    assert failure.run_id, "the accepted run failure lost its run id"
    assert failure.trace_id, "the accepted run failure lost its trace id"
    reason = str(failure)
    assert re.search(r"the provider answered 4\d\d: \S", reason), (
        f"the execute failed without Bedrock's status and reason, so the Converse error mapping lost them: {reason}"
    )
