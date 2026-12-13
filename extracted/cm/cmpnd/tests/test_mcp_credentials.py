"""`cmpnd.mcp_tools(url)` outside Cmpnd: the server's facts from a file or the registry,
the secret from the environment variable named after the credential.

Two layers. The first replaces `_connect` with a recorder, so it runs wherever the SDK's
tests run, with or without the optional MCP client library. The second drives the real
MCP client against `fake-tool-server` in a subprocess, which checks the credential in
each placement, and runs only where the `mcp` extra is installed
(`uv run --extra mcp python -m pytest tests/test_mcp_credentials.py`).
"""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import httpx
import pytest

dspy = pytest.importorskip("dspy")

from cmpnd import configuration, mcp_servers  # noqa: E402

_SECRET = "s3cr3t-value-never-shown"
_URL = "https://mcp.example.test/mcp"

_CATALOG_ANSWER = {
    "name": "catalog_answer",
    "description": "Look a question up in the stand-in catalogue.",
    "schema_hash": "sha256:catalog-answer",
    "input_schema": {
        "type": "object",
        "properties": {"question": {"type": ["string"]}, "style": {"type": ["string"]}},
        "required": ["question", "style"],
    },
}


def _server(url: str = _URL, **overrides: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "url": url,
        "credential_name": "exa-prod",
        "placement": "bearer",
        "tools": [_CATALOG_ANSWER],
    }
    entry.update(overrides)
    return entry


def _write(directory: Path, *servers: dict[str, Any]) -> Path:
    path = directory / "mcp_servers.json"
    path.write_text(json.dumps({"servers": list(servers)}))
    return path


class _FakeMcpTool:
    def __init__(self, name: str, description: str, schema: dict[str, Any]) -> None:
        self.name = name
        self.description = description
        self.inputSchema = schema  # noqa: N815 — the MCP wire name


class _FakeSession:
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        return {"echoed": arguments}


class _Recorder:
    def __init__(self) -> None:
        self.url: str | None = None
        self.headers: dict[str, str] = {}
        self.tools = [
            _FakeMcpTool(
                "catalog_answer",
                "Answer.",
                {
                    "type": "object",
                    "properties": {"question": {"type": "string"}, "style": {"type": "string"}},
                    "required": ["question", "style"],
                },
            ),
            _FakeMcpTool("not_pinned", "Never granted.", {"type": "object"}),
        ]

    def __call__(self, url: str, headers: dict[str, str], timeout_s: float) -> tuple[Any, list[Any]]:
        self.url = url
        self.headers = dict(headers)
        return _FakeSession(), list(self.tools)


@pytest.fixture(autouse=True)
def _isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No configured platform, no stray file, no stray variable."""
    monkeypatch.setattr(configuration, "_config", None)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CMPND_MCP_SERVERS_FILE", raising=False)
    monkeypatch.delenv("EXA_PROD", raising=False)
    # The redaction set lives for the process, so each test starts with none and a test
    # cannot pass on a secret an earlier one registered.
    monkeypatch.setattr(mcp_servers._REDACT, "secrets", set())


@pytest.fixture
def dialled(monkeypatch: pytest.MonkeyPatch) -> _Recorder:
    recorder = _Recorder()
    monkeypatch.setattr(mcp_servers, "_connect", recorder)
    return recorder


#: The table serve's `credentials.Variable` holds too, so the variable a download's
#: `.env.example` names is the one this SDK reads.
_CREDENTIAL_VARIABLES = json.loads(
    (Path(__file__).resolve().parents[2] / "docs" / "schemas" / "credential-variable-fixture.json").read_text()
)["cases"]


class TestTheVariableName:
    @pytest.mark.parametrize(
        ("credential", "variable"),
        [(case["credential"], case["variable"]) for case in _CREDENTIAL_VARIABLES],
    )
    def test_upper_cased_with_every_other_character_an_underscore(self, credential, variable):
        assert mcp_servers.credential_variable(credential) == variable


#: An `mcp_servers.json` exactly as serve writes it into a program's download. Serve's
#: `TestMCPServersFileMatchesTheSDKFixture` renders the same file and compares it.
_DOWNLOAD_FIXTURE = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "mcp-servers-download-fixture.json"


class TestTheFileADownloadCarries:
    def test_reads_every_server_with_its_placement_and_pinned_tools(self):
        servers = {server.url: server for server in mcp_servers.read_mcp_servers_file(_DOWNLOAD_FIXTURE)}

        assert sorted(servers) == [
            "https://mcp.corp.example/mcp",
            "https://mcp.exa.ai/mcp",
            "https://mcp.plain.example/mcp",
        ]
        corp = servers["https://mcp.corp.example/mcp"]
        assert (corp.credential_name, corp.placement) == ("corp", "oauth_client_credentials")
        assert corp.placement_fields == {
            "oauth_token_url": "https://auth.corp.example/token",
            "oauth_client_id": "c-1",
            "oauth_scope": "tools.read",
        }
        exa = servers["https://mcp.exa.ai/mcp"]
        assert (exa.credential_name, exa.placement) == ("exa-prod", "query_param")
        assert exa.placement_fields == {"query_param_name": "exaApiKey"}
        assert [tool.tool_name for tool in exa.tools] == ["crawling_exa", "web_search_exa"]
        search = exa.tools[1]
        assert search.schema_hash == "sha256:search"
        assert search.description == "Search the web <and> more & more."
        assert search.input_schema["required"] == ["query"]
        plain = servers["https://mcp.plain.example/mcp"]
        assert (plain.credential_name, plain.placement, plain.placement_fields) == ("plain", "bearer", {})
        assert [tool.tool_name for tool in plain.tools] == ["fetch"]


class TestFromTheFileWithTheVariableSet:
    def test_bearer_goes_out_as_an_authorization_header(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server())
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tools = mcp_servers.mcp_tools(_URL)

        assert dialled.headers == {"Authorization": f"Bearer {_SECRET}"}
        assert dialled.url == _URL
        assert [tool.name for tool in tools] == ["catalog_answer"], "only the pinned tools are offered"

    def test_query_param_is_composed_into_the_url(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server(placement="query_param", query_param_name="exaApiKey"))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        mcp_servers.mcp_tools(_URL)

        assert dialled.url == f"{_URL}?exaApiKey={_SECRET}"
        assert dialled.headers == {}

    def test_oauth_exchanges_the_variable_as_the_client_secret(self, dialled, monkeypatch, tmp_path):
        _write(
            tmp_path,
            _server(
                placement="oauth_client_credentials",
                oauth_token_url="https://auth.example.test/token",
                oauth_client_id="cid",
                oauth_scope="tools",
            ),
        )
        monkeypatch.setenv("EXA_PROD", _SECRET)
        asked: list[Any] = []

        def _exchange(auth: Any, timeout_s: float) -> str:
            asked.append(auth)
            return "access-abc"

        monkeypatch.setattr(mcp_servers, "_exchange_client_credentials", _exchange)

        mcp_servers.mcp_tools(_URL)

        assert [(a.token_url, a.client_id, a.client_secret, a.scope) for a in asked] == [
            ("https://auth.example.test/token", "cid", _SECRET, "tools")
        ]
        assert dialled.headers == {"Authorization": "Bearer access-abc"}

    def test_a_server_with_no_credential_connects_with_none(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server(credential_name="", placement=""))

        tools = mcp_servers.mcp_tools(_URL)

        assert dialled.url == _URL
        assert dialled.headers == {}
        assert [tool.name for tool in tools] == ["catalog_answer"]

    def test_the_reference_records_the_files_credential_and_placement(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server(placement="query_param", query_param_name="exaApiKey"))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        reference = mcp_servers.mcp_tool_reference(mcp_servers.mcp_tools(_URL)[0])

        assert reference == mcp_servers.McpToolReference(
            server_url=_URL,
            tool_name="catalog_answer",
            credential_name="exa-prod",
            placement="query_param",
            placement_fields={"query_param_name": "exaApiKey"},
        )

    def test_a_trailing_slash_names_the_same_server(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server(url=_URL + "/"))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        mcp_servers.mcp_tools(_URL)

        assert dialled.headers == {"Authorization": f"Bearer {_SECRET}"}


class TestWithTheVariableUnset:
    def test_the_tools_describe_themselves_without_dialling(self, dialled, tmp_path):
        _write(tmp_path, _server())

        tools = mcp_servers.mcp_tools(_URL)

        assert dialled.url is None
        assert [tool.name for tool in tools] == ["catalog_answer"]

    def test_calling_one_names_the_variable_to_set(self, dialled, tmp_path):
        _write(tmp_path, _server())
        tool = mcp_servers.mcp_tools(_URL)[0]

        with pytest.raises(RuntimeError) as excinfo:
            tool(question="sky", style="word")

        message = str(excinfo.value)
        assert "EXA_PROD" in message
        assert "exa-prod" in message

    def test_an_empty_variable_counts_as_unset(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server())
        monkeypatch.setenv("EXA_PROD", "")

        mcp_servers.mcp_tools(_URL)

        assert dialled.url is None


class TestWhereTheFileIs:
    def test_the_variable_names_the_file(self, dialled, monkeypatch, tmp_path):
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        path = _write(elsewhere, _server())
        monkeypatch.setenv("CMPND_MCP_SERVERS_FILE", str(path))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        mcp_servers.mcp_tools(_URL)

        assert dialled.headers == {"Authorization": f"Bearer {_SECRET}"}

    def test_a_named_file_that_is_missing_is_refused_naming_the_variable(self, dialled, monkeypatch, tmp_path):
        monkeypatch.setenv("CMPND_MCP_SERVERS_FILE", str(tmp_path / "absent.json"))

        with pytest.raises(FileNotFoundError, match="CMPND_MCP_SERVERS_FILE"):
            mcp_servers.mcp_tools(_URL)

    def test_the_file_is_read_before_the_registry(self, dialled, monkeypatch, tmp_path):
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        _write(tmp_path, _server())
        monkeypatch.setenv("EXA_PROD", _SECRET)

        def _registry(*_args: Any, **_kwargs: Any) -> Any:
            raise AssertionError("the registry was asked about a server the file names")

        monkeypatch.setattr(mcp_servers, "_registered_server", _registry)

        mcp_servers.mcp_tools(_URL)

        assert dialled.headers == {"Authorization": f"Bearer {_SECRET}"}

    def test_a_server_the_file_does_not_name_is_asked_of_the_registry(self, dialled, monkeypatch, tmp_path):
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        _write(tmp_path, _server(url="https://other.example.test/mcp"))
        asked: list[str] = []

        def _registry(url: str, timeout_s: float) -> Any:
            asked.append(url)
            return None

        monkeypatch.setattr(mcp_servers, "_registered_server", _registry)

        with pytest.raises(ValueError, match="tool-servers create"):
            mcp_servers.mcp_tools(_URL)
        assert asked == [_URL]


class TestAMalformedFileIsRefusedNamingTheField:
    @pytest.mark.parametrize(
        ("document", "field"),
        [
            ([], "servers"),
            ({}, "servers"),
            ({"servers": {}}, "servers"),
            ({"servers": [], "extra": 1}, "extra"),
            ({"servers": ["x"]}, "servers[0]"),
            ({"servers": [{k: v for k, v in _server().items() if k != "url"}]}, "servers[0].url"),
            ({"servers": [_server(url=7)]}, "servers[0].url"),
            ({"servers": [_server(url="https://x.test/mcp?k=v")]}, "servers[0].url"),
            ({"servers": [_server(credential_name=None)]}, "servers[0].credential_name"),
            ({"servers": [_server(placement="header")]}, "servers[0].placement"),
            ({"servers": [_server(placement="")]}, "servers[0].placement"),
            ({"servers": [_server(credential_name="")]}, "servers[0].credential_name"),
            ({"servers": [_server(placement="query_param")]}, "servers[0].query_param_name"),
            ({"servers": [_server(placement="oauth_client_credentials")]}, "servers[0].oauth_token_url"),
            (
                {"servers": [_server(placement="oauth_client_credentials", oauth_token_url="https://a.test/t")]},
                "servers[0].oauth_client_id",
            ),
            ({"servers": [_server(query_param_name="k")]}, "servers[0].query_param_name"),
            ({"servers": [_server(colour="blue")]}, "servers[0].colour"),
            ({"servers": [_server(tools={})]}, "servers[0].tools"),
            ({"servers": [_server(tools=[{**_CATALOG_ANSWER, "name": ""}])]}, "servers[0].tools[0].name"),
            (
                {"servers": [_server(tools=[{k: v for k, v in _CATALOG_ANSWER.items() if k != "schema_hash"}])]},
                "servers[0].tools[0].schema_hash",
            ),
            (
                {"servers": [_server(tools=[{**_CATALOG_ANSWER, "input_schema": []}])]},
                "servers[0].tools[0].input_schema",
            ),
            ({"servers": [_server(tools=[{**_CATALOG_ANSWER, "extra": 1}])]}, "servers[0].tools[0].extra"),
            ({"servers": [_server(), _server()]}, "servers[1].url"),
        ],
    )
    def test_the_refusal_names_the_field(self, dialled, tmp_path, document, field):
        (tmp_path / "mcp_servers.json").write_text(json.dumps(document))

        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools(_URL)

        message = str(excinfo.value)
        assert field in message
        assert "mcp_servers.json" in message
        assert dialled.url is None

    def test_a_file_that_is_not_json_is_refused_naming_the_file(self, dialled, tmp_path):
        (tmp_path / "mcp_servers.json").write_text("{not json")

        with pytest.raises(ValueError, match="mcp_servers.json"):
            mcp_servers.mcp_tools(_URL)


class TestTheSecretIsNeverShown:
    def _every_placement(self) -> list[dict[str, Any]]:
        return [
            _server(),
            _server(placement="query_param", query_param_name="exaApiKey"),
            _server(
                placement="oauth_client_credentials",
                oauth_token_url="https://auth.example.test/token",
                oauth_client_id="cid",
            ),
        ]

    def test_not_on_a_tool_its_reference_or_its_repr(self, dialled, monkeypatch, tmp_path):
        monkeypatch.setenv("EXA_PROD", _SECRET)
        monkeypatch.setattr(mcp_servers, "_exchange_client_credentials", lambda auth, timeout_s: "access-abc")
        for entry in self._every_placement():
            _write(tmp_path, entry)
            for tool in mcp_servers.mcp_tools(_URL):
                assert _SECRET not in repr(tool)
                assert _SECRET not in repr(mcp_servers.mcp_tool_reference(tool))
                assert _SECRET not in repr(vars(tool))

    def test_not_in_a_connection_error(self, monkeypatch, tmp_path):
        """A transport error names the URL it dialled, and a query-param URL carries the key."""
        monkeypatch.setenv("EXA_PROD", _SECRET)
        _write(tmp_path, _server(placement="query_param", query_param_name="exaApiKey"))

        def _fails(url: str, headers: dict[str, str], timeout_s: float) -> Any:
            raise httpx.ConnectError(f"could not reach {url} with {headers}")

        monkeypatch.setattr(mcp_servers, "_connect", _fails)

        with pytest.raises(ConnectionError) as excinfo:
            mcp_servers.mcp_tools(_URL)

        assert _SECRET not in str(excinfo.value)
        assert excinfo.value.__cause__ is None
        assert excinfo.value.__suppress_context__
        assert _URL in str(excinfo.value)

    def test_not_in_a_declaration_only_tools_error(self, dialled, tmp_path):
        _write(tmp_path, _server())
        tool = mcp_servers.mcp_tools(_URL)[0]
        with pytest.raises(RuntimeError) as excinfo:
            tool(question="sky", style="word")
        assert _SECRET not in str(excinfo.value)


class TestAnExplicitSecretIsNeverShown:
    """`auth=` spends a secret the caller passed, and it stays out of errors as well."""

    def test_not_in_a_connection_error(self, monkeypatch):
        def _fails(url: str, headers: dict[str, str], timeout_s: float) -> Any:
            raise httpx.ConnectError(f"could not reach {url}")

        monkeypatch.setattr(mcp_servers, "_connect", _fails)

        with pytest.raises(ConnectionError) as excinfo:
            mcp_servers.mcp_tools(_URL, auth=mcp_servers.QueryParam("exaApiKey", _SECRET))

        assert _SECRET not in str(excinfo.value)
        assert excinfo.value.__suppress_context__
        assert _URL in str(excinfo.value)

    def test_not_in_an_error_its_cause_carries(self, monkeypatch):
        def _fails(url: str, headers: dict[str, str], timeout_s: float) -> Any:
            try:
                raise httpx.ConnectError(f"could not reach {url}")
            except httpx.ConnectError as inner:
                raise RuntimeError("the session did not open") from inner

        monkeypatch.setattr(mcp_servers, "_connect", _fails)

        with pytest.raises(ConnectionError) as excinfo:
            mcp_servers.mcp_tools(_URL, auth=mcp_servers.QueryParam("exaApiKey", _SECRET))

        assert _SECRET not in str(excinfo.value)

    def test_an_error_that_names_no_secret_is_raised_as_it_was(self, monkeypatch):
        def _slow(url: str, headers: dict[str, str], timeout_s: float) -> Any:
            raise TimeoutError("the server did not answer")

        monkeypatch.setattr(mcp_servers, "_connect", _slow)

        with pytest.raises(TimeoutError, match="did not answer"):
            mcp_servers.mcp_tools(_URL, auth=mcp_servers.Bearer(_SECRET))


class TestExplicitAuthStillWins:
    def test_auth_is_used_over_the_variable(self, dialled, monkeypatch, tmp_path):
        _write(tmp_path, _server())
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tools = mcp_servers.mcp_tools(_URL, auth=mcp_servers.Bearer("explicit"))

        assert dialled.headers == {"Authorization": "Bearer explicit"}
        assert [tool.name for tool in tools] == ["catalog_answer"], "the file's pins still apply"

    def test_auth_works_with_no_file_and_no_platform(self, dialled):
        tools = mcp_servers.mcp_tools(_URL, auth=mcp_servers.Bearer("explicit"))

        assert dialled.headers == {"Authorization": "Bearer explicit"}
        assert sorted(tool.name for tool in tools) == ["catalog_answer", "not_pinned"]


def _platform(server: dict[str, Any], tools: list[dict[str, Any]]) -> Any:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/org/tool-servers":
            return httpx.Response(200, json={"tool_servers": [server]})
        return httpx.Response(200, json={"server": server, "tools": tools})

    return answer


class TestFromTheRegistry:
    def _configure(self, monkeypatch: pytest.MonkeyPatch, server: dict[str, Any]) -> None:
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        real_client = httpx.Client
        tools = [
            {**_CATALOG_ANSWER, "allow_listed": True},
            {**_CATALOG_ANSWER, "name": "denied", "allow_listed": False},
        ]
        monkeypatch.setattr(
            mcp_servers.httpx,
            "Client",
            lambda **kwargs: real_client(**kwargs, transport=httpx.MockTransport(_platform(server, tools))),
        )

    def test_a_registry_that_states_the_placement_is_used_like_the_file(self, dialled, monkeypatch):
        self._configure(
            monkeypatch,
            {
                "id": "ts_x",
                "url": _URL,
                "credential_name": "exa-prod",
                "placement": "query_param",
                "query_param_name": "exaApiKey",
            },
        )
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tools = mcp_servers.mcp_tools(_URL)

        assert dialled.url == f"{_URL}?exaApiKey={_SECRET}"
        assert [tool.name for tool in tools] == ["catalog_answer"]

    def test_a_registry_that_states_no_placement_builds_declarations(self, dialled, monkeypatch):
        """Serve leaves the placement out when credentialed-egress's listing cannot state it."""
        self._configure(monkeypatch, {"id": "ts_x", "url": _URL, "credential_name": "exa-prod"})
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tools = mcp_servers.mcp_tools(_URL)

        assert dialled.url is None
        with pytest.raises(RuntimeError) as excinfo:
            tools[0](question="sky", style="word")
        message = str(excinfo.value)
        assert "mcp_servers.json" in message
        assert _SECRET not in message


# --------------------------------------------------------------------------
# A real MCP client against fake-tool-server
# --------------------------------------------------------------------------

_FAKE_TOOL_SERVER = Path(__file__).resolve().parents[2] / "fake-tool-server"


@pytest.fixture
def tool_server(request: pytest.FixtureRequest) -> Iterator[Any]:
    """Start fake-tool-server checking the credential the test names, and stop it after."""
    pytest.importorskip("mcp")
    environment: dict[str, str] = request.param
    import os

    env = {**os.environ, **environment}
    process = subprocess.Popen(
        [sys.executable, "-m", "cmpnd_fake_tool_server", "--port", "0"],
        cwd=_FAKE_TOOL_SERVER,
        env=env,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        line = process.stdout.readline()
        origin = line.split("listening on ", 1)[1].split()[0].removesuffix("/mcp")
        yield _Running(origin)
    finally:
        process.terminate()
        process.wait(timeout=10)


class _Running:
    def __init__(self, origin: str) -> None:
        self.origin = origin
        self.url = f"{origin}/mcp"

    def calls(self) -> dict[str, Any]:
        with urllib.request.urlopen(f"{self.origin}/calls", timeout=5) as response:
            return json.loads(response.read())


class _TokenEndpoint(BaseHTTPRequestHandler):
    """An OAuth token endpoint that grants `access-abc` to the right client secret."""

    def do_POST(self) -> None:
        form = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        good = form.get("client_secret") == [_SECRET] and form.get("client_id") == ["cid"]
        body = json.dumps({"access_token": "access-abc"} if good else {"error": "invalid_client"}).encode()
        self.send_response(200 if good else 401)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args: Any) -> None:
        pass


@pytest.fixture
def token_endpoint() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _TokenEndpoint)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/token"
    finally:
        server.shutdown()
        server.server_close()


def _answer_text(result: Any) -> str:
    return result if isinstance(result, str) else str(result)


class TestARealCallCarriesTheCredential:
    @pytest.mark.parametrize("tool_server", [{"CMPND_FAKE_TOOL_SERVER_CREDENTIAL": _SECRET}], indirect=True)
    def test_bearer(self, tool_server, monkeypatch, tmp_path, caplog):
        caplog.set_level(logging.DEBUG)
        _write(tmp_path, _server(url=tool_server.url))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tool = mcp_servers.mcp_tools(tool_server.url)[0]

        assert "blue" in _answer_text(asyncio.run(tool.acall(question="the sky?", style="word")))
        assert tool_server.calls()["refused"] == 0
        assert _SECRET not in caplog.text

    @pytest.mark.parametrize(
        "tool_server",
        [{"CMPND_FAKE_TOOL_SERVER_CREDENTIAL": _SECRET, "CMPND_FAKE_TOOL_SERVER_QUERY_PARAM": "apiKey"}],
        indirect=True,
    )
    def test_query_param(self, tool_server, monkeypatch, tmp_path, caplog):
        caplog.set_level(logging.DEBUG)
        _write(tmp_path, _server(url=tool_server.url, placement="query_param", query_param_name="apiKey"))
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tool = mcp_servers.mcp_tools(tool_server.url)[0]

        assert "blue" in _answer_text(asyncio.run(tool.acall(question="the sky?", style="word")))
        assert tool_server.calls()["refused"] == 0
        assert _SECRET not in caplog.text, "the URL carrying the key reached a log"

    @pytest.mark.parametrize("tool_server", [{"CMPND_FAKE_TOOL_SERVER_CREDENTIAL": "access-abc"}], indirect=True)
    def test_oauth_client_credentials(self, tool_server, token_endpoint, monkeypatch, tmp_path, caplog):
        caplog.set_level(logging.DEBUG)
        _write(
            tmp_path,
            _server(
                url=tool_server.url,
                placement="oauth_client_credentials",
                oauth_token_url=token_endpoint,
                oauth_client_id="cid",
            ),
        )
        monkeypatch.setenv("EXA_PROD", _SECRET)

        tool = mcp_servers.mcp_tools(tool_server.url)[0]

        assert "blue" in _answer_text(asyncio.run(tool.acall(question="the sky?", style="word")))
        assert tool_server.calls()["refused"] == 0
        assert _SECRET not in caplog.text

    @pytest.mark.parametrize(
        "tool_server",
        [{"CMPND_FAKE_TOOL_SERVER_CREDENTIAL": _SECRET, "CMPND_FAKE_TOOL_SERVER_QUERY_PARAM": "apiKey"}],
        indirect=True,
    )
    def test_explicit_query_param_auth_stays_out_of_the_logs(self, tool_server, caplog):
        caplog.set_level(logging.DEBUG)

        tool = mcp_servers.mcp_tools(tool_server.url, auth=mcp_servers.QueryParam("apiKey", _SECRET))[0]

        assert "blue" in _answer_text(asyncio.run(tool.acall(question="the sky?", style="word")))
        assert tool_server.calls()["refused"] == 0
        assert _SECRET not in caplog.text, "the URL carrying the key reached a log"

    @pytest.mark.parametrize("tool_server", [{}], indirect=True)
    def test_no_credential(self, tool_server, tmp_path):
        _write(tmp_path, _server(url=tool_server.url, credential_name="", placement=""))

        tool = mcp_servers.mcp_tool(tool_server.url, "catalog_answer", result_mode="structured")

        assert "blue" in _answer_text(tool(question="the sky?", style="word"))
        assert "blue" in _answer_text(asyncio.run(tool.acall(question="the sky?", style="word")))

    @pytest.mark.parametrize("tool_server", [{"CMPND_FAKE_TOOL_SERVER_CREDENTIAL": _SECRET}], indirect=True)
    def test_unset_variable_never_reaches_the_server(self, tool_server, tmp_path):
        _write(tmp_path, _server(url=tool_server.url))

        tool = mcp_servers.mcp_tools(tool_server.url)[0]

        with pytest.raises(RuntimeError, match="EXA_PROD"):
            tool(question="the sky?", style="word")
        assert tool_server.calls() == {"by_tool": {}, "total": 0, "refused": 0}
