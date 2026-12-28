"""
Type annotations for resiliencehubv2 service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_resiliencehubv2.client import ResilienceHubV2Client

    session = get_session()
    async with session.create_client("resiliencehubv2") as client:
        client: ResilienceHubV2Client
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
    ListServicesPaginator,
    ListServiceTopologyEdgesPaginator,
    ListSystemEventsPaginator,
    ListSystemsPaginator,
    ListTestRunDependenciesPaginator,
    ListTestRunEventsPaginator,
    ListTestRunSourceEventsPaginator,
    ListTestRunSourcesPaginator,
    ListTestRunsPaginator,
    ListTestSourcesPaginator,
    ListTestsPaginator,
    ListTestTemplatesPaginator,
    ListUserJourneysPaginator,
)
from .type_defs import (
    CreateAssertionRequestTypeDef,
    CreateAssertionResponseTypeDef,
    CreateInputSourceRequestTypeDef,
    CreateInputSourceResponseTypeDef,
    CreatePolicyRequestTypeDef,
    CreatePolicyResponseTypeDef,
    CreateReportRequestTypeDef,
    CreateReportResponseTypeDef,
    CreateServiceFunctionRequestTypeDef,
    CreateServiceFunctionResourcesRequestTypeDef,
    CreateServiceFunctionResourcesResponseTypeDef,
    CreateServiceFunctionResponseTypeDef,
    CreateServiceRequestTypeDef,
    CreateServiceResponseTypeDef,
    CreateSystemRequestTypeDef,
    CreateSystemResponseTypeDef,
    CreateTestRequestTypeDef,
    CreateTestResponseTypeDef,
    CreateUserJourneyRequestTypeDef,
    CreateUserJourneyResponseTypeDef,
    DeleteAssertionRequestTypeDef,
    DeleteAssertionResponseTypeDef,
    DeleteInputSourceRequestTypeDef,
    DeleteInputSourceResponseTypeDef,
    DeletePolicyRequestTypeDef,
    DeletePolicyResponseTypeDef,
    DeleteServiceFunctionRequestTypeDef,
    DeleteServiceFunctionResourcesRequestTypeDef,
    DeleteServiceFunctionResourcesResponseTypeDef,
    DeleteServiceFunctionResponseTypeDef,
    DeleteServiceRequestTypeDef,
    DeleteServiceResponseTypeDef,
    DeleteSystemRequestTypeDef,
    DeleteSystemResponseTypeDef,
    DeleteTestRequestTypeDef,
    DeleteTestResponseTypeDef,
    DeleteTestSourcesRequestTypeDef,
    DeleteUserJourneyRequestTypeDef,
    DeleteUserJourneyResponseTypeDef,
    GetDependencyInsightsRequestTypeDef,
    GetDependencyInsightsResponseTypeDef,
    GetFailureModeFindingRequestTypeDef,
    GetFailureModeFindingResponseTypeDef,
    GetPolicyRequestTypeDef,
    GetPolicyResponseTypeDef,
    GetResilienceScoreRequestTypeDef,
    GetResilienceScoreResponseTypeDef,
    GetScoringConfigurationResponseTypeDef,
    GetServiceRequestTypeDef,
    GetServiceResponseTypeDef,
    GetSystemRequestTypeDef,
    GetSystemResponseTypeDef,
    GetTestRequestTypeDef,
    GetTestResponseTypeDef,
    GetTestRunRequestTypeDef,
    GetTestRunResponseTypeDef,
    GetTestTemplateRequestTypeDef,
    GetTestTemplateResponseTypeDef,
    GetUserJourneyRequestTypeDef,
    GetUserJourneyResponseTypeDef,
    ImportAppRequestTypeDef,
    ImportAppResponseTypeDef,
    ImportPolicyRequestTypeDef,
    ImportPolicyResponseTypeDef,
    ListAssertionsRequestTypeDef,
    ListAssertionsResponseTypeDef,
    ListDependenciesRequestTypeDef,
    ListDependenciesResponseTypeDef,
    ListFailureModeAssessmentsRequestTypeDef,
    ListFailureModeAssessmentsResponseTypeDef,
    ListFailureModeFindingsRequestTypeDef,
    ListFailureModeFindingsResponseTypeDef,
    ListInputSourcesRequestTypeDef,
    ListInputSourcesResponseTypeDef,
    ListPoliciesRequestTypeDef,
    ListPoliciesResponseTypeDef,
    ListPolicyEventsRequestTypeDef,
    ListPolicyEventsResponseTypeDef,
    ListReportsRequestTypeDef,
    ListReportsResponseTypeDef,
    ListResolvedTestRunTargetResourcesRequestTypeDef,
    ListResolvedTestRunTargetResourcesResponseTypeDef,
    ListResourcesRequestTypeDef,
    ListResourcesResponseTypeDef,
    ListServiceEventsRequestTypeDef,
    ListServiceEventsResponseTypeDef,
    ListServiceFunctionsRequestTypeDef,
    ListServiceFunctionsResponseTypeDef,
    ListServiceScoreEventsRequestTypeDef,
    ListServiceScoreEventsResponseTypeDef,
    ListServicesRequestTypeDef,
    ListServicesResponseTypeDef,
    ListServiceTopologyEdgesRequestTypeDef,
    ListServiceTopologyEdgesResponseTypeDef,
    ListSystemEventsRequestTypeDef,
    ListSystemEventsResponseTypeDef,
    ListSystemsRequestTypeDef,
    ListSystemsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    ListTestRunDependenciesRequestTypeDef,
    ListTestRunDependenciesResponseTypeDef,
    ListTestRunEventsRequestTypeDef,
    ListTestRunEventsResponseTypeDef,
    ListTestRunSourceEventsRequestTypeDef,
    ListTestRunSourceEventsResponseTypeDef,
    ListTestRunSourcesRequestTypeDef,
    ListTestRunSourcesResponseTypeDef,
    ListTestRunsRequestTypeDef,
    ListTestRunsResponseTypeDef,
    ListTestSourcesRequestTypeDef,
    ListTestSourcesResponseTypeDef,
    ListTestsRequestTypeDef,
    ListTestsResponseTypeDef,
    ListTestTemplatesRequestTypeDef,
    ListTestTemplatesResponseTypeDef,
    ListUserJourneysRequestTypeDef,
    ListUserJourneysResponseTypeDef,
    PutScoringConfigurationRequestTypeDef,
    PutScoringConfigurationResponseTypeDef,
    PutTestSourcesRequestTypeDef,
    StartDependencyInsightsRequestTypeDef,
    StartDependencyInsightsResponseTypeDef,
    StartFailureModeAssessmentRequestTypeDef,
    StartFailureModeAssessmentResponseTypeDef,
    StartTestRunRequestTypeDef,
    StartTestRunResponseTypeDef,
    StopTestRunRequestTypeDef,
    StopTestRunResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateAssertionRequestTypeDef,
    UpdateAssertionResponseTypeDef,
    UpdateDependencyRequestTypeDef,
    UpdateDependencyResponseTypeDef,
    UpdateFailureModeFindingRequestTypeDef,
    UpdateFailureModeFindingResponseTypeDef,
    UpdatePolicyRequestTypeDef,
    UpdatePolicyResponseTypeDef,
    UpdateServiceFunctionRequestTypeDef,
    UpdateServiceFunctionResponseTypeDef,
    UpdateServiceRequestTypeDef,
    UpdateServiceResponseTypeDef,
    UpdateSystemRequestTypeDef,
    UpdateSystemResponseTypeDef,
    UpdateTestRequestTypeDef,
    UpdateTestResponseTypeDef,
    UpdateUserJourneyRequestTypeDef,
    UpdateUserJourneyResponseTypeDef,
)
from .waiter import (
    FailureModeAssessmentSuccessWaiter,
    ReportSucceededWaiter,
    ServiceAssessmentCompletedWaiter,
    ServiceResourceDiscoveryCompletedWaiter,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("ResilienceHubV2Client",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class ResilienceHubV2Client(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ResilienceHubV2Client exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#generate_presigned_url)
        """

    async def create_assertion(
        self, **kwargs: Unpack[CreateAssertionRequestTypeDef]
    ) -> CreateAssertionResponseTypeDef:
        """
        Creates a resilience assertion for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_assertion.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_assertion)
        """

    async def create_input_source(
        self, **kwargs: Unpack[CreateInputSourceRequestTypeDef]
    ) -> CreateInputSourceResponseTypeDef:
        """
        Creates an input source for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_input_source.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_input_source)
        """

    async def create_policy(
        self, **kwargs: Unpack[CreatePolicyRequestTypeDef]
    ) -> CreatePolicyResponseTypeDef:
        """
        Creates a resilience policy that defines availability and disaster recovery
        requirements.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_policy)
        """

    async def create_report(
        self, **kwargs: Unpack[CreateReportRequestTypeDef]
    ) -> CreateReportResponseTypeDef:
        """
        On-demand report creation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_report)
        """

    async def create_service(
        self, **kwargs: Unpack[CreateServiceRequestTypeDef]
    ) -> CreateServiceResponseTypeDef:
        """
        Creates a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_service)
        """

    async def create_service_function(
        self, **kwargs: Unpack[CreateServiceFunctionRequestTypeDef]
    ) -> CreateServiceFunctionResponseTypeDef:
        """
        Creates a service function within a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service_function.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_service_function)
        """

    async def create_service_function_resources(
        self, **kwargs: Unpack[CreateServiceFunctionResourcesRequestTypeDef]
    ) -> CreateServiceFunctionResourcesResponseTypeDef:
        """
        Associates resources with a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service_function_resources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_service_function_resources)
        """

    async def create_system(
        self, **kwargs: Unpack[CreateSystemRequestTypeDef]
    ) -> CreateSystemResponseTypeDef:
        """
        Creates a system that represents a logical grouping of services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_system.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_system)
        """

    async def create_test(
        self, **kwargs: Unpack[CreateTestRequestTypeDef]
    ) -> CreateTestResponseTypeDef:
        """
        Creates a test for a service by configuring a test template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_test.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_test)
        """

    async def create_user_journey(
        self, **kwargs: Unpack[CreateUserJourneyRequestTypeDef]
    ) -> CreateUserJourneyResponseTypeDef:
        """
        Creates a user journey within a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_user_journey.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#create_user_journey)
        """

    async def delete_assertion(
        self, **kwargs: Unpack[DeleteAssertionRequestTypeDef]
    ) -> DeleteAssertionResponseTypeDef:
        """
        Deletes a resilience assertion from a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_assertion.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_assertion)
        """

    async def delete_input_source(
        self, **kwargs: Unpack[DeleteInputSourceRequestTypeDef]
    ) -> DeleteInputSourceResponseTypeDef:
        """
        Deletes an input source.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_input_source.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_input_source)
        """

    async def delete_policy(
        self, **kwargs: Unpack[DeletePolicyRequestTypeDef]
    ) -> DeletePolicyResponseTypeDef:
        """
        Deletes a resilience policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_policy)
        """

    async def delete_service(
        self, **kwargs: Unpack[DeleteServiceRequestTypeDef]
    ) -> DeleteServiceResponseTypeDef:
        """
        Deletes a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_service)
        """

    async def delete_service_function(
        self, **kwargs: Unpack[DeleteServiceFunctionRequestTypeDef]
    ) -> DeleteServiceFunctionResponseTypeDef:
        """
        Deletes a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service_function.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_service_function)
        """

    async def delete_service_function_resources(
        self, **kwargs: Unpack[DeleteServiceFunctionResourcesRequestTypeDef]
    ) -> DeleteServiceFunctionResourcesResponseTypeDef:
        """
        Removes resources from a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service_function_resources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_service_function_resources)
        """

    async def delete_system(
        self, **kwargs: Unpack[DeleteSystemRequestTypeDef]
    ) -> DeleteSystemResponseTypeDef:
        """
        Deletes a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_system.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_system)
        """

    async def delete_test(
        self, **kwargs: Unpack[DeleteTestRequestTypeDef]
    ) -> DeleteTestResponseTypeDef:
        """
        Deletes a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_test.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_test)
        """

    async def delete_test_sources(
        self, **kwargs: Unpack[DeleteTestSourcesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes monitoring sources from a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_test_sources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_test_sources)
        """

    async def delete_user_journey(
        self, **kwargs: Unpack[DeleteUserJourneyRequestTypeDef]
    ) -> DeleteUserJourneyResponseTypeDef:
        """
        Deletes a user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_user_journey.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#delete_user_journey)
        """

    async def get_dependency_insights(
        self, **kwargs: Unpack[GetDependencyInsightsRequestTypeDef]
    ) -> GetDependencyInsightsResponseTypeDef:
        """
        Retrieves the dependency insights generated for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_dependency_insights.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_dependency_insights)
        """

    async def get_failure_mode_finding(
        self, **kwargs: Unpack[GetFailureModeFindingRequestTypeDef]
    ) -> GetFailureModeFindingResponseTypeDef:
        """
        Retrieves a finding by findingId.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_failure_mode_finding.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_failure_mode_finding)
        """

    async def get_policy(
        self, **kwargs: Unpack[GetPolicyRequestTypeDef]
    ) -> GetPolicyResponseTypeDef:
        """
        Retrieves a resilience policy by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_policy)
        """

    async def get_resilience_score(
        self, **kwargs: Unpack[GetResilienceScoreRequestTypeDef]
    ) -> GetResilienceScoreResponseTypeDef:
        """
        Retrieves the resilience score of a service, or previews it under a proposed
        scoring configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_resilience_score.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_resilience_score)
        """

    async def get_scoring_configuration(self) -> GetScoringConfigurationResponseTypeDef:
        """
        Retrieves the active resilience scoring configuration for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_scoring_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_scoring_configuration)
        """

    async def get_service(
        self, **kwargs: Unpack[GetServiceRequestTypeDef]
    ) -> GetServiceResponseTypeDef:
        """
        Retrieves a service by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_service.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_service)
        """

    async def get_system(
        self, **kwargs: Unpack[GetSystemRequestTypeDef]
    ) -> GetSystemResponseTypeDef:
        """
        Retrieves a system by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_system.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_system)
        """

    async def get_test(self, **kwargs: Unpack[GetTestRequestTypeDef]) -> GetTestResponseTypeDef:
        """
        Retrieves a test by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_test)
        """

    async def get_test_run(
        self, **kwargs: Unpack[GetTestRunRequestTypeDef]
    ) -> GetTestRunResponseTypeDef:
        """
        Retrieves a test run by ID, including its status, results, and the
        configuration snapshotted when the run started.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test_run.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_test_run)
        """

    async def get_test_template(
        self, **kwargs: Unpack[GetTestTemplateRequestTypeDef]
    ) -> GetTestTemplateResponseTypeDef:
        """
        Retrieves a resilience test template by ARN, including the parameters it
        accepts and the fault actions it runs.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_test_template)
        """

    async def get_user_journey(
        self, **kwargs: Unpack[GetUserJourneyRequestTypeDef]
    ) -> GetUserJourneyResponseTypeDef:
        """
        Retrieves a user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_user_journey.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_user_journey)
        """

    async def import_app(
        self, **kwargs: Unpack[ImportAppRequestTypeDef]
    ) -> ImportAppResponseTypeDef:
        """
        Imports a V1 app into the V2 resource model, creating a service with the same
        name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/import_app.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#import_app)
        """

    async def import_policy(
        self, **kwargs: Unpack[ImportPolicyRequestTypeDef]
    ) -> ImportPolicyResponseTypeDef:
        """
        Imports a V1 policy into V2, mapping RTO/RPO values from V1 scenarios.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/import_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#import_policy)
        """

    async def list_assertions(
        self, **kwargs: Unpack[ListAssertionsRequestTypeDef]
    ) -> ListAssertionsResponseTypeDef:
        """
        Lists resilience assertions for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_assertions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_assertions)
        """

    async def list_dependencies(
        self, **kwargs: Unpack[ListDependenciesRequestTypeDef]
    ) -> ListDependenciesResponseTypeDef:
        """
        Lists dependencies discovered for services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_dependencies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_dependencies)
        """

    async def list_failure_mode_assessments(
        self, **kwargs: Unpack[ListFailureModeAssessmentsRequestTypeDef]
    ) -> ListFailureModeAssessmentsResponseTypeDef:
        """
        Lists failure mode assessments.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_failure_mode_assessments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_failure_mode_assessments)
        """

    async def list_failure_mode_findings(
        self, **kwargs: Unpack[ListFailureModeFindingsRequestTypeDef]
    ) -> ListFailureModeFindingsResponseTypeDef:
        """
        List findings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_failure_mode_findings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_failure_mode_findings)
        """

    async def list_input_sources(
        self, **kwargs: Unpack[ListInputSourcesRequestTypeDef]
    ) -> ListInputSourcesResponseTypeDef:
        """
        Lists input sources for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_input_sources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_input_sources)
        """

    async def list_policies(
        self, **kwargs: Unpack[ListPoliciesRequestTypeDef]
    ) -> ListPoliciesResponseTypeDef:
        """
        Lists resilience policies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_policies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_policies)
        """

    async def list_policy_events(
        self, **kwargs: Unpack[ListPolicyEventsRequestTypeDef]
    ) -> ListPolicyEventsResponseTypeDef:
        """
        Lists events for a resilience policy, including services that started or
        stopped using it, changes to cross-account sharing, and deletion of the policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_policy_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_policy_events)
        """

    async def list_reports(
        self, **kwargs: Unpack[ListReportsRequestTypeDef]
    ) -> ListReportsResponseTypeDef:
        """
        List reports for a service, or all reports owned by the account if serviceArn
        is not provided.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_reports.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_reports)
        """

    async def list_resolved_test_run_target_resources(
        self, **kwargs: Unpack[ListResolvedTestRunTargetResourcesRequestTypeDef]
    ) -> ListResolvedTestRunTargetResourcesResponseTypeDef:
        """
        Lists the AWS resources that AWS Fault Injection Service (AWS FIS) resolved as
        targets for a test run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_resolved_test_run_target_resources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_resolved_test_run_target_resources)
        """

    async def list_resources(
        self, **kwargs: Unpack[ListResourcesRequestTypeDef]
    ) -> ListResourcesResponseTypeDef:
        """
        List resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_resources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_resources)
        """

    async def list_service_events(
        self, **kwargs: Unpack[ListServiceEventsRequestTypeDef]
    ) -> ListServiceEventsResponseTypeDef:
        """
        Lists events for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_service_events)
        """

    async def list_service_functions(
        self, **kwargs: Unpack[ListServiceFunctionsRequestTypeDef]
    ) -> ListServiceFunctionsResponseTypeDef:
        """
        Lists service functions for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_functions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_service_functions)
        """

    async def list_service_score_events(
        self, **kwargs: Unpack[ListServiceScoreEventsRequestTypeDef]
    ) -> ListServiceScoreEventsResponseTypeDef:
        """
        Lists score events for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_score_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_service_score_events)
        """

    async def list_service_topology_edges(
        self, **kwargs: Unpack[ListServiceTopologyEdgesRequestTypeDef]
    ) -> ListServiceTopologyEdgesResponseTypeDef:
        """
        Lists topology edges for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_topology_edges.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_service_topology_edges)
        """

    async def list_services(
        self, **kwargs: Unpack[ListServicesRequestTypeDef]
    ) -> ListServicesResponseTypeDef:
        """
        Lists services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_services.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_services)
        """

    async def list_system_events(
        self, **kwargs: Unpack[ListSystemEventsRequestTypeDef]
    ) -> ListSystemEventsResponseTypeDef:
        """
        Lists events for a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_system_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_system_events)
        """

    async def list_systems(
        self, **kwargs: Unpack[ListSystemsRequestTypeDef]
    ) -> ListSystemsResponseTypeDef:
        """
        Lists systems.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_systems.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_systems)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_tags_for_resource)
        """

    async def list_test_run_dependencies(
        self, **kwargs: Unpack[ListTestRunDependenciesRequestTypeDef]
    ) -> ListTestRunDependenciesResponseTypeDef:
        """
        Lists the dependencies that a test run blocked.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_dependencies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_run_dependencies)
        """

    async def list_test_run_events(
        self, **kwargs: Unpack[ListTestRunEventsRequestTypeDef]
    ) -> ListTestRunEventsResponseTypeDef:
        """
        Lists the events in a test run's timeline.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_run_events)
        """

    async def list_test_run_source_events(
        self, **kwargs: Unpack[ListTestRunSourceEventsRequestTypeDef]
    ) -> ListTestRunSourceEventsResponseTypeDef:
        """
        Lists the state-change events observed for a test run monitoring source.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_source_events.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_run_source_events)
        """

    async def list_test_run_sources(
        self, **kwargs: Unpack[ListTestRunSourcesRequestTypeDef]
    ) -> ListTestRunSourcesResponseTypeDef:
        """
        Lists the monitoring source snapshots captured for a test run, optionally
        filtered by type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_sources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_run_sources)
        """

    async def list_test_runs(
        self, **kwargs: Unpack[ListTestRunsRequestTypeDef]
    ) -> ListTestRunsResponseTypeDef:
        """
        Lists the runs of a test, or all test runs for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_runs.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_runs)
        """

    async def list_test_sources(
        self, **kwargs: Unpack[ListTestSourcesRequestTypeDef]
    ) -> ListTestSourcesResponseTypeDef:
        """
        Lists the monitoring sources attached to a test, optionally filtered by type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_sources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_sources)
        """

    async def list_test_templates(
        self, **kwargs: Unpack[ListTestTemplatesRequestTypeDef]
    ) -> ListTestTemplatesResponseTypeDef:
        """
        Lists the available resilience test templates.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_templates.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_test_templates)
        """

    async def list_tests(
        self, **kwargs: Unpack[ListTestsRequestTypeDef]
    ) -> ListTestsResponseTypeDef:
        """
        Lists the tests configured for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_tests.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_tests)
        """

    async def list_user_journeys(
        self, **kwargs: Unpack[ListUserJourneysRequestTypeDef]
    ) -> ListUserJourneysResponseTypeDef:
        """
        Lists user journeys for a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_user_journeys.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#list_user_journeys)
        """

    async def put_scoring_configuration(
        self, **kwargs: Unpack[PutScoringConfigurationRequestTypeDef]
    ) -> PutScoringConfigurationResponseTypeDef:
        """
        Sets the resilience scoring configuration for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/put_scoring_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#put_scoring_configuration)
        """

    async def put_test_sources(
        self, **kwargs: Unpack[PutTestSourcesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Adds or updates the monitoring sources on a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/put_test_sources.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#put_test_sources)
        """

    async def start_dependency_insights(
        self, **kwargs: Unpack[StartDependencyInsightsRequestTypeDef]
    ) -> StartDependencyInsightsResponseTypeDef:
        """
        Starts generating dependency insights for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_dependency_insights.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#start_dependency_insights)
        """

    async def start_failure_mode_assessment(
        self, **kwargs: Unpack[StartFailureModeAssessmentRequestTypeDef]
    ) -> StartFailureModeAssessmentResponseTypeDef:
        """
        Starts a failure mode assessment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_failure_mode_assessment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#start_failure_mode_assessment)
        """

    async def start_test_run(
        self, **kwargs: Unpack[StartTestRunRequestTypeDef]
    ) -> StartTestRunResponseTypeDef:
        """
        Starts a run of a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_test_run.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#start_test_run)
        """

    async def stop_test_run(
        self, **kwargs: Unpack[StopTestRunRequestTypeDef]
    ) -> StopTestRunResponseTypeDef:
        """
        Stops an in-progress test run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/stop_test_run.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#stop_test_run)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#untag_resource)
        """

    async def update_assertion(
        self, **kwargs: Unpack[UpdateAssertionRequestTypeDef]
    ) -> UpdateAssertionResponseTypeDef:
        """
        Updates a resilience assertion.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_assertion.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_assertion)
        """

    async def update_dependency(
        self, **kwargs: Unpack[UpdateDependencyRequestTypeDef]
    ) -> UpdateDependencyResponseTypeDef:
        """
        Updates a dependency classification.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_dependency.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_dependency)
        """

    async def update_failure_mode_finding(
        self, **kwargs: Unpack[UpdateFailureModeFindingRequestTypeDef]
    ) -> UpdateFailureModeFindingResponseTypeDef:
        """
        Updates an existing finding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_failure_mode_finding.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_failure_mode_finding)
        """

    async def update_policy(
        self, **kwargs: Unpack[UpdatePolicyRequestTypeDef]
    ) -> UpdatePolicyResponseTypeDef:
        """
        Updates an existing resilience policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_policy)
        """

    async def update_service(
        self, **kwargs: Unpack[UpdateServiceRequestTypeDef]
    ) -> UpdateServiceResponseTypeDef:
        """
        Updates an existing service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_service.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_service)
        """

    async def update_service_function(
        self, **kwargs: Unpack[UpdateServiceFunctionRequestTypeDef]
    ) -> UpdateServiceFunctionResponseTypeDef:
        """
        Updates a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_service_function.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_service_function)
        """

    async def update_system(
        self, **kwargs: Unpack[UpdateSystemRequestTypeDef]
    ) -> UpdateSystemResponseTypeDef:
        """
        Updates an existing system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_system.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_system)
        """

    async def update_test(
        self, **kwargs: Unpack[UpdateTestRequestTypeDef]
    ) -> UpdateTestResponseTypeDef:
        """
        Updates the configuration of an existing test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_test.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_test)
        """

    async def update_user_journey(
        self, **kwargs: Unpack[UpdateUserJourneyRequestTypeDef]
    ) -> UpdateUserJourneyResponseTypeDef:
        """
        Updates an existing user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_user_journey.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#update_user_journey)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assertions"]
    ) -> ListAssertionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_dependencies"]
    ) -> ListDependenciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_failure_mode_assessments"]
    ) -> ListFailureModeAssessmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_failure_mode_findings"]
    ) -> ListFailureModeFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_input_sources"]
    ) -> ListInputSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_policies"]
    ) -> ListPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_policy_events"]
    ) -> ListPolicyEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_reports"]
    ) -> ListReportsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resolved_test_run_target_resources"]
    ) -> ListResolvedTestRunTargetResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resources"]
    ) -> ListResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_events"]
    ) -> ListServiceEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_functions"]
    ) -> ListServiceFunctionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_score_events"]
    ) -> ListServiceScoreEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_topology_edges"]
    ) -> ListServiceTopologyEdgesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_services"]
    ) -> ListServicesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_system_events"]
    ) -> ListSystemEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_systems"]
    ) -> ListSystemsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_dependencies"]
    ) -> ListTestRunDependenciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_events"]
    ) -> ListTestRunEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_source_events"]
    ) -> ListTestRunSourceEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_sources"]
    ) -> ListTestRunSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_runs"]
    ) -> ListTestRunsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_sources"]
    ) -> ListTestSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_templates"]
    ) -> ListTestTemplatesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tests"]
    ) -> ListTestsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_user_journeys"]
    ) -> ListUserJourneysPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["failure_mode_assessment_success"]
    ) -> FailureModeAssessmentSuccessWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["report_succeeded"]
    ) -> ReportSucceededWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["service_assessment_completed"]
    ) -> ServiceAssessmentCompletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["service_resource_discovery_completed"]
    ) -> ServiceResourceDiscoveryCompletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_resiliencehubv2/client/)
        """
