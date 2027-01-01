"""The hosted platform's API, one class per resource grouped in one client per API module; `Remote` composes the clients."""

from action_platform.remote.resources.agents import AgentsClient, AgentSessionsAPI
from action_platform.remote.resources.ai import AiAPI, AiClient, AiFixAPI
from action_platform.remote.resources.base import Resource
from action_platform.remote.resources.context import ContextAPI, ContextClient
from action_platform.remote.resources.deployments import (
    DeployAPI,
    DeploymentsClient,
    ObserveAPI,
)
from action_platform.remote.resources.events import EventsAPI, EventsClient
from action_platform.remote.resources.governance import (
    ApprovalsAPI,
    FreezesAPI,
    GithubAPI,
    GovernanceClient,
    ProtectionAPI,
    RepositoryAPI,
)
from action_platform.remote.resources.hub import HubAPI, HubClient
from action_platform.remote.resources.identity import (
    AccessAPI,
    DirectoryAPI,
    IdentityClient,
)
from action_platform.remote.resources.integrations import (
    ConnectionsAPI,
    IntegrationsClient,
)
from action_platform.remote.resources.live import LiveAPI, LiveClient
from action_platform.remote.resources.platform import (
    BulkAPI,
    FeedbackAPI,
    JobsAPI,
    MatrixAPI,
    PlatformClient,
)
from action_platform.remote.resources.projects import (
    AdoptionAPI,
    AppsAPI,
    ChangeRunsAPI,
    ConfigurationAPI,
    FlowAPI,
    InsightsAPI,
    ProjectsClient,
)
from action_platform.remote.resources.releases import (
    CiAPI,
    ReleaseNotesAPI,
    ReleasesClient,
    SecurityAPI,
)
from action_platform.remote.resources.services import (
    DatabasesAPI,
    DomainsAPI,
    SecretsAPI,
    ServicesClient,
)

__all__ = [
    "AccessAPI",
    "AdoptionAPI",
    "AgentSessionsAPI",
    "AgentsClient",
    "AiAPI",
    "AiClient",
    "AiFixAPI",
    "ApprovalsAPI",
    "AppsAPI",
    "BulkAPI",
    "ChangeRunsAPI",
    "CiAPI",
    "ConfigurationAPI",
    "ConnectionsAPI",
    "ContextAPI",
    "ContextClient",
    "DeployAPI",
    "DeploymentsClient",
    "DatabasesAPI",
    "DirectoryAPI",
    "DomainsAPI",
    "EventsAPI",
    "EventsClient",
    "FeedbackAPI",
    "FlowAPI",
    "FreezesAPI",
    "GithubAPI",
    "GovernanceClient",
    "HubAPI",
    "HubClient",
    "IdentityClient",
    "InsightsAPI",
    "IntegrationsClient",
    "JobsAPI",
    "LiveAPI",
    "LiveClient",
    "MatrixAPI",
    "ObserveAPI",
    "PlatformClient",
    "ProjectsClient",
    "ProtectionAPI",
    "ReleaseNotesAPI",
    "RepositoryAPI",
    "ReleasesClient",
    "Resource",
    "SecretsAPI",
    "SecurityAPI",
    "ServicesClient",
]
