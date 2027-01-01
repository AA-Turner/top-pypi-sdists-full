"""The platform's event stream."""

from action_platform.remote.resources.events.client import EventsClient
from action_platform.remote.resources.events.events import EventsAPI

__all__ = [
    "EventsAPI",
    "EventsClient",
]
