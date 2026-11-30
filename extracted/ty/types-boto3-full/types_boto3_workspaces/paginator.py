"""
Type annotations for workspaces service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_workspaces.client import WorkSpacesClient
    from types_boto3_workspaces.paginator import (
        DescribeAccountModificationsPaginator,
        DescribeIpGroupsPaginator,
        DescribeWorkspaceBundlesPaginator,
        DescribeWorkspaceDirectoriesPaginator,
        DescribeWorkspaceImagesPaginator,
        DescribeWorkspacesConnectionStatusPaginator,
        DescribeWorkspacesPaginator,
        ListAccountLinksPaginator,
        ListAccountModelsPaginator,
        ListAgentEnforcedPoliciesPaginator,
        ListAgenticConnectorsPaginator,
        ListAgenticContextsPaginator,
        ListAgenticPersonaConfigurationsPaginator,
        ListAvailableManagementCidrRangesPaginator,
        ListSupportedModelsPaginator,
        ListWorkspaceEnforcedPoliciesPaginator,
    )

    session = Session()
    client: WorkSpacesClient = session.client("workspaces")

    describe_account_modifications_paginator: DescribeAccountModificationsPaginator = client.get_paginator("describe_account_modifications")
    describe_ip_groups_paginator: DescribeIpGroupsPaginator = client.get_paginator("describe_ip_groups")
    describe_workspace_bundles_paginator: DescribeWorkspaceBundlesPaginator = client.get_paginator("describe_workspace_bundles")
    describe_workspace_directories_paginator: DescribeWorkspaceDirectoriesPaginator = client.get_paginator("describe_workspace_directories")
    describe_workspace_images_paginator: DescribeWorkspaceImagesPaginator = client.get_paginator("describe_workspace_images")
    describe_workspaces_connection_status_paginator: DescribeWorkspacesConnectionStatusPaginator = client.get_paginator("describe_workspaces_connection_status")
    describe_workspaces_paginator: DescribeWorkspacesPaginator = client.get_paginator("describe_workspaces")
    list_account_links_paginator: ListAccountLinksPaginator = client.get_paginator("list_account_links")
    list_account_models_paginator: ListAccountModelsPaginator = client.get_paginator("list_account_models")
    list_agent_enforced_policies_paginator: ListAgentEnforcedPoliciesPaginator = client.get_paginator("list_agent_enforced_policies")
    list_agentic_connectors_paginator: ListAgenticConnectorsPaginator = client.get_paginator("list_agentic_connectors")
    list_agentic_contexts_paginator: ListAgenticContextsPaginator = client.get_paginator("list_agentic_contexts")
    list_agentic_persona_configurations_paginator: ListAgenticPersonaConfigurationsPaginator = client.get_paginator("list_agentic_persona_configurations")
    list_available_management_cidr_ranges_paginator: ListAvailableManagementCidrRangesPaginator = client.get_paginator("list_available_management_cidr_ranges")
    list_supported_models_paginator: ListSupportedModelsPaginator = client.get_paginator("list_supported_models")
    list_workspace_enforced_policies_paginator: ListWorkspaceEnforcedPoliciesPaginator = client.get_paginator("list_workspace_enforced_policies")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    DescribeAccountModificationsRequestPaginateTypeDef,
    DescribeAccountModificationsResultTypeDef,
    DescribeIpGroupsRequestPaginateTypeDef,
    DescribeIpGroupsResultTypeDef,
    DescribeWorkspaceBundlesRequestPaginateTypeDef,
    DescribeWorkspaceBundlesResultTypeDef,
    DescribeWorkspaceDirectoriesRequestPaginateTypeDef,
    DescribeWorkspaceDirectoriesResultTypeDef,
    DescribeWorkspaceImagesRequestPaginateTypeDef,
    DescribeWorkspaceImagesResultTypeDef,
    DescribeWorkspacesConnectionStatusRequestPaginateTypeDef,
    DescribeWorkspacesConnectionStatusResultTypeDef,
    DescribeWorkspacesRequestPaginateTypeDef,
    DescribeWorkspacesResultTypeDef,
    ListAccountLinksRequestPaginateTypeDef,
    ListAccountLinksResultTypeDef,
    ListAccountModelsRequestPaginateTypeDef,
    ListAccountModelsResultTypeDef,
    ListAgentEnforcedPoliciesRequestPaginateTypeDef,
    ListAgentEnforcedPoliciesResultTypeDef,
    ListAgenticConnectorsRequestPaginateTypeDef,
    ListAgenticConnectorsResultTypeDef,
    ListAgenticContextsRequestPaginateTypeDef,
    ListAgenticContextsResultTypeDef,
    ListAgenticPersonaConfigurationsRequestPaginateTypeDef,
    ListAgenticPersonaConfigurationsResultTypeDef,
    ListAvailableManagementCidrRangesRequestPaginateTypeDef,
    ListAvailableManagementCidrRangesResultTypeDef,
    ListSupportedModelsRequestPaginateTypeDef,
    ListSupportedModelsResultTypeDef,
    ListWorkspaceEnforcedPoliciesRequestPaginateTypeDef,
    ListWorkspaceEnforcedPoliciesResultTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "DescribeAccountModificationsPaginator",
    "DescribeIpGroupsPaginator",
    "DescribeWorkspaceBundlesPaginator",
    "DescribeWorkspaceDirectoriesPaginator",
    "DescribeWorkspaceImagesPaginator",
    "DescribeWorkspacesConnectionStatusPaginator",
    "DescribeWorkspacesPaginator",
    "ListAccountLinksPaginator",
    "ListAccountModelsPaginator",
    "ListAgentEnforcedPoliciesPaginator",
    "ListAgenticConnectorsPaginator",
    "ListAgenticContextsPaginator",
    "ListAgenticPersonaConfigurationsPaginator",
    "ListAvailableManagementCidrRangesPaginator",
    "ListSupportedModelsPaginator",
    "ListWorkspaceEnforcedPoliciesPaginator",
)


if TYPE_CHECKING:
    _DescribeAccountModificationsPaginatorBase = Paginator[
        DescribeAccountModificationsResultTypeDef
    ]
else:
    _DescribeAccountModificationsPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeAccountModificationsPaginator(_DescribeAccountModificationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeAccountModifications.html#WorkSpaces.Paginator.DescribeAccountModifications)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeaccountmodificationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeAccountModificationsRequestPaginateTypeDef]
    ) -> PageIterator[DescribeAccountModificationsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeAccountModifications.html#WorkSpaces.Paginator.DescribeAccountModifications.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeaccountmodificationspaginator)
        """


if TYPE_CHECKING:
    _DescribeIpGroupsPaginatorBase = Paginator[DescribeIpGroupsResultTypeDef]
else:
    _DescribeIpGroupsPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeIpGroupsPaginator(_DescribeIpGroupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeIpGroups.html#WorkSpaces.Paginator.DescribeIpGroups)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeipgroupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeIpGroupsRequestPaginateTypeDef]
    ) -> PageIterator[DescribeIpGroupsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeIpGroups.html#WorkSpaces.Paginator.DescribeIpGroups.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeipgroupspaginator)
        """


if TYPE_CHECKING:
    _DescribeWorkspaceBundlesPaginatorBase = Paginator[DescribeWorkspaceBundlesResultTypeDef]
else:
    _DescribeWorkspaceBundlesPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeWorkspaceBundlesPaginator(_DescribeWorkspaceBundlesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceBundles.html#WorkSpaces.Paginator.DescribeWorkspaceBundles)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacebundlespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeWorkspaceBundlesRequestPaginateTypeDef]
    ) -> PageIterator[DescribeWorkspaceBundlesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceBundles.html#WorkSpaces.Paginator.DescribeWorkspaceBundles.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacebundlespaginator)
        """


if TYPE_CHECKING:
    _DescribeWorkspaceDirectoriesPaginatorBase = Paginator[
        DescribeWorkspaceDirectoriesResultTypeDef
    ]
else:
    _DescribeWorkspaceDirectoriesPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeWorkspaceDirectoriesPaginator(_DescribeWorkspaceDirectoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceDirectories.html#WorkSpaces.Paginator.DescribeWorkspaceDirectories)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacedirectoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeWorkspaceDirectoriesRequestPaginateTypeDef]
    ) -> PageIterator[DescribeWorkspaceDirectoriesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceDirectories.html#WorkSpaces.Paginator.DescribeWorkspaceDirectories.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacedirectoriespaginator)
        """


if TYPE_CHECKING:
    _DescribeWorkspaceImagesPaginatorBase = Paginator[DescribeWorkspaceImagesResultTypeDef]
else:
    _DescribeWorkspaceImagesPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeWorkspaceImagesPaginator(_DescribeWorkspaceImagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceImages.html#WorkSpaces.Paginator.DescribeWorkspaceImages)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspaceimagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeWorkspaceImagesRequestPaginateTypeDef]
    ) -> PageIterator[DescribeWorkspaceImagesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaceImages.html#WorkSpaces.Paginator.DescribeWorkspaceImages.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspaceimagespaginator)
        """


if TYPE_CHECKING:
    _DescribeWorkspacesConnectionStatusPaginatorBase = Paginator[
        DescribeWorkspacesConnectionStatusResultTypeDef
    ]
else:
    _DescribeWorkspacesConnectionStatusPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeWorkspacesConnectionStatusPaginator(_DescribeWorkspacesConnectionStatusPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspacesConnectionStatus.html#WorkSpaces.Paginator.DescribeWorkspacesConnectionStatus)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacesconnectionstatuspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeWorkspacesConnectionStatusRequestPaginateTypeDef]
    ) -> PageIterator[DescribeWorkspacesConnectionStatusResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspacesConnectionStatus.html#WorkSpaces.Paginator.DescribeWorkspacesConnectionStatus.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacesconnectionstatuspaginator)
        """


if TYPE_CHECKING:
    _DescribeWorkspacesPaginatorBase = Paginator[DescribeWorkspacesResultTypeDef]
else:
    _DescribeWorkspacesPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeWorkspacesPaginator(_DescribeWorkspacesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaces.html#WorkSpaces.Paginator.DescribeWorkspaces)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeWorkspacesRequestPaginateTypeDef]
    ) -> PageIterator[DescribeWorkspacesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/DescribeWorkspaces.html#WorkSpaces.Paginator.DescribeWorkspaces.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#describeworkspacespaginator)
        """


if TYPE_CHECKING:
    _ListAccountLinksPaginatorBase = Paginator[ListAccountLinksResultTypeDef]
else:
    _ListAccountLinksPaginatorBase = Paginator  # type: ignore[assignment]


class ListAccountLinksPaginator(_ListAccountLinksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAccountLinks.html#WorkSpaces.Paginator.ListAccountLinks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listaccountlinkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAccountLinksRequestPaginateTypeDef]
    ) -> PageIterator[ListAccountLinksResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAccountLinks.html#WorkSpaces.Paginator.ListAccountLinks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listaccountlinkspaginator)
        """


if TYPE_CHECKING:
    _ListAccountModelsPaginatorBase = Paginator[ListAccountModelsResultTypeDef]
else:
    _ListAccountModelsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAccountModelsPaginator(_ListAccountModelsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAccountModels.html#WorkSpaces.Paginator.ListAccountModels)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listaccountmodelspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAccountModelsRequestPaginateTypeDef]
    ) -> PageIterator[ListAccountModelsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAccountModels.html#WorkSpaces.Paginator.ListAccountModels.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listaccountmodelspaginator)
        """


if TYPE_CHECKING:
    _ListAgentEnforcedPoliciesPaginatorBase = Paginator[ListAgentEnforcedPoliciesResultTypeDef]
else:
    _ListAgentEnforcedPoliciesPaginatorBase = Paginator  # type: ignore[assignment]


class ListAgentEnforcedPoliciesPaginator(_ListAgentEnforcedPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgentEnforcedPolicies.html#WorkSpaces.Paginator.ListAgentEnforcedPolicies)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagentenforcedpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentEnforcedPoliciesRequestPaginateTypeDef]
    ) -> PageIterator[ListAgentEnforcedPoliciesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgentEnforcedPolicies.html#WorkSpaces.Paginator.ListAgentEnforcedPolicies.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagentenforcedpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListAgenticConnectorsPaginatorBase = Paginator[ListAgenticConnectorsResultTypeDef]
else:
    _ListAgenticConnectorsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAgenticConnectorsPaginator(_ListAgenticConnectorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticConnectors.html#WorkSpaces.Paginator.ListAgenticConnectors)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticconnectorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgenticConnectorsRequestPaginateTypeDef]
    ) -> PageIterator[ListAgenticConnectorsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticConnectors.html#WorkSpaces.Paginator.ListAgenticConnectors.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticconnectorspaginator)
        """


if TYPE_CHECKING:
    _ListAgenticContextsPaginatorBase = Paginator[ListAgenticContextsResultTypeDef]
else:
    _ListAgenticContextsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAgenticContextsPaginator(_ListAgenticContextsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticContexts.html#WorkSpaces.Paginator.ListAgenticContexts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticcontextspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgenticContextsRequestPaginateTypeDef]
    ) -> PageIterator[ListAgenticContextsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticContexts.html#WorkSpaces.Paginator.ListAgenticContexts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticcontextspaginator)
        """


if TYPE_CHECKING:
    _ListAgenticPersonaConfigurationsPaginatorBase = Paginator[
        ListAgenticPersonaConfigurationsResultTypeDef
    ]
else:
    _ListAgenticPersonaConfigurationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAgenticPersonaConfigurationsPaginator(_ListAgenticPersonaConfigurationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticPersonaConfigurations.html#WorkSpaces.Paginator.ListAgenticPersonaConfigurations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticpersonaconfigurationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgenticPersonaConfigurationsRequestPaginateTypeDef]
    ) -> PageIterator[ListAgenticPersonaConfigurationsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAgenticPersonaConfigurations.html#WorkSpaces.Paginator.ListAgenticPersonaConfigurations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listagenticpersonaconfigurationspaginator)
        """


if TYPE_CHECKING:
    _ListAvailableManagementCidrRangesPaginatorBase = Paginator[
        ListAvailableManagementCidrRangesResultTypeDef
    ]
else:
    _ListAvailableManagementCidrRangesPaginatorBase = Paginator  # type: ignore[assignment]


class ListAvailableManagementCidrRangesPaginator(_ListAvailableManagementCidrRangesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAvailableManagementCidrRanges.html#WorkSpaces.Paginator.ListAvailableManagementCidrRanges)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listavailablemanagementcidrrangespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAvailableManagementCidrRangesRequestPaginateTypeDef]
    ) -> PageIterator[ListAvailableManagementCidrRangesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListAvailableManagementCidrRanges.html#WorkSpaces.Paginator.ListAvailableManagementCidrRanges.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listavailablemanagementcidrrangespaginator)
        """


if TYPE_CHECKING:
    _ListSupportedModelsPaginatorBase = Paginator[ListSupportedModelsResultTypeDef]
else:
    _ListSupportedModelsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSupportedModelsPaginator(_ListSupportedModelsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListSupportedModels.html#WorkSpaces.Paginator.ListSupportedModels)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listsupportedmodelspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSupportedModelsRequestPaginateTypeDef]
    ) -> PageIterator[ListSupportedModelsResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListSupportedModels.html#WorkSpaces.Paginator.ListSupportedModels.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listsupportedmodelspaginator)
        """


if TYPE_CHECKING:
    _ListWorkspaceEnforcedPoliciesPaginatorBase = Paginator[
        ListWorkspaceEnforcedPoliciesResultTypeDef
    ]
else:
    _ListWorkspaceEnforcedPoliciesPaginatorBase = Paginator  # type: ignore[assignment]


class ListWorkspaceEnforcedPoliciesPaginator(_ListWorkspaceEnforcedPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListWorkspaceEnforcedPolicies.html#WorkSpaces.Paginator.ListWorkspaceEnforcedPolicies)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listworkspaceenforcedpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListWorkspaceEnforcedPoliciesRequestPaginateTypeDef]
    ) -> PageIterator[ListWorkspaceEnforcedPoliciesResultTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/workspaces/paginator/ListWorkspaceEnforcedPolicies.html#WorkSpaces.Paginator.ListWorkspaceEnforcedPolicies.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_workspaces/paginators/#listworkspaceenforcedpoliciespaginator)
        """
