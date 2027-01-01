"""MCP APIs: a connection API that is a remote MCP server, limited to the declared tools."""

import json
import os
from importlib.metadata import version
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    ApiKeyConnection,
    Bearer,
    ClientCredentialsConnection,
    McpApi,
    McpTool,
    OAuth2Connection,
    Secret,
    SlackConnection,
    XeroConnection,
)
from segmentstream_connections._inspection import connections_manifest, inspect_connections

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/mcp-connections.json"
MCP_URL = "https://api.githubcopilot.com/mcp"
REPOSITORY = {"owner": "segmentstream", "repo": "segmentstream"}
API_KEY = {
    "key": "github",
    "name": "GitHub",
    "provider": "github",
    "headers": {"Authorization": Bearer(Secret(label="Token"))},
}
OAUTH = {
    "key": "oauth",
    "name": "Custom OAuth",
    "provider": "example",
    "authorization_url": "https://auth.example.com/authorize",
    "token_url": "https://auth.example.com/token",
    "client_id": Secret(),
    "client_secret": Secret(),
    "scopes": ("read",),
}
CLIENT_CREDENTIALS = {
    "key": "client_credentials",
    "name": "Client credentials",
    "provider": "example",
    "token_url": "https://auth.example.com/token",
}
DECLARATIONS = [
    (ApiKeyConnection, API_KEY),
    (OAuth2Connection, OAUTH),
    (ClientCredentialsConnection, CLIENT_CREDENTIALS),
]


def github_mcp() -> McpApi:
    return McpApi(
        MCP_URL,
        tools={
            "search_code": McpTool.read(),
            "get_file_contents": McpTool.read(**REPOSITORY),
            "issue_write": McpTool.write(method="create", **REPOSITORY),
        },
    )


def test_mcp_tools_declare_access_and_fixed_values() -> None:
    assert McpTool.read() == McpTool(access="read", fixed={})
    tool = McpTool.write(method="create", limit=5, draft=False)

    assert tool.access == "write"
    assert tool.fixed == {"method": "create", "limit": 5, "draft": False}
    assert type(tool.fixed["draft"]) is bool
    assert type(tool.fixed["limit"]) is int


@pytest.mark.parametrize("declaration,arguments", DECLARATIONS)
def test_every_http_connection_accepts_mcp_apis_and_keeps_apis_as_urls(
    declaration, arguments
) -> None:
    mcp = github_mcp()
    connection = declaration(
        **arguments,
        apis={"api": "https://api.github.com/repos/o/r", "mcp": mcp},
        default_api="api",
    )

    # A REST base gains its slash; an MCP endpoint stays exactly as declared.
    assert connection.apis == {
        "api": "https://api.github.com/repos/o/r/",
        "mcp": MCP_URL,
    }
    assert all(isinstance(url, str) for url in connection.apis.values())
    assert connection.mcp == {"mcp": mcp}
    assert connection.mcp["mcp"].url == MCP_URL


@pytest.mark.parametrize("declaration,arguments", DECLARATIONS)
def test_connections_without_mcp_apis_have_none_and_manifests_without_mcp(
    declaration, arguments
) -> None:
    connection = declaration(**arguments, apis={"api": "https://api.example.com/"})

    assert connection.mcp == {}
    [item] = connections_manifest((connection,))["connections"]
    assert "mcp" not in item


@pytest.mark.parametrize("declaration,arguments", DECLARATIONS)
def test_manifest_writes_each_mcp_api_with_access_and_fixed_values(declaration, arguments) -> None:
    connection = declaration(
        **arguments, apis={"api": "https://api.example.com/", "mcp": github_mcp()}
    )

    manifest = connections_manifest((connection,))
    [item] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert item["apis"]["mcp"] == MCP_URL
    assert item["mcp"] == {
        "mcp": {
            "tools": {
                "search_code": {"access": "read", "fixed": {}},
                "get_file_contents": {"access": "read", "fixed": REPOSITORY},
                "issue_write": {"access": "write", "fixed": {"method": "create", **REPOSITORY}},
            }
        }
    }


def test_read_only_connections_may_declare_mcp_apis() -> None:
    connection = ApiKeyConnection(**API_KEY, read_only=True, apis={"mcp": github_mcp()})

    [item] = connections_manifest((connection,))["connections"]
    assert item["readOnly"] is True
    assert set(item["mcp"]["mcp"]["tools"]) == {"search_code", "get_file_contents", "issue_write"}


def test_the_mcp_declaration_distinguishes_otherwise_equal_connections() -> None:
    url_only = ApiKeyConnection(**API_KEY, apis={"mcp": MCP_URL + "/"})
    declared = ApiKeyConnection(
        **API_KEY, apis={"mcp": McpApi(MCP_URL + "/", tools={"x": McpTool.read()})}
    )

    assert url_only.apis == declared.apis
    assert url_only != declared


@pytest.mark.parametrize(
    "name",
    [
        "a",
        "search_code",
        "get_file_contents2",
        "v2_list",
        "x" * 64,
        "a_" + "b" * 62,
    ],
)
def test_mcp_tool_names_are_snake_case_of_at_most_64_characters(name: str) -> None:
    assert set(McpApi(MCP_URL, tools={name: McpTool.read()}).tools) == {name}


@pytest.mark.parametrize(
    "name",
    [
        "",
        "Search",
        "searchCode",
        "_search",
        "search_",
        "search__code",
        "2fa",
        "search-code",
        "search.code",
        "x" * 65,
    ],
)
def test_mcp_tool_names_are_refused_unless_snake_case(name: str) -> None:
    with pytest.raises(ValidationError, match="snake_case"):
        McpApi(MCP_URL, tools={name: McpTool.read()})


def test_mcp_apis_allow_one_to_one_hundred_tools() -> None:
    assert len(McpApi(MCP_URL, tools={f"t{i}": McpTool.read() for i in range(100)}).tools) == 100
    with pytest.raises(ValidationError, match="1 to 100 tools"):
        McpApi(MCP_URL, tools={})
    with pytest.raises(ValidationError, match="1 to 100 tools"):
        McpApi(MCP_URL, tools={f"t{i}": McpTool.read() for i in range(101)})


@pytest.mark.parametrize("tool", ["read", None, {"access": "admin"}, {"access": "read", "x": 1}])
def test_mcp_tools_must_be_declarations(tool: object) -> None:
    with pytest.raises(ValidationError):
        McpApi(MCP_URL, tools={"search_code": tool})  # type: ignore[dict-item]


@pytest.mark.parametrize("access", ["Read", "admin", "", None])
def test_mcp_tool_access_is_read_or_write(access: object) -> None:
    with pytest.raises(ValidationError):
        McpTool(access=access, fixed={})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "fixed",
    [
        {"owner": None},
        {"labels": ["bug"]},
        {"filter": {"state": "open"}},
        {"limit": float("nan")},
        {"limit": float("inf")},
        {"ratio": 0.5},
        {"limit": 1e16},
        {"body": "x" * 1025},
        {"body": "\U0001f600" * 513},
        {"1owner": "o"},
        {"owner-name": "o"},
        {"x" * 65: "o"},
        {f"a{i}": i for i in range(17)},
    ],
)
def test_fixed_values_are_named_json_scalars(fixed: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        McpTool.write(**fixed)  # type: ignore[arg-type]


def test_fixed_values_allow_sixteen_named_scalars_and_long_strings() -> None:
    fixed = {f"_a{i}": i for i in range(15)} | {"Body": "x" * 1024}

    assert McpTool.write(**fixed).fixed == fixed


@pytest.mark.parametrize(
    "url",
    [
        "http://api.example.com/mcp",
        "https://localhost/mcp",
        "https://10.0.0.1/mcp",
        "https://api.example.com/mcp?x=1",
        "https://user:secret@api.example.com/mcp",
        "https://api.example.com:8443/mcp",
        "https://api.example.com/a/../mcp",
    ],
)
def test_mcp_api_urls_are_validated_like_any_api(url: str) -> None:
    with pytest.raises(ValidationError):
        McpApi(url, tools={"search_code": McpTool.read()})


def test_mcp_api_names_are_validated_like_any_api() -> None:
    with pytest.raises(ValidationError, match="lowercase identifiers"):
        ApiKeyConnection(**API_KEY, apis={"MCP": github_mcp()})


def test_mcp_apis_count_towards_the_api_limit() -> None:
    apis: dict[str, str | McpApi] = {f"api{i}": "https://api.example.com/" for i in range(16)}
    with pytest.raises(ValidationError, match="at most 16 HTTP APIs"):
        ApiKeyConnection(**API_KEY, apis={**apis, "mcp": github_mcp()})


@pytest.mark.parametrize(
    "declaration,arguments",
    [(SlackConnection, {"key": "slack"}), (XeroConnection, {"key": "xero"})],
)
def test_presets_with_fixed_apis_do_not_accept_mcp_apis(declaration, arguments) -> None:
    with pytest.raises(ValidationError, match="accepts only key"):
        declaration(**arguments, apis={"mcp": github_mcp()})


def test_inspection_loads_mcp_apis_from_workspace_connections(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "connections.py").write_text(
        """
from segmentstream_connections import ApiKeyConnection, Bearer, McpApi, McpTool, Secret

REPOSITORY = {"owner": "segmentstream", "repo": "segmentstream"}

connections = (
    ApiKeyConnection(
        key="github",
        name="GitHub",
        provider="github",
        headers={"Authorization": Bearer(Secret(label="Token"))},
        apis={
            "api": "https://api.github.com/repos/segmentstream/segmentstream/",
            "mcp": McpApi(
                "https://api.githubcopilot.com/mcp/",
                tools={
                    "search_code": McpTool.read(),
                    "issue_write": McpTool.write(method="create", **REPOSITORY),
                },
            ),
        },
        default_api="api",
    ),
)
""".lstrip(),
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 27
    assert manifest["sdkVersion"] == version("segmentstream-connections")
    [item] = manifest["connections"]
    assert item["apis"] == {
        "api": "https://api.github.com/repos/segmentstream/segmentstream/",
        "mcp": "https://api.githubcopilot.com/mcp/",
    }
    assert item["defaultApi"] == "api"
    assert item["mcp"] == {
        "mcp": {
            "tools": {
                "issue_write": {
                    "access": "write",
                    "fixed": {
                        "method": "create",
                        "owner": "segmentstream",
                        "repo": "segmentstream",
                    },
                },
                "search_code": {"access": "read", "fixed": {}},
            }
        }
    }


def test_shared_mcp_connections_manifest_fixture() -> None:
    """The SDK-owned MCP contract that backend-next's manifest and proxy tests read."""
    declarations = (
        ApiKeyConnection(
            **API_KEY,
            apis={"api": "https://api.github.com/repos/segmentstream/segmentstream/"}
            | {"mcp": github_mcp()},
            default_api="api",
        ),
        ApiKeyConnection(
            **{**API_KEY, "key": "github_read"},
            read_only=True,
            apis={"mcp": github_mcp()},
        ),
        OAuth2Connection(
            **OAUTH,
            apis={
                "mcp": McpApi(
                    "https://mcp.example.com/",
                    tools={"lookup": McpTool.read(limit=10, exact=True)},
                )
            },
        ),
        ClientCredentialsConnection(
            **CLIENT_CREDENTIALS,
            apis={
                "rest": "https://api.example.com/",
                "mcp": McpApi(
                    "https://api.example.com/mcp", tools={"create_item": McpTool.write()}
                ),
            },
            default_api="rest",
        ),
    )
    manifest = {**connections_manifest(declarations), "sdkVersion": "0.0.0"}
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered


@pytest.mark.parametrize("value", [2**53, -(2**53), 9007199254740993])
def test_fixed_integers_beyond_javascript_precision_are_refused(value: int) -> None:
    with pytest.raises(ValidationError, match="2\\*\\*53 - 1"):
        McpTool.write(record_id=value)


def test_fixed_integers_within_javascript_precision_are_kept() -> None:
    assert McpTool.write(record_id=2**53 - 1, other=-(2**53 - 1)).fixed == {
        "record_id": 2**53 - 1,
        "other": -(2**53 - 1),
    }


def test_mcp_endpoints_are_kept_exactly_as_declared() -> None:
    connection = ApiKeyConnection(
        key="linear",
        name="Linear",
        provider="linear",
        headers={"Authorization": Bearer(Secret())},
        apis={
            "api": "https://api.example.com/v1",
            "mcp": McpApi("https://mcp.example.com/mcp", tools={"search": McpTool.read()}),
        },
        default_api="api",
    )

    # A REST base gains its slash; an MCP endpoint is called exactly where the provider serves it.
    assert connection.apis == {
        "api": "https://api.example.com/v1/",
        "mcp": "https://mcp.example.com/mcp",
    }
    [item] = connections_manifest((connection,))["connections"]
    assert item["apis"]["mcp"] == "https://mcp.example.com/mcp"


def test_tiktok_ads_declares_mcp_tools_on_its_managed_server() -> None:
    from segmentstream_connections import TikTokAdsConnection

    connection = TikTokAdsConnection(
        key="tiktok_ads",
        mcp_tools={
            "report_integrated_get": McpTool.read(),
            "campaign_create": McpTool.write(advertiser_id="7000000000000000000"),
        },
    )
    item = connections_manifest((connection,))
    assert item["schemaVersion"] == 30
    assert item["connections"][0]["mcp"] == {
        "mcp": {
            "tools": {
                "report_integrated_get": {"access": "read", "fixed": {}},
                "campaign_create": {
                    "access": "write",
                    "fixed": {"advertiser_id": "7000000000000000000"},
                },
            }
        }
    }
    plain = connections_manifest((TikTokAdsConnection(key="tiktok_ads"),))
    assert "mcp" not in plain["connections"][0]


@pytest.mark.parametrize("name", ["campaign_create", "pangle_block_list", "report_task_cancel"])
def test_tiktok_ads_refuses_a_read_declaration_of_a_tool_that_may_write(name: str) -> None:
    from segmentstream_connections import TikTokAdsConnection

    with pytest.raises(ValidationError, match="McpTool.write"):
        TikTokAdsConnection(key="tiktok_ads", mcp_tools={name: McpTool.read()})
    TikTokAdsConnection(key="tiktok_ads", mcp_tools={name: McpTool.write()})
