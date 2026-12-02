"""
Type annotations for amplifygen3 service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_amplifygen3.client import AmplifyGen3Client
    from types_boto3_amplifygen3.paginator import (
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

    session = Session()
    client: AmplifyGen3Client = session.client("amplifygen3")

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

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    GetEnvironmentsForNetworkConnectorRequestPaginateTypeDef,
    GetEnvironmentsForNetworkConnectorResponseTypeDef,
    ListAccessControlsRequestPaginateTypeDef,
    ListAccessControlsResponseTypeDef,
    ListAliasesRequestPaginateTypeDef,
    ListAliasesResponseTypeDef,
    ListApiKeysRequestPaginateTypeDef,
    ListApiKeysResponseTypeDef,
    ListAppsRequestPaginateTypeDef,
    ListAppsResponseTypeDef,
    ListBranchesRequestPaginateTypeDef,
    ListBranchesResponseTypeDef,
    ListDeploymentsForAppRequestPaginateTypeDef,
    ListDeploymentsForAppResponseTypeDef,
    ListDeploymentsForEnvironmentRequestPaginateTypeDef,
    ListDeploymentsForEnvironmentResponseTypeDef,
    ListDomainAssociationsForAccountRequestPaginateTypeDef,
    ListDomainAssociationsForAccountResponseTypeDef,
    ListDomainAssociationsForAppRequestPaginateTypeDef,
    ListDomainAssociationsForAppResponseTypeDef,
    ListEnvironmentsRequestPaginateTypeDef,
    ListEnvironmentsResponseTypeDef,
    ListEnvironmentVariablesRequestPaginateTypeDef,
    ListEnvironmentVariablesResponseTypeDef,
    ListGitBranchesRequestPaginateTypeDef,
    ListGitBranchesResponseTypeDef,
    ListGitConnectionsRequestPaginateTypeDef,
    ListGitConnectionsResponseTypeDef,
    ListIntegrationConfigurationsRequestPaginateTypeDef,
    ListIntegrationConfigurationsResponseTypeDef,
    ListIntegrationConnectionsRequestPaginateTypeDef,
    ListIntegrationConnectionsResponseTypeDef,
    ListIntegrationTypesRequestPaginateTypeDef,
    ListIntegrationTypesResponseTypeDef,
    ListNetworkConnectorsRequestPaginateTypeDef,
    ListNetworkConnectorsResponseTypeDef,
    ListPlanViolationsRequestPaginateTypeDef,
    ListPlanViolationsResponseTypeDef,
    ListRepositoriesRequestPaginateTypeDef,
    ListRepositoriesResponseTypeDef,
    ListSourceUploadsRequestPaginateTypeDef,
    ListSourceUploadsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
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


if TYPE_CHECKING:
    _GetEnvironmentsForNetworkConnectorPaginatorBase = Paginator[
        GetEnvironmentsForNetworkConnectorResponseTypeDef
    ]
else:
    _GetEnvironmentsForNetworkConnectorPaginatorBase = Paginator  # type: ignore[assignment]


class GetEnvironmentsForNetworkConnectorPaginator(_GetEnvironmentsForNetworkConnectorPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/GetEnvironmentsForNetworkConnector.html#AmplifyGen3.Paginator.GetEnvironmentsForNetworkConnector)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#getenvironmentsfornetworkconnectorpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetEnvironmentsForNetworkConnectorRequestPaginateTypeDef]
    ) -> PageIterator[GetEnvironmentsForNetworkConnectorResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/GetEnvironmentsForNetworkConnector.html#AmplifyGen3.Paginator.GetEnvironmentsForNetworkConnector.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#getenvironmentsfornetworkconnectorpaginator)
        """


if TYPE_CHECKING:
    _ListAccessControlsPaginatorBase = Paginator[ListAccessControlsResponseTypeDef]
else:
    _ListAccessControlsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAccessControlsPaginator(_ListAccessControlsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListAccessControls.html#AmplifyGen3.Paginator.ListAccessControls)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listaccesscontrolspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAccessControlsRequestPaginateTypeDef]
    ) -> PageIterator[ListAccessControlsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListAccessControls.html#AmplifyGen3.Paginator.ListAccessControls.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listaccesscontrolspaginator)
        """


if TYPE_CHECKING:
    _ListAliasesPaginatorBase = Paginator[ListAliasesResponseTypeDef]
else:
    _ListAliasesPaginatorBase = Paginator  # type: ignore[assignment]


class ListAliasesPaginator(_ListAliasesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListAliases.html#AmplifyGen3.Paginator.ListAliases)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listaliasespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAliasesRequestPaginateTypeDef]
    ) -> PageIterator[ListAliasesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListAliases.html#AmplifyGen3.Paginator.ListAliases.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listaliasespaginator)
        """


if TYPE_CHECKING:
    _ListApiKeysPaginatorBase = Paginator[ListApiKeysResponseTypeDef]
else:
    _ListApiKeysPaginatorBase = Paginator  # type: ignore[assignment]


class ListApiKeysPaginator(_ListApiKeysPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListApiKeys.html#AmplifyGen3.Paginator.ListApiKeys)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listapikeyspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListApiKeysRequestPaginateTypeDef]
    ) -> PageIterator[ListApiKeysResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListApiKeys.html#AmplifyGen3.Paginator.ListApiKeys.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listapikeyspaginator)
        """


if TYPE_CHECKING:
    _ListAppsPaginatorBase = Paginator[ListAppsResponseTypeDef]
else:
    _ListAppsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAppsPaginator(_ListAppsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListApps.html#AmplifyGen3.Paginator.ListApps)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listappspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAppsRequestPaginateTypeDef]
    ) -> PageIterator[ListAppsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListApps.html#AmplifyGen3.Paginator.ListApps.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listappspaginator)
        """


if TYPE_CHECKING:
    _ListBranchesPaginatorBase = Paginator[ListBranchesResponseTypeDef]
else:
    _ListBranchesPaginatorBase = Paginator  # type: ignore[assignment]


class ListBranchesPaginator(_ListBranchesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListBranches.html#AmplifyGen3.Paginator.ListBranches)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listbranchespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBranchesRequestPaginateTypeDef]
    ) -> PageIterator[ListBranchesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListBranches.html#AmplifyGen3.Paginator.ListBranches.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listbranchespaginator)
        """


if TYPE_CHECKING:
    _ListDeploymentsForAppPaginatorBase = Paginator[ListDeploymentsForAppResponseTypeDef]
else:
    _ListDeploymentsForAppPaginatorBase = Paginator  # type: ignore[assignment]


class ListDeploymentsForAppPaginator(_ListDeploymentsForAppPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDeploymentsForApp.html#AmplifyGen3.Paginator.ListDeploymentsForApp)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdeploymentsforapppaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDeploymentsForAppRequestPaginateTypeDef]
    ) -> PageIterator[ListDeploymentsForAppResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDeploymentsForApp.html#AmplifyGen3.Paginator.ListDeploymentsForApp.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdeploymentsforapppaginator)
        """


if TYPE_CHECKING:
    _ListDeploymentsForEnvironmentPaginatorBase = Paginator[
        ListDeploymentsForEnvironmentResponseTypeDef
    ]
else:
    _ListDeploymentsForEnvironmentPaginatorBase = Paginator  # type: ignore[assignment]


class ListDeploymentsForEnvironmentPaginator(_ListDeploymentsForEnvironmentPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDeploymentsForEnvironment.html#AmplifyGen3.Paginator.ListDeploymentsForEnvironment)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdeploymentsforenvironmentpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDeploymentsForEnvironmentRequestPaginateTypeDef]
    ) -> PageIterator[ListDeploymentsForEnvironmentResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDeploymentsForEnvironment.html#AmplifyGen3.Paginator.ListDeploymentsForEnvironment.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdeploymentsforenvironmentpaginator)
        """


if TYPE_CHECKING:
    _ListDomainAssociationsForAccountPaginatorBase = Paginator[
        ListDomainAssociationsForAccountResponseTypeDef
    ]
else:
    _ListDomainAssociationsForAccountPaginatorBase = Paginator  # type: ignore[assignment]


class ListDomainAssociationsForAccountPaginator(_ListDomainAssociationsForAccountPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDomainAssociationsForAccount.html#AmplifyGen3.Paginator.ListDomainAssociationsForAccount)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdomainassociationsforaccountpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainAssociationsForAccountRequestPaginateTypeDef]
    ) -> PageIterator[ListDomainAssociationsForAccountResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDomainAssociationsForAccount.html#AmplifyGen3.Paginator.ListDomainAssociationsForAccount.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdomainassociationsforaccountpaginator)
        """


if TYPE_CHECKING:
    _ListDomainAssociationsForAppPaginatorBase = Paginator[
        ListDomainAssociationsForAppResponseTypeDef
    ]
else:
    _ListDomainAssociationsForAppPaginatorBase = Paginator  # type: ignore[assignment]


class ListDomainAssociationsForAppPaginator(_ListDomainAssociationsForAppPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDomainAssociationsForApp.html#AmplifyGen3.Paginator.ListDomainAssociationsForApp)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdomainassociationsforapppaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainAssociationsForAppRequestPaginateTypeDef]
    ) -> PageIterator[ListDomainAssociationsForAppResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListDomainAssociationsForApp.html#AmplifyGen3.Paginator.ListDomainAssociationsForApp.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listdomainassociationsforapppaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentVariablesPaginatorBase = Paginator[ListEnvironmentVariablesResponseTypeDef]
else:
    _ListEnvironmentVariablesPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnvironmentVariablesPaginator(_ListEnvironmentVariablesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListEnvironmentVariables.html#AmplifyGen3.Paginator.ListEnvironmentVariables)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listenvironmentvariablespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentVariablesRequestPaginateTypeDef]
    ) -> PageIterator[ListEnvironmentVariablesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListEnvironmentVariables.html#AmplifyGen3.Paginator.ListEnvironmentVariables.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listenvironmentvariablespaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentsPaginatorBase = Paginator[ListEnvironmentsResponseTypeDef]
else:
    _ListEnvironmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnvironmentsPaginator(_ListEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListEnvironments.html#AmplifyGen3.Paginator.ListEnvironments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentsRequestPaginateTypeDef]
    ) -> PageIterator[ListEnvironmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListEnvironments.html#AmplifyGen3.Paginator.ListEnvironments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListGitBranchesPaginatorBase = Paginator[ListGitBranchesResponseTypeDef]
else:
    _ListGitBranchesPaginatorBase = Paginator  # type: ignore[assignment]


class ListGitBranchesPaginator(_ListGitBranchesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListGitBranches.html#AmplifyGen3.Paginator.ListGitBranches)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listgitbranchespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGitBranchesRequestPaginateTypeDef]
    ) -> PageIterator[ListGitBranchesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListGitBranches.html#AmplifyGen3.Paginator.ListGitBranches.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listgitbranchespaginator)
        """


if TYPE_CHECKING:
    _ListGitConnectionsPaginatorBase = Paginator[ListGitConnectionsResponseTypeDef]
else:
    _ListGitConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListGitConnectionsPaginator(_ListGitConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListGitConnections.html#AmplifyGen3.Paginator.ListGitConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listgitconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGitConnectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListGitConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListGitConnections.html#AmplifyGen3.Paginator.ListGitConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listgitconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListIntegrationConfigurationsPaginatorBase = Paginator[
        ListIntegrationConfigurationsResponseTypeDef
    ]
else:
    _ListIntegrationConfigurationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListIntegrationConfigurationsPaginator(_ListIntegrationConfigurationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationConfigurations.html#AmplifyGen3.Paginator.ListIntegrationConfigurations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationconfigurationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntegrationConfigurationsRequestPaginateTypeDef]
    ) -> PageIterator[ListIntegrationConfigurationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationConfigurations.html#AmplifyGen3.Paginator.ListIntegrationConfigurations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationconfigurationspaginator)
        """


if TYPE_CHECKING:
    _ListIntegrationConnectionsPaginatorBase = Paginator[ListIntegrationConnectionsResponseTypeDef]
else:
    _ListIntegrationConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListIntegrationConnectionsPaginator(_ListIntegrationConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationConnections.html#AmplifyGen3.Paginator.ListIntegrationConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntegrationConnectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListIntegrationConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationConnections.html#AmplifyGen3.Paginator.ListIntegrationConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListIntegrationTypesPaginatorBase = Paginator[ListIntegrationTypesResponseTypeDef]
else:
    _ListIntegrationTypesPaginatorBase = Paginator  # type: ignore[assignment]


class ListIntegrationTypesPaginator(_ListIntegrationTypesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationTypes.html#AmplifyGen3.Paginator.ListIntegrationTypes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationtypespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntegrationTypesRequestPaginateTypeDef]
    ) -> PageIterator[ListIntegrationTypesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListIntegrationTypes.html#AmplifyGen3.Paginator.ListIntegrationTypes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listintegrationtypespaginator)
        """


if TYPE_CHECKING:
    _ListNetworkConnectorsPaginatorBase = Paginator[ListNetworkConnectorsResponseTypeDef]
else:
    _ListNetworkConnectorsPaginatorBase = Paginator  # type: ignore[assignment]


class ListNetworkConnectorsPaginator(_ListNetworkConnectorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListNetworkConnectors.html#AmplifyGen3.Paginator.ListNetworkConnectors)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listnetworkconnectorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListNetworkConnectorsRequestPaginateTypeDef]
    ) -> PageIterator[ListNetworkConnectorsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListNetworkConnectors.html#AmplifyGen3.Paginator.ListNetworkConnectors.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listnetworkconnectorspaginator)
        """


if TYPE_CHECKING:
    _ListPlanViolationsPaginatorBase = Paginator[ListPlanViolationsResponseTypeDef]
else:
    _ListPlanViolationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPlanViolationsPaginator(_ListPlanViolationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListPlanViolations.html#AmplifyGen3.Paginator.ListPlanViolations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listplanviolationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPlanViolationsRequestPaginateTypeDef]
    ) -> PageIterator[ListPlanViolationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListPlanViolations.html#AmplifyGen3.Paginator.ListPlanViolations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listplanviolationspaginator)
        """


if TYPE_CHECKING:
    _ListRepositoriesPaginatorBase = Paginator[ListRepositoriesResponseTypeDef]
else:
    _ListRepositoriesPaginatorBase = Paginator  # type: ignore[assignment]


class ListRepositoriesPaginator(_ListRepositoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListRepositories.html#AmplifyGen3.Paginator.ListRepositories)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listrepositoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRepositoriesRequestPaginateTypeDef]
    ) -> PageIterator[ListRepositoriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListRepositories.html#AmplifyGen3.Paginator.ListRepositories.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listrepositoriespaginator)
        """


if TYPE_CHECKING:
    _ListSourceUploadsPaginatorBase = Paginator[ListSourceUploadsResponseTypeDef]
else:
    _ListSourceUploadsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSourceUploadsPaginator(_ListSourceUploadsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListSourceUploads.html#AmplifyGen3.Paginator.ListSourceUploads)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listsourceuploadspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSourceUploadsRequestPaginateTypeDef]
    ) -> PageIterator[ListSourceUploadsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/amplifygen3/paginator/ListSourceUploads.html#AmplifyGen3.Paginator.ListSourceUploads.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_amplifygen3/paginators/#listsourceuploadspaginator)
        """
