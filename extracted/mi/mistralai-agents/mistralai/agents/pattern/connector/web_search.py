"""A connector that gives the agent web search and page fetching."""

from __future__ import annotations

from mistralai.workflows.plugins.mistralai.connectors.decorator import ConnectorSlot


class WebSearch(ConnectorSlot):
    """Give the agent web search and page fetching through Mistral's ``web_search`` connector::

        agents.Agent(
            model="mistral-large-4",
            connectors=[agents.all_connectors(), agents.pattern.connector.WebSearch()],
        )

    The agent finds the connector through tool discovery and calls ``web_search`` to search and
    ``open_url`` to read a page. Like every connector, it needs programmatic tool calling, which is on by
    default. The connector needs no sign-in and runs as the session user, so it cannot be combined with
    ``run_as="deployment"`` connectors, and the agent's deployment must be hardened, which ``agents deploy``
    and ``agents serve`` do for you. To run the agent without web access, leave it out.
    """

    gateway = True

    def __init__(self) -> None:
        super().__init__("web_search")

    def __repr__(self) -> str:
        return "WebSearch()"
