"""The client of the identity module, which composes its resources."""

from action_platform.remote.resources.identity.access import AccessAPI
from action_platform.remote.resources.identity.directory import DirectoryAPI


class IdentityClient(
    AccessAPI,
    DirectoryAPI,
):
    """Every resource of the identity module in one client."""
