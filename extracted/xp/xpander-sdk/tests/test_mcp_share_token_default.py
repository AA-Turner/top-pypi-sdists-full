from xpander_sdk.modules.tools_repository.models.mcp import MCPServerDetails


def test_sign_in_reuse_across_agents_is_off_unless_chosen():
    assert MCPServerDetails(url="https://mcp.example.com/mcp").share_user_token_across_other_agents is False
    assert MCPServerDetails(url="https://mcp.example.com/mcp", share_user_token_across_other_agents=True).share_user_token_across_other_agents is True
