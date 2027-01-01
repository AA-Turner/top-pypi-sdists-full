"""The client of the context module, which composes its resources."""

from action_platform.remote.resources.context.notes import ContextAPI


class ContextClient(
    ContextAPI,
):
    """Every resource of the context module in one client."""
