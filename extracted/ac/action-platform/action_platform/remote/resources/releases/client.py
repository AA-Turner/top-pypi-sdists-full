"""The client of the releases module, which composes its resources."""

from action_platform.remote.resources.releases.ci import CiAPI
from action_platform.remote.resources.releases.release_notes import ReleaseNotesAPI
from action_platform.remote.resources.releases.security import SecurityAPI


class ReleasesClient(
    CiAPI,
    ReleaseNotesAPI,
    SecurityAPI,
):
    """Every resource of the releases module in one client."""
