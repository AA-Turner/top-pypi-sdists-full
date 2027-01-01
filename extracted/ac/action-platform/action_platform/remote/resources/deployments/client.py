"""The client of the deployments module, which composes its resources."""

from action_platform.remote.resources.deployments.deploy import DeployAPI
from action_platform.remote.resources.deployments.observe import ObserveAPI


class DeploymentsClient(
    DeployAPI,
    ObserveAPI,
):
    """Every resource of the deployments module in one client."""
