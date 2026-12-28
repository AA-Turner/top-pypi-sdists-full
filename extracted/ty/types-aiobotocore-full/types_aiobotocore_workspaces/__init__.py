"""
Main interface for workspaces service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_workspaces/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_workspaces import (
        Client,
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
        WorkSpacesClient,
    )

    session = get_session()
    async with session.create_client("workspaces") as client:
        client: WorkSpacesClient
        ...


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

from .client import WorkSpacesClient
from .paginator import (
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

Client = WorkSpacesClient


__all__ = (
    "Client",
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
    "WorkSpacesClient",
)
