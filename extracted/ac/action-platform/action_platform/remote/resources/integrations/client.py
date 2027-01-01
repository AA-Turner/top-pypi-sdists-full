"""The client of the integrations module, which composes its resources."""

from action_platform.remote.resources.integrations.connections import ConnectionsAPI


class IntegrationsClient(
    ConnectionsAPI,
):
    """Every resource of the integrations module in one client."""
