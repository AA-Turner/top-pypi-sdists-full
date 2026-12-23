"""CLI run commands keep stdout JSON and report accepted IDs on stderr."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import httpx
import pytest

from cmpnd.cli import main

DEPLOYMENT_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
RUN_ID = "dr_RUNIDENTITY1"


def _envelope(status: str, result: object = None) -> dict:
    return {
        "deployment_run_id": RUN_ID,
        "deployment_id": DEPLOYMENT_ID,
        "status": status,
        "status_url": f"/api/v1/deployments/runs/{RUN_ID}",
        "result_url": f"/api/v1/deployments/runs/{RUN_ID}/result",
        "result_available": status in {"completed", "failed"},
        "result": result,
    }


def _run_cli(monkeypatch: pytest.MonkeyPatch, args: list[str], handler):
    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *a, **kw: original(*a, transport=httpx.MockTransport(handler), **kw),
    )
    monkeypatch.setattr(sys, "argv", ["cmpnd", "--api-key", "test", "--endpoint", "https://example.test", *args])
    main()


def test_run_json_inline_prints_only_program_output(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        body = _envelope("completed", {"output": {"answer": "yes"}})
        return httpx.Response(200, json={**body, "result_state": "pending", "result_available": False}, request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, '{"question":"hi"}', "--json"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out) == {"answer": "yes"}
    assert RUN_ID in out.err
    assert [req.method for req in seen] == ["POST"]
    assert seen[0].headers["Prefer"] == "wait=5"


@pytest.mark.parametrize("verb", ["run", "deployments"])
def test_nested_body_keeps_selectors_and_labels_beside_inputs(monkeypatch: pytest.MonkeyPatch, capsys, verb: str):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    body = {
        "inputs": {"question": "hi"},
        "program_name": "answer",
        "lm": {"model": "openai/gpt-4o-mini"},
        "metadata": {"source": "cli"},
        "tags": {"team": "a"},
        "labels": {"env": "prod", "teams": ["a", "b"]},
    }
    args = ["run", DEPLOYMENT_ID, json.dumps(body)]
    args = ["deployments", *args] if verb == "deployments" else [*args, "--json"]
    _run_cli(monkeypatch, args, answer)
    assert json.loads(capsys.readouterr().out) == {"answer": "yes"}
    assert [(req.method, req.url.path) for req in seen] == [("POST", f"/api/v1/deployments/{DEPLOYMENT_ID}/runs")]
    assert json.loads(seen[0].content) == body


def test_flat_body_lifts_selectors_out_of_the_inputs(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    body = {
        "question": "hi",
        "program_name": "answer",
        "lm": {"model": "m"},
        "tags": {"team": "a"},
        "labels": {"env": "prod"},
    }
    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, json.dumps(body), "--json"], answer)
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "hi"},
        "program_name": "answer",
        "lm": {"model": "m"},
        "tags": {"team": "a"},
        "labels": {"env": "prod"},
    }


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"question": "hi", "deployment_run_id": RUN_ID}, "deployment_run_id is reserved for serve"),
        ({"inputs": {"question": "hi"}, "lms": []}, "lms is reserved for serve"),
        ({"inputs": {"question": "hi"}, "question": "again"}, "question must be inside it"),
        ({"inputs": {"deployment_run_id": RUN_ID}}, "deployment_run_id is reserved for serve"),
        ({"question": "hi", "metadata": {"n": 1}}, "metadata must be a dict"),
        ({"question": "hi", "labels": {"cmpnd.x": "y"}}, "reserved cmpnd.*"),
        ({"question": "hi", "tags": {"dspy.module_class": "Fake"}}, "tags: label key 'dspy.module_class' is in"),
        ({"question": "hi", "metadata": {"m": "v" * 300}}, "metadata: label 'm' holds a value of 300 bytes"),
        ([1, 2], "must be a JSON object"),
    ],
)
def test_run_refuses_a_bad_body_without_a_request(monkeypatch: pytest.MonkeyPatch, capsys, body, message):
    seen = []
    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, json.dumps(body)], lambda req: seen.append(req))
    assert caught.value.code != 0
    assert message in capsys.readouterr().err
    assert seen == []


@pytest.mark.parametrize("verb", ["run", "deployments"])
@pytest.mark.parametrize("nested", [False, True])
def test_label_flags_label_the_run(monkeypatch: pytest.MonkeyPatch, capsys, verb: str, nested: bool):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    body = {"inputs": {"question": "hi"}} if nested else {"question": "hi"}
    args = ["run", DEPLOYMENT_ID, json.dumps(body), "--label", "teams=search", "--label", "env=prod"]
    args += ["--label", "teams=support"]
    _run_cli(monkeypatch, ["deployments", *args] if verb == "deployments" else args, answer)
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "hi"},
        "labels": {"teams": ["search", "support"], "env": "prod"},
    }


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--label", "cmpnd.x=y"], "--label: label key 'cmpnd.x' is in the reserved cmpnd.* namespace"),
        (["--label", "m=" + "v" * 300], "--label: label 'm' holds a value of 300 bytes, past the 256-byte cap"),
        (["--label", "k" * 129 + "=v"], "must be 1 to 128 bytes, got 129"),
        (["--label", "env"], "must be KEY=VALUE, got 'env'"),
    ],
)
def test_a_label_flag_past_a_rule_is_refused_without_a_request(monkeypatch: pytest.MonkeyPatch, capsys, argv, message):
    seen = []
    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, '{"question": "hi"}', *argv], lambda req: seen.append(req))
    assert caught.value.code != 0
    assert message in capsys.readouterr().err
    assert seen == []


def test_labels_in_the_body_and_a_label_flag_are_refused(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []
    body = json.dumps({"question": "hi", "labels": {"env": "prod"}})
    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, body, "--label", "env=canary"], lambda req: seen.append(req))
    assert "labels are given both in the run body and with --label" in capsys.readouterr().err
    assert seen == []


@pytest.mark.parametrize(
    ("env", "flag", "budget", "prefer"),
    [
        (None, None, 180.0, "wait=5"),
        ("4", None, 4.0, "wait=2"),
        ("600", ["--timeout", "2.5"], 2.5, None),
    ],
)
def test_blocking_run_budget_comes_from_the_http_timeout(
    monkeypatch: pytest.MonkeyPatch, capsys, env, flag, budget, prefer
):
    from cmpnd import deployment_runs

    seen = []
    monkeypatch.setattr(deployment_runs, "_now", lambda: 0.0)
    if env is None:
        monkeypatch.delenv("CMPND_HTTP_TIMEOUT", raising=False)
    else:
        monkeypatch.setenv("CMPND_HTTP_TIMEOUT", env)

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json", *(flag or [])], answer)
    assert seen[0].headers.get("Prefer") == prefer
    assert seen[0].extensions["timeout"]["read"] == budget


def test_shell_and_deploy_run_use_the_http_timeout(monkeypatch: pytest.MonkeyPatch, capsys):
    from cmpnd import deployment_runs
    from cmpnd.cli import api_client, shell
    from cmpnd.cli.commands import top

    seen = []
    original = httpx.Client
    monkeypatch.setattr(deployment_runs, "_now", lambda: 0.0)
    monkeypatch.setattr(httpx, "Client", lambda *a, **kw: original(*a, transport=httpx.MockTransport(answer), **kw))
    monkeypatch.setattr(top, "_schema_data", lambda *_: {"input_fields": None})

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    client = api_client.ApiClient("test", "https://example.test", timeout=45)
    shell.Deployment(client, {"deployment_id": DEPLOYMENT_ID}).run({"question": "hi"})
    assert "yes" in capsys.readouterr().out
    assert [(req.method, req.url.path) for req in seen] == [("POST", f"/api/v1/deployments/{DEPLOYMENT_ID}/runs")]
    assert seen[0].extensions["timeout"]["read"] == 45


def test_run_reports_an_unsupported_server(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(404, json={"error": "not found"}, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}"], answer)
    assert caught.value.code != 0
    err = capsys.readouterr().err
    assert f"Deployment {DEPLOYMENT_ID} was not found" in err and "No run was submitted" in err
    assert "does not support" not in err
    assert [req.method for req in seen] == ["POST"]


def test_failed_run_in_human_mode_prints_the_stored_failure(monkeypatch: pytest.MonkeyPatch, capsys):
    failure = {
        "error": {"type": "EgressFailed", "message": "provider refused"},
        "execution_status": 503,
        "retryable": True,
        "failure": {"domain": "provider", "upstream_status": 429, "attempts": 3},
    }

    def answer(req):
        return httpx.Response(200, json={**_envelope("failed", failure), "error_code": "EgressFailed"}, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}"], answer)
    assert caught.value.code != 0
    out = capsys.readouterr()
    assert out.out == ""
    assert f"Deployment run {RUN_ID} failed: EgressFailed: provider refused (provider status 429)" in out.err


def test_interrupted_run_names_the_accepted_run(monkeypatch: pytest.MonkeyPatch, capsys):
    from cmpnd import deployment_runs

    def interrupted(_: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(deployment_runs, "_sleep", interrupted)
    with pytest.raises(SystemExit) as caught:
        _run_cli(
            monkeypatch,
            ["run", DEPLOYMENT_ID, "{}"],
            lambda req: httpx.Response(202, json=_envelope("queued"), request=req),
        )
    assert caught.value.code == 130
    assert f"cmpnd deployments runs wait {RUN_ID}" in capsys.readouterr().err


@pytest.mark.parametrize("verb", [["run", DEPLOYMENT_ID, "{}"], ["deployments", "runs", "wait", RUN_ID]])
def test_a_wait_that_runs_out_names_why_the_run_is_still_open(monkeypatch: pytest.MonkeyPatch, capsys, verb):
    from cmpnd import deployment_runs

    clock = iter(float(tick) for tick in range(1000))
    monkeypatch.setattr(deployment_runs, "_now", lambda: next(clock))
    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)
    waiting = {**_envelope("queued"), "status_reason": "execution_authority_unavailable"}

    def answer(req):
        return httpx.Response(202 if req.method == "POST" else 200, json=waiting, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, [*verb, "--timeout", "6"], answer)
    assert caught.value.code != 0
    err = capsys.readouterr().err
    assert f"Deployment run {RUN_ID} has not settled" in err
    assert "queued: execution_authority_unavailable" in err
    assert f"cmpnd deployments runs wait {RUN_ID}" in err
    assert f"cmpnd deployments runs cancel {RUN_ID}" in err


@pytest.mark.parametrize("verb", [["run", DEPLOYMENT_ID, "{}"], ["deployments", "runs", "wait", RUN_ID]])
def test_a_wait_that_runs_out_names_the_trace_the_run_is_streaming(monkeypatch: pytest.MonkeyPatch, capsys, verb):
    from cmpnd import deployment_runs

    clock = iter(float(tick) for tick in range(1000))
    monkeypatch.setattr(deployment_runs, "_now", lambda: next(clock))
    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)
    running = {**_envelope("running"), "trace_id": TRACE_ID}

    def answer(req):
        if req.method == "POST":
            return httpx.Response(202, json=_envelope("queued"), request=req)
        return httpx.Response(200, json=running, request=req)

    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, [*verb, "--timeout", "6"], answer)
    err = capsys.readouterr().err
    assert f"Deployment run {RUN_ID} has not settled (running)" in err
    assert f"cmpnd traces show {TRACE_ID}" in err


def test_run_names_its_trace_on_stderr_as_soon_as_a_read_names_it(monkeypatch: pytest.MonkeyPatch, capsys):
    """The trace streams while the run runs, so the CLI names it on the first read that
    does, once, before the run settles."""
    from cmpnd import deployment_runs

    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)
    replies = [
        (202, _envelope("queued")),
        (200, {**_envelope("running"), "trace_id": TRACE_ID}),
        (200, {**_envelope("running"), "trace_id": TRACE_ID}),
        (200, {**_envelope("completed", {"output": {"answer": "yes"}}), "trace_id": TRACE_ID}),
    ]
    seen_before_settled: list[bool] = []

    def answer(req):
        status, body = replies.pop(0)
        if body["status"] == "completed":
            seen_before_settled.append(f"Trace: {TRACE_ID}" in capsys.readouterr().err)
        return httpx.Response(status, json=body, request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out) == {"answer": "yes"}
    assert seen_before_settled == [True]
    assert f"Trace: {TRACE_ID}" not in out.err, "the trace was named twice"


def test_run_json_timeout_carries_the_trace_id_and_pending_cancel(monkeypatch: pytest.MonkeyPatch, capsys):
    from cmpnd import deployment_runs

    requested = "2026-12-22T08:30:00Z"
    clock = iter(float(tick) for tick in range(1000))
    monkeypatch.setattr(deployment_runs, "_now", lambda: next(clock))
    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)

    def answer(req):
        if req.method == "POST":
            return httpx.Response(202, json=_envelope("queued"), request=req)
        header = {**_envelope("running"), "trace_id": TRACE_ID, "cancel_requested_at": requested}
        return httpx.Response(200, json=header, request=req)

    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json", "--timeout", "6"], answer)
    reported = json.loads(capsys.readouterr().out)
    assert reported["deployment_run_id"] == RUN_ID
    assert reported["trace_id"] == TRACE_ID
    assert reported["cancel_requested_at"] == requested
    assert requested in reported["error"]
    assert "runs cancel" not in reported["error"]
    assert "has not settled" in reported["error"]


@pytest.mark.parametrize(
    ("code", "header"),
    [
        (202, {**_envelope("running"), "cancel_requested_at": "2026-12-22T08:30:00Z"}),
        (200, {**_envelope("failed"), "error_code": "cancelled"}),
        (200, _envelope("completed")),
        (200, {**_envelope("failed"), "error_code": "ProgramError"}),
    ],
)
def test_runs_cancel_prints_the_current_header(monkeypatch: pytest.MonkeyPatch, capsys, code, header):
    seen = []
    header = {k: v for k, v in header.items() if k != "result"}

    def answer(req):
        seen.append(req)
        return httpx.Response(code, json=header, request=req)

    _run_cli(monkeypatch, ["deployments", "runs", "cancel", RUN_ID], answer)
    assert [(req.method, req.url.path) for req in seen] == [("POST", f"/api/v1/deployments/runs/{RUN_ID}/cancel")]
    assert json.loads(capsys.readouterr().out) == header


def test_runs_cancel_refusal_exits_nonzero(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(403, json={"error": "permission denied"}, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", "cancel", RUN_ID], answer)
    assert caught.value.code != 0
    assert "permission denied" in capsys.readouterr().err


def test_interrupted_submission_reports_uncertainty(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        raise KeyboardInterrupt

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}"], answer)
    assert caught.value.code == 130
    err = capsys.readouterr().err
    assert "uncertain" in err and f"cmpnd deployments runs list --deployment {DEPLOYMENT_ID}" in err


@pytest.mark.parametrize("status", [503, 504])
def test_run_reports_a_server_error_on_submission_as_uncertain(monkeypatch: pytest.MonkeyPatch, capsys, status):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(status, json={"error": "acceptance uncertain"}, request=req)

    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out)["deployment_run_id"] is None
    assert f"uncertain after serve answered {status}" in out.err and "runs list" in out.err
    assert len(seen) == 1


def test_runs_list_sends_every_filter(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json={"deployment_runs": [], "next_cursor": None}, request=req)

    _run_cli(
        monkeypatch,
        [
            "deployments",
            "runs",
            "list",
            "--status",
            "failed",
            "--result-available",
            "false",
            "--accepted-after",
            "2026-10-01T00:00:00Z",
            "--accepted-before",
            "2026-10-02T00:00:00Z",
        ],
        answer,
    )
    assert seen[0].url.path == "/api/v1/deployments/runs"
    assert dict(seen[0].url.params) == {
        "limit": "50",
        "offset": "0",
        "status": "failed",
        "result_available": "false",
        "accepted_after": "2026-10-01T00:00:00Z",
        "accepted_before": "2026-10-02T00:00:00Z",
    }


def test_run_async_returns_handle_without_get(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(202, json=_envelope("queued"), request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--async", "--json"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out)["deployment_run_id"] == RUN_ID
    assert RUN_ID in out.err
    assert len(seen) == 1 and "Prefer" not in seen[0].headers


def test_run_json_preserves_null_program_output(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(200, json=_envelope("completed", {"output": None}), request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    assert capsys.readouterr().out == "null\n"


def test_run_reads_stdin_as_program_inputs(monkeypatch: pytest.MonkeyPatch, capsys):
    from io import StringIO

    seen = []
    monkeypatch.setattr(sys, "stdin", StringIO('{"question":"from stdin"}'))

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "-", "--json"], answer)
    assert json.loads(seen[0].content) == {"inputs": {"question": "from stdin"}}
    assert json.loads(capsys.readouterr().out) == {"answer": "yes"}


def test_run_preacceptance_conflict_suggests_deployment_status(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(409, json={"error": "deployment is not ready"}, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}"], answer)
    assert caught.value.code != 0
    assert "cmpnd status" in capsys.readouterr().err


def test_runs_list_uses_nested_collection_and_deprecated_cursor(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json={"deployment_runs": [], "next_cursor": None}, request=req)

    _run_cli(
        monkeypatch,
        ["deployments", "runs", "list", "--deployment", DEPLOYMENT_ID, "--cursor", "page2", "--limit", "3"],
        answer,
    )
    out = capsys.readouterr()
    assert json.loads(out.out) == {"deployment_runs": [], "next_cursor": None}
    assert "'--cursor' is deprecated; use '--offset' instead" in out.err
    assert seen[0].url.path == f"/api/v1/deployments/{DEPLOYMENT_ID}/runs"
    assert dict(seen[0].url.params) == {"limit": "3", "cursor": "page2"}


def test_runs_list_pages_by_offset(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []
    page = {"deployment_runs": [], "limit": 3, "offset": 6, "total": 6, "has_more": False, "next_cursor": None}

    def answer(req):
        seen.append(req)
        return httpx.Response(200, json=page, request=req)

    _run_cli(monkeypatch, ["deployments", "runs", "list", "--limit", "3", "--offset", "6"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out) == page and "deprecated" not in out.err
    assert dict(seen[0].url.params) == {"limit": "3", "offset": "6"}


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--offset", "-1"], "--offset must be 0 or more"),
        (["--limit", "101"], "--limit must be between 1 and 100"),
        (["--offset", "3", "--cursor", "page2"], "--offset or --cursor, not both"),
    ],
)
def test_runs_list_rejects_bad_paging_before_any_request(monkeypatch: pytest.MonkeyPatch, capsys, argv, message):
    def answer(req):
        raise AssertionError(f"unexpected request {req.url}")

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", "list", *argv], answer)
    assert caught.value.code != 0
    assert message in capsys.readouterr().err


def test_runs_list_refuses_a_server_that_ignored_the_offset(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(200, json={"deployment_runs": [_envelope("queued")], "next_cursor": "c"}, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", "list", "--offset", "50"], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0 and out.out == ""
    assert "does not page deployment runs by offset" in out.err


def test_failed_result_prints_json_and_exits_nonzero(monkeypatch: pytest.MonkeyPatch, capsys):
    failure = {"error": {"type": "ProgramError", "message": "bad input"}, "execution_status": 500}

    def answer(req):
        return httpx.Response(200, json=failure, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", "result", RUN_ID], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0
    assert json.loads(out.out) == failure
    assert f"Deployment run {RUN_ID} failed: ProgramError: bad input" in out.err


def test_run_json_failure_keeps_machine_readable_stdout(monkeypatch: pytest.MonkeyPatch, capsys):
    failure = {"error": {"type": "ProgramError", "message": "bad input"}, "execution_status": 500}

    def answer(req):
        return httpx.Response(200, json=_envelope("failed", failure), request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0
    assert json.loads(out.out)["result"] == failure
    assert RUN_ID in out.err


def test_run_json_uncertain_submission_reports_discovery_without_an_id(monkeypatch: pytest.MonkeyPatch, capsys):
    seen = []

    def answer(req):
        seen.append(req)
        raise httpx.ReadTimeout("reply lost", request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0
    assert json.loads(out.out)["deployment_run_id"] is None
    assert "runs list" in out.err
    assert len(seen) == 1


@pytest.mark.parametrize("code", ["run_result_lost", "run_result_expired"])
def test_run_json_reports_result_error_code(monkeypatch: pytest.MonkeyPatch, capsys, code):
    seen = []

    def answer(req):
        seen.append(req.method)
        if len(seen) == 1:
            pending = {**_envelope("completed"), "result_state": "pending", "result_available": False}
            return httpx.Response(200, json=pending)
        return httpx.Response(410, json={"error_code": code})

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    reported = json.loads(capsys.readouterr().out)
    assert caught.value.code != 0 and seen == ["POST", "GET"]
    assert reported["deployment_run_id"] == RUN_ID and reported["error_code"] == code


@pytest.mark.parametrize("verb", ["wait", "result"])
def test_pending_retention_reports_loss(monkeypatch: pytest.MonkeyPatch, capsys, verb):
    from cmpnd import deployment_runs

    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)
    pending = {**_envelope("completed"), "result_state": "pending", "result_available": False}
    replies = [(202, pending), (410, {"error_code": "run_result_lost"})]

    def answer(req):
        assert req.method == "GET"
        if req.url.path.endswith("/result"):
            status, body = replies.pop(0)
            return httpx.Response(status, json=body)
        return httpx.Response(200, json=pending)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", verb, RUN_ID], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0 and not replies
    assert "lost" in out.err and RUN_ID in out.err and not out.out


def test_wait_expiry_exits_nonzero_with_run_id(monkeypatch: pytest.MonkeyPatch, capsys):
    replies = [
        (200, _envelope("completed")),
        (410, {"error": "expired"}),
    ]

    def answer(req):
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    with pytest.raises(SystemExit) as caught:
        _run_cli(monkeypatch, ["deployments", "runs", "wait", RUN_ID], answer)
    out = capsys.readouterr()
    assert caught.value.code != 0
    assert RUN_ID in out.err
    assert out.out == ""


_WITHOUT_DSPY = """
import builtins, httpx, json, sys
original_import = builtins.__import__
def without_dspy(name, *args, **kwargs):
    if name == "dspy" or name.startswith("dspy."):
        raise ImportError("JSON run command imported dspy")
    return original_import(name, *args, **kwargs)
builtins.__import__ = without_dspy
replies = {replies!r}
def answer(request):
    if request.url.path == "/api/v1/platform/addresses":
        origin = "https://example.test"
        return httpx.Response(200, json={{"app": origin, "api": origin, "ingest": origin}}, request=request)
    status, body = replies.pop(0)
    return httpx.Response(status, json=body, request=request)
original_client = httpx.Client
httpx.Client = lambda *args, **kwargs: original_client(*args, transport=httpx.MockTransport(answer), **kwargs)
sys.argv = ["cmpnd", "--api-key", "test", "--endpoint", "https://example.test", *{argv!r}]
from cmpnd.cli import main
main()
"""


@pytest.mark.parametrize(
    ("argv", "replies"),
    [
        (["run", DEPLOYMENT_ID, "{}", "--async", "--json"], [(202, _envelope("queued"))]),
        (
            ["run", DEPLOYMENT_ID, '{"question": "hi"}', "--json"],
            [(202, _envelope("queued")), (200, _envelope("completed", {"output": {"answer": "yes"}}))],
        ),
        (["deployments", "runs", "list"], [(200, {"deployment_runs": [_envelope("queued")], "next_cursor": None})]),
        (["deployments", "runs", "show", RUN_ID], [(200, _envelope("queued"))]),
        (["deployments", "runs", "result", RUN_ID], [(200, {"output": {"answer": "yes"}})]),
        (
            ["deployments", "runs", "wait", RUN_ID],
            [(200, _envelope("completed", {"output": {"answer": "yes"}}))],
        ),
    ],
)
def test_json_run_commands_do_not_import_dspy(argv: list[str], replies: list, tmp_path):
    code = _WITHOUT_DSPY.format(replies=replies, argv=argv)
    env = {**os.environ, "CMPND_CONFIG_DIR": str(tmp_path)}
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert "JSON run command imported dspy" not in result.stderr
    out = json.loads(result.stdout)
    assert RUN_ID in result.stdout or "yes" in json.dumps(out)


TRACE_ID = "0b9c6f2e-4f1d-4c3a-9e2b-7a1d5c3e8f00"


def test_failed_run_names_its_trace_on_stderr(monkeypatch: pytest.MonkeyPatch, capsys):
    failure = {"error": {"type": "ProgramError", "message": "bad input"}, "execution_status": 500}

    def answer(req):
        return httpx.Response(200, json={**_envelope("failed", failure), "trace_id": TRACE_ID}, request=req)

    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}"], answer)
    assert f"Trace: {TRACE_ID}" in capsys.readouterr().err


def test_completed_run_names_its_trace_on_stderr_and_keeps_stdout_the_output(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(
            200, json={**_envelope("completed", {"output": {"answer": "yes"}}), "trace_id": TRACE_ID}, request=req
        )

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    out = capsys.readouterr()
    assert json.loads(out.out) == {"answer": "yes"}
    assert f"Trace: {TRACE_ID}" in out.err


def test_run_without_a_trace_names_none(monkeypatch: pytest.MonkeyPatch, capsys):
    def answer(req):
        return httpx.Response(200, json=_envelope("completed", {"output": {"answer": "yes"}}), request=req)

    _run_cli(monkeypatch, ["run", DEPLOYMENT_ID, "{}", "--json"], answer)
    assert "Trace:" not in capsys.readouterr().err
