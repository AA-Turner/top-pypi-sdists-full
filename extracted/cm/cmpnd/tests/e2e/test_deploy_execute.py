"""E2E tests for deploy + execute flow through Rails to AWS Lambda.

Deploys a simple DSPy Predict module once per session, then exercises
the execute endpoint, OpenAPI spec, and (when RAILS_HOST is set) trace
verification.
"""

from __future__ import annotations

import os
import time
import uuid

import dspy
import pytest
import yaml

import cmpnd
from cmpnd_ingest.endpoints import Endpoints
from tests.e2e.conftest import CMPND_E2E_API_KEY, E2E_ENDPOINT, spans_ready
from tests.e2e.helpers import named_program, platform_client, poll_until, program_id_for
from tests.e2e.target_capabilities import needs_a_real_lm

pytestmark = pytest.mark.e2e

# ---------------------------------------------------------------------------
# Skip markers
# ---------------------------------------------------------------------------

traces_available = pytest.mark.skipif(
    not os.getenv("RAILS_HOST"),
    reason="Lambda cannot reach localhost — set RAILS_HOST for trace tests",
)

# ---------------------------------------------------------------------------
# Session-scoped deployment fixture — deploy once, reuse across all tests
# ---------------------------------------------------------------------------

_SIGNATURE = "question -> answer"


@pytest.fixture(scope="session")
def program():
    """A simple Predict module under a fresh program name."""
    return named_program("test_deploy_execute", dspy.Predict(_SIGNATURE))


@pytest.fixture(scope="session")
def program_id(program):
    """The program the shared deployment names, and the key its traces are searched by.

    Made before the deploy, so the deploy finds the program by its name.
    """
    return program_id_for(program.name)


@pytest.fixture(scope="session")
def deployment_id(program, program_id):
    """Deploy the program under its name and return the deployment_id."""
    dep_id = platform_client().deploy_program(program, timeout=120)
    assert dep_id is not None
    return dep_id


# ---------------------------------------------------------------------------
# Deploy tests
# ---------------------------------------------------------------------------


class TestDeploy:
    def test_deploy_returns_deployed_program(self, deployment_id):
        assert isinstance(deployment_id, cmpnd.DeployedProgram)
        assert len(str(deployment_id)) > 0

    def test_deployment_status_is_ready(self, server_client, deployment_id):
        data = server_client.get_deployment(deployment_id)
        assert data["status"] == "ready"

    def test_deployment_has_litellm_model(self, server_client, deployment_id):
        data = server_client.get_deployment(deployment_id)
        assert data["litellm_model"] is not None
        assert "/" in data["litellm_model"]  # e.g. "groq/llama-3.1-8b-instant"


# ---------------------------------------------------------------------------
# Execute tests
# ---------------------------------------------------------------------------


class TestDeployCarriesState:
    """CMP-289: the served artifact must carry the optimized program *state*.
    The executor fake echoes the last demo's output values when the prompt
    carries demos, so a served execution reveals whether demos survived the
    deploy round trip — without a real LM. Demos dropped (the regression) →
    the served prompt has no demo turn → the fake returns "fake"."""

    def test_deploy_carries_demos(self):
        from dspy.primitives.prediction import Prediction

        module = dspy.ChainOfThought("message -> action")
        module.predict.demos = [
            dspy.Example(message="buy crypto now", reasoning="spam link", action="delete").with_inputs("message")
        ]
        dep = platform_client().deploy_program(named_program("test_deploy_execute", module), timeout=120)

        result = platform_client().run_deployment(dep, message="buy crypto now")
        assert isinstance(result, Prediction)
        assert result.action == "delete", (
            f"served program lost its demo: action={getattr(result, 'action', None)!r} (expected 'delete')"
        )


class TestExecute:
    def test_execute_returns_prediction(self, deployment_id):
        from dspy.primitives.prediction import Prediction

        result = platform_client().run_deployment(deployment_id, question="What is 2+2? Answer with just the number.")
        assert isinstance(result, Prediction)
        assert hasattr(result, "answer")
        assert len(result.answer) > 0

    def test_a_run_returns_a_prediction(self, deployment_id):
        from dspy.primitives.prediction import Prediction

        result = platform_client().run_deployment(deployment_id, question="What is 3+1? Answer with just the number.")
        assert isinstance(result, Prediction)
        assert hasattr(result, "answer")

    def test_execute_output_has_no_internal_fields(self, deployment_id):
        result = platform_client().run_deployment(deployment_id, question="What is 3+1?")
        assert not hasattr(result, "llm_api_key")
        assert not hasattr(result, "llm_api_host")
        assert not hasattr(result, "cmpnd_api_url")

    def test_execute_not_ready_raises(self, server_client):
        """Executing against a nonexistent deployment raises RuntimeError."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        with pytest.raises(Exception):
            platform_client().run_deployment(fake_id, question="test")


class TestBackgroundRun:
    """A run the caller submits and comes back for, which ``run_deployment`` never does."""

    def test_a_submitted_run_settles_and_is_read_back(self, deployment_id):
        client = platform_client()
        run_id = client.submit_deployment_run(deployment_id, {"question": "What is 2+2?"})["deployment_run_id"]

        settled = client.wait_deployment_run(run_id, timeout=120)
        assert settled["status"] == "completed", settled

        header = client.get_deployment_run(run_id)
        assert (header["status"], header["deployment_id"]) == ("completed", str(deployment_id))
        assert client.get_deployment_run_result(run_id)["output"]["answer"]
        listed = client.list_deployment_runs(deployment_id)["deployment_runs"]
        assert run_id in {run["deployment_run_id"] for run in listed}


class TestDeployRefused:
    def test_a_provider_the_organization_does_not_have_is_refused_by_name(self, program):
        """``get_provider`` catches a wrong name before the deploy. This provider skips
        that lookup, as one an owner removed after it would, so serve refuses the deploy
        and the client shows serve's message."""
        missing = cmpnd.Provider.for_testing(f"e2e-missing-{uuid.uuid4().hex[:12]}")
        with pytest.raises(RuntimeError) as refused:
            platform_client().deploy_program(program, provider=missing, timeout=120)
        assert "HTTP 422" in str(refused.value)
        assert missing.name in str(refused.value)


# ---------------------------------------------------------------------------
# OpenAPI spec tests
# ---------------------------------------------------------------------------


class TestOpenAPISpec:
    @pytest.fixture(scope="class")
    def openapi_spec(self, server_client, deployment_id):
        raw = server_client.get_deployment_openapi(deployment_id)
        return yaml.safe_load(raw)

    def test_openapi_is_valid_yaml(self, openapi_spec):
        assert isinstance(openapi_spec, dict)
        assert openapi_spec.get("openapi") == "3.1.0"

    def test_openapi_server_is_the_platforms_api_address(self, openapi_spec):
        """A deployment's spec names the address the platform states for its API, which
        is the configured endpoint only where one address serves every role."""
        servers = openapi_spec.get("servers", [])
        assert len(servers) >= 1
        api = Endpoints(E2E_ENDPOINT, CMPND_E2E_API_KEY).addresses().api
        assert servers[0]["url"].startswith(api)

    def test_openapi_has_post_path(self, openapi_spec):
        paths = openapi_spec.get("paths", {})
        post_ops = [(path, methods["post"]) for path, methods in paths.items() if "post" in methods]
        assert len(post_ops) >= 1

    def test_openapi_request_schema_has_question(self, openapi_spec):
        paths = openapi_spec.get("paths", {})
        for _path, methods in paths.items():
            if "post" not in methods:
                continue
            schema = methods["post"]["requestBody"]["content"]["application/json"]["schema"]
            assert "question" in schema.get("properties", {}), "question field missing from request schema"
            assert "question" in schema.get("required", []), "question not in required fields"

    def test_openapi_no_internal_fields_in_properties(self, openapi_spec):
        # `lms` is the sharpest of these: the worker declares it REQUIRED, so a spec that
        # kept it would tell a caller to send the LM bindings — serve's to resolve, and
        # carrying live credentials.
        internal = {"lms", "llm_api_key", "llm_api_host", "cmpnd_api_url"}
        paths = openapi_spec.get("paths", {})
        for _path, methods in paths.items():
            if "post" not in methods:
                continue
            schema = methods["post"]["requestBody"]["content"]["application/json"]["schema"]
            props = set(schema.get("properties", {}).keys())
            leaked = props & internal
            assert not leaked, f"Internal fields in properties: {leaked}"

    def test_openapi_no_internal_fields_in_required(self, openapi_spec):
        # `lms` is the sharpest of these: the worker declares it REQUIRED, so a spec that
        # kept it would tell a caller to send the LM bindings — serve's to resolve, and
        # carrying live credentials.
        internal = {"lms", "llm_api_key", "llm_api_host", "cmpnd_api_url"}
        paths = openapi_spec.get("paths", {})
        for _path, methods in paths.items():
            if "post" not in methods:
                continue
            schema = methods["post"]["requestBody"]["content"]["application/json"]["schema"]
            required = set(schema.get("required", []))
            leaked = required & internal
            assert not leaked, f"Internal fields in required: {leaked}"

    # The spec's output schema comes from a real execution, which the fake LM
    # does not complete for this program.
    @needs_a_real_lm
    def test_openapi_response_schema_has_answer(self, openapi_spec):
        paths = openapi_spec.get("paths", {})
        for _path, methods in paths.items():
            if "post" not in methods:
                continue
            resp_schema = methods["post"]["responses"]["200"]["content"]["application/json"]["schema"]
            # The response wraps program outputs in an "output" object alongside
            # "stats" and "traces" — check for "answer" inside output.properties.
            output_schema = resp_schema.get("properties", {}).get("output", {})
            assert "answer" in output_schema.get("properties", {}), "answer field missing from response output schema"


# ---------------------------------------------------------------------------
# Trace verification (requires Lambda -> Rails connectivity)
# ---------------------------------------------------------------------------


# How long a second export gets to appear behind the first one. Only the
# exact-count assertions pay it, and only once their trace is already visible.
_SETTLE_S = 5.0


def _search_traces_since(server_client, before: float, **filters):
    """A zero-argument search for traces matching ``filters``, newer than ``before``."""
    start_from = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(before))

    def _search() -> list[dict]:
        return server_client.search_traces(start_time_from=start_from, **filters).get("traces", [])

    return _search


def _traces_since(server_client, before: float, **filters) -> list[dict]:
    """Traces matching ``filters`` and newer than ``before``, polled to a deadline.

    The executor exports a trace back to the server *after* ``run_deployment()`` has
    already returned to the caller, so trace visibility trails the call by
    however long that export plus ingest takes — a duration no constant can be
    picked for, since it moves with backend load. Poll until the trace shows up
    (CMP-843). Returns the empty list on timeout so the caller's assertion, not
    this helper, reports the failure.
    """
    return poll_until(_search_traces_since(server_client, before, **filters), timeout=60.0, interval=3.0)


def _settled_traces_since(server_client, before: float, **filters) -> list[dict]:
    """The same, re-read once after a settle window, for exact-count assertions.

    ``len(traces) == 1`` is not a claim that a trace arrived — it is a claim
    that a *second* one did not, which is how these tests catch an exporter
    that double-exports or a deployment filter that bleeds. Returning on the
    first visible row would let a duplicate still in flight land behind the
    assertion, so once the set is non-empty give a straggler a fixed window to
    show up and assert on what the second read sees.
    """
    traces = _traces_since(server_client, before, **filters)
    if not traces:
        return traces
    time.sleep(_SETTLE_S)
    return _search_traces_since(server_client, before, **filters)()


class TestExecutionTraces:
    @traces_available
    def test_execute_trace_arrives(self, server_client, deployment_id, program_id):
        """After execute, a trace attributed to the deployment's program should appear."""
        before = time.time()

        platform_client().run_deployment(deployment_id, question="What is 7+3?")

        traces = _traces_since(server_client, before, program_id=program_id)
        assert len(traces) >= 1, f"Expected at least 1 trace, got {len(traces)}"

    @traces_available
    def test_execute_trace_has_spans(self, server_client, deployment_id, program_id):
        """Execution trace should contain module and lm_call spans."""
        before = time.time()

        platform_client().run_deployment(deployment_id, question="What is 5+5?")

        traces = _traces_since(server_client, before, program_id=program_id)
        assert len(traces) >= 1

        trace_id = traces[0]["trace_id"]
        data = server_client.get_trace(trace_id, ready=spans_ready({"lm_call": 1}))
        spans = data.get("spans", [])
        span_types = {s.get("span_type") for s in spans}

        assert "lm_call" in span_types, f"Expected lm_call span, got types: {span_types}"

    @traces_available
    def test_execute_trace_has_token_counts(self, server_client, deployment_id, program_id):
        """Execution trace should have positive token counts."""
        before = time.time()

        platform_client().run_deployment(deployment_id, question="What is 4*4?")

        traces = _traces_since(server_client, before, program_id=program_id)
        assert len(traces) >= 1

        trace = traces[0]
        assert trace.get("total_tokens", 0) > 0, "Expected positive total_tokens"

    @traces_available
    def test_execute_trace_status_ok(self, server_client, deployment_id, program_id):
        """Execution trace should have status 'ok'."""
        before = time.time()

        platform_client().run_deployment(deployment_id, question="What is 1+1?")

        traces = _traces_since(server_client, before, program_id=program_id)
        assert len(traces) >= 1
        assert traces[0].get("status") == "ok"

    # -----------------------------------------------------------------------
    # Traces stamped with deployment_id round-trip through Rails.
    #
    # The program-keyed tests above are content with `>= 1` because every
    # execute against the shared deployment lands under its program. The
    # deployment_id is the per-row join key those tests can't assert on — these can.
    # -----------------------------------------------------------------------

    @traces_available
    def test_execute_trace_carries_deployment_id(self, server_client, deployment_id):
        """A single execute against a fresh deployment produces exactly one
        trace stamped with that deployment's id."""
        # Use a dedicated deployment so we can assert == 1 (not >= 1).
        # The shared session-scoped `deployment_id` fixture is reused by every
        # other test in this class, so it accumulates traces.
        module = dspy.Predict(_SIGNATURE)
        local_dep_id = platform_client().deploy_program(named_program("test_deploy_execute", module), timeout=120)

        before = time.time()
        platform_client().run_deployment(local_dep_id, question="What is 6+1?")

        traces = _settled_traces_since(server_client, before, deployment_id=local_dep_id)
        assert len(traces) == 1, f"expected exactly 1 trace stamped with deployment_id, got {len(traces)}: {traces!r}"
        assert traces[0].get("deployment_id") == local_dep_id, (
            f"trace deployment_id mismatch: {traces[0].get('deployment_id')!r} vs {local_dep_id!r}"
        )

    @traces_available
    def test_execute_trace_deployment_id_distinguishes_deployments(self, server_client):
        """Two deployments of the same module → two distinct deployment_ids;
        traces from each are returned only by their own filter, even though
        they share program_signature_hash. This is the regression that would
        catch a `_LambdaExporter` that forgets to stamp."""
        module_a = dspy.Predict(_SIGNATURE)
        module_b = dspy.Predict(_SIGNATURE)
        dep_a = platform_client().deploy_program(named_program("test_deploy_execute", module_a), timeout=120)
        dep_b = platform_client().deploy_program(named_program("test_deploy_execute", module_b), timeout=120)
        assert dep_a != dep_b

        before = time.time()
        platform_client().run_deployment(dep_a, question="What is 2+2?")
        platform_client().run_deployment(dep_b, question="What is 9-3?")

        traces_a = _settled_traces_since(server_client, before, deployment_id=dep_a)
        traces_b = _settled_traces_since(server_client, before, deployment_id=dep_b)

        assert len(traces_a) == 1, f"expected exactly 1 trace for dep_a, got {len(traces_a)}: {traces_a!r}"
        assert len(traces_b) == 1, f"expected exactly 1 trace for dep_b, got {len(traces_b)}: {traces_b!r}"
        assert traces_a[0]["deployment_id"] == dep_a
        assert traces_b[0]["deployment_id"] == dep_b
        assert traces_a[0]["trace_id"] != traces_b[0]["trace_id"], "deployment_id filter is bleeding across deployments"

    @traces_available
    def test_execute_metadata_and_tags_reach_the_trace(self, server_client):
        """CMP-292: metadata/tags passed to execute ride through the proxy and
        the executor merges them onto the served root trace. Search omits
        metadata (the CMP-290 gap), so read the full trace by id to assert."""
        module = dspy.Predict(_SIGNATURE)
        local_dep_id = platform_client().deploy_program(named_program("test_deploy_execute", module), timeout=120)

        before = time.time()
        platform_client().run_deployment(
            local_dep_id,
            question="What is 8+1?",
            metadata={"discord.message_id": "msg-292"},
            tags={"channel": "general"},
        )

        traces = _settled_traces_since(server_client, before, deployment_id=local_dep_id)
        assert len(traces) == 1, f"expected exactly 1 trace, got {len(traces)}: {traces!r}"

        trace = server_client.get_trace(traces[0]["trace_id"])
        assert trace.get("metadata", {}).get("discord.message_id") == "msg-292", (
            f"metadata did not reach the served trace: {trace.get('metadata')!r}"
        )
        assert trace.get("tags", {}).get("channel") == "general", (
            f"tags did not reach the served trace: {trace.get('tags')!r}"
        )
