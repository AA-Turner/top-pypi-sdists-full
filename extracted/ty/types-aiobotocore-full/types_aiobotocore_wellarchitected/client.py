"""
Type annotations for wellarchitected service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_wellarchitected.client import WellArchitectedClient

    session = get_session()
    async with session.create_client("wellarchitected") as client:
        client: WellArchitectedClient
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
    ListAgentContextsPaginator,
    ListAgentGoalsPaginator,
    ListAgentOrganizationalReportsPaginator,
    ListAgentProfilesPaginator,
    ListAgentRecommendationGenerationsPaginator,
    ListAgentRecommendationItemsPaginator,
    ListAgentRecommendationsPaginator,
)
from .type_defs import (
    AssociateLensesInputTypeDef,
    AssociateProfilesInputTypeDef,
    CreateAgentBasicProfileRequestTypeDef,
    CreateAgentBasicProfileResponseTypeDef,
    CreateAgentContextRequestTypeDef,
    CreateAgentContextResponseTypeDef,
    CreateAgentGoalRequestTypeDef,
    CreateAgentGoalResponseTypeDef,
    CreateAgentOrganizationalProfileRequestTypeDef,
    CreateAgentOrganizationalProfileResponseTypeDef,
    CreateAgentOrganizationalReportRequestTypeDef,
    CreateAgentOrganizationalReportResponseTypeDef,
    CreateAgentProfileRequestTypeDef,
    CreateAgentProfileResponseTypeDef,
    CreateLensShareInputTypeDef,
    CreateLensShareOutputTypeDef,
    CreateLensVersionInputTypeDef,
    CreateLensVersionOutputTypeDef,
    CreateMilestoneInputTypeDef,
    CreateMilestoneOutputTypeDef,
    CreateProfileInputTypeDef,
    CreateProfileOutputTypeDef,
    CreateProfileShareInputTypeDef,
    CreateProfileShareOutputTypeDef,
    CreateReviewTemplateInputTypeDef,
    CreateReviewTemplateOutputTypeDef,
    CreateTemplateShareInputTypeDef,
    CreateTemplateShareOutputTypeDef,
    CreateWorkloadInputTypeDef,
    CreateWorkloadOutputTypeDef,
    CreateWorkloadShareInputTypeDef,
    CreateWorkloadShareOutputTypeDef,
    DeleteAgentContextRequestTypeDef,
    DeleteAgentGoalRequestTypeDef,
    DeleteAgentOrganizationalReportRequestTypeDef,
    DeleteAgentProfilePolicyRequestTypeDef,
    DeleteAgentProfileRequestTypeDef,
    DeleteAgentRecommendationPolicyRequestTypeDef,
    DeleteLensInputTypeDef,
    DeleteLensShareInputTypeDef,
    DeleteProfileInputTypeDef,
    DeleteProfileShareInputTypeDef,
    DeleteReviewTemplateInputTypeDef,
    DeleteTemplateShareInputTypeDef,
    DeleteWorkloadInputTypeDef,
    DeleteWorkloadShareInputTypeDef,
    DisassociateLensesInputTypeDef,
    DisassociateProfilesInputTypeDef,
    EmptyResponseMetadataTypeDef,
    ExportLensInputTypeDef,
    ExportLensOutputTypeDef,
    GetAgentContextRequestTypeDef,
    GetAgentContextResponseTypeDef,
    GetAgentGoalRequestTypeDef,
    GetAgentGoalResponseTypeDef,
    GetAgentOrganizationalReportDataRequestTypeDef,
    GetAgentOrganizationalReportDataResponseTypeDef,
    GetAgentOrganizationalReportRequestTypeDef,
    GetAgentOrganizationalReportResponseTypeDef,
    GetAgentPreferencesResponseTypeDef,
    GetAgentProfilePolicyRequestTypeDef,
    GetAgentProfilePolicyResponseTypeDef,
    GetAgentProfileRequestTypeDef,
    GetAgentProfileResponseTypeDef,
    GetAgentRecommendationGenerationRequestTypeDef,
    GetAgentRecommendationGenerationResponseTypeDef,
    GetAgentRecommendationPolicyRequestTypeDef,
    GetAgentRecommendationPolicyResponseTypeDef,
    GetAgentRecommendationRequestTypeDef,
    GetAgentRecommendationResponseTypeDef,
    GetAnswerInputTypeDef,
    GetAnswerOutputTypeDef,
    GetConsolidatedReportInputTypeDef,
    GetConsolidatedReportOutputTypeDef,
    GetGlobalSettingsOutputTypeDef,
    GetLensInputTypeDef,
    GetLensOutputTypeDef,
    GetLensReviewInputTypeDef,
    GetLensReviewOutputTypeDef,
    GetLensReviewReportInputTypeDef,
    GetLensReviewReportOutputTypeDef,
    GetLensVersionDifferenceInputTypeDef,
    GetLensVersionDifferenceOutputTypeDef,
    GetMilestoneInputTypeDef,
    GetMilestoneOutputTypeDef,
    GetProfileInputTypeDef,
    GetProfileOutputTypeDef,
    GetProfileTemplateOutputTypeDef,
    GetReviewTemplateAnswerInputTypeDef,
    GetReviewTemplateAnswerOutputTypeDef,
    GetReviewTemplateInputTypeDef,
    GetReviewTemplateLensReviewInputTypeDef,
    GetReviewTemplateLensReviewOutputTypeDef,
    GetReviewTemplateOutputTypeDef,
    GetWorkloadInputTypeDef,
    GetWorkloadOutputTypeDef,
    ImportLensInputTypeDef,
    ImportLensOutputTypeDef,
    ListAgentContextsRequestTypeDef,
    ListAgentContextsResponseTypeDef,
    ListAgentGoalsRequestTypeDef,
    ListAgentGoalsResponseTypeDef,
    ListAgentOrganizationalReportsRequestTypeDef,
    ListAgentOrganizationalReportsResponseTypeDef,
    ListAgentProfilesRequestTypeDef,
    ListAgentProfilesResponseTypeDef,
    ListAgentRecommendationGenerationsRequestTypeDef,
    ListAgentRecommendationGenerationsResponseTypeDef,
    ListAgentRecommendationItemsRequestTypeDef,
    ListAgentRecommendationItemsResponseTypeDef,
    ListAgentRecommendationsRequestTypeDef,
    ListAgentRecommendationsResponseTypeDef,
    ListAnswersInputTypeDef,
    ListAnswersOutputTypeDef,
    ListCheckDetailsInputTypeDef,
    ListCheckDetailsOutputTypeDef,
    ListCheckSummariesInputTypeDef,
    ListCheckSummariesOutputTypeDef,
    ListLensesInputTypeDef,
    ListLensesOutputTypeDef,
    ListLensReviewImprovementsInputTypeDef,
    ListLensReviewImprovementsOutputTypeDef,
    ListLensReviewsInputTypeDef,
    ListLensReviewsOutputTypeDef,
    ListLensSharesInputTypeDef,
    ListLensSharesOutputTypeDef,
    ListMilestonesInputTypeDef,
    ListMilestonesOutputTypeDef,
    ListNotificationsInputTypeDef,
    ListNotificationsOutputTypeDef,
    ListProfileNotificationsInputTypeDef,
    ListProfileNotificationsOutputTypeDef,
    ListProfileSharesInputTypeDef,
    ListProfileSharesOutputTypeDef,
    ListProfilesInputTypeDef,
    ListProfilesOutputTypeDef,
    ListReviewTemplateAnswersInputTypeDef,
    ListReviewTemplateAnswersOutputTypeDef,
    ListReviewTemplatesInputTypeDef,
    ListReviewTemplatesOutputTypeDef,
    ListShareInvitationsInputTypeDef,
    ListShareInvitationsOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    ListTemplateSharesInputTypeDef,
    ListTemplateSharesOutputTypeDef,
    ListWorkloadSharesInputTypeDef,
    ListWorkloadSharesOutputTypeDef,
    ListWorkloadsInputTypeDef,
    ListWorkloadsOutputTypeDef,
    PutAgentPreferencesRequestTypeDef,
    PutAgentProfilePolicyRequestTypeDef,
    PutAgentRecommendationFeedbackRequestTypeDef,
    PutAgentRecommendationPolicyRequestTypeDef,
    SendAgentOrganizationalReportDataToS3RequestTypeDef,
    SendAgentOrganizationalReportDataToS3ResponseTypeDef,
    StartAgentRecommendationGenerationRequestTypeDef,
    StartAgentRecommendationGenerationResponseTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateAgentContextRequestTypeDef,
    UpdateAgentContextResponseTypeDef,
    UpdateAgentGoalRequestTypeDef,
    UpdateAgentGoalResponseTypeDef,
    UpdateAgentOrganizationalProfileRequestTypeDef,
    UpdateAgentOrganizationalProfileResponseTypeDef,
    UpdateAgentProfileRequestTypeDef,
    UpdateAgentProfileResponseTypeDef,
    UpdateAgentRecommendationStatusRequestTypeDef,
    UpdateAnswerInputTypeDef,
    UpdateAnswerOutputTypeDef,
    UpdateGlobalSettingsInputTypeDef,
    UpdateIntegrationInputTypeDef,
    UpdateLensReviewInputTypeDef,
    UpdateLensReviewOutputTypeDef,
    UpdateProfileInputTypeDef,
    UpdateProfileOutputTypeDef,
    UpdateReviewTemplateAnswerInputTypeDef,
    UpdateReviewTemplateAnswerOutputTypeDef,
    UpdateReviewTemplateInputTypeDef,
    UpdateReviewTemplateLensReviewInputTypeDef,
    UpdateReviewTemplateLensReviewOutputTypeDef,
    UpdateReviewTemplateOutputTypeDef,
    UpdateShareInvitationInputTypeDef,
    UpdateShareInvitationOutputTypeDef,
    UpdateWorkloadInputTypeDef,
    UpdateWorkloadOutputTypeDef,
    UpdateWorkloadShareInputTypeDef,
    UpdateWorkloadShareOutputTypeDef,
    UpgradeLensReviewInputTypeDef,
    UpgradeProfileVersionInputTypeDef,
    UpgradeReviewTemplateLensReviewInputTypeDef,
)
from .waiter import AgentOrganizationalReportCompletedWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("WellArchitectedClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class WellArchitectedClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected.html#WellArchitected.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        WellArchitectedClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected.html#WellArchitected.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#generate_presigned_url)
        """

    async def associate_lenses(
        self, **kwargs: Unpack[AssociateLensesInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Associate a lens to a workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/associate_lenses.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#associate_lenses)
        """

    async def associate_profiles(
        self, **kwargs: Unpack[AssociateProfilesInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Associate a profile with a workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/associate_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#associate_profiles)
        """

    async def create_agent_basic_profile(
        self, **kwargs: Unpack[CreateAgentBasicProfileRequestTypeDef]
    ) -> CreateAgentBasicProfileResponseTypeDef:
        """
        Creates a Basic profile for the calling account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_basic_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_basic_profile)
        """

    async def create_agent_context(
        self, **kwargs: Unpack[CreateAgentContextRequestTypeDef]
    ) -> CreateAgentContextResponseTypeDef:
        """
        Creates a context associated with an optimization profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_context)
        """

    async def create_agent_goal(
        self, **kwargs: Unpack[CreateAgentGoalRequestTypeDef]
    ) -> CreateAgentGoalResponseTypeDef:
        """
        Creates an optimization goal associated with a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_goal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_goal)
        """

    async def create_agent_organizational_profile(
        self, **kwargs: Unpack[CreateAgentOrganizationalProfileRequestTypeDef]
    ) -> CreateAgentOrganizationalProfileResponseTypeDef:
        """
        Creates an Organizational Profile for use with AWS Organizations integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_organizational_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_organizational_profile)
        """

    async def create_agent_organizational_report(
        self, **kwargs: Unpack[CreateAgentOrganizationalReportRequestTypeDef]
    ) -> CreateAgentOrganizationalReportResponseTypeDef:
        """
        Creates an Organizational Report, which is an asynchronously-materialized,
        point-in-time snapshot of recommendations across all Agent Profiles within the
        caller's AWS Organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_organizational_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_organizational_report)
        """

    async def create_agent_profile(
        self, **kwargs: Unpack[CreateAgentProfileRequestTypeDef]
    ) -> CreateAgentProfileResponseTypeDef:
        """
        Creates an optimization profile that defines the scope and configuration for
        generating recommendations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_agent_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_agent_profile)
        """

    async def create_lens_share(
        self, **kwargs: Unpack[CreateLensShareInputTypeDef]
    ) -> CreateLensShareOutputTypeDef:
        """
        Create a lens share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_lens_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_lens_share)
        """

    async def create_lens_version(
        self, **kwargs: Unpack[CreateLensVersionInputTypeDef]
    ) -> CreateLensVersionOutputTypeDef:
        """
        Create a new lens version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_lens_version.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_lens_version)
        """

    async def create_milestone(
        self, **kwargs: Unpack[CreateMilestoneInputTypeDef]
    ) -> CreateMilestoneOutputTypeDef:
        """
        Create a milestone for an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_milestone.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_milestone)
        """

    async def create_profile(
        self, **kwargs: Unpack[CreateProfileInputTypeDef]
    ) -> CreateProfileOutputTypeDef:
        """
        Create a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_profile)
        """

    async def create_profile_share(
        self, **kwargs: Unpack[CreateProfileShareInputTypeDef]
    ) -> CreateProfileShareOutputTypeDef:
        """
        Create a profile share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_profile_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_profile_share)
        """

    async def create_review_template(
        self, **kwargs: Unpack[CreateReviewTemplateInputTypeDef]
    ) -> CreateReviewTemplateOutputTypeDef:
        """
        Create a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_review_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_review_template)
        """

    async def create_template_share(
        self, **kwargs: Unpack[CreateTemplateShareInputTypeDef]
    ) -> CreateTemplateShareOutputTypeDef:
        """
        Create a review template share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_template_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_template_share)
        """

    async def create_workload(
        self, **kwargs: Unpack[CreateWorkloadInputTypeDef]
    ) -> CreateWorkloadOutputTypeDef:
        """
        Create a new workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_workload)
        """

    async def create_workload_share(
        self, **kwargs: Unpack[CreateWorkloadShareInputTypeDef]
    ) -> CreateWorkloadShareOutputTypeDef:
        """
        Create a workload share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/create_workload_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#create_workload_share)
        """

    async def delete_agent_context(
        self, **kwargs: Unpack[DeleteAgentContextRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a context associated with a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_context)
        """

    async def delete_agent_goal(
        self, **kwargs: Unpack[DeleteAgentGoalRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an optimization goal from a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_goal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_goal)
        """

    async def delete_agent_organizational_report(
        self, **kwargs: Unpack[DeleteAgentOrganizationalReportRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an Organizational Report and its associated artifacts.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_organizational_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_organizational_report)
        """

    async def delete_agent_profile(
        self, **kwargs: Unpack[DeleteAgentProfileRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an optimization profile and its associated configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_profile)
        """

    async def delete_agent_profile_policy(
        self, **kwargs: Unpack[DeleteAgentProfilePolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the resource-based policy from an Agent Profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_profile_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_profile_policy)
        """

    async def delete_agent_recommendation_policy(
        self, **kwargs: Unpack[DeleteAgentRecommendationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the resource-based policy from an individual Agent Recommendation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_agent_recommendation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_agent_recommendation_policy)
        """

    async def delete_lens(
        self, **kwargs: Unpack[DeleteLensInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete an existing lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_lens.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_lens)
        """

    async def delete_lens_share(
        self, **kwargs: Unpack[DeleteLensShareInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a lens share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_lens_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_lens_share)
        """

    async def delete_profile(
        self, **kwargs: Unpack[DeleteProfileInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_profile)
        """

    async def delete_profile_share(
        self, **kwargs: Unpack[DeleteProfileShareInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a profile share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_profile_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_profile_share)
        """

    async def delete_review_template(
        self, **kwargs: Unpack[DeleteReviewTemplateInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_review_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_review_template)
        """

    async def delete_template_share(
        self, **kwargs: Unpack[DeleteTemplateShareInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a review template share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_template_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_template_share)
        """

    async def delete_workload(
        self, **kwargs: Unpack[DeleteWorkloadInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_workload)
        """

    async def delete_workload_share(
        self, **kwargs: Unpack[DeleteWorkloadShareInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Delete a workload share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/delete_workload_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#delete_workload_share)
        """

    async def disassociate_lenses(
        self, **kwargs: Unpack[DisassociateLensesInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Disassociate a lens from a workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/disassociate_lenses.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#disassociate_lenses)
        """

    async def disassociate_profiles(
        self, **kwargs: Unpack[DisassociateProfilesInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Disassociate a profile from a workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/disassociate_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#disassociate_profiles)
        """

    async def export_lens(
        self, **kwargs: Unpack[ExportLensInputTypeDef]
    ) -> ExportLensOutputTypeDef:
        """
        Export an existing lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/export_lens.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#export_lens)
        """

    async def get_agent_context(
        self, **kwargs: Unpack[GetAgentContextRequestTypeDef]
    ) -> GetAgentContextResponseTypeDef:
        """
        Retrieves detailed information about a specific context associated with a
        profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_context)
        """

    async def get_agent_goal(
        self, **kwargs: Unpack[GetAgentGoalRequestTypeDef]
    ) -> GetAgentGoalResponseTypeDef:
        """
        Retrieves detailed information about a specific optimization goal.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_goal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_goal)
        """

    async def get_agent_organizational_report(
        self, **kwargs: Unpack[GetAgentOrganizationalReportRequestTypeDef]
    ) -> GetAgentOrganizationalReportResponseTypeDef:
        """
        Retrieves metadata and current state for a single Organizational Report.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_organizational_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_organizational_report)
        """

    async def get_agent_organizational_report_data(
        self, **kwargs: Unpack[GetAgentOrganizationalReportDataRequestTypeDef]
    ) -> GetAgentOrganizationalReportDataResponseTypeDef:
        """
        Retrieves the data artifact for a completed Organizational Report as a
        short-lived presigned S3 URL.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_organizational_report_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_organizational_report_data)
        """

    async def get_agent_preferences(self) -> GetAgentPreferencesResponseTypeDef:
        """
        Returns the caller's complete set of Well-Architected Agent preferences with
        their current states.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_preferences)
        """

    async def get_agent_profile(
        self, **kwargs: Unpack[GetAgentProfileRequestTypeDef]
    ) -> GetAgentProfileResponseTypeDef:
        """
        Retrieves detailed information about an optimization profile, including its
        configuration and metadata.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_profile)
        """

    async def get_agent_profile_policy(
        self, **kwargs: Unpack[GetAgentProfilePolicyRequestTypeDef]
    ) -> GetAgentProfilePolicyResponseTypeDef:
        """
        Retrieves the resource-based policy attached to an Agent Profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_profile_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_profile_policy)
        """

    async def get_agent_recommendation(
        self, **kwargs: Unpack[GetAgentRecommendationRequestTypeDef]
    ) -> GetAgentRecommendationResponseTypeDef:
        """
        <important> <p>Application-level recommendations are a new recommendation
        format currently in beta.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_recommendation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_recommendation)
        """

    async def get_agent_recommendation_generation(
        self, **kwargs: Unpack[GetAgentRecommendationGenerationRequestTypeDef]
    ) -> GetAgentRecommendationGenerationResponseTypeDef:
        """
        <important> <p>Application-level recommendations are a new recommendation
        format currently in beta.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_recommendation_generation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_recommendation_generation)
        """

    async def get_agent_recommendation_policy(
        self, **kwargs: Unpack[GetAgentRecommendationPolicyRequestTypeDef]
    ) -> GetAgentRecommendationPolicyResponseTypeDef:
        """
        Retrieves the resource-based policy attached to an individual Agent
        Recommendation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_agent_recommendation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_agent_recommendation_policy)
        """

    async def get_answer(self, **kwargs: Unpack[GetAnswerInputTypeDef]) -> GetAnswerOutputTypeDef:
        """
        Get the answer to a specific question in a workload review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_answer.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_answer)
        """

    async def get_consolidated_report(
        self, **kwargs: Unpack[GetConsolidatedReportInputTypeDef]
    ) -> GetConsolidatedReportOutputTypeDef:
        """
        Get a consolidated report of your workloads.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_consolidated_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_consolidated_report)
        """

    async def get_global_settings(self) -> GetGlobalSettingsOutputTypeDef:
        """
        Global settings for all workloads.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_global_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_global_settings)
        """

    async def get_lens(self, **kwargs: Unpack[GetLensInputTypeDef]) -> GetLensOutputTypeDef:
        """
        Get an existing lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_lens.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_lens)
        """

    async def get_lens_review(
        self, **kwargs: Unpack[GetLensReviewInputTypeDef]
    ) -> GetLensReviewOutputTypeDef:
        """
        Get lens review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_lens_review)
        """

    async def get_lens_review_report(
        self, **kwargs: Unpack[GetLensReviewReportInputTypeDef]
    ) -> GetLensReviewReportOutputTypeDef:
        """
        Get lens review report.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_lens_review_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_lens_review_report)
        """

    async def get_lens_version_difference(
        self, **kwargs: Unpack[GetLensVersionDifferenceInputTypeDef]
    ) -> GetLensVersionDifferenceOutputTypeDef:
        """
        Get lens version differences.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_lens_version_difference.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_lens_version_difference)
        """

    async def get_milestone(
        self, **kwargs: Unpack[GetMilestoneInputTypeDef]
    ) -> GetMilestoneOutputTypeDef:
        """
        Get a milestone for an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_milestone.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_milestone)
        """

    async def get_profile(
        self, **kwargs: Unpack[GetProfileInputTypeDef]
    ) -> GetProfileOutputTypeDef:
        """
        Get profile information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_profile)
        """

    async def get_profile_template(self) -> GetProfileTemplateOutputTypeDef:
        """
        Get profile template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_profile_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_profile_template)
        """

    async def get_review_template(
        self, **kwargs: Unpack[GetReviewTemplateInputTypeDef]
    ) -> GetReviewTemplateOutputTypeDef:
        """
        Get review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_review_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_review_template)
        """

    async def get_review_template_answer(
        self, **kwargs: Unpack[GetReviewTemplateAnswerInputTypeDef]
    ) -> GetReviewTemplateAnswerOutputTypeDef:
        """
        Get review template answer.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_review_template_answer.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_review_template_answer)
        """

    async def get_review_template_lens_review(
        self, **kwargs: Unpack[GetReviewTemplateLensReviewInputTypeDef]
    ) -> GetReviewTemplateLensReviewOutputTypeDef:
        """
        Get a lens review associated with a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_review_template_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_review_template_lens_review)
        """

    async def get_workload(
        self, **kwargs: Unpack[GetWorkloadInputTypeDef]
    ) -> GetWorkloadOutputTypeDef:
        """
        Get an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_workload)
        """

    async def import_lens(
        self, **kwargs: Unpack[ImportLensInputTypeDef]
    ) -> ImportLensOutputTypeDef:
        """
        Import a new custom lens or update an existing custom lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/import_lens.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#import_lens)
        """

    async def list_agent_contexts(
        self, **kwargs: Unpack[ListAgentContextsRequestTypeDef]
    ) -> ListAgentContextsResponseTypeDef:
        """
        Lists contexts associated with a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_contexts.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_contexts)
        """

    async def list_agent_goals(
        self, **kwargs: Unpack[ListAgentGoalsRequestTypeDef]
    ) -> ListAgentGoalsResponseTypeDef:
        """
        Lists optimization goals associated with a specified profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_goals.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_goals)
        """

    async def list_agent_organizational_reports(
        self, **kwargs: Unpack[ListAgentOrganizationalReportsRequestTypeDef]
    ) -> ListAgentOrganizationalReportsResponseTypeDef:
        """
        Lists Organizational Reports owned by the caller's account within the caller's
        AWS Organization, ordered by most recently created first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_organizational_reports.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_organizational_reports)
        """

    async def list_agent_profiles(
        self, **kwargs: Unpack[ListAgentProfilesRequestTypeDef]
    ) -> ListAgentProfilesResponseTypeDef:
        """
        Lists optimization profiles in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_profiles)
        """

    async def list_agent_recommendation_generations(
        self, **kwargs: Unpack[ListAgentRecommendationGenerationsRequestTypeDef]
    ) -> ListAgentRecommendationGenerationsResponseTypeDef:
        """
        <important> <p>Application-level recommendations are a new recommendation
        format currently in beta.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_recommendation_generations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_recommendation_generations)
        """

    async def list_agent_recommendation_items(
        self, **kwargs: Unpack[ListAgentRecommendationItemsRequestTypeDef]
    ) -> ListAgentRecommendationItemsResponseTypeDef:
        """
        <important> <p>Application-level recommendations are a new recommendation
        format currently in beta.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_recommendation_items.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_recommendation_items)
        """

    async def list_agent_recommendations(
        self, **kwargs: Unpack[ListAgentRecommendationsRequestTypeDef]
    ) -> ListAgentRecommendationsResponseTypeDef:
        """
        <important> <p>Application-level recommendations are a new recommendation
        format currently in beta.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_agent_recommendations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_agent_recommendations)
        """

    async def list_answers(
        self, **kwargs: Unpack[ListAnswersInputTypeDef]
    ) -> ListAnswersOutputTypeDef:
        """
        List of answers for a particular workload and lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_answers.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_answers)
        """

    async def list_check_details(
        self, **kwargs: Unpack[ListCheckDetailsInputTypeDef]
    ) -> ListCheckDetailsOutputTypeDef:
        """
        List of Trusted Advisor check details by account related to the workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_check_details.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_check_details)
        """

    async def list_check_summaries(
        self, **kwargs: Unpack[ListCheckSummariesInputTypeDef]
    ) -> ListCheckSummariesOutputTypeDef:
        """
        List of Trusted Advisor checks summarized for all accounts related to the
        workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_check_summaries.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_check_summaries)
        """

    async def list_lens_review_improvements(
        self, **kwargs: Unpack[ListLensReviewImprovementsInputTypeDef]
    ) -> ListLensReviewImprovementsOutputTypeDef:
        """
        List the improvements of a particular lens review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_lens_review_improvements.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_lens_review_improvements)
        """

    async def list_lens_reviews(
        self, **kwargs: Unpack[ListLensReviewsInputTypeDef]
    ) -> ListLensReviewsOutputTypeDef:
        """
        List lens reviews for a particular workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_lens_reviews.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_lens_reviews)
        """

    async def list_lens_shares(
        self, **kwargs: Unpack[ListLensSharesInputTypeDef]
    ) -> ListLensSharesOutputTypeDef:
        """
        List the lens shares associated with the lens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_lens_shares.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_lens_shares)
        """

    async def list_lenses(
        self, **kwargs: Unpack[ListLensesInputTypeDef]
    ) -> ListLensesOutputTypeDef:
        """
        List the available lenses.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_lenses.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_lenses)
        """

    async def list_milestones(
        self, **kwargs: Unpack[ListMilestonesInputTypeDef]
    ) -> ListMilestonesOutputTypeDef:
        """
        List all milestones for an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_milestones.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_milestones)
        """

    async def list_notifications(
        self, **kwargs: Unpack[ListNotificationsInputTypeDef]
    ) -> ListNotificationsOutputTypeDef:
        """
        List lens notifications.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_notifications.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_notifications)
        """

    async def list_profile_notifications(
        self, **kwargs: Unpack[ListProfileNotificationsInputTypeDef]
    ) -> ListProfileNotificationsOutputTypeDef:
        """
        List profile notifications.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_profile_notifications.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_profile_notifications)
        """

    async def list_profile_shares(
        self, **kwargs: Unpack[ListProfileSharesInputTypeDef]
    ) -> ListProfileSharesOutputTypeDef:
        """
        List profile shares.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_profile_shares.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_profile_shares)
        """

    async def list_profiles(
        self, **kwargs: Unpack[ListProfilesInputTypeDef]
    ) -> ListProfilesOutputTypeDef:
        """
        List profiles.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_profiles)
        """

    async def list_review_template_answers(
        self, **kwargs: Unpack[ListReviewTemplateAnswersInputTypeDef]
    ) -> ListReviewTemplateAnswersOutputTypeDef:
        """
        List the answers of a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_review_template_answers.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_review_template_answers)
        """

    async def list_review_templates(
        self, **kwargs: Unpack[ListReviewTemplatesInputTypeDef]
    ) -> ListReviewTemplatesOutputTypeDef:
        """
        List review templates.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_review_templates.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_review_templates)
        """

    async def list_share_invitations(
        self, **kwargs: Unpack[ListShareInvitationsInputTypeDef]
    ) -> ListShareInvitationsOutputTypeDef:
        """
        List the share invitations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_share_invitations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_share_invitations)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        List the tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_tags_for_resource)
        """

    async def list_template_shares(
        self, **kwargs: Unpack[ListTemplateSharesInputTypeDef]
    ) -> ListTemplateSharesOutputTypeDef:
        """
        List review template shares.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_template_shares.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_template_shares)
        """

    async def list_workload_shares(
        self, **kwargs: Unpack[ListWorkloadSharesInputTypeDef]
    ) -> ListWorkloadSharesOutputTypeDef:
        """
        List the workload shares associated with the workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_workload_shares.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_workload_shares)
        """

    async def list_workloads(
        self, **kwargs: Unpack[ListWorkloadsInputTypeDef]
    ) -> ListWorkloadsOutputTypeDef:
        """
        Paginated list of workloads.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/list_workloads.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#list_workloads)
        """

    async def put_agent_preferences(
        self, **kwargs: Unpack[PutAgentPreferencesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Creates or replaces the caller's Well-Architected Agent preferences.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/put_agent_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#put_agent_preferences)
        """

    async def put_agent_profile_policy(
        self, **kwargs: Unpack[PutAgentProfilePolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Attaches or replaces a resource-based policy on an Agent Profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/put_agent_profile_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#put_agent_profile_policy)
        """

    async def put_agent_recommendation_feedback(
        self, **kwargs: Unpack[PutAgentRecommendationFeedbackRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Submits user feedback on a recommendation to help improve future optimization
        suggestions and track implementation outcomes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/put_agent_recommendation_feedback.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#put_agent_recommendation_feedback)
        """

    async def put_agent_recommendation_policy(
        self, **kwargs: Unpack[PutAgentRecommendationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Attaches or replaces a resource-based policy on an individual Agent
        Recommendation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/put_agent_recommendation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#put_agent_recommendation_policy)
        """

    async def send_agent_organizational_report_data_to_s3(
        self, **kwargs: Unpack[SendAgentOrganizationalReportDataToS3RequestTypeDef]
    ) -> SendAgentOrganizationalReportDataToS3ResponseTypeDef:
        """
        Writes the data artifact for a completed Organizational Report directly into a
        caller-owned S3 bucket.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/send_agent_organizational_report_data_to_s3.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#send_agent_organizational_report_data_to_s3)
        """

    async def start_agent_recommendation_generation(
        self, **kwargs: Unpack[StartAgentRecommendationGenerationRequestTypeDef]
    ) -> StartAgentRecommendationGenerationResponseTypeDef:
        """
        Starts a recommendation generation process for the specified agent profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/start_agent_recommendation_generation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#start_agent_recommendation_generation)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds one or more tags to the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Deletes specified tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#untag_resource)
        """

    async def update_agent_context(
        self, **kwargs: Unpack[UpdateAgentContextRequestTypeDef]
    ) -> UpdateAgentContextResponseTypeDef:
        """
        Updates an existing context associated with a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_agent_context)
        """

    async def update_agent_goal(
        self, **kwargs: Unpack[UpdateAgentGoalRequestTypeDef]
    ) -> UpdateAgentGoalResponseTypeDef:
        """
        Updates the pillars and title of an existing goal associated with a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_agent_goal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_agent_goal)
        """

    async def update_agent_organizational_profile(
        self, **kwargs: Unpack[UpdateAgentOrganizationalProfileRequestTypeDef]
    ) -> UpdateAgentOrganizationalProfileResponseTypeDef:
        """
        Updates an Organizational Profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_agent_organizational_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_agent_organizational_profile)
        """

    async def update_agent_profile(
        self, **kwargs: Unpack[UpdateAgentProfileRequestTypeDef]
    ) -> UpdateAgentProfileResponseTypeDef:
        """
        Updates an existing optimization profile's configuration, including its
        pillars, execution role, and aggregation settings.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_agent_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_agent_profile)
        """

    async def update_agent_recommendation_status(
        self, **kwargs: Unpack[UpdateAgentRecommendationStatusRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates the status of a recommendation to track its progress through the
        implementation lifecycle.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_agent_recommendation_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_agent_recommendation_status)
        """

    async def update_answer(
        self, **kwargs: Unpack[UpdateAnswerInputTypeDef]
    ) -> UpdateAnswerOutputTypeDef:
        """
        Update the answer to a specific question in a workload review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_answer.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_answer)
        """

    async def update_global_settings(
        self, **kwargs: Unpack[UpdateGlobalSettingsInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Update whether the Amazon Web Services account is opted into organization
        sharing and discovery integration features.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_global_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_global_settings)
        """

    async def update_integration(
        self, **kwargs: Unpack[UpdateIntegrationInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Update integration features.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_integration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_integration)
        """

    async def update_lens_review(
        self, **kwargs: Unpack[UpdateLensReviewInputTypeDef]
    ) -> UpdateLensReviewOutputTypeDef:
        """
        Update lens review for a particular workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_lens_review)
        """

    async def update_profile(
        self, **kwargs: Unpack[UpdateProfileInputTypeDef]
    ) -> UpdateProfileOutputTypeDef:
        """
        Update a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_profile)
        """

    async def update_review_template(
        self, **kwargs: Unpack[UpdateReviewTemplateInputTypeDef]
    ) -> UpdateReviewTemplateOutputTypeDef:
        """
        Update a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_review_template.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_review_template)
        """

    async def update_review_template_answer(
        self, **kwargs: Unpack[UpdateReviewTemplateAnswerInputTypeDef]
    ) -> UpdateReviewTemplateAnswerOutputTypeDef:
        """
        Update a review template answer.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_review_template_answer.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_review_template_answer)
        """

    async def update_review_template_lens_review(
        self, **kwargs: Unpack[UpdateReviewTemplateLensReviewInputTypeDef]
    ) -> UpdateReviewTemplateLensReviewOutputTypeDef:
        """
        Update a lens review associated with a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_review_template_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_review_template_lens_review)
        """

    async def update_share_invitation(
        self, **kwargs: Unpack[UpdateShareInvitationInputTypeDef]
    ) -> UpdateShareInvitationOutputTypeDef:
        """
        Update a workload or custom lens share invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_share_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_share_invitation)
        """

    async def update_workload(
        self, **kwargs: Unpack[UpdateWorkloadInputTypeDef]
    ) -> UpdateWorkloadOutputTypeDef:
        """
        Update an existing workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_workload)
        """

    async def update_workload_share(
        self, **kwargs: Unpack[UpdateWorkloadShareInputTypeDef]
    ) -> UpdateWorkloadShareOutputTypeDef:
        """
        Update a workload share.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/update_workload_share.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#update_workload_share)
        """

    async def upgrade_lens_review(
        self, **kwargs: Unpack[UpgradeLensReviewInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Upgrade lens review for a particular workload.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/upgrade_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#upgrade_lens_review)
        """

    async def upgrade_profile_version(
        self, **kwargs: Unpack[UpgradeProfileVersionInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Upgrade a profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/upgrade_profile_version.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#upgrade_profile_version)
        """

    async def upgrade_review_template_lens_review(
        self, **kwargs: Unpack[UpgradeReviewTemplateLensReviewInputTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Upgrade the lens review of a review template.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/upgrade_review_template_lens_review.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#upgrade_review_template_lens_review)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_contexts"]
    ) -> ListAgentContextsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_goals"]
    ) -> ListAgentGoalsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_organizational_reports"]
    ) -> ListAgentOrganizationalReportsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_profiles"]
    ) -> ListAgentProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_recommendation_generations"]
    ) -> ListAgentRecommendationGenerationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_recommendation_items"]
    ) -> ListAgentRecommendationItemsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_recommendations"]
    ) -> ListAgentRecommendationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_paginator)
        """

    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["agent_organizational_report_completed"]
    ) -> AgentOrganizationalReportCompletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected.html#WellArchitected.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected.html#WellArchitected.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/client/)
        """
