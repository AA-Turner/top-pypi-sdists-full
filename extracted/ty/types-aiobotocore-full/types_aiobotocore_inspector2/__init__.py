"""
Main interface for inspector2 service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_inspector2/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_inspector2 import (
        Client,
        ConnectorConnectedWaiter,
        ConnectorDeletedWaiter,
        ConnectorEnabledWaiter,
        GetCisScanResultDetailsPaginator,
        GetClustersForImagePaginator,
        Inspector2Client,
        ListAccountPermissionsPaginator,
        ListCisScanConfigurationsPaginator,
        ListCisScanResultsAggregatedByChecksPaginator,
        ListCisScanResultsAggregatedByTargetResourcePaginator,
        ListCisScansPaginator,
        ListConnectorScanConfigurationsPaginator,
        ListConnectorsPaginator,
        ListCoveragePaginator,
        ListCoverageStatisticsPaginator,
        ListDelegatedAdminAccountsPaginator,
        ListFiltersPaginator,
        ListFindingAggregationsPaginator,
        ListFindingsPaginator,
        ListMembersPaginator,
        ListOnDemandScansPaginator,
        ListUsageTotalsPaginator,
        SearchVulnerabilitiesPaginator,
    )

    session = get_session()
    async with session.create_client("inspector2") as client:
        client: Inspector2Client
        ...


    connector_connected_waiter: ConnectorConnectedWaiter = client.get_waiter("connector_connected")
    connector_deleted_waiter: ConnectorDeletedWaiter = client.get_waiter("connector_deleted")
    connector_enabled_waiter: ConnectorEnabledWaiter = client.get_waiter("connector_enabled")

    get_cis_scan_result_details_paginator: GetCisScanResultDetailsPaginator = client.get_paginator("get_cis_scan_result_details")
    get_clusters_for_image_paginator: GetClustersForImagePaginator = client.get_paginator("get_clusters_for_image")
    list_account_permissions_paginator: ListAccountPermissionsPaginator = client.get_paginator("list_account_permissions")
    list_cis_scan_configurations_paginator: ListCisScanConfigurationsPaginator = client.get_paginator("list_cis_scan_configurations")
    list_cis_scan_results_aggregated_by_checks_paginator: ListCisScanResultsAggregatedByChecksPaginator = client.get_paginator("list_cis_scan_results_aggregated_by_checks")
    list_cis_scan_results_aggregated_by_target_resource_paginator: ListCisScanResultsAggregatedByTargetResourcePaginator = client.get_paginator("list_cis_scan_results_aggregated_by_target_resource")
    list_cis_scans_paginator: ListCisScansPaginator = client.get_paginator("list_cis_scans")
    list_connector_scan_configurations_paginator: ListConnectorScanConfigurationsPaginator = client.get_paginator("list_connector_scan_configurations")
    list_connectors_paginator: ListConnectorsPaginator = client.get_paginator("list_connectors")
    list_coverage_paginator: ListCoveragePaginator = client.get_paginator("list_coverage")
    list_coverage_statistics_paginator: ListCoverageStatisticsPaginator = client.get_paginator("list_coverage_statistics")
    list_delegated_admin_accounts_paginator: ListDelegatedAdminAccountsPaginator = client.get_paginator("list_delegated_admin_accounts")
    list_filters_paginator: ListFiltersPaginator = client.get_paginator("list_filters")
    list_finding_aggregations_paginator: ListFindingAggregationsPaginator = client.get_paginator("list_finding_aggregations")
    list_findings_paginator: ListFindingsPaginator = client.get_paginator("list_findings")
    list_members_paginator: ListMembersPaginator = client.get_paginator("list_members")
    list_on_demand_scans_paginator: ListOnDemandScansPaginator = client.get_paginator("list_on_demand_scans")
    list_usage_totals_paginator: ListUsageTotalsPaginator = client.get_paginator("list_usage_totals")
    search_vulnerabilities_paginator: SearchVulnerabilitiesPaginator = client.get_paginator("search_vulnerabilities")
    ```
"""

from .client import Inspector2Client
from .paginator import (
    GetCisScanResultDetailsPaginator,
    GetClustersForImagePaginator,
    ListAccountPermissionsPaginator,
    ListCisScanConfigurationsPaginator,
    ListCisScanResultsAggregatedByChecksPaginator,
    ListCisScanResultsAggregatedByTargetResourcePaginator,
    ListCisScansPaginator,
    ListConnectorScanConfigurationsPaginator,
    ListConnectorsPaginator,
    ListCoveragePaginator,
    ListCoverageStatisticsPaginator,
    ListDelegatedAdminAccountsPaginator,
    ListFiltersPaginator,
    ListFindingAggregationsPaginator,
    ListFindingsPaginator,
    ListMembersPaginator,
    ListOnDemandScansPaginator,
    ListUsageTotalsPaginator,
    SearchVulnerabilitiesPaginator,
)
from .waiter import ConnectorConnectedWaiter, ConnectorDeletedWaiter, ConnectorEnabledWaiter

Client = Inspector2Client


__all__ = (
    "Client",
    "ConnectorConnectedWaiter",
    "ConnectorDeletedWaiter",
    "ConnectorEnabledWaiter",
    "GetCisScanResultDetailsPaginator",
    "GetClustersForImagePaginator",
    "Inspector2Client",
    "ListAccountPermissionsPaginator",
    "ListCisScanConfigurationsPaginator",
    "ListCisScanResultsAggregatedByChecksPaginator",
    "ListCisScanResultsAggregatedByTargetResourcePaginator",
    "ListCisScansPaginator",
    "ListConnectorScanConfigurationsPaginator",
    "ListConnectorsPaginator",
    "ListCoveragePaginator",
    "ListCoverageStatisticsPaginator",
    "ListDelegatedAdminAccountsPaginator",
    "ListFiltersPaginator",
    "ListFindingAggregationsPaginator",
    "ListFindingsPaginator",
    "ListMembersPaginator",
    "ListOnDemandScansPaginator",
    "ListUsageTotalsPaginator",
    "SearchVulnerabilitiesPaginator",
)
