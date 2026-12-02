"""CMP-313: server-owned eval-run + example id minting.

Mirrors the optimization-start contract. ``on_evaluate_start`` POSTs a
``running`` header synchronously and adopts the server-assigned ``eval_run_id``;
``on_evaluate_end`` PATCHes the completion; the SDK no longer sends
``example_id`` (the server mints it on ingest).
"""

import httpx
import pytest

from tests._exporter_helpers import decode_body, send_now

pytest.importorskip("dspy")

from cmpnd.configuration import Config  # noqa: E402
from cmpnd.exporter import BatchExporter  # noqa: E402
from cmpnd.models import EvalExampleBuilder, EvalRunBuilder  # noqa: E402


def _config() -> Config:
    return Config(api_key="test", endpoint="http://localhost:9999")


def test_export_eval_start_is_synchronous_and_returns_server_id():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["body"] = decode_body(request)
        return httpx.Response(200, json={"eval_run_id": "ev_SERVERMINTED"})

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
    eval_run = EvalRunBuilder(module_class="P", metric_name="m")

    assigned = exporter.export_eval_start(eval_run)

    assert assigned == "ev_SERVERMINTED"
    assert captured["method"] == "POST"
    assert captured["path"] == "/api/v1/evals"
    # SDK sends the sentinel + a "running" header, never a pre-formatted id.
    assert captured["body"]["eval_run_id"] == "new"
    assert captured["body"]["status"] == "running"


def test_eval_completion_patches_the_run_path():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))

    send_now(exporter, "_send_eval_runs", [{"eval_run_id": "ev_SERVERMINTED", "examples": []}])

    assert captured["method"] == "PATCH"
    assert captured["path"] == "/api/v1/evals/ev_SERVERMINTED"


def test_example_payload_carries_no_example_id():
    ex = EvalExampleBuilder(eval_run_id="ev_X", example_index=0)
    payload = ex.to_api_dict()
    assert "example_id" not in payload
    assert payload["eval_run_id"] == "ev_X"


def test_eval_start_fails_loud_after_retries():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
    eval_run = EvalRunBuilder(module_class="P")

    with pytest.raises(RuntimeError):
        exporter.export_eval_start(eval_run)
