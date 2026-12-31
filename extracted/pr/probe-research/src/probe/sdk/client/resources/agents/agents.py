"""AgentsMixin, Client's reads of the team's episodic agents and rules: their settings, templates, activity and the
team's kill switch (twins: app/agents/episodic/management, app/agents/rules/management). Read-only: changing an agent
or a rule takes an owner or admin signed in to the dashboard, never a key."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from probe.generated.api_paths import (
    AGENTS,
    AGENTS_CAPABILITIES,
    AGENTS_TEMPLATES,
    AGENT_ACTIVITY,
    RULES,
    RULES_TEMPLATES,
    RULE_ACTIVITY,
    TEAM_AGENT_ACTIONS_PAUSED,
)


class AgentsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_agents(self) -> list[dict[str, Any]]:
        """``GET /v1/agents``: the team's agents, each with its turns in the last 24 h and a week of actions by
        status. ``NotFoundError`` (``NOT_ENABLED``) where agents are off for the team."""
        return self.transport.get(AGENTS)

    def list_agent_templates(self) -> list[dict[str, Any]]:
        """``GET /v1/agents/templates``: what an agent can be made from, with its defaults."""
        return self.transport.get(AGENTS_TEMPLATES)

    def list_agent_capabilities(self) -> dict[str, Any]:
        """``GET /v1/agents/capabilities``: ``{triggers, actions, schedule_minutes}``, what can set off an agent or
        rule (each trigger with its signals, options and message placeholders) and what it can do (each action with
        ``is_available``), in plain words."""
        return self.transport.get(AGENTS_CAPABILITIES)

    def get_agent_activity(self, agent_id: str, *, limit: int = 50) -> dict[str, Any]:
        """``GET /v1/agents/{id}/activity``: its recent ``wakes`` and ``actions``, newest first. A dry-run
        proposal says ``delivery: never_sent``."""
        return self.transport.get(AGENT_ACTIVITY.format(agent_id=quote(agent_id, safe='')), params={"limit": limit})

    def get_agent_actions_paused(self) -> dict[str, Any]:
        """``GET /v1/team/agent-actions-paused``: ``{paused_at}``, null while agent actions run."""
        return self.transport.get(TEAM_AGENT_ACTIONS_PAUSED)

    def list_rules(self) -> list[dict[str, Any]]:
        """``GET /v1/rules``: the team's "when X happens, do Y" rules, each with a week of what it did. A rule in
        test mode (``is_dry_run``) records what it would do and sends nothing."""
        return self.transport.get(RULES)

    def list_rule_templates(self) -> list[dict[str, Any]]:
        """``GET /v1/rules/templates``: ready rules, each a trigger, an action and a message."""
        return self.transport.get(RULES_TEMPLATES)

    def get_rule_activity(self, rule_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        """``GET /v1/rules/{id}/activity``: its recent actions, newest first."""
        return self.transport.get(RULE_ACTIVITY.format(rule_id=quote(rule_id, safe='')), params={"limit": limit})
