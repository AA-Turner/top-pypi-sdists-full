"""Drive the operator commands and inspect the key sent on each request."""

import json
import sys

import httpx
import pytest

from cmpnd import cli
from cmpnd.cli import credentials


def test_enter_scope_and_leave(monkeypatch, tmp_path, capsys):
    endpoint = "http://support.test"
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("CMPND_ENDPOINT", endpoint)
    monkeypatch.setenv("CMPND_CLI_ADMIN", "1")
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    credentials.save(endpoint, "operator-key", org_id="o_home")
    requests = []
    refuse_scoped = False

    def respond(request):
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(201, json={"id": "ae_support", "org_id": "o_target", "slug": "target"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if refuse_scoped and request.headers["X-API-Key"].startswith("cs_"):
            return httpx.Response(401)
        return httpx.Response(200, json={"organization": {"id": "o_target"}})

    original = httpx.Client

    def test_client(*args, **kwargs):
        return original(*args, transport=httpx.MockTransport(respond), **kwargs)

    monkeypatch.setattr(httpx, "Client", test_client)

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["cmpnd", *args])
        cli.main()
        return capsys.readouterr()

    assert "target" in run("admin", "org", "enter", "o_target", "--reason", "Investigate a run").out
    assert json.loads(requests[0].content) == {"org_id": "o_target", "reason": "Investigate a run"}
    assert requests[0].headers["X-API-Key"] == "operator-key"
    run("auth")
    assert requests[-1].headers["X-API-Key"] == "cs_ae_support.operator-key"
    assert credentials.load(endpoint) == "operator-key"
    refuse_scoped = True
    request_count = len(requests)
    with pytest.raises(SystemExit):
        run("auth")
    assert "cmpnd admin org leave" in capsys.readouterr().err
    assert len(requests) == request_count + 1
    assert requests[-1].headers["X-API-Key"] == "cs_ae_support.operator-key"

    run("admin", "org", "leave")
    assert requests[-1].url.path == "/api/v1/admin/org-support/ae_support"
    assert requests[-1].headers["X-API-Key"] == "operator-key"
    run("auth")
    assert requests[-1].headers["X-API-Key"] == "operator-key"
