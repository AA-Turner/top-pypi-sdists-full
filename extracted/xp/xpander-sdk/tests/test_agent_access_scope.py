"""Agents load whatever access scope the platform returns."""

from datetime import datetime, timezone
from typing import Optional

import pytest

from xpander_sdk.modules.agents.models.agent import (
    AgentAccessScope,
    AgentInstructions,
    AgentStatus,
)
from xpander_sdk.modules.agents.models.agent_list import AgentsListItem


def _item(scope: Optional[str]) -> AgentsListItem:
    return AgentsListItem(
        id="a",
        name="Support Bot",
        icon="bot",
        instructions=AgentInstructions(),
        status=AgentStatus.ACTIVE,
        organization_id="o",
        created_at=datetime.now(timezone.utc),
        access_scope=scope,
    )


@pytest.mark.parametrize(
    "scope,expected",
    [
        ("project", AgentAccessScope.Project),
        ("organizational", AgentAccessScope.Organizational),
        ("personal", AgentAccessScope.Personal),
        (None, None),
    ],
)
def test_known_scopes_parse(
    scope: Optional[str], expected: Optional[AgentAccessScope]
) -> None:
    assert _item(scope).access_scope == expected


def test_unknown_scope_loads_as_unset() -> None:
    assert _item("some_future_scope").access_scope is None


def test_default_stays_organizational() -> None:
    item = AgentsListItem(
        id="a",
        name="n",
        icon="i",
        instructions=AgentInstructions(),
        status=AgentStatus.ACTIVE,
        organization_id="o",
        created_at=datetime.now(timezone.utc),
    )
    assert item.access_scope == AgentAccessScope.Organizational
