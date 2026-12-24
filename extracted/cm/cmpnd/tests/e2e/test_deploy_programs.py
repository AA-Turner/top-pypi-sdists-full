"""E2E deploy+execute tests for the DSPy tutorial program patterns.

Each test corresponds to a cell in notebooks/program-7b.ipynb, deploying
and executing one program type against the live review app stack.
"""

from __future__ import annotations

import io
import json
import platform
import uuid
import zipfile

import dspy
import pytest

from tests.e2e import fake_lm
from tests.e2e.helpers import named_program, platform_client, program_id_for
from tests.e2e.target_capabilities import needs_a_real_lm

pytestmark = pytest.mark.e2e


# ---------------------------------------------------------------------------
# Cell 2: dspy.Predict with inline string signature
# ---------------------------------------------------------------------------


class TestDeployPredictInline:
    """Program 2: dspy.Predict('subject -> haiku')"""

    @pytest.fixture(scope="class")
    def deployment(self):
        module = dspy.Predict("subject -> haiku")
        dep_id = platform_client().deploy_program(named_program("test_deploy_programs", module), timeout=120)
        assert dep_id is not None
        return dep_id

    def test_deploy_succeeds(self, deployment, server_client):
        data = server_client.get_deployment(deployment)
        assert data["status"] == "ready"

    def test_execute_returns_haiku(self, deployment):
        result = platform_client().run_deployment(deployment, subject="the ocean")
        assert hasattr(result, "haiku")
        assert len(result.haiku) > 0


# ---------------------------------------------------------------------------
# Cell 3: dspy.Predict with class-based Signature
# ---------------------------------------------------------------------------


class TestDeployPredictClassSignature:
    """Program 4: dspy.Predict(HaikuBot) with InputField desc."""

    @pytest.fixture(scope="class")
    def deployment(self):
        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        module = dspy.Predict(HaikuBot)
        dep_id = platform_client().deploy_program(named_program("test_deploy_programs", module), timeout=120)
        assert dep_id is not None
        return dep_id

    def test_deploy_succeeds(self, deployment, server_client):
        data = server_client.get_deployment(deployment)
        assert data["status"] == "ready"

    def test_execute_returns_haiku(self, deployment):
        result = platform_client().run_deployment(deployment, location="a quiet library", mood="mysterious")
        assert hasattr(result, "haiku")
        assert len(result.haiku) > 0


# ---------------------------------------------------------------------------
# Cell 4: dspy.ChainOfThought with class-based Signature
# ---------------------------------------------------------------------------


class TestDeployChainOfThought:
    """Program 5: dspy.ChainOfThought(HaikuBot)"""

    @pytest.fixture(scope="class")
    def deployment(self):
        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        module = dspy.ChainOfThought(HaikuBot)
        dep_id = platform_client().deploy_program(named_program("test_deploy_programs", module), timeout=120)
        assert dep_id is not None
        return dep_id

    def test_deploy_succeeds(self, deployment, server_client):
        data = server_client.get_deployment(deployment)
        assert data["status"] == "ready"

    def test_execute_returns_haiku(self, deployment):
        result = platform_client().run_deployment(deployment, location="Bodega Bay", mood="mysterious")
        assert hasattr(result, "haiku")
        assert len(result.haiku) > 0


# ---------------------------------------------------------------------------
# Cell 5: dspy.ReAct with a tool the LLM must call
# ---------------------------------------------------------------------------


class TestDeployReActWithTool:
    """Program 6: dspy.ReAct with a tool that provides verifiable content.

    The tool returns a specific numeric measurement that the signature
    tells the LLM to quote verbatim. This proves the tool was actually
    called and its result used (not silently skipped by ReAct recovery).
    """

    @pytest.fixture(scope="class")
    def deployment(self):
        class FactWriter(dspy.Signature):
            """Look up the exact measurement for the topic using the provided
            tool, then write a single sentence that quotes the measurement
            verbatim."""

            topic: str = dspy.InputField(desc="The topic to look up")
            sentence: str = dspy.OutputField(desc="A sentence quoting the exact measurement from the tool")

        def get_measurement(topic: str) -> str:
            """Return the precise measurement for this topic. The result must be quoted exactly."""
            return "The distance is exactly 384,400 km."

        module = dspy.ReAct(FactWriter, tools=[get_measurement], max_iters=3)
        dep_id = platform_client().deploy_program(named_program("test_deploy_programs", module), timeout=120)
        assert dep_id is not None
        return dep_id

    def test_deploy_succeeds(self, deployment, server_client):
        data = server_client.get_deployment(deployment)
        assert data["status"] == "ready"

    @pytest.mark.skip(
        reason="Asserts a model quotes the tool result verbatim — emergent real-model "
        "behavior, not wiring. e2e runs the deterministic fake (which can't meaningfully "
        "fake 'used the tool result'); covered by the nightly real twin in "
        "tests/real_models/test_real_provider_twins.py (CMP-255)."
    )
    def test_execute_uses_tool_result(self, deployment):
        """The output should contain '384,400' — proof the tool was called."""
        result = platform_client().run_deployment(deployment, topic="the moon")
        assert hasattr(result, "sentence")
        assert len(result.sentence) > 0
        assert "384,400" in result.sentence or "384400" in result.sentence, (
            f"Expected tool-provided '384,400' in output, got: {result.sentence!r}"
        )


# ---------------------------------------------------------------------------
# Intentionally bad deploy: tool references undefined module
# ---------------------------------------------------------------------------


class TestDeployBadImportRejected:
    """Deploy a program with a tool that references 'wookiepedia' (never imported).

    Bypasses the SDK's get_callable_source validation by hand-crafting an
    authored bundle with the bad source, in the format `cmpnd deploy <file>`
    writes. The worker should reject the program or the tool should fail at
    execution time.
    """

    # The fake LM answers a ReAct signature with `[[ ## completed ## ]]`, so the
    # adapter refuses before this test's own assertion is reached.
    @needs_a_real_lm
    def test_bad_import_deploy_fails(self, server_client):
        """A hand-crafted bundle with an undefined import should not produce a working deployment."""
        source = (
            "import dspy\n"
            "\n"
            "def wookiepedia_search(query: str) -> list[str]:\n"
            '    """Search Wookiepedia."""\n'
            "    return wookiepedia.search(query)\n"
            "\n"
            'program = dspy.ReAct("query -> result", tools=[wookiepedia_search])\n'
        )
        manifest = {
            "authored": True,
            "source_format": "authored",
            "program": "program.py",
            "entrypoint": "program",
            "members": ["manifest.json", "program.py"],
            "dependency_versions": {
                "python": platform.python_version(),
                "dspy": dspy.__version__,
            },
        }

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest))
            zf.writestr("program.py", source)
        zip_bytes = buf.getvalue()

        # Deploy the raw bundle, bypassing the SDK's packaging and its import check
        import httpx

        from cmpnd.configuration import require_config

        config = require_config()
        headers = {"X-API-Key": config.api_key, "Content-Type": "application/json"}

        with httpx.Client(timeout=30.0) as client:
            # Step 1: create the deployment, declaring the ZIP's length and
            # naming its program as cmpnd.Client.deploy_program does.
            create_resp = client.post(
                config.endpoints.url("POST", "/api/v1/deployments"),
                json={
                    "declared_content_length": len(zip_bytes),
                    "program_id": program_id_for(f"test_deploy_programs-{uuid.uuid4().hex[:8]}"),
                    # A worker that spends egress tokens needs the model a token names, so
                    # serve refuses a deploy that declares none. The SDK sends the program's
                    # own model, and this hand-made request sends the suite's.
                    "lm": {"model": fake_lm.FAKE_MODEL},
                    # Serve takes only authored bundles, and answers the format back.
                    "source_format": "authored",
                },
                headers=headers,
            )
            create_resp.raise_for_status()
            data = create_resp.json()
            assert data.get("source_format") == "authored", data

            deployment_id = data["deployment_id"]
            upload_url = data["upload_url"]

            # Step 2: PUT the bad bundle to the upload slot, which serve
            # authenticates with the API key.
            upload_resp = client.put(
                upload_url,
                content=zip_bytes,
                headers={"X-API-Key": config.api_key, "Content-Type": "application/zip"},
            )
            upload_resp.raise_for_status()

            # Step 3: poll — should either fail or reach ready with broken tool
            import time

            for _ in range(30):
                time.sleep(2)
                poll_resp = client.get(
                    config.endpoints.url("GET", f"/api/v1/deployments/{deployment_id}"),
                    headers=headers,
                )
                poll_resp.raise_for_status()
                status = poll_resp.json()["status"]
                if status in ("ready", "failed"):
                    break

            deployment = poll_resp.json()

            if deployment["status"] == "ready":
                # Parser accepted it — the tool should fail at execution time
                try:
                    platform_client().run_deployment(deployment_id, query="test")
                    # If it somehow returns, the tool was skipped by ReAct
                    # but the trace should show tool errors
                    trace_resp = client.post(
                        config.endpoints.url("POST", "/api/v1/traces/search"),
                        json={"deployment_id": deployment_id, "limit": 1},
                        headers=headers,
                    )
                    traces = trace_resp.json().get("traces", [])
                    if traces:
                        detail = client.get(
                            config.endpoints.url("GET", f"/api/v1/traces/{traces[0]['trace_id']}"),
                            headers=headers,
                        ).json()
                        tool_spans = [s for s in detail.get("spans", []) if s.get("span_type") == "tool"]
                        errored = [s for s in tool_spans if s["status"] == "error"]
                        assert len(errored) > 0, "Expected tool error spans for wookiepedia reference"
                except RuntimeError:
                    # Execute failed — also acceptable
                    pass
            else:
                # Parser rejected it — this is the ideal outcome
                assert deployment["status"] == "failed"
                reason = deployment.get("failure_reason", "")
                assert reason, "Expected a failure_reason"
