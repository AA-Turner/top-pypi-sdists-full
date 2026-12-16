"""
Type annotations for resiliencehubv2 service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_resiliencehubv2.client import ResilienceHubV2Client

    session = Session()
    client: ResilienceHubV2Client = session.client("resiliencehubv2")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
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
    ListTestTemplateVersionsPaginator,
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
    CreateTestTemplateRequestTypeDef,
    CreateTestTemplateResponseTypeDef,
    CreateTestTemplateVersionRequestTypeDef,
    CreateTestTemplateVersionResponseTypeDef,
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
    DeleteTestTemplateRequestTypeDef,
    DeleteTestTemplateResponseTypeDef,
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
    ListTestTemplateVersionsRequestTypeDef,
    ListTestTemplateVersionsResponseTypeDef,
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
    UpdateTestTemplateRequestTypeDef,
    UpdateTestTemplateResponseTypeDef,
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
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class ResilienceHubV2Client(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ResilienceHubV2Client exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2.html#ResilienceHubV2.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#generate_presigned_url)
        """

    def create_assertion(
        self, **kwargs: Unpack[CreateAssertionRequestTypeDef]
    ) -> CreateAssertionResponseTypeDef:
        """
        Creates a resilience assertion for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_assertion.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_assertion)
        """

    def create_input_source(
        self, **kwargs: Unpack[CreateInputSourceRequestTypeDef]
    ) -> CreateInputSourceResponseTypeDef:
        """
        Creates an input source for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_input_source.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_input_source)
        """

    def create_policy(
        self, **kwargs: Unpack[CreatePolicyRequestTypeDef]
    ) -> CreatePolicyResponseTypeDef:
        """
        Creates a resilience policy that defines availability and disaster recovery
        requirements.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_policy)
        """

    def create_report(
        self, **kwargs: Unpack[CreateReportRequestTypeDef]
    ) -> CreateReportResponseTypeDef:
        """
        On-demand report creation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_report.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_report)
        """

    def create_service(
        self, **kwargs: Unpack[CreateServiceRequestTypeDef]
    ) -> CreateServiceResponseTypeDef:
        """
        Creates a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_service)
        """

    def create_service_function(
        self, **kwargs: Unpack[CreateServiceFunctionRequestTypeDef]
    ) -> CreateServiceFunctionResponseTypeDef:
        """
        Creates a service function within a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service_function.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_service_function)
        """

    def create_service_function_resources(
        self, **kwargs: Unpack[CreateServiceFunctionResourcesRequestTypeDef]
    ) -> CreateServiceFunctionResourcesResponseTypeDef:
        """
        Associates resources with a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_service_function_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_service_function_resources)
        """

    def create_system(
        self, **kwargs: Unpack[CreateSystemRequestTypeDef]
    ) -> CreateSystemResponseTypeDef:
        """
        Creates a system that represents a logical grouping of services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_system.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_system)
        """

    def create_test(self, **kwargs: Unpack[CreateTestRequestTypeDef]) -> CreateTestResponseTypeDef:
        """
        Creates a test for a service by configuring a test template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_test.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_test)
        """

    def create_test_template(
        self, **kwargs: Unpack[CreateTestTemplateRequestTypeDef]
    ) -> CreateTestTemplateResponseTypeDef:
        """
        The <code>CreateTestTemplate</code> operation creates a custom test template in
        AWS Resilience Hub.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_test_template.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_test_template)
        """

    def create_test_template_version(
        self, **kwargs: Unpack[CreateTestTemplateVersionRequestTypeDef]
    ) -> CreateTestTemplateVersionResponseTypeDef:
        """
        Creates a new version of a custom test template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_test_template_version.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_test_template_version)
        """

    def create_user_journey(
        self, **kwargs: Unpack[CreateUserJourneyRequestTypeDef]
    ) -> CreateUserJourneyResponseTypeDef:
        """
        Creates a user journey within a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/create_user_journey.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#create_user_journey)
        """

    def delete_assertion(
        self, **kwargs: Unpack[DeleteAssertionRequestTypeDef]
    ) -> DeleteAssertionResponseTypeDef:
        """
        Deletes a resilience assertion from a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_assertion.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_assertion)
        """

    def delete_input_source(
        self, **kwargs: Unpack[DeleteInputSourceRequestTypeDef]
    ) -> DeleteInputSourceResponseTypeDef:
        """
        Deletes an input source.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_input_source.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_input_source)
        """

    def delete_policy(
        self, **kwargs: Unpack[DeletePolicyRequestTypeDef]
    ) -> DeletePolicyResponseTypeDef:
        """
        Deletes a resilience policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_policy)
        """

    def delete_service(
        self, **kwargs: Unpack[DeleteServiceRequestTypeDef]
    ) -> DeleteServiceResponseTypeDef:
        """
        Deletes a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_service)
        """

    def delete_service_function(
        self, **kwargs: Unpack[DeleteServiceFunctionRequestTypeDef]
    ) -> DeleteServiceFunctionResponseTypeDef:
        """
        Deletes a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service_function.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_service_function)
        """

    def delete_service_function_resources(
        self, **kwargs: Unpack[DeleteServiceFunctionResourcesRequestTypeDef]
    ) -> DeleteServiceFunctionResourcesResponseTypeDef:
        """
        Removes resources from a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_service_function_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_service_function_resources)
        """

    def delete_system(
        self, **kwargs: Unpack[DeleteSystemRequestTypeDef]
    ) -> DeleteSystemResponseTypeDef:
        """
        Deletes a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_system.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_system)
        """

    def delete_test(self, **kwargs: Unpack[DeleteTestRequestTypeDef]) -> DeleteTestResponseTypeDef:
        """
        Deletes a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_test.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_test)
        """

    def delete_test_sources(
        self, **kwargs: Unpack[DeleteTestSourcesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes monitoring sources from a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_test_sources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_test_sources)
        """

    def delete_test_template(
        self, **kwargs: Unpack[DeleteTestTemplateRequestTypeDef]
    ) -> DeleteTestTemplateResponseTypeDef:
        """
        Deletes a custom test template and all of its versions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_test_template.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_test_template)
        """

    def delete_user_journey(
        self, **kwargs: Unpack[DeleteUserJourneyRequestTypeDef]
    ) -> DeleteUserJourneyResponseTypeDef:
        """
        Deletes a user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/delete_user_journey.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#delete_user_journey)
        """

    def get_dependency_insights(
        self, **kwargs: Unpack[GetDependencyInsightsRequestTypeDef]
    ) -> GetDependencyInsightsResponseTypeDef:
        """
        Retrieves the dependency insights generated for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_dependency_insights.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_dependency_insights)
        """

    def get_failure_mode_finding(
        self, **kwargs: Unpack[GetFailureModeFindingRequestTypeDef]
    ) -> GetFailureModeFindingResponseTypeDef:
        """
        Retrieves a finding by findingId.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_failure_mode_finding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_failure_mode_finding)
        """

    def get_policy(self, **kwargs: Unpack[GetPolicyRequestTypeDef]) -> GetPolicyResponseTypeDef:
        """
        Retrieves a resilience policy by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_policy)
        """

    def get_resilience_score(
        self, **kwargs: Unpack[GetResilienceScoreRequestTypeDef]
    ) -> GetResilienceScoreResponseTypeDef:
        """
        Retrieves the resilience score of a service, or previews it under a proposed
        scoring configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_resilience_score.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_resilience_score)
        """

    def get_scoring_configuration(self) -> GetScoringConfigurationResponseTypeDef:
        """
        Retrieves the active resilience scoring configuration for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_scoring_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_scoring_configuration)
        """

    def get_service(self, **kwargs: Unpack[GetServiceRequestTypeDef]) -> GetServiceResponseTypeDef:
        """
        Retrieves a service by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_service.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_service)
        """

    def get_system(self, **kwargs: Unpack[GetSystemRequestTypeDef]) -> GetSystemResponseTypeDef:
        """
        Retrieves a system by ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_system.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_system)
        """

    def get_test(self, **kwargs: Unpack[GetTestRequestTypeDef]) -> GetTestResponseTypeDef:
        """
        Retrieves a test by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_test)
        """

    def get_test_run(self, **kwargs: Unpack[GetTestRunRequestTypeDef]) -> GetTestRunResponseTypeDef:
        """
        Retrieves a test run by ID, including its status, results, and the
        configuration snapshotted when the run started.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_test_run)
        """

    def get_test_template(
        self, **kwargs: Unpack[GetTestTemplateRequestTypeDef]
    ) -> GetTestTemplateResponseTypeDef:
        """
        Retrieves a resilience test template by ARN, including the parameters it
        accepts and the fault actions it runs.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_test_template.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_test_template)
        """

    def get_user_journey(
        self, **kwargs: Unpack[GetUserJourneyRequestTypeDef]
    ) -> GetUserJourneyResponseTypeDef:
        """
        Retrieves a user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_user_journey.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_user_journey)
        """

    def import_app(self, **kwargs: Unpack[ImportAppRequestTypeDef]) -> ImportAppResponseTypeDef:
        """
        Imports a V1 app into the V2 resource model, creating a service with the same
        name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/import_app.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#import_app)
        """

    def import_policy(
        self, **kwargs: Unpack[ImportPolicyRequestTypeDef]
    ) -> ImportPolicyResponseTypeDef:
        """
        Imports a V1 policy into V2, mapping RTO/RPO values from V1 scenarios.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/import_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#import_policy)
        """

    def list_assertions(
        self, **kwargs: Unpack[ListAssertionsRequestTypeDef]
    ) -> ListAssertionsResponseTypeDef:
        """
        Lists resilience assertions for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_assertions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_assertions)
        """

    def list_dependencies(
        self, **kwargs: Unpack[ListDependenciesRequestTypeDef]
    ) -> ListDependenciesResponseTypeDef:
        """
        Lists dependencies discovered for services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_dependencies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_dependencies)
        """

    def list_failure_mode_assessments(
        self, **kwargs: Unpack[ListFailureModeAssessmentsRequestTypeDef]
    ) -> ListFailureModeAssessmentsResponseTypeDef:
        """
        Lists failure mode assessments.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_failure_mode_assessments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_failure_mode_assessments)
        """

    def list_failure_mode_findings(
        self, **kwargs: Unpack[ListFailureModeFindingsRequestTypeDef]
    ) -> ListFailureModeFindingsResponseTypeDef:
        """
        List findings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_failure_mode_findings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_failure_mode_findings)
        """

    def list_input_sources(
        self, **kwargs: Unpack[ListInputSourcesRequestTypeDef]
    ) -> ListInputSourcesResponseTypeDef:
        """
        Lists input sources for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_input_sources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_input_sources)
        """

    def list_policies(
        self, **kwargs: Unpack[ListPoliciesRequestTypeDef]
    ) -> ListPoliciesResponseTypeDef:
        """
        Lists resilience policies.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_policies)
        """

    def list_policy_events(
        self, **kwargs: Unpack[ListPolicyEventsRequestTypeDef]
    ) -> ListPolicyEventsResponseTypeDef:
        """
        Lists events for a resilience policy, including services that started or
        stopped using it, changes to cross-account sharing, and deletion of the policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_policy_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_policy_events)
        """

    def list_reports(
        self, **kwargs: Unpack[ListReportsRequestTypeDef]
    ) -> ListReportsResponseTypeDef:
        """
        List reports for a service, or all reports owned by the account if serviceArn
        is not provided.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_reports.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_reports)
        """

    def list_resolved_test_run_target_resources(
        self, **kwargs: Unpack[ListResolvedTestRunTargetResourcesRequestTypeDef]
    ) -> ListResolvedTestRunTargetResourcesResponseTypeDef:
        """
        Lists the AWS resources that AWS Fault Injection Service (AWS FIS) resolved as
        targets for a test run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_resolved_test_run_target_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_resolved_test_run_target_resources)
        """

    def list_resources(
        self, **kwargs: Unpack[ListResourcesRequestTypeDef]
    ) -> ListResourcesResponseTypeDef:
        """
        List resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_resources)
        """

    def list_service_events(
        self, **kwargs: Unpack[ListServiceEventsRequestTypeDef]
    ) -> ListServiceEventsResponseTypeDef:
        """
        Lists events for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_service_events)
        """

    def list_service_functions(
        self, **kwargs: Unpack[ListServiceFunctionsRequestTypeDef]
    ) -> ListServiceFunctionsResponseTypeDef:
        """
        Lists service functions for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_functions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_service_functions)
        """

    def list_service_score_events(
        self, **kwargs: Unpack[ListServiceScoreEventsRequestTypeDef]
    ) -> ListServiceScoreEventsResponseTypeDef:
        """
        Lists score events for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_score_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_service_score_events)
        """

    def list_service_topology_edges(
        self, **kwargs: Unpack[ListServiceTopologyEdgesRequestTypeDef]
    ) -> ListServiceTopologyEdgesResponseTypeDef:
        """
        Lists topology edges for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_service_topology_edges.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_service_topology_edges)
        """

    def list_services(
        self, **kwargs: Unpack[ListServicesRequestTypeDef]
    ) -> ListServicesResponseTypeDef:
        """
        Lists services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_services.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_services)
        """

    def list_system_events(
        self, **kwargs: Unpack[ListSystemEventsRequestTypeDef]
    ) -> ListSystemEventsResponseTypeDef:
        """
        Lists events for a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_system_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_system_events)
        """

    def list_systems(
        self, **kwargs: Unpack[ListSystemsRequestTypeDef]
    ) -> ListSystemsResponseTypeDef:
        """
        Lists systems.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_systems.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_systems)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_tags_for_resource)
        """

    def list_test_run_dependencies(
        self, **kwargs: Unpack[ListTestRunDependenciesRequestTypeDef]
    ) -> ListTestRunDependenciesResponseTypeDef:
        """
        Lists the dependencies that a test run blocked.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_dependencies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_run_dependencies)
        """

    def list_test_run_events(
        self, **kwargs: Unpack[ListTestRunEventsRequestTypeDef]
    ) -> ListTestRunEventsResponseTypeDef:
        """
        Lists the events in a test run's timeline.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_run_events)
        """

    def list_test_run_source_events(
        self, **kwargs: Unpack[ListTestRunSourceEventsRequestTypeDef]
    ) -> ListTestRunSourceEventsResponseTypeDef:
        """
        Lists the state-change events observed for a test run monitoring source.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_source_events.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_run_source_events)
        """

    def list_test_run_sources(
        self, **kwargs: Unpack[ListTestRunSourcesRequestTypeDef]
    ) -> ListTestRunSourcesResponseTypeDef:
        """
        Lists the monitoring source snapshots captured for a test run, optionally
        filtered by type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_run_sources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_run_sources)
        """

    def list_test_runs(
        self, **kwargs: Unpack[ListTestRunsRequestTypeDef]
    ) -> ListTestRunsResponseTypeDef:
        """
        Lists the runs of a test, or all test runs for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_runs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_runs)
        """

    def list_test_sources(
        self, **kwargs: Unpack[ListTestSourcesRequestTypeDef]
    ) -> ListTestSourcesResponseTypeDef:
        """
        Lists the monitoring sources attached to a test, optionally filtered by type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_sources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_sources)
        """

    def list_test_template_versions(
        self, **kwargs: Unpack[ListTestTemplateVersionsRequestTypeDef]
    ) -> ListTestTemplateVersionsResponseTypeDef:
        """
        Lists the versions of a test template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_template_versions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_template_versions)
        """

    def list_test_templates(
        self, **kwargs: Unpack[ListTestTemplatesRequestTypeDef]
    ) -> ListTestTemplatesResponseTypeDef:
        """
        Lists the available resilience test templates.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_test_templates.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_test_templates)
        """

    def list_tests(self, **kwargs: Unpack[ListTestsRequestTypeDef]) -> ListTestsResponseTypeDef:
        """
        Lists the tests configured for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_tests.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_tests)
        """

    def list_user_journeys(
        self, **kwargs: Unpack[ListUserJourneysRequestTypeDef]
    ) -> ListUserJourneysResponseTypeDef:
        """
        Lists user journeys for a system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/list_user_journeys.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#list_user_journeys)
        """

    def put_scoring_configuration(
        self, **kwargs: Unpack[PutScoringConfigurationRequestTypeDef]
    ) -> PutScoringConfigurationResponseTypeDef:
        """
        Sets the resilience scoring configuration for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/put_scoring_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#put_scoring_configuration)
        """

    def put_test_sources(self, **kwargs: Unpack[PutTestSourcesRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or updates the monitoring sources on a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/put_test_sources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#put_test_sources)
        """

    def start_dependency_insights(
        self, **kwargs: Unpack[StartDependencyInsightsRequestTypeDef]
    ) -> StartDependencyInsightsResponseTypeDef:
        """
        Starts generating dependency insights for a service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_dependency_insights.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#start_dependency_insights)
        """

    def start_failure_mode_assessment(
        self, **kwargs: Unpack[StartFailureModeAssessmentRequestTypeDef]
    ) -> StartFailureModeAssessmentResponseTypeDef:
        """
        Starts a failure mode assessment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_failure_mode_assessment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#start_failure_mode_assessment)
        """

    def start_test_run(
        self, **kwargs: Unpack[StartTestRunRequestTypeDef]
    ) -> StartTestRunResponseTypeDef:
        """
        Starts a run of a test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/start_test_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#start_test_run)
        """

    def stop_test_run(
        self, **kwargs: Unpack[StopTestRunRequestTypeDef]
    ) -> StopTestRunResponseTypeDef:
        """
        Stops an in-progress test run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/stop_test_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#stop_test_run)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds tags to a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#untag_resource)
        """

    def update_assertion(
        self, **kwargs: Unpack[UpdateAssertionRequestTypeDef]
    ) -> UpdateAssertionResponseTypeDef:
        """
        Updates a resilience assertion.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_assertion.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_assertion)
        """

    def update_dependency(
        self, **kwargs: Unpack[UpdateDependencyRequestTypeDef]
    ) -> UpdateDependencyResponseTypeDef:
        """
        Updates a dependency classification.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_dependency.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_dependency)
        """

    def update_failure_mode_finding(
        self, **kwargs: Unpack[UpdateFailureModeFindingRequestTypeDef]
    ) -> UpdateFailureModeFindingResponseTypeDef:
        """
        Updates an existing finding.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_failure_mode_finding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_failure_mode_finding)
        """

    def update_policy(
        self, **kwargs: Unpack[UpdatePolicyRequestTypeDef]
    ) -> UpdatePolicyResponseTypeDef:
        """
        Updates an existing resilience policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_policy)
        """

    def update_service(
        self, **kwargs: Unpack[UpdateServiceRequestTypeDef]
    ) -> UpdateServiceResponseTypeDef:
        """
        Updates an existing service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_service.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_service)
        """

    def update_service_function(
        self, **kwargs: Unpack[UpdateServiceFunctionRequestTypeDef]
    ) -> UpdateServiceFunctionResponseTypeDef:
        """
        Updates a service function.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_service_function.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_service_function)
        """

    def update_system(
        self, **kwargs: Unpack[UpdateSystemRequestTypeDef]
    ) -> UpdateSystemResponseTypeDef:
        """
        Updates an existing system.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_system.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_system)
        """

    def update_test(self, **kwargs: Unpack[UpdateTestRequestTypeDef]) -> UpdateTestResponseTypeDef:
        """
        Updates the configuration of an existing test.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_test.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_test)
        """

    def update_test_template(
        self, **kwargs: Unpack[UpdateTestTemplateRequestTypeDef]
    ) -> UpdateTestTemplateResponseTypeDef:
        """
        Updates the description and organization sharing of a custom test template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_test_template.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_test_template)
        """

    def update_user_journey(
        self, **kwargs: Unpack[UpdateUserJourneyRequestTypeDef]
    ) -> UpdateUserJourneyResponseTypeDef:
        """
        Updates an existing user journey.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/update_user_journey.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#update_user_journey)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assertions"]
    ) -> ListAssertionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_dependencies"]
    ) -> ListDependenciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_failure_mode_assessments"]
    ) -> ListFailureModeAssessmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_failure_mode_findings"]
    ) -> ListFailureModeFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_input_sources"]
    ) -> ListInputSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_policies"]
    ) -> ListPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_policy_events"]
    ) -> ListPolicyEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_reports"]
    ) -> ListReportsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resolved_test_run_target_resources"]
    ) -> ListResolvedTestRunTargetResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resources"]
    ) -> ListResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_events"]
    ) -> ListServiceEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_functions"]
    ) -> ListServiceFunctionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_score_events"]
    ) -> ListServiceScoreEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_service_topology_edges"]
    ) -> ListServiceTopologyEdgesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_services"]
    ) -> ListServicesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_system_events"]
    ) -> ListSystemEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_systems"]
    ) -> ListSystemsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_dependencies"]
    ) -> ListTestRunDependenciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_events"]
    ) -> ListTestRunEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_source_events"]
    ) -> ListTestRunSourceEventsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_run_sources"]
    ) -> ListTestRunSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_runs"]
    ) -> ListTestRunsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_sources"]
    ) -> ListTestSourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_template_versions"]
    ) -> ListTestTemplateVersionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_test_templates"]
    ) -> ListTestTemplatesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tests"]
    ) -> ListTestsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_user_journeys"]
    ) -> ListUserJourneysPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["failure_mode_assessment_success"]
    ) -> FailureModeAssessmentSuccessWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["report_succeeded"]
    ) -> ReportSucceededWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["service_assessment_completed"]
    ) -> ServiceAssessmentCompletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["service_resource_discovery_completed"]
    ) -> ServiceResourceDiscoveryCompletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/resiliencehubv2/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/client/#get_waiter)
        """
