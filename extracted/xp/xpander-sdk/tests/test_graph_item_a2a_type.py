"""The SDK reads an `a2a` graph item from the registry, and every existing graph item parses as before."""

import pytest

from xpander_sdk.modules.agents.models.agent import AgentGraphItem, AgentGraphItemType

EXISTING = [
    {"id": "g-mcp", "item_id": "mcp-1", "type": "mcp", "targets": [],
     "settings": {"mcp_settings": {"type": "remote", "name": "Jira", "url": "https://mcp.example.com/mcp"}}},
    {"id": "g-skills", "item_id": "skills", "type": "skills", "targets": [],
     "settings": {"skills_settings": {"enabled_skills": ["web-search"]}}},
    {"id": "g-agent", "item_id": "agent-2", "type": "agent", "targets": []},
]


@pytest.mark.parametrize("raw", EXISTING, ids=lambda r: r["type"])
def test_existing_items_parse_and_carry_no_a2a_settings(raw):
    item = AgentGraphItem.model_validate(raw)
    assert item.type.value == raw["type"]
    assert item.settings is None or item.settings.a2a_settings is None
    assert AgentGraphItem.model_validate_json(item.model_dump_json()) == item


def test_an_a2a_item_names_its_registry_entry():
    item = AgentGraphItem.model_validate(
        {"id": "g-a2a", "item_id": "reg-1", "type": "a2a", "targets": [], "settings": {"a2a_settings": {"registry_id": "reg-1"}}}
    )
    assert item.type == AgentGraphItemType.A2A and item.settings.a2a_settings.registry_id == "reg-1"
