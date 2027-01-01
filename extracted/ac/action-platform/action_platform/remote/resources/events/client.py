"""The client of the events module, which composes its resources."""

from action_platform.remote.resources.events.events import EventsAPI


class EventsClient(
    EventsAPI,
):
    """Every resource of the events module in one client."""
