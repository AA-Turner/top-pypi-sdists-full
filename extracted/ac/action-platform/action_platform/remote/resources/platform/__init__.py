"""What every module shares: background jobs, one action on several apps, the platform's offer and feedback."""

from action_platform.remote.resources.platform.bulk import BulkAPI
from action_platform.remote.resources.platform.client import PlatformClient
from action_platform.remote.resources.platform.feedback import FeedbackAPI
from action_platform.remote.resources.platform.jobs import JobsAPI
from action_platform.remote.resources.platform.matrix import MatrixAPI

__all__ = [
    "BulkAPI",
    "FeedbackAPI",
    "JobsAPI",
    "MatrixAPI",
    "PlatformClient",
]
