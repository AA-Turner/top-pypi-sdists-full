"""
Main interface for amplifygen3 service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_amplifygen3/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_amplifygen3 import (
        AmplifyGen3Client,
        Client,
        GetEnvironmentsForNetworkConnectorPaginator,
        ListAccessControlsPaginator,
        ListAliasesPaginator,
        ListApiKeysPaginator,
        ListAppsPaginator,
        ListBranchesPaginator,
        ListDeploymentsForAppPaginator,
        ListDeploymentsForEnvironmentPaginator,
        ListDomainAssociationsForAccountPaginator,
        ListDomainAssociationsForAppPaginator,
        ListEnvironmentVariablesPaginator,
        ListEnvironmentsPaginator,
        ListGitBranchesPaginator,
        ListGitConnectionsPaginator,
        ListIntegrationConfigurationsPaginator,
        ListIntegrationConnectionsPaginator,
        ListIntegrationTypesPaginator,
        ListNetworkConnectorsPaginator,
        ListPlanViolationsPaginator,
        ListRepositoriesPaginator,
        ListSourceUploadsPaginator,
    )

    session = get_session()
    async with session.create_client("amplifygen3") as client:
        client: AmplifyGen3Client
        ...


    get_environments_for_network_connector_paginator: GetEnvironmentsForNetworkConnectorPaginator = client.get_paginator("get_environments_for_network_connector")
    list_access_controls_paginator: ListAccessControlsPaginator = client.get_paginator("list_access_controls")
    list_aliases_paginator: ListAliasesPaginator = client.get_paginator("list_aliases")
    list_api_keys_paginator: ListApiKeysPaginator = client.get_paginator("list_api_keys")
    list_apps_paginator: ListAppsPaginator = client.get_paginator("list_apps")
    list_branches_paginator: ListBranchesPaginator = client.get_paginator("list_branches")
    list_deployments_for_app_paginator: ListDeploymentsForAppPaginator = client.get_paginator("list_deployments_for_app")
    list_deployments_for_environment_paginator: ListDeploymentsForEnvironmentPaginator = client.get_paginator("list_deployments_for_environment")
    list_domain_associations_for_account_paginator: ListDomainAssociationsForAccountPaginator = client.get_paginator("list_domain_associations_for_account")
    list_domain_associations_for_app_paginator: ListDomainAssociationsForAppPaginator = client.get_paginator("list_domain_associations_for_app")
    list_environment_variables_paginator: ListEnvironmentVariablesPaginator = client.get_paginator("list_environment_variables")
    list_environments_paginator: ListEnvironmentsPaginator = client.get_paginator("list_environments")
    list_git_branches_paginator: ListGitBranchesPaginator = client.get_paginator("list_git_branches")
    list_git_connections_paginator: ListGitConnectionsPaginator = client.get_paginator("list_git_connections")
    list_integration_configurations_paginator: ListIntegrationConfigurationsPaginator = client.get_paginator("list_integration_configurations")
    list_integration_connections_paginator: ListIntegrationConnectionsPaginator = client.get_paginator("list_integration_connections")
    list_integration_types_paginator: ListIntegrationTypesPaginator = client.get_paginator("list_integration_types")
    list_network_connectors_paginator: ListNetworkConnectorsPaginator = client.get_paginator("list_network_connectors")
    list_plan_violations_paginator: ListPlanViolationsPaginator = client.get_paginator("list_plan_violations")
    list_repositories_paginator: ListRepositoriesPaginator = client.get_paginator("list_repositories")
    list_source_uploads_paginator: ListSourceUploadsPaginator = client.get_paginator("list_source_uploads")
    ```
"""

from .client import AmplifyGen3Client
from .paginator import (
    GetEnvironmentsForNetworkConnectorPaginator,
    ListAccessControlsPaginator,
    ListAliasesPaginator,
    ListApiKeysPaginator,
    ListAppsPaginator,
    ListBranchesPaginator,
    ListDeploymentsForAppPaginator,
    ListDeploymentsForEnvironmentPaginator,
    ListDomainAssociationsForAccountPaginator,
    ListDomainAssociationsForAppPaginator,
    ListEnvironmentsPaginator,
    ListEnvironmentVariablesPaginator,
    ListGitBranchesPaginator,
    ListGitConnectionsPaginator,
    ListIntegrationConfigurationsPaginator,
    ListIntegrationConnectionsPaginator,
    ListIntegrationTypesPaginator,
    ListNetworkConnectorsPaginator,
    ListPlanViolationsPaginator,
    ListRepositoriesPaginator,
    ListSourceUploadsPaginator,
)

Client = AmplifyGen3Client


__all__ = (
    "AmplifyGen3Client",
    "Client",
    "GetEnvironmentsForNetworkConnectorPaginator",
    "ListAccessControlsPaginator",
    "ListAliasesPaginator",
    "ListApiKeysPaginator",
    "ListAppsPaginator",
    "ListBranchesPaginator",
    "ListDeploymentsForAppPaginator",
    "ListDeploymentsForEnvironmentPaginator",
    "ListDomainAssociationsForAccountPaginator",
    "ListDomainAssociationsForAppPaginator",
    "ListEnvironmentVariablesPaginator",
    "ListEnvironmentsPaginator",
    "ListGitBranchesPaginator",
    "ListGitConnectionsPaginator",
    "ListIntegrationConfigurationsPaginator",
    "ListIntegrationConnectionsPaginator",
    "ListIntegrationTypesPaginator",
    "ListNetworkConnectorsPaginator",
    "ListPlanViolationsPaginator",
    "ListRepositoriesPaginator",
    "ListSourceUploadsPaginator",
)
