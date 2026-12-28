"""
Main interface for network-firewall service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_network_firewall/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_network_firewall import (
        Client,
        FirewallPolicyActiveWaiter,
        GetAnalysisReportResultsPaginator,
        ListAnalysisReportsPaginator,
        ListContainerAssociationsPaginator,
        ListContextStoresPaginator,
        ListFirewallPoliciesPaginator,
        ListFirewallPoliciesV2Paginator,
        ListFirewallsPaginator,
        ListFlowOperationResultsPaginator,
        ListFlowOperationsPaginator,
        ListResourcesInContextStorePaginator,
        ListRuleGroupsPaginator,
        ListTLSInspectionConfigurationsPaginator,
        ListTagsForResourcePaginator,
        ListVpcEndpointAssociationsPaginator,
        NetworkFirewallClient,
    )

    session = get_session()
    async with session.create_client("network-firewall") as client:
        client: NetworkFirewallClient
        ...


    firewall_policy_active_waiter: FirewallPolicyActiveWaiter = client.get_waiter("firewall_policy_active")

    get_analysis_report_results_paginator: GetAnalysisReportResultsPaginator = client.get_paginator("get_analysis_report_results")
    list_analysis_reports_paginator: ListAnalysisReportsPaginator = client.get_paginator("list_analysis_reports")
    list_container_associations_paginator: ListContainerAssociationsPaginator = client.get_paginator("list_container_associations")
    list_context_stores_paginator: ListContextStoresPaginator = client.get_paginator("list_context_stores")
    list_firewall_policies_paginator: ListFirewallPoliciesPaginator = client.get_paginator("list_firewall_policies")
    list_firewall_policies_v2_paginator: ListFirewallPoliciesV2Paginator = client.get_paginator("list_firewall_policies_v2")
    list_firewalls_paginator: ListFirewallsPaginator = client.get_paginator("list_firewalls")
    list_flow_operation_results_paginator: ListFlowOperationResultsPaginator = client.get_paginator("list_flow_operation_results")
    list_flow_operations_paginator: ListFlowOperationsPaginator = client.get_paginator("list_flow_operations")
    list_resources_in_context_store_paginator: ListResourcesInContextStorePaginator = client.get_paginator("list_resources_in_context_store")
    list_rule_groups_paginator: ListRuleGroupsPaginator = client.get_paginator("list_rule_groups")
    list_tls_inspection_configurations_paginator: ListTLSInspectionConfigurationsPaginator = client.get_paginator("list_tls_inspection_configurations")
    list_tags_for_resource_paginator: ListTagsForResourcePaginator = client.get_paginator("list_tags_for_resource")
    list_vpc_endpoint_associations_paginator: ListVpcEndpointAssociationsPaginator = client.get_paginator("list_vpc_endpoint_associations")
    ```
"""

from .client import NetworkFirewallClient
from .paginator import (
    GetAnalysisReportResultsPaginator,
    ListAnalysisReportsPaginator,
    ListContainerAssociationsPaginator,
    ListContextStoresPaginator,
    ListFirewallPoliciesPaginator,
    ListFirewallPoliciesV2Paginator,
    ListFirewallsPaginator,
    ListFlowOperationResultsPaginator,
    ListFlowOperationsPaginator,
    ListResourcesInContextStorePaginator,
    ListRuleGroupsPaginator,
    ListTagsForResourcePaginator,
    ListTLSInspectionConfigurationsPaginator,
    ListVpcEndpointAssociationsPaginator,
)
from .waiter import FirewallPolicyActiveWaiter

Client = NetworkFirewallClient


__all__ = (
    "Client",
    "FirewallPolicyActiveWaiter",
    "GetAnalysisReportResultsPaginator",
    "ListAnalysisReportsPaginator",
    "ListContainerAssociationsPaginator",
    "ListContextStoresPaginator",
    "ListFirewallPoliciesPaginator",
    "ListFirewallPoliciesV2Paginator",
    "ListFirewallsPaginator",
    "ListFlowOperationResultsPaginator",
    "ListFlowOperationsPaginator",
    "ListResourcesInContextStorePaginator",
    "ListRuleGroupsPaginator",
    "ListTLSInspectionConfigurationsPaginator",
    "ListTagsForResourcePaginator",
    "ListVpcEndpointAssociationsPaginator",
    "NetworkFirewallClient",
)
