"""An app's services: its secrets, domains and databases."""

from action_platform.remote.resources.services.client import ServicesClient
from action_platform.remote.resources.services.databases import DatabasesAPI
from action_platform.remote.resources.services.domains import DomainsAPI
from action_platform.remote.resources.services.secrets import SecretsAPI

__all__ = [
    "DatabasesAPI",
    "DomainsAPI",
    "SecretsAPI",
    "ServicesClient",
]
