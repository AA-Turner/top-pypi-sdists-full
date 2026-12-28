"""
Type annotations for networkflowmonitor service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_networkflowmonitor.client import NetworkFlowMonitorClient

    session = get_session()
    async with session.create_client("networkflowmonitor") as client:
        client: NetworkFlowMonitorClient
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

from aiobotocore.client import AioBaseClient
from botocore.client import ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    GetMonitorScopeSuggestionsPaginator,
    GetQueryResultsMonitorTopContributorsPaginator,
    GetQueryResultsPerformanceMonitorPaginator,
    GetQueryResultsWorkloadInsightsTopContributorsDataPaginator,
    GetQueryResultsWorkloadInsightsTopContributorsPaginator,
    ListMonitorsPaginator,
    ListPerformanceMonitorsPaginator,
    ListScopesPaginator,
)
from .type_defs import (
    CreateMonitorInputTypeDef,
    CreateMonitorOutputTypeDef,
    CreatePerformanceMonitorInputTypeDef,
    CreatePerformanceMonitorOutputTypeDef,
    CreateScopeInputTypeDef,
    CreateScopeOutputTypeDef,
    DeleteMonitorInputTypeDef,
    DeletePerformanceMonitorInputTypeDef,
    DeleteScopeInputTypeDef,
    GetMonitorInputTypeDef,
    GetMonitorOutputTypeDef,
    GetMonitorScopeSuggestionsInputTypeDef,
    GetMonitorScopeSuggestionsOutputTypeDef,
    GetPerformanceMonitorInputTypeDef,
    GetPerformanceMonitorOutputTypeDef,
    GetQueryResultsMonitorTopContributorsInputTypeDef,
    GetQueryResultsMonitorTopContributorsOutputTypeDef,
    GetQueryResultsPerformanceMonitorInputTypeDef,
    GetQueryResultsPerformanceMonitorOutputTypeDef,
    GetQueryResultsWorkloadInsightsTopContributorsDataInputTypeDef,
    GetQueryResultsWorkloadInsightsTopContributorsDataOutputTypeDef,
    GetQueryResultsWorkloadInsightsTopContributorsInputTypeDef,
    GetQueryResultsWorkloadInsightsTopContributorsOutputTypeDef,
    GetQueryStatusMonitorTopContributorsInputTypeDef,
    GetQueryStatusMonitorTopContributorsOutputTypeDef,
    GetQueryStatusPerformanceMonitorInputTypeDef,
    GetQueryStatusPerformanceMonitorOutputTypeDef,
    GetQueryStatusWorkloadInsightsTopContributorsDataInputTypeDef,
    GetQueryStatusWorkloadInsightsTopContributorsDataOutputTypeDef,
    GetQueryStatusWorkloadInsightsTopContributorsInputTypeDef,
    GetQueryStatusWorkloadInsightsTopContributorsOutputTypeDef,
    GetScopeInputTypeDef,
    GetScopeOutputTypeDef,
    ListMonitorsInputTypeDef,
    ListMonitorsOutputTypeDef,
    ListPerformanceMonitorsInputTypeDef,
    ListPerformanceMonitorsOutputTypeDef,
    ListScopesInputTypeDef,
    ListScopesOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    StartQueryMonitorTopContributorsInputTypeDef,
    StartQueryMonitorTopContributorsOutputTypeDef,
    StartQueryPerformanceMonitorInputTypeDef,
    StartQueryPerformanceMonitorOutputTypeDef,
    StartQueryWorkloadInsightsTopContributorsDataInputTypeDef,
    StartQueryWorkloadInsightsTopContributorsDataOutputTypeDef,
    StartQueryWorkloadInsightsTopContributorsInputTypeDef,
    StartQueryWorkloadInsightsTopContributorsOutputTypeDef,
    StopQueryMonitorTopContributorsInputTypeDef,
    StopQueryPerformanceMonitorInputTypeDef,
    StopQueryWorkloadInsightsTopContributorsDataInputTypeDef,
    StopQueryWorkloadInsightsTopContributorsInputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateMonitorInputTypeDef,
    UpdateMonitorOutputTypeDef,
    UpdatePerformanceMonitorInputTypeDef,
    UpdatePerformanceMonitorOutputTypeDef,
    UpdateScopeInputTypeDef,
    UpdateScopeOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("NetworkFlowMonitorClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class NetworkFlowMonitorClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor.html#NetworkFlowMonitor.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        NetworkFlowMonitorClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor.html#NetworkFlowMonitor.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#generate_presigned_url)
        """

    async def create_monitor(
        self, **kwargs: Unpack[CreateMonitorInputTypeDef]
    ) -> CreateMonitorOutputTypeDef:
        """
        Create a monitor for specific network flows between local and remote resources,
        so that you can monitor network performance for one or several of your
        workloads.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/create_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#create_monitor)
        """

    async def create_performance_monitor(
        self, **kwargs: Unpack[CreatePerformanceMonitorInputTypeDef]
    ) -> CreatePerformanceMonitorOutputTypeDef:
        """
        Create a performance monitor to monitor the traffic of the Amazon Virtual
        Private Clouds (VPCs) that you specify as targets, to determine whether the
        Amazon Web Services network is causing issues for your workloads.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/create_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#create_performance_monitor)
        """

    async def create_scope(
        self, **kwargs: Unpack[CreateScopeInputTypeDef]
    ) -> CreateScopeOutputTypeDef:
        """
        In Network Flow Monitor, you specify a scope for the service to generate
        metrics for.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/create_scope.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#create_scope)
        """

    async def delete_monitor(self, **kwargs: Unpack[DeleteMonitorInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a monitor in Network Flow Monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/delete_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#delete_monitor)
        """

    async def delete_performance_monitor(
        self, **kwargs: Unpack[DeletePerformanceMonitorInputTypeDef]
    ) -> dict[str, Any]:
        """
        Delete a performance monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/delete_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#delete_performance_monitor)
        """

    async def delete_scope(self, **kwargs: Unpack[DeleteScopeInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a scope that has been defined.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/delete_scope.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#delete_scope)
        """

    async def get_monitor(
        self, **kwargs: Unpack[GetMonitorInputTypeDef]
    ) -> GetMonitorOutputTypeDef:
        """
        Gets information about a monitor in Network Flow Monitor based on a monitor
        name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_monitor)
        """

    async def get_monitor_scope_suggestions(
        self, **kwargs: Unpack[GetMonitorScopeSuggestionsInputTypeDef]
    ) -> GetMonitorScopeSuggestionsOutputTypeDef:
        """
        Returns the accounts that are sending traffic to, or receiving traffic from,
        resources in a monitor, but that aren't included in the monitoring scope for
        the monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_monitor_scope_suggestions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_monitor_scope_suggestions)
        """

    async def get_performance_monitor(
        self, **kwargs: Unpack[GetPerformanceMonitorInputTypeDef]
    ) -> GetPerformanceMonitorOutputTypeDef:
        """
        Returns information about a performance monitor, including the resources that
        it monitors, its status, and the tags for the monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_performance_monitor)
        """

    async def get_query_results_monitor_top_contributors(
        self, **kwargs: Unpack[GetQueryResultsMonitorTopContributorsInputTypeDef]
    ) -> GetQueryResultsMonitorTopContributorsOutputTypeDef:
        """
        Return the data for a query with the Network Flow Monitor query interface.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_results_monitor_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_results_monitor_top_contributors)
        """

    async def get_query_results_performance_monitor(
        self, **kwargs: Unpack[GetQueryResultsPerformanceMonitorInputTypeDef]
    ) -> GetQueryResultsPerformanceMonitorOutputTypeDef:
        """
        Returns the results of a query for the Network Flow Monitor query interface,
        for a specified query ID and performance monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_results_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_results_performance_monitor)
        """

    async def get_query_results_workload_insights_top_contributors(
        self, **kwargs: Unpack[GetQueryResultsWorkloadInsightsTopContributorsInputTypeDef]
    ) -> GetQueryResultsWorkloadInsightsTopContributorsOutputTypeDef:
        """
        Return the data for a query with the Network Flow Monitor query interface.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_results_workload_insights_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_results_workload_insights_top_contributors)
        """

    async def get_query_results_workload_insights_top_contributors_data(
        self, **kwargs: Unpack[GetQueryResultsWorkloadInsightsTopContributorsDataInputTypeDef]
    ) -> GetQueryResultsWorkloadInsightsTopContributorsDataOutputTypeDef:
        """
        Return the data for a query with the Network Flow Monitor query interface.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_results_workload_insights_top_contributors_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_results_workload_insights_top_contributors_data)
        """

    async def get_query_status_monitor_top_contributors(
        self, **kwargs: Unpack[GetQueryStatusMonitorTopContributorsInputTypeDef]
    ) -> GetQueryStatusMonitorTopContributorsOutputTypeDef:
        """
        Returns the current status of a query for the Network Flow Monitor query
        interface, for a specified query ID and monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_status_monitor_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_status_monitor_top_contributors)
        """

    async def get_query_status_performance_monitor(
        self, **kwargs: Unpack[GetQueryStatusPerformanceMonitorInputTypeDef]
    ) -> GetQueryStatusPerformanceMonitorOutputTypeDef:
        """
        Returns the current status of a query for the Network Flow Monitor query
        interface, for a specified query ID and performance monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_status_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_status_performance_monitor)
        """

    async def get_query_status_workload_insights_top_contributors(
        self, **kwargs: Unpack[GetQueryStatusWorkloadInsightsTopContributorsInputTypeDef]
    ) -> GetQueryStatusWorkloadInsightsTopContributorsOutputTypeDef:
        """
        Return the data for a query with the Network Flow Monitor query interface.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_status_workload_insights_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_status_workload_insights_top_contributors)
        """

    async def get_query_status_workload_insights_top_contributors_data(
        self, **kwargs: Unpack[GetQueryStatusWorkloadInsightsTopContributorsDataInputTypeDef]
    ) -> GetQueryStatusWorkloadInsightsTopContributorsDataOutputTypeDef:
        """
        Returns the current status of a query for the Network Flow Monitor query
        interface, for a specified query ID and monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_query_status_workload_insights_top_contributors_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_query_status_workload_insights_top_contributors_data)
        """

    async def get_scope(self, **kwargs: Unpack[GetScopeInputTypeDef]) -> GetScopeOutputTypeDef:
        """
        Gets information about a scope, including the name, status, tags, and target
        details.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_scope.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_scope)
        """

    async def list_monitors(
        self, **kwargs: Unpack[ListMonitorsInputTypeDef]
    ) -> ListMonitorsOutputTypeDef:
        """
        List all monitors in an account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/list_monitors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#list_monitors)
        """

    async def list_performance_monitors(
        self, **kwargs: Unpack[ListPerformanceMonitorsInputTypeDef]
    ) -> ListPerformanceMonitorsOutputTypeDef:
        """
        Returns a list of the performance monitors in an account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/list_performance_monitors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#list_performance_monitors)
        """

    async def list_scopes(
        self, **kwargs: Unpack[ListScopesInputTypeDef]
    ) -> ListScopesOutputTypeDef:
        """
        List all the scopes for an account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/list_scopes.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#list_scopes)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Returns all the tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#list_tags_for_resource)
        """

    async def start_query_monitor_top_contributors(
        self, **kwargs: Unpack[StartQueryMonitorTopContributorsInputTypeDef]
    ) -> StartQueryMonitorTopContributorsOutputTypeDef:
        """
        Create a query that you can use with the Network Flow Monitor query interface
        to return the top contributors for a monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/start_query_monitor_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#start_query_monitor_top_contributors)
        """

    async def start_query_performance_monitor(
        self, **kwargs: Unpack[StartQueryPerformanceMonitorInputTypeDef]
    ) -> StartQueryPerformanceMonitorOutputTypeDef:
        """
        Create a query that you can use with the Network Flow Monitor query interface
        to return the top paths for a performance monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/start_query_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#start_query_performance_monitor)
        """

    async def start_query_workload_insights_top_contributors(
        self, **kwargs: Unpack[StartQueryWorkloadInsightsTopContributorsInputTypeDef]
    ) -> StartQueryWorkloadInsightsTopContributorsOutputTypeDef:
        """
        Create a query with the Network Flow Monitor query interface that you can run
        to return workload insights top contributors.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/start_query_workload_insights_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#start_query_workload_insights_top_contributors)
        """

    async def start_query_workload_insights_top_contributors_data(
        self, **kwargs: Unpack[StartQueryWorkloadInsightsTopContributorsDataInputTypeDef]
    ) -> StartQueryWorkloadInsightsTopContributorsDataOutputTypeDef:
        """
        Create a query with the Network Flow Monitor query interface that you can run
        to return data for workload insights top contributors.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/start_query_workload_insights_top_contributors_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#start_query_workload_insights_top_contributors_data)
        """

    async def stop_query_monitor_top_contributors(
        self, **kwargs: Unpack[StopQueryMonitorTopContributorsInputTypeDef]
    ) -> dict[str, Any]:
        """
        Stop a top contributors query for a monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/stop_query_monitor_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#stop_query_monitor_top_contributors)
        """

    async def stop_query_performance_monitor(
        self, **kwargs: Unpack[StopQueryPerformanceMonitorInputTypeDef]
    ) -> dict[str, Any]:
        """
        Stop a query for the Network Flow Monitor query interface, for a specified
        query ID and performance monitor.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/stop_query_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#stop_query_performance_monitor)
        """

    async def stop_query_workload_insights_top_contributors(
        self, **kwargs: Unpack[StopQueryWorkloadInsightsTopContributorsInputTypeDef]
    ) -> dict[str, Any]:
        """
        Stop a top contributors query for workload insights.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/stop_query_workload_insights_top_contributors.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#stop_query_workload_insights_top_contributors)
        """

    async def stop_query_workload_insights_top_contributors_data(
        self, **kwargs: Unpack[StopQueryWorkloadInsightsTopContributorsDataInputTypeDef]
    ) -> dict[str, Any]:
        """
        Stop a top contributors data query for workload insights.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/stop_query_workload_insights_top_contributors_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#stop_query_workload_insights_top_contributors_data)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds a tag to a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes a tag from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#untag_resource)
        """

    async def update_monitor(
        self, **kwargs: Unpack[UpdateMonitorInputTypeDef]
    ) -> UpdateMonitorOutputTypeDef:
        """
        Update a monitor to add or remove local or remote resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/update_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#update_monitor)
        """

    async def update_performance_monitor(
        self, **kwargs: Unpack[UpdatePerformanceMonitorInputTypeDef]
    ) -> UpdatePerformanceMonitorOutputTypeDef:
        """
        Update a performance monitor, to add or remove the resources that the monitor
        tracks network performance for.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/update_performance_monitor.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#update_performance_monitor)
        """

    async def update_scope(
        self, **kwargs: Unpack[UpdateScopeInputTypeDef]
    ) -> UpdateScopeOutputTypeDef:
        """
        Update a scope to add or remove resources that you want to be available for
        Network Flow Monitor to generate metrics for, when you have active agents on
        those resources sending metrics reports to the Network Flow Monitor backend.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/update_scope.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#update_scope)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_monitor_scope_suggestions"]
    ) -> GetMonitorScopeSuggestionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_query_results_monitor_top_contributors"]
    ) -> GetQueryResultsMonitorTopContributorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_query_results_performance_monitor"]
    ) -> GetQueryResultsPerformanceMonitorPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_query_results_workload_insights_top_contributors_data"]
    ) -> GetQueryResultsWorkloadInsightsTopContributorsDataPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_query_results_workload_insights_top_contributors"]
    ) -> GetQueryResultsWorkloadInsightsTopContributorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_monitors"]
    ) -> ListMonitorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_performance_monitors"]
    ) -> ListPerformanceMonitorsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_scopes"]
    ) -> ListScopesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor.html#NetworkFlowMonitor.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkflowmonitor.html#NetworkFlowMonitor.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkflowmonitor/client/)
        """
