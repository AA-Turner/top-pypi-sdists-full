"""agents: the team's episodic agents and rules, read-only on a client (`agents.py`; twins: app/agents/episodic/management,
app/agents/rules/management)."""

from .agents import AgentsMixin

__all__ = ["AgentsMixin"]
