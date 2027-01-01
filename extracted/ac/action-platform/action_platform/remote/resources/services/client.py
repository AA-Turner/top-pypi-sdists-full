"""The client of the services module, which composes its resources."""

from action_platform.remote.resources.services.databases import DatabasesAPI
from action_platform.remote.resources.services.domains import DomainsAPI
from action_platform.remote.resources.services.secrets import SecretsAPI


class ServicesClient(
    DatabasesAPI,
    DomainsAPI,
    SecretsAPI,
):
    """Every resource of the services module in one client."""
