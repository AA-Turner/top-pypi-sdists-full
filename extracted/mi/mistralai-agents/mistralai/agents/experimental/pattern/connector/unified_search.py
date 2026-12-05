"""Experimental: a connector that searches the session's connectors in one call."""

from mistralai.vibe_agents.session_workflow.agent_settings import UNIFIED_SEARCH_CONNECTOR_NAME
from mistralai.workflows.plugins.mistralai.connectors.decorator import ConnectorSlot


class UnifiedSearch(ConnectorSlot):
    """Experimental: give the agent Mistral's unified search through the ``unified_search`` connector::

        agents.Agent(
            model="mistral-large-4",
            connectors=[
                agents.all_connectors(),
                agents.pattern.connector.WebSearch(),
                agents.experimental.pattern.connector.UnifiedSearch(),
            ],
        )

    Its ``search`` tool searches the session's connectors in one call and ranks their results together.
    Each call names the connectors that are ready in the session, with their tools, and unified search
    searches only those: add ``WebSearch()`` for it to search the web too. Of those, it searches the kinds
    of connectors it supports, such as Notion or Gmail, and skips the others.

    It calls a connector's tool only when the tool needs no approval: its connector marks it read-only, and
    the agent's permission mode and rules run every call to it without asking. A tool the rules deny is left
    out, and so is a connector with no tool left. It calls those tools itself,
    so the agent's hooks and approvals see one ``search`` call, not the reads behind it. The connector needs
    no sign-in and runs as the session user, so it cannot be combined with ``run_as="deployment"``
    connectors.
    """

    gateway = True

    def __init__(self) -> None:
        super().__init__(UNIFIED_SEARCH_CONNECTOR_NAME)

    def __repr__(self) -> str:
        return "UnifiedSearch()"
