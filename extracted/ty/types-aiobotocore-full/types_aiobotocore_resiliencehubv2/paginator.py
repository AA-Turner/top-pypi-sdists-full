"""
Type annotations for resiliencehubv2 service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_resiliencehubv2.client import ResilienceHubV2Client
    from types_aiobotocore_resiliencehubv2.paginator import (
        ListAssertionsPaginator,
        ListDependenciesPaginator,
        ListFailureModeAssessmentsPaginator,
        ListFailureModeFindingsPaginator,
        ListInputSourcesPaginator,
        ListPoliciesPaginator,
        ListPolicyEventsPaginator,
        ListReportsPaginator,
        ListResolvedTestRunTargetResourcesPaginator,
        ListResourcesPaginator,
        ListServiceEventsPaginator,
        ListServiceFunctionsPaginator,
        ListServiceScoreEventsPaginator,
        ListServiceTopologyEdgesPaginator,
        ListServicesPaginator,
        ListSystemEventsPaginator,
        ListSystemsPaginator,
        ListTestRunDependenciesPaginator,
        ListTestRunEventsPaginator,
        ListTestRunSourceEventsPaginator,
        ListTestRunSourcesPaginator,
        ListTestRunsPaginator,
        ListTestSourcesPaginator,
        ListTestTemplatesPaginator,
        ListTestsPaginator,
        ListUserJourneysPaginator,
    )

    session = get_session()
    with session.create_client("resiliencehubv2") as client:
        client: ResilienceHubV2Client

        list_assertions_paginator: ListAssertionsPaginator = client.get_paginator("list_assertions")
        list_dependencies_paginator: ListDependenciesPaginator = client.get_paginator("list_dependencies")
        list_failure_mode_assessments_paginator: ListFailureModeAssessmentsPaginator = client.get_paginator("list_failure_mode_assessments")
        list_failure_mode_findings_paginator: ListFailureModeFindingsPaginator = client.get_paginator("list_failure_mode_findings")
        list_input_sources_paginator: ListInputSourcesPaginator = client.get_paginator("list_input_sources")
        list_policies_paginator: ListPoliciesPaginator = client.get_paginator("list_policies")
        list_policy_events_paginator: ListPolicyEventsPaginator = client.get_paginator("list_policy_events")
        list_reports_paginator: ListReportsPaginator = client.get_paginator("list_reports")
        list_resolved_test_run_target_resources_paginator: ListResolvedTestRunTargetResourcesPaginator = client.get_paginator("list_resolved_test_run_target_resources")
        list_resources_paginator: ListResourcesPaginator = client.get_paginator("list_resources")
        list_service_events_paginator: ListServiceEventsPaginator = client.get_paginator("list_service_events")
        list_service_functions_paginator: ListServiceFunctionsPaginator = client.get_paginator("list_service_functions")
        list_service_score_events_paginator: ListServiceScoreEventsPaginator = client.get_paginator("list_service_score_events")
        list_service_topology_edges_paginator: ListServiceTopologyEdgesPaginator = client.get_paginator("list_service_topology_edges")
        list_services_paginator: ListServicesPaginator = client.get_paginator("list_services")
        list_system_events_paginator: ListSystemEventsPaginator = client.get_paginator("list_system_events")
        list_systems_paginator: ListSystemsPaginator = client.get_paginator("list_systems")
        list_test_run_dependencies_paginator: ListTestRunDependenciesPaginator = client.get_paginator("list_test_run_dependencies")
        list_test_run_events_paginator: ListTestRunEventsPaginator = client.get_paginator("list_test_run_events")
        list_test_run_source_events_paginator: ListTestRunSourceEventsPaginator = client.get_paginator("list_test_run_source_events")
        list_test_run_sources_paginator: ListTestRunSourcesPaginator = client.get_paginator("list_test_run_sources")
        list_test_runs_paginator: ListTestRunsPaginator = client.get_paginator("list_test_runs")
        list_test_sources_paginator: ListTestSourcesPaginator = client.get_paginator("list_test_sources")
        list_test_templates_paginator: ListTestTemplatesPaginator = client.get_paginator("list_test_templates")
        list_tests_paginator: ListTestsPaginator = client.get_paginator("list_tests")
        list_user_journeys_paginator: ListUserJourneysPaginator = client.get_paginator("list_user_journeys")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAssertionsRequestPaginateTypeDef,
    ListAssertionsResponseTypeDef,
    ListDependenciesRequestPaginateTypeDef,
    ListDependenciesResponseTypeDef,
    ListFailureModeAssessmentsRequestPaginateTypeDef,
    ListFailureModeAssessmentsResponseTypeDef,
    ListFailureModeFindingsRequestPaginateTypeDef,
    ListFailureModeFindingsResponseTypeDef,
    ListInputSourcesRequestPaginateTypeDef,
    ListInputSourcesResponseTypeDef,
    ListPoliciesRequestPaginateTypeDef,
    ListPoliciesResponseTypeDef,
    ListPolicyEventsRequestPaginateTypeDef,
    ListPolicyEventsResponseTypeDef,
    ListReportsRequestPaginateTypeDef,
    ListReportsResponseTypeDef,
    ListResolvedTestRunTargetResourcesRequestPaginateTypeDef,
    ListResolvedTestRunTargetResourcesResponseTypeDef,
    ListResourcesRequestPaginateTypeDef,
    ListResourcesResponseTypeDef,
    ListServiceEventsRequestPaginateTypeDef,
    ListServiceEventsResponseTypeDef,
    ListServiceFunctionsRequestPaginateTypeDef,
    ListServiceFunctionsResponseTypeDef,
    ListServiceScoreEventsRequestPaginateTypeDef,
    ListServiceScoreEventsResponseTypeDef,
    ListServicesRequestPaginateTypeDef,
    ListServicesResponseTypeDef,
    ListServiceTopologyEdgesRequestPaginateTypeDef,
    ListServiceTopologyEdgesResponseTypeDef,
    ListSystemEventsRequestPaginateTypeDef,
    ListSystemEventsResponseTypeDef,
    ListSystemsRequestPaginateTypeDef,
    ListSystemsResponseTypeDef,
    ListTestRunDependenciesRequestPaginateTypeDef,
    ListTestRunDependenciesResponseTypeDef,
    ListTestRunEventsRequestPaginateTypeDef,
    ListTestRunEventsResponseTypeDef,
    ListTestRunSourceEventsRequestPaginateTypeDef,
    ListTestRunSourceEventsResponseTypeDef,
    ListTestRunSourcesRequestPaginateTypeDef,
    ListTestRunSourcesResponseTypeDef,
    ListTestRunsRequestPaginateTypeDef,
    ListTestRunsResponseTypeDef,
    ListTestSourcesRequestPaginateTypeDef,
    ListTestSourcesResponseTypeDef,
    ListTestsRequestPaginateTypeDef,
    ListTestsResponseTypeDef,
    ListTestTemplatesRequestPaginateTypeDef,
    ListTestTemplatesResponseTypeDef,
    ListUserJourneysRequestPaginateTypeDef,
    ListUserJourneysResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAssertionsPaginator",
    "ListDependenciesPaginator",
    "ListFailureModeAssessmentsPaginator",
    "ListFailureModeFindingsPaginator",
    "ListInputSourcesPaginator",
    "ListPoliciesPaginator",
    "ListPolicyEventsPaginator",
    "ListReportsPaginator",
    "ListResolvedTestRunTargetResourcesPaginator",
    "ListResourcesPaginator",
    "ListServiceEventsPaginator",
    "ListServiceFunctionsPaginator",
    "ListServiceScoreEventsPaginator",
    "ListServiceTopologyEdgesPaginator",
    "ListServicesPaginator",
    "ListSystemEventsPaginator",
    "ListSystemsPaginator",
    "ListTestRunDependenciesPaginator",
    "ListTestRunEventsPaginator",
    "ListTestRunSourceEventsPaginator",
    "ListTestRunSourcesPaginator",
    "ListTestRunsPaginator",
    "ListTestSourcesPaginator",
    "ListTestTemplatesPaginator",
    "ListTestsPaginator",
    "ListUserJourneysPaginator",
)


if TYPE_CHECKING:
    _ListAssertionsPaginatorBase = AioPaginator[ListAssertionsResponseTypeDef]
else:
    _ListAssertionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssertionsPaginator(_ListAssertionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListAssertions.html#ResilienceHubV2.Paginator.ListAssertions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listassertionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssertionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAssertionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListAssertions.html#ResilienceHubV2.Paginator.ListAssertions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listassertionspaginator)
        """


if TYPE_CHECKING:
    _ListDependenciesPaginatorBase = AioPaginator[ListDependenciesResponseTypeDef]
else:
    _ListDependenciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDependenciesPaginator(_ListDependenciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListDependencies.html#ResilienceHubV2.Paginator.ListDependencies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listdependenciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDependenciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDependenciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListDependencies.html#ResilienceHubV2.Paginator.ListDependencies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listdependenciespaginator)
        """


if TYPE_CHECKING:
    _ListFailureModeAssessmentsPaginatorBase = AioPaginator[
        ListFailureModeAssessmentsResponseTypeDef
    ]
else:
    _ListFailureModeAssessmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListFailureModeAssessmentsPaginator(_ListFailureModeAssessmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListFailureModeAssessments.html#ResilienceHubV2.Paginator.ListFailureModeAssessments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listfailuremodeassessmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListFailureModeAssessmentsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListFailureModeAssessmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListFailureModeAssessments.html#ResilienceHubV2.Paginator.ListFailureModeAssessments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listfailuremodeassessmentspaginator)
        """


if TYPE_CHECKING:
    _ListFailureModeFindingsPaginatorBase = AioPaginator[ListFailureModeFindingsResponseTypeDef]
else:
    _ListFailureModeFindingsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListFailureModeFindingsPaginator(_ListFailureModeFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListFailureModeFindings.html#ResilienceHubV2.Paginator.ListFailureModeFindings)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listfailuremodefindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListFailureModeFindingsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListFailureModeFindingsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListFailureModeFindings.html#ResilienceHubV2.Paginator.ListFailureModeFindings.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listfailuremodefindingspaginator)
        """


if TYPE_CHECKING:
    _ListInputSourcesPaginatorBase = AioPaginator[ListInputSourcesResponseTypeDef]
else:
    _ListInputSourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListInputSourcesPaginator(_ListInputSourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListInputSources.html#ResilienceHubV2.Paginator.ListInputSources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listinputsourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInputSourcesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListInputSourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListInputSources.html#ResilienceHubV2.Paginator.ListInputSources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listinputsourcespaginator)
        """


if TYPE_CHECKING:
    _ListPoliciesPaginatorBase = AioPaginator[ListPoliciesResponseTypeDef]
else:
    _ListPoliciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPoliciesPaginator(_ListPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListPolicies.html#ResilienceHubV2.Paginator.ListPolicies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPoliciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListPolicies.html#ResilienceHubV2.Paginator.ListPolicies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListPolicyEventsPaginatorBase = AioPaginator[ListPolicyEventsResponseTypeDef]
else:
    _ListPolicyEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyEventsPaginator(_ListPolicyEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListPolicyEvents.html#ResilienceHubV2.Paginator.ListPolicyEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listpolicyeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListPolicyEvents.html#ResilienceHubV2.Paginator.ListPolicyEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listpolicyeventspaginator)
        """


if TYPE_CHECKING:
    _ListReportsPaginatorBase = AioPaginator[ListReportsResponseTypeDef]
else:
    _ListReportsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListReportsPaginator(_ListReportsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListReports.html#ResilienceHubV2.Paginator.ListReports)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listreportspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListReportsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListReportsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListReports.html#ResilienceHubV2.Paginator.ListReports.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listreportspaginator)
        """


if TYPE_CHECKING:
    _ListResolvedTestRunTargetResourcesPaginatorBase = AioPaginator[
        ListResolvedTestRunTargetResourcesResponseTypeDef
    ]
else:
    _ListResolvedTestRunTargetResourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListResolvedTestRunTargetResourcesPaginator(_ListResolvedTestRunTargetResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListResolvedTestRunTargetResources.html#ResilienceHubV2.Paginator.ListResolvedTestRunTargetResources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listresolvedtestruntargetresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResolvedTestRunTargetResourcesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListResolvedTestRunTargetResourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListResolvedTestRunTargetResources.html#ResilienceHubV2.Paginator.ListResolvedTestRunTargetResources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listresolvedtestruntargetresourcespaginator)
        """


if TYPE_CHECKING:
    _ListResourcesPaginatorBase = AioPaginator[ListResourcesResponseTypeDef]
else:
    _ListResourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListResourcesPaginator(_ListResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListResources.html#ResilienceHubV2.Paginator.ListResources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourcesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListResourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListResources.html#ResilienceHubV2.Paginator.ListResources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listresourcespaginator)
        """


if TYPE_CHECKING:
    _ListServiceEventsPaginatorBase = AioPaginator[ListServiceEventsResponseTypeDef]
else:
    _ListServiceEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListServiceEventsPaginator(_ListServiceEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceEvents.html#ResilienceHubV2.Paginator.ListServiceEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listserviceeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListServiceEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListServiceEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceEvents.html#ResilienceHubV2.Paginator.ListServiceEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listserviceeventspaginator)
        """


if TYPE_CHECKING:
    _ListServiceFunctionsPaginatorBase = AioPaginator[ListServiceFunctionsResponseTypeDef]
else:
    _ListServiceFunctionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListServiceFunctionsPaginator(_ListServiceFunctionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceFunctions.html#ResilienceHubV2.Paginator.ListServiceFunctions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicefunctionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListServiceFunctionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListServiceFunctionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceFunctions.html#ResilienceHubV2.Paginator.ListServiceFunctions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicefunctionspaginator)
        """


if TYPE_CHECKING:
    _ListServiceScoreEventsPaginatorBase = AioPaginator[ListServiceScoreEventsResponseTypeDef]
else:
    _ListServiceScoreEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListServiceScoreEventsPaginator(_ListServiceScoreEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceScoreEvents.html#ResilienceHubV2.Paginator.ListServiceScoreEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicescoreeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListServiceScoreEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListServiceScoreEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceScoreEvents.html#ResilienceHubV2.Paginator.ListServiceScoreEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicescoreeventspaginator)
        """


if TYPE_CHECKING:
    _ListServiceTopologyEdgesPaginatorBase = AioPaginator[ListServiceTopologyEdgesResponseTypeDef]
else:
    _ListServiceTopologyEdgesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListServiceTopologyEdgesPaginator(_ListServiceTopologyEdgesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceTopologyEdges.html#ResilienceHubV2.Paginator.ListServiceTopologyEdges)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicetopologyedgespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListServiceTopologyEdgesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListServiceTopologyEdgesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServiceTopologyEdges.html#ResilienceHubV2.Paginator.ListServiceTopologyEdges.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicetopologyedgespaginator)
        """


if TYPE_CHECKING:
    _ListServicesPaginatorBase = AioPaginator[ListServicesResponseTypeDef]
else:
    _ListServicesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListServicesPaginator(_ListServicesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServices.html#ResilienceHubV2.Paginator.ListServices)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListServicesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListServicesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListServices.html#ResilienceHubV2.Paginator.ListServices.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listservicespaginator)
        """


if TYPE_CHECKING:
    _ListSystemEventsPaginatorBase = AioPaginator[ListSystemEventsResponseTypeDef]
else:
    _ListSystemEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSystemEventsPaginator(_ListSystemEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListSystemEvents.html#ResilienceHubV2.Paginator.ListSystemEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listsystemeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSystemEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSystemEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListSystemEvents.html#ResilienceHubV2.Paginator.ListSystemEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listsystemeventspaginator)
        """


if TYPE_CHECKING:
    _ListSystemsPaginatorBase = AioPaginator[ListSystemsResponseTypeDef]
else:
    _ListSystemsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSystemsPaginator(_ListSystemsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListSystems.html#ResilienceHubV2.Paginator.ListSystems)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listsystemspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSystemsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSystemsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListSystems.html#ResilienceHubV2.Paginator.ListSystems.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listsystemspaginator)
        """


if TYPE_CHECKING:
    _ListTestRunDependenciesPaginatorBase = AioPaginator[ListTestRunDependenciesResponseTypeDef]
else:
    _ListTestRunDependenciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestRunDependenciesPaginator(_ListTestRunDependenciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunDependencies.html#ResilienceHubV2.Paginator.ListTestRunDependencies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrundependenciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestRunDependenciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestRunDependenciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunDependencies.html#ResilienceHubV2.Paginator.ListTestRunDependencies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrundependenciespaginator)
        """


if TYPE_CHECKING:
    _ListTestRunEventsPaginatorBase = AioPaginator[ListTestRunEventsResponseTypeDef]
else:
    _ListTestRunEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestRunEventsPaginator(_ListTestRunEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunEvents.html#ResilienceHubV2.Paginator.ListTestRunEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestruneventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestRunEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestRunEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunEvents.html#ResilienceHubV2.Paginator.ListTestRunEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestruneventspaginator)
        """


if TYPE_CHECKING:
    _ListTestRunSourceEventsPaginatorBase = AioPaginator[ListTestRunSourceEventsResponseTypeDef]
else:
    _ListTestRunSourceEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestRunSourceEventsPaginator(_ListTestRunSourceEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunSourceEvents.html#ResilienceHubV2.Paginator.ListTestRunSourceEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunsourceeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestRunSourceEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestRunSourceEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunSourceEvents.html#ResilienceHubV2.Paginator.ListTestRunSourceEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunsourceeventspaginator)
        """


if TYPE_CHECKING:
    _ListTestRunSourcesPaginatorBase = AioPaginator[ListTestRunSourcesResponseTypeDef]
else:
    _ListTestRunSourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestRunSourcesPaginator(_ListTestRunSourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunSources.html#ResilienceHubV2.Paginator.ListTestRunSources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunsourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestRunSourcesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestRunSourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRunSources.html#ResilienceHubV2.Paginator.ListTestRunSources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunsourcespaginator)
        """


if TYPE_CHECKING:
    _ListTestRunsPaginatorBase = AioPaginator[ListTestRunsResponseTypeDef]
else:
    _ListTestRunsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestRunsPaginator(_ListTestRunsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRuns.html#ResilienceHubV2.Paginator.ListTestRuns)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestRunsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestRunsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestRuns.html#ResilienceHubV2.Paginator.ListTestRuns.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestrunspaginator)
        """


if TYPE_CHECKING:
    _ListTestSourcesPaginatorBase = AioPaginator[ListTestSourcesResponseTypeDef]
else:
    _ListTestSourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestSourcesPaginator(_ListTestSourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestSources.html#ResilienceHubV2.Paginator.ListTestSources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestsourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestSourcesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestSourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestSources.html#ResilienceHubV2.Paginator.ListTestSources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestsourcespaginator)
        """


if TYPE_CHECKING:
    _ListTestTemplatesPaginatorBase = AioPaginator[ListTestTemplatesResponseTypeDef]
else:
    _ListTestTemplatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestTemplatesPaginator(_ListTestTemplatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestTemplates.html#ResilienceHubV2.Paginator.ListTestTemplates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtesttemplatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestTemplatesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestTemplatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTestTemplates.html#ResilienceHubV2.Paginator.ListTestTemplates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtesttemplatespaginator)
        """


if TYPE_CHECKING:
    _ListTestsPaginatorBase = AioPaginator[ListTestsResponseTypeDef]
else:
    _ListTestsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTestsPaginator(_ListTestsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTests.html#ResilienceHubV2.Paginator.ListTests)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTestsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTestsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListTests.html#ResilienceHubV2.Paginator.ListTests.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listtestspaginator)
        """


if TYPE_CHECKING:
    _ListUserJourneysPaginatorBase = AioPaginator[ListUserJourneysResponseTypeDef]
else:
    _ListUserJourneysPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListUserJourneysPaginator(_ListUserJourneysPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListUserJourneys.html#ResilienceHubV2.Paginator.ListUserJourneys)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listuserjourneyspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUserJourneysRequestPaginateTypeDef]
    ) -> AioPageIterator[ListUserJourneysResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/paginator/ListUserJourneys.html#ResilienceHubV2.Paginator.ListUserJourneys.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/paginators/#listuserjourneyspaginator)
        """
