"""The client of the live module, which composes its resources."""

from action_platform.remote.resources.live.live import LiveAPI


class LiveClient(
    LiveAPI,
):
    """Every resource of the live module in one client."""
