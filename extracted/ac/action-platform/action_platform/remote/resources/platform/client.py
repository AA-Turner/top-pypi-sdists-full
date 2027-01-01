"""The client of the platform module, which composes its resources."""

from action_platform.remote.resources.platform.bulk import BulkAPI
from action_platform.remote.resources.platform.feedback import FeedbackAPI
from action_platform.remote.resources.platform.jobs import JobsAPI
from action_platform.remote.resources.platform.matrix import MatrixAPI


class PlatformClient(
    BulkAPI,
    FeedbackAPI,
    JobsAPI,
    MatrixAPI,
):
    """Every resource of the platform module in one client."""
