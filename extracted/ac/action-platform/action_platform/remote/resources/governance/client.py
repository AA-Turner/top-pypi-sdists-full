"""The client of the governance module, which composes its resources."""

from action_platform.remote.resources.governance.approvals import ApprovalsAPI
from action_platform.remote.resources.governance.freezes import FreezesAPI
from action_platform.remote.resources.governance.github import GithubAPI
from action_platform.remote.resources.governance.protection import ProtectionAPI
from action_platform.remote.resources.governance.repository import RepositoryAPI


class GovernanceClient(
    ApprovalsAPI,
    FreezesAPI,
    GithubAPI,
    ProtectionAPI,
    RepositoryAPI,
):
    """Every resource of the governance module in one client."""
