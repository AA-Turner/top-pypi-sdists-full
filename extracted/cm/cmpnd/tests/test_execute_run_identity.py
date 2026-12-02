"""Durable run identity stays outside program output and survives failures."""

from __future__ import annotations

import argparse
import json
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import authored, deployment, execution
from cmpnd.cli.api_client import ApiClient
from cmpnd.cli.commands import deployments, top

RUN_ID = "dr_RUNIDENTITY1"
DEPLOYMENT_ID = "d_aaaaaaaaaaaa"
# A full legacy UUID, which `cmpnd run` takes without listing deployments to resolve a prefix.
CLI_DEPLOYMENT_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"


def _run(status: str, result: object) -> dict:
    return {
        "deployment_run_id": RUN_ID,
        "deployment_id": DEPLOYMENT_ID,
        "status": status,
        "status_url": f"/api/v1/deployments/runs/{RUN_ID}",
        "result_url": f"/api/v1/deployments/runs/{RUN_ID}/result",
        "result_available": True,
        "result": result,
    }


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="test", endpoint="http://localhost:9999")


@pytest.fixture
def transport(monkeypatch):
    original_client = httpx.Client
    responses, requests = [], []

    def handler(request):
        requests.append(request)
        return responses.pop(0)

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *args, **kwargs: original_client(*args, transport=httpx.MockTransport(handler), **kwargs),
    )
    yield responses, requests


def test_execute_keeps_user_output_names(transport):
    responses, requests = transport
    output = {"answer": "hello", "output": {"nested": True}, "deployment_run_id": "program field"}
    responses.append(httpx.Response(200, json=_run("completed", {"output": output})))
    result = _client().run_deployment(DEPLOYMENT_ID, question="hello")
    assert dict(result) == output
    assert _client().deployment_run_id(result) == RUN_ID
    assert json.loads(requests[0].content) == {"inputs": {"question": "hello"}}


def test_raw_success_without_run_envelope_is_rejected(transport):
    responses, _ = transport
    responses.append(httpx.Response(200, json={"answer": "old server output"}))
    with pytest.raises(RuntimeError, match="invalid run envelope") as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().deployment_run_id(caught.value) is None


def test_cli_run_and_deploy_run_print_identity_on_stderr(transport, capsys):
    responses, _ = transport
    responses.append(httpx.Response(200, json=_run("completed", {"output": {"answer": "hello"}})))
    client = ApiClient(api_key="test", endpoint="http://localhost:9999")
    top.cmd_run(client, argparse.Namespace(id=CLI_DEPLOYMENT_ID, body='{"question":"hello"}', json=True))
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"answer": "hello"}
    assert RUN_ID in captured.err

    # After the deploy, the CLI reads the program's default tag to say how to promote the version.
    responses.append(httpx.Response(200, json={"program_id": "p_capitalqa001", "name": "capital-qa"}))
    responses.append(httpx.Response(200, json={"program_id": "p_capitalqa001", "tags": []}))
    responses.append(httpx.Response(200, json=_run("completed", {"output": {"answer": "hello"}})))
    prepared = authored.PreparedSource(bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={})
    args = argparse.Namespace(
        source="program.py",
        program_name="capital-qa",
        program_id=None,
        run='{"question":"hello"}',
        json=True,
        metadata=None,
        entrypoint="program",
        source_root=None,
        include=[],
    )
    with (
        mock.patch.object(authored, "prepare_file", autospec=True, return_value=prepared),
        mock.patch.object(
            deployment, "deploy_bundle", autospec=True, return_value=execution.DeployedProgram(CLI_DEPLOYMENT_ID)
        ),
    ):
        top.cmd_deploy(client, args)
    captured = capsys.readouterr()
    assert RUN_ID in captured.err
    assert "cmpnd programs tag capital-qa main" in captured.err
    assert json.loads(captured.out.split("\n", 1)[1]) == {"answer": "hello"}


def test_raw_deployments_run_alias_reads_same_result(transport, capsys):
    responses, _ = transport
    responses.append(httpx.Response(200, json=_run("completed", {"output": {"answer": "hello"}})))
    client = ApiClient(api_key="test", endpoint="http://localhost:9999")
    result = deployments.handle_run(client, argparse.Namespace(id=DEPLOYMENT_ID, body="{}"))
    assert result == {"answer": "hello"}
    assert RUN_ID in capsys.readouterr().err


def test_stored_error_and_null_output_keep_run_id(transport):
    responses, _ = transport
    responses.append(httpx.Response(200, json=_run("failed", {"error": {"message": "bad input"}})))
    with pytest.raises(cmpnd.RunFailed) as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert caught.value.execution_status is None
    assert not isinstance(caught.value, httpx.HTTPStatusError)

    responses.append(httpx.Response(200, json=_run("completed", {"output": None})))
    result = _client().run_deployment(DEPLOYMENT_ID)
    assert result.output is None
    assert _client().deployment_run_id(result) == RUN_ID
