"""Apps, their adoption, configuration, change runs, git-flow and insights."""

from action_platform.remote.resources.projects.adoption import AdoptionAPI
from action_platform.remote.resources.projects.apps import AppsAPI
from action_platform.remote.resources.projects.change_runs import ChangeRunsAPI
from action_platform.remote.resources.projects.client import ProjectsClient
from action_platform.remote.resources.projects.configuration import ConfigurationAPI
from action_platform.remote.resources.projects.flow import FlowAPI
from action_platform.remote.resources.projects.insights import InsightsAPI

__all__ = [
    "AdoptionAPI",
    "AppsAPI",
    "ChangeRunsAPI",
    "ConfigurationAPI",
    "FlowAPI",
    "InsightsAPI",
    "ProjectsClient",
]
