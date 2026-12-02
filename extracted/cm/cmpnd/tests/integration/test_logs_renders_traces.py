"""Cross-stack test that `cmpnd logs <id>` renders the real per-deployment
trace count served by the gap-2.5 trace-search filter.

This rounds out the un-happy-path integration suite by covering the *CLI
rendering* end of the same chain: `_LambdaExporter` stamps traces with the
deployment_id, cmpnd-serve persists them, the trace-search API filters on
deployment_id, and `cmd_logs` consumes that endpoint.

Skipped when:
  - bin/dev or the stub is down (see conftest fixtures), or
  - the stub isn't running with STUB_RUN_PARSER=1, or
  - no Groq provider key is configured for the cli-dev org (so the real LLM
    call inside `client.run_deployment()` would 422 with ProviderKeyMissing), or
  - RAILS_HOST is unset (Lambda exporter has nowhere to POST traces back to;
    on the local stub this still resolves because the executor handler runs
    in-process, but `_observe()` skips trace export when cmpnd_api_url is
    None — so RAILS_HOST is required for the round-trip to succeed).
"""

from __future__ import annotations

import os
import time

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient

from .conftest import upload_deploy_zip

pytestmark = [pytest.mark.integration]


def _create_and_upload_real_module(serve: httpx.Client, stub_url: str) -> str:
    """Deploy a real dspy.Predict module through serve and the stub. Returns
    the deployment id once status reaches `ready`. Skips on parser failure."""
    import dspy

    from cmpnd.field_types import describe_signature
    from cmpnd.packaging import _get_module_signature, _signature_to_string, generate_source_zip
    from tests._identity_helpers import program_hash_for_sig

    module = dspy.Predict("question -> answer")
    sig = _get_module_signature(module)
    body = {
        "program_signature_hash": program_hash_for_sig(sig),
        "signature_name": _signature_to_string(sig),
        "module_class": type(module).__name__,
        "input_fields": list(sig.input_fields.keys()),
        "output_fields": list(sig.output_fields.keys()),
        "input_field_types": [field.annotation for field in describe_signature(sig).inputs],
        "output_field_types": [field.annotation for field in describe_signature(sig).outputs],
        # Declare the program's own LM, because the dspy.Predict module above
        # has none attached. On a worker that spends egress tokens, serve
        # refuses a deployment that declares no model ("lm.model is required").
        # A deploy carries no key: the run spends the org's default
        # credential, or the operator's own key on a serve with no credential service.
        "lm": {"model": os.environ.get("CMPND_SMOKE_LM_MODEL", "openai/stub")},
    }
    resp = serve.post("/api/v1/deployments", json=body)
    resp.raise_for_status()
    created = resp.json()
    deployment_id = created["deployment_id"]

    # PUT the real source ZIP to the slot the create response names.
    zip_bytes = generate_source_zip(module, None)
    upload_deploy_zip(created, zip_bytes)

    # Poll until ready or failed.
    deadline = time.time() + 60.0
    while time.time() < deadline:
        r = serve.get(f"/api/v1/deployments/{deployment_id}")
        r.raise_for_status()
        d = r.json()
        if d["status"] == "ready":
            return deployment_id
        if d["status"] == "failed":
            pytest.skip(f"deploy parser failed unexpectedly: {d.get('failure_reason')!r}")
        time.sleep(0.5)
    pytest.fail(f"deployment {deployment_id} did not reach ready in 60s")


class TestLogsRendersTraces:
    def test_logs_shows_one_trace_after_one_execute(
        self,
        rails_client: httpx.Client,
        parser_running: None,
        capsys: pytest.CaptureFixture,
    ) -> None:
        if not os.environ.get("RAILS_HOST"):
            pytest.skip("RAILS_HOST required so the stub's _LambdaExporter can post traces back")

        import cmpnd

        api_key = os.environ["CMPND_API_KEY"]
        endpoint = os.environ.get("CMPND_ENDPOINT", "http://localhost:3000")
        client = cmpnd.Client(api_key=api_key, endpoint=endpoint, project_tags=["integration-tests"])

        deployment_id = _create_and_upload_real_module(rails_client, "http://localhost:9292")

        # Real execute against the stub. Skip cleanly if the org has no provider
        # key configured — that's a setup gap, not a test failure.
        try:
            client.run_deployment(deployment_id, question="What is 2+2?")
        except Exception as exc:
            msg = str(exc)
            if "ProviderKeyMissing" in msg or "provider" in msg.lower() or "lm.model" in msg.lower() or "422" in msg:
                pytest.skip(f"deployment has no LM/provider configured: {exc}")
            raise

        # _LambdaExporter posts traces back to RAILS_HOST asynchronously. Give it
        # a moment, then query through the same channel `cmd_logs` uses.
        time.sleep(3)

        # Sanity: the trace-search API returns the deployment_id-stamped trace.
        search = rails_client.post("/api/v1/traces/search", json={"deployment_id": deployment_id})
        search.raise_for_status()
        traces = search.json().get("traces", [])
        assert len(traces) == 1, f"expected exactly 1 trace, got {len(traces)}: {traces!r}"

        # Render `cmpnd logs <id>` by calling cmd_logs in-process.
        from argparse import Namespace

        from cmpnd.cli.commands import top

        client = ApiClient(api_key=api_key, endpoint=endpoint)
        args = Namespace(id=deployment_id, json=False)

        # cmd_logs writes to stdout; capsys captures.
        capsys.readouterr()  # drain anything pending
        top.cmd_logs(client, args)
        captured = capsys.readouterr()

        out = captured.out
        # The new gap-2.5 surface: real per-deployment trace count + hint.
        assert "Traces: 1 produced" in out, f"expected 'Traces: 1 produced' in cmpnd logs output; got:\n{out}"
        short = deployment_id.replace("-", "")[:12]
        assert f"cmpnd traces list --all --deployment {short}" in out, (
            f"expected the traces-list hint in cmpnd logs output; got:\n{out}"
        )
