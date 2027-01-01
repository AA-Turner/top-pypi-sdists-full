"""The client of the projects module, which composes its resources."""

from action_platform.remote.resources.projects.adoption import AdoptionAPI
from action_platform.remote.resources.projects.apps import AppsAPI
from action_platform.remote.resources.projects.change_runs import ChangeRunsAPI
from action_platform.remote.resources.projects.configuration import ConfigurationAPI
from action_platform.remote.resources.projects.flow import FlowAPI
from action_platform.remote.resources.projects.insights import InsightsAPI


class ProjectsClient(
    AdoptionAPI,
    AppsAPI,
    ChangeRunsAPI,
    ConfigurationAPI,
    FlowAPI,
    InsightsAPI,
):
    """Every resource of the projects module in one client."""
