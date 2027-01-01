from contextlib import contextmanager

import httpx
from typer.testing import CliRunner

from cosmosforge.client import cli


def test_artifact_listing_and_download(monkeypatch, tmp_path):
    seen = []

    class Client:
        def get(self, path, params=None):
            seen.append(path)
            if path.endswith("/artifacts"):
                assert params == {"limit": 50}
                return httpx.Response(200, json={"files": [
                    {"path": "task/rubrics/job/check_report.json", "bytes": 15}]})
            return httpx.Response(200, content=b'{"results": []}')

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    listing = CliRunner().invoke(cli.app, ["artifacts", "run-1"])
    assert listing.exit_code == 0, listing.output
    assert "check_report.json" in listing.output
    destination = tmp_path / "check_report.json"
    download = CliRunner().invoke(cli.app, ["artifact", "run-1",
        "task/rubrics/job/check_report.json", "--output", str(destination)])
    assert download.exit_code == 0, download.output
    assert destination.read_bytes() == b'{"results": []}'
    assert seen == ["/runs/run-1/artifacts",
                    "/runs/run-1/artifacts/task/rubrics/job/check_report.json"]


def test_artifact_json_stream_and_limited_table(monkeypatch):
    import json

    def respond(request):
        if request.url.params:
            assert request.url.params["limit"] == "1"
            return httpx.Response(200, json={"files": [{"path": "a", "bytes": 3}], "has_more": True})
        return httpx.Response(200, json={"files": [{"path": "a", "bytes": 3}, {"path": "b", "bytes": 4}]})

    monkeypatch.setattr(cli, "load_config", lambda: None)
    monkeypatch.setattr(cli, "_client", lambda cfg: httpx.Client(
        base_url="http://test", transport=httpx.MockTransport(respond)))
    cmd = ["artifacts", "batch", "--limit", "1"]
    table = CliRunner().invoke(cli.app, cmd)
    assert table.exit_code == 0 and "first 1" in table.output
    full = CliRunner().invoke(cli.app, cmd + ["--output", "json"])
    assert full.exit_code == 0 and len(json.loads(full.output)["files"]) == 2
