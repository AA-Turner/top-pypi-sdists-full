from contextlib import contextmanager

import httpx
import pytest
from rich.console import Console
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.commands.runs import _row
from cosmosforge.client.local import submission


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.setattr(cli, "load_config", lambda: pytest.fail("Unexpected service access"))
    return CliRunner()


def test_local_analysis_routes_selected_check(monkeypatch, runner, tmp_path):
    check = "tbs-analyze"
    calls = []
    monkeypatch.setattr(submission, "review", lambda *args: calls.append(args))
    result = runner.invoke(cli.app, ["local", check, str(tmp_path), "--detach", "--concurrency", "2"])
    assert result.exit_code == 0, result.output
    assert calls == [(tmp_path, [check], True, True, 2)]


def test_run_listing_uses_analysis_result():
    row = _row("r", {"state": "done", "passed": True, "meta": {"checks": ["tbs-analyze"]}})
    assert row[3] == "tbs-analyze" and row[6] == "View details"


@pytest.mark.parametrize("tty,term", [(False, "xterm"), (True, "xterm"), (True, "dumb")])
def test_attached_run_progress(monkeypatch, runner, tty, term):
    payload = {"state": "running", "total": 200, "completed": 10, "running": 15,
               "downloading": 3, "queued": 175}
    responses = iter([payload, {"state": "done", "passed": True, "report": {"tasks": []}}])

    @contextmanager
    def client(_config):
        def respond(request):
            if request.method == "POST":
                return httpx.Response(202, json={"run_id": "run-test"})
            return httpx.Response(200, json=next(responses))

        with httpx.Client(transport=httpx.MockTransport(respond), base_url="http://test") as connection:
            yield connection

    monkeypatch.setattr(cli, "_client", client)
    monkeypatch.setattr(cli, "load_config", object)
    monkeypatch.setattr(cli, "POLL_INTERVAL", 0)
    monkeypatch.setattr(cli, "Console", lambda **kw: Console(force_terminal=tty, width=100, **kw))
    result = runner.invoke(cli.app, ["tbs-analyze", "folder"], env={"TERM": term})
    assert result.exit_code == 0, result.output
    assert "RUN_ID=run-test" in result.stdout and "run-test: done" in result.stdout
    progress = result.stderr if tty and term == "xterm" else result.stdout
    assert "10/200 complete" in progress and "12 running" in progress and "3 downloading" in progress
