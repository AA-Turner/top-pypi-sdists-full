"""The client of the agents module, which composes its resources."""

from action_platform.remote.resources.agents.agents import AgentSessionsAPI


class AgentsClient(
    AgentSessionsAPI,
):
    """Every resource of the agents module in one client."""
