import pytest
from pydantic import ValidationError

from segmentstream_connections import GitHubConnection, McpTool
from segmentstream_connections._inspection import connections_manifest


def test_repository_publishes_a_canonical_bound_address():
    preset = GitHubConnection(key="source", repository="Example/Project", read_only=True)
    manifest = connections_manifest((preset,))
    assert manifest["schemaVersion"] == 29
    assert manifest["connections"][0] == {
        "type": "managed",
        "key": "source",
        "provider": "github",
        "application": "segmentstream",
        "name": "GitHub",
        "scopes": [],
        "repository": "example/project",
        "readOnly": True,
    }


@pytest.mark.parametrize("repo", ["", "owner/..", "a/b/c", "x/%2F", "x/.", "x/y?ref=z", "a/@b"])
def test_repository_rejects_paths(repo):
    with pytest.raises(ValidationError, match="owner/name"):
        GitHubConnection(key="source", repository=repo)


def test_member_access_requires_explicit_consent():
    with pytest.raises(ValidationError, match="as_user=True"):
        GitHubConnection(key="source")
    with pytest.raises(ValidationError, match="without a repository"):
        GitHubConnection(key="source", repository="example/repo", as_user=True)
    member = GitHubConnection(key="source", as_user=True)
    assert "repository" not in connections_manifest((member,))["connections"][0]


def test_github_billing_and_repository_tools_are_separate():
    tools = {
        "issue_write": McpTool.write(owner="acme", repo="project"),
        "search_code": McpTool.read(),
    }
    app = GitHubConnection(key="gh", repository="acme/project", mcp_tools=tools)
    billing = GitHubConnection(
        key="cost", repository="acme/project", read_only=True, billing_only=True
    )
    manifest = connections_manifest((app, billing))
    assert manifest["schemaVersion"] == 30
    repo, costs = manifest["connections"]
    assert repo["mcp"]["mcp"]["tools"]["issue_write"]["fixed"] == {
        "owner": "acme",
        "repo": "project",
    }
    assert "apis" not in repo
    assert costs["readOnly"] and costs["billingOnly"] and "mcp" not in costs
    with pytest.raises(ValidationError):
        GitHubConnection(key="gh", repository="acme/project", billing_only=True)
    with pytest.raises(ValidationError):
        GitHubConnection(
            key="gh", repository="acme/project", billing_only=True, read_only=True, mcp_tools=tools
        )
    own = GitHubConnection(key="gh", application="own", repository="acme/project", mcp_tools=tools)
    own_costs = GitHubConnection(
        key="cost", application="own", repository="acme/project", read_only=True, billing_only=True
    )
    own_manifest = connections_manifest((own, own_costs))
    assert own_manifest["connections"] == [{**item, "application": "own"} for item in (repo, costs)]
    with pytest.raises(ValidationError):
        GitHubConnection(key="gh", repository="acme/else", mcp_tools=tools)
    with pytest.raises(ValidationError):
        GitHubConnection(
            key="gh", repository="acme/project", mcp_tools={"issue_write": McpTool.read()}
        )


def test_one_github_connection_includes_usage_and_keeps_mcp():
    tools = {"issue_read": McpTool.read(owner="acme", repo="project")}
    app = GitHubConnection(
        key="github_app", repository="acme/project", include_billing=True, mcp_tools=tools
    )
    manifest = connections_manifest((app,))
    assert manifest["schemaVersion"] == 31
    (item,) = manifest["connections"]
    assert item["includeBilling"] is True
    assert "billingOnly" not in item and "readOnly" not in item
    assert "issue_read" in item["mcp"]["mcp"]["tools"]
    with pytest.raises(ValidationError):
        GitHubConnection(key="github", as_user=True, include_billing=True)
    with pytest.raises(ValidationError):
        GitHubConnection(
            key="github",
            repository="acme/project",
            include_billing=True,
            billing_only=True,
            read_only=True,
        )


def test_private_repository_oauth_scope_is_only_for_own_app():
    own = GitHubConnection(key="gh", application="own", scopes=("repo", "read:org"))
    assert own.requested_scopes() == ("repo", "read:org")
    assert GitHubConnection(key="gh", application="own").requested_scopes() == ()
    with pytest.raises(ValidationError):
        GitHubConnection(key="gh", scopes=("repo",))
