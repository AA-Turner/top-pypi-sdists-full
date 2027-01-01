"""The client of the hub module, which composes its resources."""

from action_platform.remote.resources.hub.hub import HubAPI


class HubClient(
    HubAPI,
):
    """Every resource of the hub module in one client."""
