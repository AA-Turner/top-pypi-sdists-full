"""
Type annotations for partnercentral-account service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_partnercentral_account.client import PartnerCentralAccountAPIClient

    session = get_session()
    async with session.create_client("partnercentral-account") as client:
        client: PartnerCentralAccountAPIClient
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
    ListBusinessPlanAssociationsPaginator,
    ListBusinessPlanAttachmentImportTasksPaginator,
    ListBusinessPlanAttachmentsPaginator,
    ListBusinessPlanHistoryPaginator,
    ListBusinessPlanItemsPaginator,
    ListBusinessPlansPaginator,
    ListBusinessPlanSubmissionTasksPaginator,
    ListConnectionInvitationsPaginator,
    ListConnectionsPaginator,
    ListPartnersPaginator,
)
from .type_defs import (
    AcceptConnectionInvitationRequestTypeDef,
    AcceptConnectionInvitationResponseTypeDef,
    AssociateAwsTrainingCertificationEmailDomainRequestTypeDef,
    AssociateBusinessPlanRequestTypeDef,
    CancelBusinessPlanRequestTypeDef,
    CancelBusinessPlanResponseTypeDef,
    CancelBusinessPlanSubmissionTaskRequestTypeDef,
    CancelBusinessPlanSubmissionTaskResponseTypeDef,
    CancelConnectionInvitationRequestTypeDef,
    CancelConnectionInvitationResponseTypeDef,
    CancelConnectionRequestTypeDef,
    CancelConnectionResponseTypeDef,
    CancelProfileUpdateTaskRequestTypeDef,
    CancelProfileUpdateTaskResponseTypeDef,
    CreateBusinessPlanItemRequestTypeDef,
    CreateBusinessPlanItemResponseTypeDef,
    CreateBusinessPlanRequestTypeDef,
    CreateBusinessPlanResponseTypeDef,
    CreateConnectionInvitationRequestTypeDef,
    CreateConnectionInvitationResponseTypeDef,
    CreatePartnerRequestTypeDef,
    CreatePartnerResponseTypeDef,
    DeleteBusinessPlanAttachmentRequestTypeDef,
    DeleteBusinessPlanAttachmentResponseTypeDef,
    DeleteBusinessPlanItemRequestTypeDef,
    DisassociateAwsTrainingCertificationEmailDomainRequestTypeDef,
    DisassociateBusinessPlanRequestTypeDef,
    GetAllianceLeadContactRequestTypeDef,
    GetAllianceLeadContactResponseTypeDef,
    GetBusinessPlanAttachmentImportTaskRequestTypeDef,
    GetBusinessPlanAttachmentImportTaskResponseTypeDef,
    GetBusinessPlanAttachmentRequestTypeDef,
    GetBusinessPlanAttachmentResponseTypeDef,
    GetBusinessPlanItemRequestTypeDef,
    GetBusinessPlanItemResponseTypeDef,
    GetBusinessPlanItemSchemaRequestTypeDef,
    GetBusinessPlanItemSchemaResponseTypeDef,
    GetBusinessPlanRequestTypeDef,
    GetBusinessPlanResponseTypeDef,
    GetBusinessPlanSettingsRequestTypeDef,
    GetBusinessPlanSettingsResponseTypeDef,
    GetBusinessPlanSubmissionTaskRequestTypeDef,
    GetBusinessPlanSubmissionTaskResponseTypeDef,
    GetConnectionInvitationRequestTypeDef,
    GetConnectionInvitationResponseTypeDef,
    GetConnectionPreferencesRequestTypeDef,
    GetConnectionPreferencesResponseTypeDef,
    GetConnectionRequestTypeDef,
    GetConnectionResponseTypeDef,
    GetPartnerRequestTypeDef,
    GetPartnerResponseTypeDef,
    GetProfileUpdateTaskRequestTypeDef,
    GetProfileUpdateTaskResponseTypeDef,
    GetProfileVisibilityRequestTypeDef,
    GetProfileVisibilityResponseTypeDef,
    GetQualificationsAssociationDetailsRequestTypeDef,
    GetQualificationsAssociationDetailsResponseTypeDef,
    GetQualificationsAssociationTaskRequestTypeDef,
    GetQualificationsAssociationTaskResponseTypeDef,
    GetQualificationsDisassociationTaskRequestTypeDef,
    GetQualificationsDisassociationTaskResponseTypeDef,
    GetVerificationRequestTypeDef,
    GetVerificationResponseTypeDef,
    ListBusinessPlanAssociationsRequestTypeDef,
    ListBusinessPlanAssociationsResponseTypeDef,
    ListBusinessPlanAttachmentImportTasksRequestTypeDef,
    ListBusinessPlanAttachmentImportTasksResponseTypeDef,
    ListBusinessPlanAttachmentsRequestTypeDef,
    ListBusinessPlanAttachmentsResponseTypeDef,
    ListBusinessPlanHistoryRequestTypeDef,
    ListBusinessPlanHistoryResponseTypeDef,
    ListBusinessPlanItemsRequestTypeDef,
    ListBusinessPlanItemsResponseTypeDef,
    ListBusinessPlansRequestTypeDef,
    ListBusinessPlansResponseTypeDef,
    ListBusinessPlanSubmissionTasksRequestTypeDef,
    ListBusinessPlanSubmissionTasksResponseTypeDef,
    ListConnectionInvitationsRequestTypeDef,
    ListConnectionInvitationsResponseTypeDef,
    ListConnectionsRequestTypeDef,
    ListConnectionsResponseTypeDef,
    ListPartnersRequestTypeDef,
    ListPartnersResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    PutAllianceLeadContactRequestTypeDef,
    PutAllianceLeadContactResponseTypeDef,
    PutBusinessPlanSettingsRequestTypeDef,
    PutBusinessPlanSettingsResponseTypeDef,
    PutProfileVisibilityRequestTypeDef,
    PutProfileVisibilityResponseTypeDef,
    RejectConnectionInvitationRequestTypeDef,
    RejectConnectionInvitationResponseTypeDef,
    SendEmailVerificationCodeRequestTypeDef,
    StartBusinessPlanAttachmentImportTaskRequestTypeDef,
    StartBusinessPlanAttachmentImportTaskResponseTypeDef,
    StartBusinessPlanSubmissionTaskRequestTypeDef,
    StartBusinessPlanSubmissionTaskResponseTypeDef,
    StartProfileUpdateTaskRequestTypeDef,
    StartProfileUpdateTaskResponseTypeDef,
    StartQualificationsAssociationTaskRequestTypeDef,
    StartQualificationsAssociationTaskResponseTypeDef,
    StartQualificationsDisassociationTaskRequestTypeDef,
    StartQualificationsDisassociationTaskResponseTypeDef,
    StartVerificationRequestTypeDef,
    StartVerificationResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateBusinessPlanItemRequestTypeDef,
    UpdateBusinessPlanItemResponseTypeDef,
    UpdateBusinessPlanRequestTypeDef,
    UpdateBusinessPlanResponseTypeDef,
    UpdateConnectionPreferencesRequestTypeDef,
    UpdateConnectionPreferencesResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("PartnerCentralAccountAPIClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class PartnerCentralAccountAPIClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account.html#PartnerCentralAccountAPI.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        PartnerCentralAccountAPIClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account.html#PartnerCentralAccountAPI.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#generate_presigned_url)
        """

    async def accept_connection_invitation(
        self, **kwargs: Unpack[AcceptConnectionInvitationRequestTypeDef]
    ) -> AcceptConnectionInvitationResponseTypeDef:
        """
        Accepts a connection invitation from another partner, establishing a formal
        partnership connection between the two parties.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/accept_connection_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#accept_connection_invitation)
        """

    async def associate_aws_training_certification_email_domain(
        self, **kwargs: Unpack[AssociateAwsTrainingCertificationEmailDomainRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Associates an email domain with AWS training and certification for the partner
        account, enabling automatic verification of employee certifications.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/associate_aws_training_certification_email_domain.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#associate_aws_training_certification_email_domain)
        """

    async def associate_business_plan(
        self, **kwargs: Unpack[AssociateBusinessPlanRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Links an item in a business plan to an opportunity or a campaign in AWS Partner
        Central.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/associate_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#associate_business_plan)
        """

    async def cancel_business_plan(
        self, **kwargs: Unpack[CancelBusinessPlanRequestTypeDef]
    ) -> CancelBusinessPlanResponseTypeDef:
        """
        Cancels a business plan in <code>DRAFT</code>, <code>IN_REVIEW</code>, or
        <code>ACTIVE</code> status and returns the canceled plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/cancel_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#cancel_business_plan)
        """

    async def cancel_business_plan_submission_task(
        self, **kwargs: Unpack[CancelBusinessPlanSubmissionTaskRequestTypeDef]
    ) -> CancelBusinessPlanSubmissionTaskResponseTypeDef:
        """
        Cancels the open submission task of a business plan, which withdraws the plan
        from review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/cancel_business_plan_submission_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#cancel_business_plan_submission_task)
        """

    async def cancel_connection(
        self, **kwargs: Unpack[CancelConnectionRequestTypeDef]
    ) -> CancelConnectionResponseTypeDef:
        """
        Cancels an existing connection between partners, terminating the partnership
        relationship.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/cancel_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#cancel_connection)
        """

    async def cancel_connection_invitation(
        self, **kwargs: Unpack[CancelConnectionInvitationRequestTypeDef]
    ) -> CancelConnectionInvitationResponseTypeDef:
        """
        Cancels a pending connection invitation before it has been accepted or rejected.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/cancel_connection_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#cancel_connection_invitation)
        """

    async def cancel_profile_update_task(
        self, **kwargs: Unpack[CancelProfileUpdateTaskRequestTypeDef]
    ) -> CancelProfileUpdateTaskResponseTypeDef:
        """
        Cancels an in-progress profile update task, stopping any pending changes to the
        partner profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/cancel_profile_update_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#cancel_profile_update_task)
        """

    async def create_business_plan(
        self, **kwargs: Unpack[CreateBusinessPlanRequestTypeDef]
    ) -> CreateBusinessPlanResponseTypeDef:
        """
        Creates a business plan in <code>DRAFT</code> status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/create_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#create_business_plan)
        """

    async def create_business_plan_item(
        self, **kwargs: Unpack[CreateBusinessPlanItemRequestTypeDef]
    ) -> CreateBusinessPlanItemResponseTypeDef:
        """
        Creates an item in a business plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/create_business_plan_item.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#create_business_plan_item)
        """

    async def create_connection_invitation(
        self, **kwargs: Unpack[CreateConnectionInvitationRequestTypeDef]
    ) -> CreateConnectionInvitationResponseTypeDef:
        """
        Creates a new connection invitation to establish a partnership with another
        organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/create_connection_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#create_connection_invitation)
        """

    async def create_partner(
        self, **kwargs: Unpack[CreatePartnerRequestTypeDef]
    ) -> CreatePartnerResponseTypeDef:
        """
        Creates a new partner account in the AWS Partner Network with the specified
        details and configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/create_partner.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#create_partner)
        """

    async def delete_business_plan_attachment(
        self, **kwargs: Unpack[DeleteBusinessPlanAttachmentRequestTypeDef]
    ) -> DeleteBusinessPlanAttachmentResponseTypeDef:
        """
        Deletes an attachment from a business plan and returns the details of the
        deleted attachment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/delete_business_plan_attachment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#delete_business_plan_attachment)
        """

    async def delete_business_plan_item(
        self, **kwargs: Unpack[DeleteBusinessPlanItemRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Permanently deletes an item from a business plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/delete_business_plan_item.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#delete_business_plan_item)
        """

    async def disassociate_aws_training_certification_email_domain(
        self, **kwargs: Unpack[DisassociateAwsTrainingCertificationEmailDomainRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the association between an email domain and AWS training and
        certification for the partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/disassociate_aws_training_certification_email_domain.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#disassociate_aws_training_certification_email_domain)
        """

    async def disassociate_business_plan(
        self, **kwargs: Unpack[DisassociateBusinessPlanRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the link between an item in a business plan and an opportunity or a
        campaign.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/disassociate_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#disassociate_business_plan)
        """

    async def get_alliance_lead_contact(
        self, **kwargs: Unpack[GetAllianceLeadContactRequestTypeDef]
    ) -> GetAllianceLeadContactResponseTypeDef:
        """
        Retrieves the alliance lead contact information for a partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_alliance_lead_contact.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_alliance_lead_contact)
        """

    async def get_business_plan(
        self, **kwargs: Unpack[GetBusinessPlanRequestTypeDef]
    ) -> GetBusinessPlanResponseTypeDef:
        """
        Returns the details of a business plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan)
        """

    async def get_business_plan_attachment(
        self, **kwargs: Unpack[GetBusinessPlanAttachmentRequestTypeDef]
    ) -> GetBusinessPlanAttachmentResponseTypeDef:
        """
        Returns the details of an attachment in a business plan and a presigned URL
        that you can use to download the file.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_attachment.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_attachment)
        """

    async def get_business_plan_attachment_import_task(
        self, **kwargs: Unpack[GetBusinessPlanAttachmentImportTaskRequestTypeDef]
    ) -> GetBusinessPlanAttachmentImportTaskResponseTypeDef:
        """
        Returns the details of an attachment import task.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_attachment_import_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_attachment_import_task)
        """

    async def get_business_plan_item(
        self, **kwargs: Unpack[GetBusinessPlanItemRequestTypeDef]
    ) -> GetBusinessPlanItemResponseTypeDef:
        """
        Returns the details of an item in a business plan, including its
        <code>Detail</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_item.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_item)
        """

    async def get_business_plan_item_schema(
        self, **kwargs: Unpack[GetBusinessPlanItemSchemaRequestTypeDef]
    ) -> GetBusinessPlanItemSchemaResponseTypeDef:
        """
        Returns the JSON Schema (draft-07) that the items of a business plan must
        follow.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_item_schema.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_item_schema)
        """

    async def get_business_plan_settings(
        self, **kwargs: Unpack[GetBusinessPlanSettingsRequestTypeDef]
    ) -> GetBusinessPlanSettingsResponseTypeDef:
        """
        Returns your business plan settings for a catalog, including whether you allow
        AWS to make changes to your business plans.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_settings)
        """

    async def get_business_plan_submission_task(
        self, **kwargs: Unpack[GetBusinessPlanSubmissionTaskRequestTypeDef]
    ) -> GetBusinessPlanSubmissionTaskResponseTypeDef:
        """
        Returns the details of a submission task.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_business_plan_submission_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_business_plan_submission_task)
        """

    async def get_connection(
        self, **kwargs: Unpack[GetConnectionRequestTypeDef]
    ) -> GetConnectionResponseTypeDef:
        """
        Retrieves detailed information about a specific connection between partners.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_connection)
        """

    async def get_connection_invitation(
        self, **kwargs: Unpack[GetConnectionInvitationRequestTypeDef]
    ) -> GetConnectionInvitationResponseTypeDef:
        """
        Retrieves detailed information about a specific connection invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_connection_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_connection_invitation)
        """

    async def get_connection_preferences(
        self, **kwargs: Unpack[GetConnectionPreferencesRequestTypeDef]
    ) -> GetConnectionPreferencesResponseTypeDef:
        """
        Retrieves the connection preferences for a partner account, including access
        settings and exclusions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_connection_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_connection_preferences)
        """

    async def get_partner(
        self, **kwargs: Unpack[GetPartnerRequestTypeDef]
    ) -> GetPartnerResponseTypeDef:
        """
        Retrieves detailed information about a specific partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_partner.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_partner)
        """

    async def get_profile_update_task(
        self, **kwargs: Unpack[GetProfileUpdateTaskRequestTypeDef]
    ) -> GetProfileUpdateTaskResponseTypeDef:
        """
        Retrieves information about a specific profile update task.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_profile_update_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_profile_update_task)
        """

    async def get_profile_visibility(
        self, **kwargs: Unpack[GetProfileVisibilityRequestTypeDef]
    ) -> GetProfileVisibilityResponseTypeDef:
        """
        Retrieves the visibility settings for a partner profile, determining who can
        see the profile information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_profile_visibility.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_profile_visibility)
        """

    async def get_qualifications_association_details(
        self, **kwargs: Unpack[GetQualificationsAssociationDetailsRequestTypeDef]
    ) -> GetQualificationsAssociationDetailsResponseTypeDef:
        """
        Returns your current qualifications association status, the primary partner,
        and the full list of partners associated under the primary partner.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_qualifications_association_details.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_qualifications_association_details)
        """

    async def get_qualifications_association_task(
        self, **kwargs: Unpack[GetQualificationsAssociationTaskRequestTypeDef]
    ) -> GetQualificationsAssociationTaskResponseTypeDef:
        """
        Retrieves the status and details of the most recent qualifications association
        task for your partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_qualifications_association_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_qualifications_association_task)
        """

    async def get_qualifications_disassociation_task(
        self, **kwargs: Unpack[GetQualificationsDisassociationTaskRequestTypeDef]
    ) -> GetQualificationsDisassociationTaskResponseTypeDef:
        """
        Retrieves the status and details of the most recent qualifications
        disassociation task for your partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_qualifications_disassociation_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_qualifications_disassociation_task)
        """

    async def get_verification(
        self, **kwargs: Unpack[GetVerificationRequestTypeDef]
    ) -> GetVerificationResponseTypeDef:
        """
        Retrieves the current status and details of a verification process for a
        partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_verification.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_verification)
        """

    async def list_business_plan_associations(
        self, **kwargs: Unpack[ListBusinessPlanAssociationsRequestTypeDef]
    ) -> ListBusinessPlanAssociationsResponseTypeDef:
        """
        Lists the associations between your business plan items and opportunities or
        campaigns, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_associations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_associations)
        """

    async def list_business_plan_attachment_import_tasks(
        self, **kwargs: Unpack[ListBusinessPlanAttachmentImportTasksRequestTypeDef]
    ) -> ListBusinessPlanAttachmentImportTasksResponseTypeDef:
        """
        Lists the attachment import tasks of a business plan, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_attachment_import_tasks.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_attachment_import_tasks)
        """

    async def list_business_plan_attachments(
        self, **kwargs: Unpack[ListBusinessPlanAttachmentsRequestTypeDef]
    ) -> ListBusinessPlanAttachmentsResponseTypeDef:
        """
        Lists the attachments of a business plan in file name order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_attachments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_attachments)
        """

    async def list_business_plan_history(
        self, **kwargs: Unpack[ListBusinessPlanHistoryRequestTypeDef]
    ) -> ListBusinessPlanHistoryResponseTypeDef:
        """
        Lists the change history of a business plan and its items, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_history.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_history)
        """

    async def list_business_plan_items(
        self, **kwargs: Unpack[ListBusinessPlanItemsRequestTypeDef]
    ) -> ListBusinessPlanItemsResponseTypeDef:
        """
        Lists business plan items, most recently updated first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_items.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_items)
        """

    async def list_business_plan_submission_tasks(
        self, **kwargs: Unpack[ListBusinessPlanSubmissionTasksRequestTypeDef]
    ) -> ListBusinessPlanSubmissionTasksResponseTypeDef:
        """
        Lists the submission tasks of a business plan, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plan_submission_tasks.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plan_submission_tasks)
        """

    async def list_business_plans(
        self, **kwargs: Unpack[ListBusinessPlansRequestTypeDef]
    ) -> ListBusinessPlansResponseTypeDef:
        """
        Lists your business plans in a catalog, most recently updated first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_business_plans.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_business_plans)
        """

    async def list_connection_invitations(
        self, **kwargs: Unpack[ListConnectionInvitationsRequestTypeDef]
    ) -> ListConnectionInvitationsResponseTypeDef:
        """
        Lists connection invitations for the partner account, with optional filtering
        by status, type, and other criteria.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_connection_invitations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_connection_invitations)
        """

    async def list_connections(
        self, **kwargs: Unpack[ListConnectionsRequestTypeDef]
    ) -> ListConnectionsResponseTypeDef:
        """
        Lists active connections for the partner account, with optional filtering by
        connection type and participant.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_connections.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_connections)
        """

    async def list_partners(
        self, **kwargs: Unpack[ListPartnersRequestTypeDef]
    ) -> ListPartnersResponseTypeDef:
        """
        Lists partner accounts in the catalog, providing a summary view of all partners.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_partners.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_partners)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists all tags associated with a specific AWS Partner Central Account resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#list_tags_for_resource)
        """

    async def put_alliance_lead_contact(
        self, **kwargs: Unpack[PutAllianceLeadContactRequestTypeDef]
    ) -> PutAllianceLeadContactResponseTypeDef:
        """
        Creates or updates the alliance lead contact information for a partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/put_alliance_lead_contact.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#put_alliance_lead_contact)
        """

    async def put_business_plan_settings(
        self, **kwargs: Unpack[PutBusinessPlanSettingsRequestTypeDef]
    ) -> PutBusinessPlanSettingsResponseTypeDef:
        """
        Updates your business plan settings for a catalog.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/put_business_plan_settings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#put_business_plan_settings)
        """

    async def put_profile_visibility(
        self, **kwargs: Unpack[PutProfileVisibilityRequestTypeDef]
    ) -> PutProfileVisibilityResponseTypeDef:
        """
        Sets the visibility level for a partner profile, controlling who can view the
        profile information.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/put_profile_visibility.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#put_profile_visibility)
        """

    async def reject_connection_invitation(
        self, **kwargs: Unpack[RejectConnectionInvitationRequestTypeDef]
    ) -> RejectConnectionInvitationResponseTypeDef:
        """
        Rejects a connection invitation from another partner, declining the partnership
        request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/reject_connection_invitation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#reject_connection_invitation)
        """

    async def send_email_verification_code(
        self, **kwargs: Unpack[SendEmailVerificationCodeRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Sends an email verification code to the specified email address for account
        verification purposes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/send_email_verification_code.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#send_email_verification_code)
        """

    async def start_business_plan_attachment_import_task(
        self, **kwargs: Unpack[StartBusinessPlanAttachmentImportTaskRequestTypeDef]
    ) -> StartBusinessPlanAttachmentImportTaskResponseTypeDef:
        """
        Starts a task that attaches a file to a business plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_business_plan_attachment_import_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_business_plan_attachment_import_task)
        """

    async def start_business_plan_submission_task(
        self, **kwargs: Unpack[StartBusinessPlanSubmissionTaskRequestTypeDef]
    ) -> StartBusinessPlanSubmissionTaskResponseTypeDef:
        """
        Submits a business plan in <code>DRAFT</code> status for AWS review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_business_plan_submission_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_business_plan_submission_task)
        """

    async def start_profile_update_task(
        self, **kwargs: Unpack[StartProfileUpdateTaskRequestTypeDef]
    ) -> StartProfileUpdateTaskResponseTypeDef:
        """
        Initiates a profile update task to modify partner profile information
        asynchronously.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_profile_update_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_profile_update_task)
        """

    async def start_qualifications_association_task(
        self, **kwargs: Unpack[StartQualificationsAssociationTaskRequestTypeDef]
    ) -> StartQualificationsAssociationTaskResponseTypeDef:
        """
        Initiates an asynchronous task to associate your partner qualifications with a
        primary account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_qualifications_association_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_qualifications_association_task)
        """

    async def start_qualifications_disassociation_task(
        self, **kwargs: Unpack[StartQualificationsDisassociationTaskRequestTypeDef]
    ) -> StartQualificationsDisassociationTaskResponseTypeDef:
        """
        Initiates an asynchronous task to disassociate your partner qualifications from
        a primary account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_qualifications_disassociation_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_qualifications_disassociation_task)
        """

    async def start_verification(
        self, **kwargs: Unpack[StartVerificationRequestTypeDef]
    ) -> StartVerificationResponseTypeDef:
        """
        Initiates a new verification process for a partner account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/start_verification.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#start_verification)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or updates tags for a specified AWS Partner Central Account resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes specified tags from an AWS Partner Central Account resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#untag_resource)
        """

    async def update_business_plan(
        self, **kwargs: Unpack[UpdateBusinessPlanRequestTypeDef]
    ) -> UpdateBusinessPlanResponseTypeDef:
        """
        Updates a business plan and returns the updated plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/update_business_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#update_business_plan)
        """

    async def update_business_plan_item(
        self, **kwargs: Unpack[UpdateBusinessPlanItemRequestTypeDef]
    ) -> UpdateBusinessPlanItemResponseTypeDef:
        """
        Updates an item in a business plan and returns the updated item.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/update_business_plan_item.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#update_business_plan_item)
        """

    async def update_connection_preferences(
        self, **kwargs: Unpack[UpdateConnectionPreferencesRequestTypeDef]
    ) -> UpdateConnectionPreferencesResponseTypeDef:
        """
        Updates the connection preferences for a partner account, modifying access
        settings and exclusions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/update_connection_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#update_connection_preferences)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_associations"]
    ) -> ListBusinessPlanAssociationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_attachment_import_tasks"]
    ) -> ListBusinessPlanAttachmentImportTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_attachments"]
    ) -> ListBusinessPlanAttachmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_history"]
    ) -> ListBusinessPlanHistoryPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_items"]
    ) -> ListBusinessPlanItemsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plan_submission_tasks"]
    ) -> ListBusinessPlanSubmissionTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_plans"]
    ) -> ListBusinessPlansPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_connection_invitations"]
    ) -> ListConnectionInvitationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_connections"]
    ) -> ListConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_partners"]
    ) -> ListPartnersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account.html#PartnerCentralAccountAPI.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account.html#PartnerCentralAccountAPI.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/client/)
        """
