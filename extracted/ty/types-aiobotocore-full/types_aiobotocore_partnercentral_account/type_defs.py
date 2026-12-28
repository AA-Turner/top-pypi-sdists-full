"""
Type annotations for partnercentral-account service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_partnercentral_account.type_defs import AcceptConnectionInvitationRequestTypeDef

    data: AcceptConnectionInvitationRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccessTypeType,
    AttachmentSourceType,
    AwsEngagementType,
    BusinessPlanAttachmentImportTaskStatusType,
    BusinessPlanHistoryActionType,
    BusinessPlanHistoryChangeActorType,
    BusinessPlanHistoryScopeType,
    BusinessPlanItemStageType,
    BusinessPlanItemStatusType,
    BusinessPlanItemTypeType,
    BusinessPlanLocationType,
    BusinessPlanStatusType,
    BusinessPlanSubmissionTaskStatusType,
    BusinessValidationCodeType,
    CompletionStatusType,
    ConnectionTypeStatusType,
    ConnectionTypeType,
    IndustrySegmentType,
    InvitationStatusType,
    ParticipantTypeType,
    PrimarySolutionTypeType,
    ProfileTaskStatusType,
    ProfileValidationErrorReasonType,
    ProfileVisibilityType,
    QualificationsAssociationStatusType,
    QualificationsAssociationTaskStatusType,
    QualificationsDisassociationTaskStatusType,
    VerificationStatusType,
    VerificationTypeType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AcceptConnectionInvitationRequestTypeDef",
    "AcceptConnectionInvitationResponseTypeDef",
    "AccountSummaryTypeDef",
    "AllianceLeadContactTypeDef",
    "AssociateAwsTrainingCertificationEmailDomainRequestTypeDef",
    "AssociateBusinessPlanRequestTypeDef",
    "AssociationSummaryTypeDef",
    "AttachmentDetailTypeDef",
    "AttachmentSummaryTypeDef",
    "BusinessPlanAttachmentImportTaskTypeDef",
    "BusinessPlanErrorDetailTypeDef",
    "BusinessPlanHistoryAttributeChangeTypeDef",
    "BusinessPlanHistoryEntryTypeDef",
    "BusinessPlanItemSummaryTypeDef",
    "BusinessPlanSubmissionTaskTypeDef",
    "BusinessPlanSummaryTypeDef",
    "BusinessVerificationDetailsTypeDef",
    "BusinessVerificationResponseTypeDef",
    "CancelBusinessPlanRequestTypeDef",
    "CancelBusinessPlanResponseTypeDef",
    "CancelBusinessPlanSubmissionTaskRequestTypeDef",
    "CancelBusinessPlanSubmissionTaskResponseTypeDef",
    "CancelConnectionInvitationRequestTypeDef",
    "CancelConnectionInvitationResponseTypeDef",
    "CancelConnectionRequestTypeDef",
    "CancelConnectionResponseTypeDef",
    "CancelProfileUpdateTaskRequestTypeDef",
    "CancelProfileUpdateTaskResponseTypeDef",
    "ConnectionInvitationSummaryTypeDef",
    "ConnectionSummaryTypeDef",
    "ConnectionTypeDef",
    "ConnectionTypeDetailTypeDef",
    "ConnectionTypeSummaryTypeDef",
    "CreateBusinessPlanItemRequestTypeDef",
    "CreateBusinessPlanItemResponseTypeDef",
    "CreateBusinessPlanRequestTypeDef",
    "CreateBusinessPlanResponseTypeDef",
    "CreateConnectionInvitationRequestTypeDef",
    "CreateConnectionInvitationResponseTypeDef",
    "CreatePartnerRequestTypeDef",
    "CreatePartnerResponseTypeDef",
    "DeleteBusinessPlanAttachmentRequestTypeDef",
    "DeleteBusinessPlanAttachmentResponseTypeDef",
    "DeleteBusinessPlanItemRequestTypeDef",
    "DisassociateAwsTrainingCertificationEmailDomainRequestTypeDef",
    "DisassociateBusinessPlanRequestTypeDef",
    "ErrorDetailTypeDef",
    "GetAllianceLeadContactRequestTypeDef",
    "GetAllianceLeadContactResponseTypeDef",
    "GetBusinessPlanAttachmentImportTaskRequestTypeDef",
    "GetBusinessPlanAttachmentImportTaskResponseTypeDef",
    "GetBusinessPlanAttachmentRequestTypeDef",
    "GetBusinessPlanAttachmentResponseTypeDef",
    "GetBusinessPlanItemRequestTypeDef",
    "GetBusinessPlanItemResponseTypeDef",
    "GetBusinessPlanItemSchemaRequestTypeDef",
    "GetBusinessPlanItemSchemaResponseTypeDef",
    "GetBusinessPlanRequestTypeDef",
    "GetBusinessPlanResponseTypeDef",
    "GetBusinessPlanSettingsRequestTypeDef",
    "GetBusinessPlanSettingsResponseTypeDef",
    "GetBusinessPlanSubmissionTaskRequestTypeDef",
    "GetBusinessPlanSubmissionTaskResponseTypeDef",
    "GetConnectionInvitationRequestTypeDef",
    "GetConnectionInvitationResponseTypeDef",
    "GetConnectionPreferencesRequestTypeDef",
    "GetConnectionPreferencesResponseTypeDef",
    "GetConnectionRequestTypeDef",
    "GetConnectionResponseTypeDef",
    "GetPartnerRequestTypeDef",
    "GetPartnerResponseTypeDef",
    "GetProfileUpdateTaskRequestTypeDef",
    "GetProfileUpdateTaskResponseTypeDef",
    "GetProfileVisibilityRequestTypeDef",
    "GetProfileVisibilityResponseTypeDef",
    "GetQualificationsAssociationDetailsRequestTypeDef",
    "GetQualificationsAssociationDetailsResponseTypeDef",
    "GetQualificationsAssociationTaskRequestTypeDef",
    "GetQualificationsAssociationTaskResponseTypeDef",
    "GetQualificationsDisassociationTaskRequestTypeDef",
    "GetQualificationsDisassociationTaskResponseTypeDef",
    "GetVerificationRequestTypeDef",
    "GetVerificationResponseTypeDef",
    "HeadquartersTypeDef",
    "ListBusinessPlanAssociationsRequestPaginateTypeDef",
    "ListBusinessPlanAssociationsRequestTypeDef",
    "ListBusinessPlanAssociationsResponseTypeDef",
    "ListBusinessPlanAttachmentImportTasksRequestPaginateTypeDef",
    "ListBusinessPlanAttachmentImportTasksRequestTypeDef",
    "ListBusinessPlanAttachmentImportTasksResponseTypeDef",
    "ListBusinessPlanAttachmentsRequestPaginateTypeDef",
    "ListBusinessPlanAttachmentsRequestTypeDef",
    "ListBusinessPlanAttachmentsResponseTypeDef",
    "ListBusinessPlanHistoryRequestPaginateTypeDef",
    "ListBusinessPlanHistoryRequestTypeDef",
    "ListBusinessPlanHistoryResponseTypeDef",
    "ListBusinessPlanItemsRequestPaginateTypeDef",
    "ListBusinessPlanItemsRequestTypeDef",
    "ListBusinessPlanItemsResponseTypeDef",
    "ListBusinessPlanSubmissionTasksRequestPaginateTypeDef",
    "ListBusinessPlanSubmissionTasksRequestTypeDef",
    "ListBusinessPlanSubmissionTasksResponseTypeDef",
    "ListBusinessPlansRequestPaginateTypeDef",
    "ListBusinessPlansRequestTypeDef",
    "ListBusinessPlansResponseTypeDef",
    "ListConnectionInvitationsRequestPaginateTypeDef",
    "ListConnectionInvitationsRequestTypeDef",
    "ListConnectionInvitationsResponseTypeDef",
    "ListConnectionsRequestPaginateTypeDef",
    "ListConnectionsRequestTypeDef",
    "ListConnectionsResponseTypeDef",
    "ListPartnersRequestPaginateTypeDef",
    "ListPartnersRequestTypeDef",
    "ListPartnersResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "LocalizedContentTypeDef",
    "PaginatorConfigTypeDef",
    "ParticipantTypeDef",
    "PartnerDomainTypeDef",
    "PartnerProfileSummaryTypeDef",
    "PartnerProfileTypeDef",
    "PartnerSummaryTypeDef",
    "PutAllianceLeadContactRequestTypeDef",
    "PutAllianceLeadContactResponseTypeDef",
    "PutBusinessPlanSettingsRequestTypeDef",
    "PutBusinessPlanSettingsResponseTypeDef",
    "PutProfileVisibilityRequestTypeDef",
    "PutProfileVisibilityResponseTypeDef",
    "QualificationsAssociationPartnerTypeDef",
    "RegistrantVerificationResponseTypeDef",
    "RejectConnectionInvitationRequestTypeDef",
    "RejectConnectionInvitationResponseTypeDef",
    "ResponseMetadataTypeDef",
    "SellerProfileSummaryTypeDef",
    "SendEmailVerificationCodeRequestTypeDef",
    "StartBusinessPlanAttachmentImportTaskRequestTypeDef",
    "StartBusinessPlanAttachmentImportTaskResponseTypeDef",
    "StartBusinessPlanSubmissionTaskRequestTypeDef",
    "StartBusinessPlanSubmissionTaskResponseTypeDef",
    "StartProfileUpdateTaskRequestTypeDef",
    "StartProfileUpdateTaskResponseTypeDef",
    "StartQualificationsAssociationTaskRequestTypeDef",
    "StartQualificationsAssociationTaskResponseTypeDef",
    "StartQualificationsDisassociationTaskRequestTypeDef",
    "StartQualificationsDisassociationTaskResponseTypeDef",
    "StartVerificationRequestTypeDef",
    "StartVerificationResponseTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TaskDetailsOutputTypeDef",
    "TaskDetailsTypeDef",
    "TaskDetailsUnionTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateBusinessPlanItemRequestTypeDef",
    "UpdateBusinessPlanItemResponseTypeDef",
    "UpdateBusinessPlanRequestTypeDef",
    "UpdateBusinessPlanResponseTypeDef",
    "UpdateConnectionPreferencesRequestTypeDef",
    "UpdateConnectionPreferencesResponseTypeDef",
    "VerificationDetailsTypeDef",
    "VerificationResponseDetailsTypeDef",
)


class AcceptConnectionInvitationRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    ClientToken: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AccountSummaryTypeDef(TypedDict):
    Name: str


class AllianceLeadContactTypeDef(TypedDict):
    FirstName: str
    LastName: str
    Email: str
    BusinessTitle: str


class AssociateAwsTrainingCertificationEmailDomainRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    Email: str
    EmailVerificationCode: str
    ClientToken: NotRequired[str]


class AssociateBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: str
    AssociationResourceIdentifier: str


class AssociationSummaryTypeDef(TypedDict):
    Catalog: str
    PlanId: str
    PlanItemId: str
    AssociationResourceArn: str
    AssociatedAt: datetime


class AttachmentDetailTypeDef(TypedDict):
    FileName: str
    Source: AttachmentSourceType
    CreatedAt: datetime
    PlanItemId: NotRequired[str]
    SizeBytes: NotRequired[int]
    ContentType: NotRequired[str]


class AttachmentSummaryTypeDef(TypedDict):
    FileName: str
    Source: AttachmentSourceType
    CreatedAt: datetime
    PlanId: NotRequired[str]
    PlanArn: NotRequired[str]
    Catalog: NotRequired[str]
    PlanItemId: NotRequired[str]
    SizeBytes: NotRequired[int]
    ContentType: NotRequired[str]


class BusinessPlanErrorDetailTypeDef(TypedDict):
    Reason: BusinessValidationCodeType
    Message: str
    Name: NotRequired[str]


class BusinessPlanHistoryAttributeChangeTypeDef(TypedDict):
    AttributeName: str
    OldValue: NotRequired[dict[str, Any]]
    NewValue: NotRequired[dict[str, Any]]


BusinessPlanItemSummaryTypeDef = TypedDict(
    "BusinessPlanItemSummaryTypeDef",
    {
        "PlanItemId": str,
        "PlanId": str,
        "PlanArn": str,
        "Catalog": str,
        "Type": BusinessPlanItemTypeType,
        "Status": BusinessPlanItemStatusType,
        "UpdatedAt": datetime,
        "Name": NotRequired[str],
        "DisplayName": NotRequired[str],
        "Owner": NotRequired[str],
        "Stage": NotRequired[BusinessPlanItemStageType],
        "Location": NotRequired[BusinessPlanLocationType],
        "ParentItemId": NotRequired[str],
    },
)


class BusinessPlanSummaryTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Name: str
    Status: BusinessPlanStatusType
    Location: BusinessPlanLocationType
    CreatedAt: datetime
    UpdatedAt: datetime
    EndedAt: NotRequired[datetime]


class BusinessVerificationDetailsTypeDef(TypedDict):
    LegalName: str
    RegistrationId: str
    CountryCode: str
    JurisdictionOfIncorporation: NotRequired[str]


class CancelBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    ClientToken: NotRequired[str]


class CancelBusinessPlanSubmissionTaskRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    TaskId: str
    ClientToken: NotRequired[str]


class CancelConnectionInvitationRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    ClientToken: str


class CancelConnectionRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    ConnectionType: ConnectionTypeType
    Reason: str
    ClientToken: str


class CancelProfileUpdateTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    TaskId: str
    ClientToken: NotRequired[str]


class ErrorDetailTypeDef(TypedDict):
    Locale: str
    Message: str
    Reason: ProfileValidationErrorReasonType


class ConnectionInvitationSummaryTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    ConnectionType: ConnectionTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    OtherParticipantIdentifier: str
    ParticipantType: ParticipantTypeType
    Status: InvitationStatusType
    ConnectionId: NotRequired[str]
    ExpiresAt: NotRequired[datetime]


TimestampTypeDef = Union[datetime, str]


class TagTypeDef(TypedDict):
    Key: str
    Value: str


class CreateConnectionInvitationRequestTypeDef(TypedDict):
    Catalog: str
    ClientToken: str
    ConnectionType: ConnectionTypeType
    Email: str
    Message: str
    Name: str
    ReceiverIdentifier: str


class PartnerDomainTypeDef(TypedDict):
    DomainName: str
    RegisteredAt: datetime


class DeleteBusinessPlanAttachmentRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    FileName: str
    ClientToken: NotRequired[str]


class DeleteBusinessPlanItemRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: str


class DisassociateAwsTrainingCertificationEmailDomainRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    DomainName: str
    ClientToken: NotRequired[str]


class DisassociateBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: str
    AssociationResourceIdentifier: str


class GetAllianceLeadContactRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetBusinessPlanAttachmentImportTaskRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    TaskId: str


class GetBusinessPlanAttachmentRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    FileName: str


class GetBusinessPlanItemRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: str


class GetBusinessPlanItemSchemaRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str


class GetBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetBusinessPlanSettingsRequestTypeDef(TypedDict):
    Catalog: str


class GetBusinessPlanSubmissionTaskRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    TaskId: str


class GetConnectionInvitationRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetConnectionPreferencesRequestTypeDef(TypedDict):
    Catalog: str


class GetConnectionRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetPartnerRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetProfileUpdateTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetProfileVisibilityRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetQualificationsAssociationDetailsRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class QualificationsAssociationPartnerTypeDef(TypedDict):
    ProfileId: NotRequired[str]
    AccountId: NotRequired[str]


class GetQualificationsAssociationTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetQualificationsDisassociationTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str


class GetVerificationRequestTypeDef(TypedDict):
    VerificationType: VerificationTypeType


class HeadquartersTypeDef(TypedDict):
    CountryCode: str
    SubdivisionCode: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListBusinessPlanAssociationsRequestTypeDef(TypedDict):
    Catalog: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    PlanIdentifier: NotRequired[str]
    AssociationResourceIdentifier: NotRequired[str]


class ListBusinessPlanAttachmentImportTasksRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListBusinessPlanAttachmentsRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


ListBusinessPlanHistoryRequestTypeDef = TypedDict(
    "ListBusinessPlanHistoryRequestTypeDef",
    {
        "Catalog": str,
        "PlanIdentifier": str,
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
        "Scope": NotRequired[BusinessPlanHistoryScopeType],
        "PlanItemId": NotRequired[str],
        "Type": NotRequired[BusinessPlanItemTypeType],
    },
)
ListBusinessPlanItemsRequestTypeDef = TypedDict(
    "ListBusinessPlanItemsRequestTypeDef",
    {
        "Catalog": str,
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
        "PlanIdentifier": NotRequired[str],
        "Type": NotRequired[BusinessPlanItemTypeType],
        "Status": NotRequired[BusinessPlanItemStatusType],
        "Location": NotRequired[BusinessPlanLocationType],
        "ParentItemId": NotRequired[str],
        "ContributionByItemId": NotRequired[str],
        "ContributionToItemId": NotRequired[str],
    },
)


class ListBusinessPlanSubmissionTasksRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListConnectionInvitationsRequestTypeDef(TypedDict):
    Catalog: str
    NextToken: NotRequired[str]
    ConnectionType: NotRequired[ConnectionTypeType]
    MaxResults: NotRequired[int]
    OtherParticipantIdentifiers: NotRequired[Sequence[str]]
    ParticipantType: NotRequired[ParticipantTypeType]
    Status: NotRequired[InvitationStatusType]


class ListConnectionsRequestTypeDef(TypedDict):
    Catalog: str
    NextToken: NotRequired[str]
    ConnectionType: NotRequired[str]
    MaxResults: NotRequired[int]
    OtherParticipantIdentifiers: NotRequired[Sequence[str]]


class ListPartnersRequestTypeDef(TypedDict):
    Catalog: str
    NextToken: NotRequired[str]


class PartnerSummaryTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    LegalName: str
    CreatedAt: datetime


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class LocalizedContentTypeDef(TypedDict):
    DisplayName: str
    Description: str
    WebsiteUrl: str
    LogoUrl: str
    Locale: str


class PartnerProfileSummaryTypeDef(TypedDict):
    Id: str
    Name: str


class SellerProfileSummaryTypeDef(TypedDict):
    Id: str
    Name: str


class PutBusinessPlanSettingsRequestTypeDef(TypedDict):
    Catalog: str
    AllowAwsEngagement: NotRequired[AwsEngagementType]
    ClientToken: NotRequired[str]


class PutProfileVisibilityRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    Visibility: ProfileVisibilityType


class RegistrantVerificationResponseTypeDef(TypedDict):
    CompletionUrl: str
    CompletionUrlExpiresAt: datetime


class RejectConnectionInvitationRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    ClientToken: str
    Reason: NotRequired[str]


class SendEmailVerificationCodeRequestTypeDef(TypedDict):
    Catalog: str
    Email: str


class StartBusinessPlanAttachmentImportTaskRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    FileUrl: str
    PlanItemId: NotRequired[str]
    ClientToken: NotRequired[str]


class StartBusinessPlanSubmissionTaskRequestTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    ClientToken: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class UpdateConnectionPreferencesRequestTypeDef(TypedDict):
    Catalog: str
    Revision: int
    AccessType: AccessTypeType
    ExcludedParticipantIdentifiers: NotRequired[Sequence[str]]


class CancelBusinessPlanResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Name: str
    EndedAt: datetime
    Location: BusinessPlanLocationType
    AnalysisDocument: str
    Status: BusinessPlanStatusType
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CancelConnectionInvitationResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    ConnectionId: str
    ConnectionType: ConnectionTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: datetime
    OtherParticipantIdentifier: str
    ParticipantType: ParticipantTypeType
    Status: InvitationStatusType
    InvitationMessage: str
    InviterEmail: str
    InviterName: str
    ResponseMetadata: ResponseMetadataTypeDef


CreateBusinessPlanItemResponseTypeDef = TypedDict(
    "CreateBusinessPlanItemResponseTypeDef",
    {
        "PlanId": str,
        "PlanArn": str,
        "PlanItemId": str,
        "Catalog": str,
        "Type": BusinessPlanItemTypeType,
        "Name": str,
        "Owner": str,
        "Status": BusinessPlanItemStatusType,
        "CompletionStatus": CompletionStatusType,
        "Stage": BusinessPlanItemStageType,
        "DueAt": datetime,
        "Location": BusinessPlanLocationType,
        "ParentItemId": str,
        "ContributesToItemIds": list[str],
        "Keywords": list[str],
        "Detail": dict[str, Any],
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class CreateBusinessPlanResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Name: str
    EndedAt: datetime
    Location: BusinessPlanLocationType
    AnalysisDocument: str
    Status: BusinessPlanStatusType
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConnectionInvitationResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    ConnectionId: str
    ConnectionType: ConnectionTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: datetime
    OtherParticipantIdentifier: str
    ParticipantType: ParticipantTypeType
    Status: InvitationStatusType
    InvitationMessage: str
    InviterEmail: str
    InviterName: str
    ResponseMetadata: ResponseMetadataTypeDef


GetBusinessPlanItemResponseTypeDef = TypedDict(
    "GetBusinessPlanItemResponseTypeDef",
    {
        "PlanId": str,
        "PlanArn": str,
        "PlanItemId": str,
        "Catalog": str,
        "Type": BusinessPlanItemTypeType,
        "Name": str,
        "Owner": str,
        "Status": BusinessPlanItemStatusType,
        "CompletionStatus": CompletionStatusType,
        "Stage": BusinessPlanItemStageType,
        "DueAt": datetime,
        "Location": BusinessPlanLocationType,
        "ParentItemId": str,
        "ContributesToItemIds": list[str],
        "Keywords": list[str],
        "Detail": dict[str, Any],
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetBusinessPlanItemSchemaResponseTypeDef(TypedDict):
    PlanId: str
    PlanArn: str
    Catalog: str
    Schema: dict[str, Any]
    ResponseMetadata: ResponseMetadataTypeDef


class GetBusinessPlanResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Name: str
    EndedAt: datetime
    Location: BusinessPlanLocationType
    AnalysisDocument: str
    Status: BusinessPlanStatusType
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetBusinessPlanSettingsResponseTypeDef(TypedDict):
    AllowAwsEngagement: AwsEngagementType
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectionInvitationResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    ConnectionId: str
    ConnectionType: ConnectionTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: datetime
    OtherParticipantIdentifier: str
    ParticipantType: ParticipantTypeType
    Status: InvitationStatusType
    InvitationMessage: str
    InviterEmail: str
    InviterName: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectionPreferencesResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    AccessType: AccessTypeType
    ExcludedParticipantIds: list[str]
    UpdatedAt: datetime
    Revision: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetProfileVisibilityResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    Visibility: ProfileVisibilityType
    ProfileId: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutBusinessPlanSettingsResponseTypeDef(TypedDict):
    AllowAwsEngagement: AwsEngagementType
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PutProfileVisibilityResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    Visibility: ProfileVisibilityType
    ProfileId: str
    ResponseMetadata: ResponseMetadataTypeDef


class RejectConnectionInvitationResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    ConnectionId: str
    ConnectionType: ConnectionTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: datetime
    OtherParticipantIdentifier: str
    ParticipantType: ParticipantTypeType
    Status: InvitationStatusType
    InvitationMessage: str
    InviterEmail: str
    InviterName: str
    ResponseMetadata: ResponseMetadataTypeDef


UpdateBusinessPlanItemResponseTypeDef = TypedDict(
    "UpdateBusinessPlanItemResponseTypeDef",
    {
        "PlanId": str,
        "PlanArn": str,
        "PlanItemId": str,
        "Catalog": str,
        "Type": BusinessPlanItemTypeType,
        "Name": str,
        "Owner": str,
        "Status": BusinessPlanItemStatusType,
        "CompletionStatus": CompletionStatusType,
        "Stage": BusinessPlanItemStageType,
        "DueAt": datetime,
        "Location": BusinessPlanLocationType,
        "ParentItemId": str,
        "ContributesToItemIds": list[str],
        "Keywords": list[str],
        "Detail": dict[str, Any],
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class UpdateBusinessPlanResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Name: str
    EndedAt: datetime
    Location: BusinessPlanLocationType
    AnalysisDocument: str
    Status: BusinessPlanStatusType
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConnectionPreferencesResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    AccessType: AccessTypeType
    ExcludedParticipantIds: list[str]
    UpdatedAt: datetime
    Revision: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetAllianceLeadContactResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    AllianceLeadContact: AllianceLeadContactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutAllianceLeadContactRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    AllianceLeadContact: AllianceLeadContactTypeDef
    EmailVerificationCode: NotRequired[str]


class PutAllianceLeadContactResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    AllianceLeadContact: AllianceLeadContactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListBusinessPlanAssociationsResponseTypeDef(TypedDict):
    Associations: list[AssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetBusinessPlanAttachmentResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Attachment: AttachmentDetailTypeDef
    DownloadUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteBusinessPlanAttachmentResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    Attachment: AttachmentSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListBusinessPlanAttachmentsResponseTypeDef(TypedDict):
    AttachmentSummaryList: list[AttachmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BusinessPlanAttachmentImportTaskTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanAttachmentImportTaskStatusType
    FileName: str
    StartedAt: datetime
    PlanItemId: NotRequired[str]
    EndedAt: NotRequired[datetime]
    ErrorDetailList: NotRequired[list[BusinessPlanErrorDetailTypeDef]]


class BusinessPlanSubmissionTaskTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanSubmissionTaskStatusType
    StartedAt: datetime
    EndedAt: NotRequired[datetime]
    ErrorDetailList: NotRequired[list[BusinessPlanErrorDetailTypeDef]]


class CancelBusinessPlanSubmissionTaskResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanSubmissionTaskStatusType
    StartedAt: datetime
    EndedAt: datetime
    ErrorDetailList: list[BusinessPlanErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetBusinessPlanAttachmentImportTaskResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanAttachmentImportTaskStatusType
    FileName: str
    PlanItemId: str
    StartedAt: datetime
    EndedAt: datetime
    ErrorDetailList: list[BusinessPlanErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetBusinessPlanSubmissionTaskResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanSubmissionTaskStatusType
    StartedAt: datetime
    EndedAt: datetime
    ErrorDetailList: list[BusinessPlanErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartBusinessPlanAttachmentImportTaskResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanAttachmentImportTaskStatusType
    FileName: str
    PlanItemId: str
    StartedAt: datetime
    EndedAt: datetime
    ErrorDetailList: list[BusinessPlanErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartBusinessPlanSubmissionTaskResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    Catalog: str
    TaskId: str
    Status: BusinessPlanSubmissionTaskStatusType
    StartedAt: datetime
    EndedAt: datetime
    ErrorDetailList: list[BusinessPlanErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


BusinessPlanHistoryEntryTypeDef = TypedDict(
    "BusinessPlanHistoryEntryTypeDef",
    {
        "Id": str,
        "Scope": BusinessPlanHistoryScopeType,
        "Action": BusinessPlanHistoryActionType,
        "PlanId": str,
        "PlanArn": str,
        "Catalog": str,
        "ChangedBy": BusinessPlanHistoryChangeActorType,
        "ChangedAt": datetime,
        "Changes": list[BusinessPlanHistoryAttributeChangeTypeDef],
        "PlanItemId": NotRequired[str],
        "Type": NotRequired[BusinessPlanItemTypeType],
    },
)


class ListBusinessPlanItemsResponseTypeDef(TypedDict):
    BusinessPlanItemSummaryList: list[BusinessPlanItemSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListBusinessPlansResponseTypeDef(TypedDict):
    BusinessPlanSummaryList: list[BusinessPlanSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BusinessVerificationResponseTypeDef(TypedDict):
    BusinessVerificationDetails: BusinessVerificationDetailsTypeDef
    CompletionUrl: NotRequired[str]
    CompletionUrlExpiresAt: NotRequired[datetime]


class VerificationDetailsTypeDef(TypedDict):
    BusinessVerificationDetails: NotRequired[BusinessVerificationDetailsTypeDef]
    RegistrantVerificationDetails: NotRequired[Mapping[str, Any]]


class ListConnectionInvitationsResponseTypeDef(TypedDict):
    ConnectionInvitationSummaries: list[ConnectionInvitationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


CreateBusinessPlanItemRequestTypeDef = TypedDict(
    "CreateBusinessPlanItemRequestTypeDef",
    {
        "Catalog": str,
        "PlanIdentifier": str,
        "Type": BusinessPlanItemTypeType,
        "Name": str,
        "Detail": Mapping[str, Any],
        "Status": NotRequired[BusinessPlanItemStatusType],
        "Owner": NotRequired[str],
        "Location": NotRequired[BusinessPlanLocationType],
        "Stage": NotRequired[BusinessPlanItemStageType],
        "DueAt": NotRequired[TimestampTypeDef],
        "ParentItemId": NotRequired[str],
        "ContributesToItemIds": NotRequired[Sequence[str]],
        "Keywords": NotRequired[Sequence[str]],
        "ClientToken": NotRequired[str],
    },
)


class ListBusinessPlansRequestTypeDef(TypedDict):
    Catalog: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Status: NotRequired[BusinessPlanStatusType]
    Name: NotRequired[str]
    Location: NotRequired[BusinessPlanLocationType]
    EndedAfter: NotRequired[TimestampTypeDef]
    EndedBefore: NotRequired[TimestampTypeDef]


UpdateBusinessPlanItemRequestTypeDef = TypedDict(
    "UpdateBusinessPlanItemRequestTypeDef",
    {
        "Catalog": str,
        "PlanIdentifier": str,
        "Name": str,
        "PlanItemId": str,
        "Type": NotRequired[BusinessPlanItemTypeType],
        "Status": NotRequired[BusinessPlanItemStatusType],
        "Owner": NotRequired[str],
        "Location": NotRequired[BusinessPlanLocationType],
        "Stage": NotRequired[BusinessPlanItemStageType],
        "DueAt": NotRequired[TimestampTypeDef],
        "ParentItemId": NotRequired[str],
        "ContributesToItemIds": NotRequired[Sequence[str]],
        "Keywords": NotRequired[Sequence[str]],
        "Detail": NotRequired[Mapping[str, Any]],
    },
)


class UpdateBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    Name: NotRequired[str]
    EndedAt: NotRequired[TimestampTypeDef]
    Location: NotRequired[BusinessPlanLocationType]
    AnalysisDocument: NotRequired[str]


class CreateBusinessPlanRequestTypeDef(TypedDict):
    Catalog: str
    Name: str
    Location: BusinessPlanLocationType
    ClientToken: NotRequired[str]
    EndedAt: NotRequired[TimestampTypeDef]
    AnalysisDocument: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreatePartnerRequestTypeDef(TypedDict):
    Catalog: str
    LegalName: str
    PrimarySolutionType: PrimarySolutionTypeType
    AllianceLeadContact: AllianceLeadContactTypeDef
    EmailVerificationCode: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class ListTagsForResourceResponseTypeDef(TypedDict):
    ResourceArn: str
    Tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Sequence[TagTypeDef]


class GetQualificationsAssociationDetailsResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    Status: QualificationsAssociationStatusType
    PrimaryPartner: QualificationsAssociationPartnerTypeDef
    AssociatedPartners: list[QualificationsAssociationPartnerTypeDef]
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetQualificationsAssociationTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    Status: QualificationsAssociationTaskStatusType
    PrimaryPartner: QualificationsAssociationPartnerTypeDef
    StartedAt: datetime
    EndedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetQualificationsDisassociationTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    Status: QualificationsDisassociationTaskStatusType
    AssociatedPartner: QualificationsAssociationPartnerTypeDef
    StartedAt: datetime
    EndedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartQualificationsAssociationTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    PrimaryPartner: QualificationsAssociationPartnerTypeDef
    ClientToken: NotRequired[str]


class StartQualificationsAssociationTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    Status: QualificationsAssociationTaskStatusType
    PrimaryPartner: QualificationsAssociationPartnerTypeDef
    StartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartQualificationsDisassociationTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    AssociatedPartner: QualificationsAssociationPartnerTypeDef
    ClientToken: NotRequired[str]


class StartQualificationsDisassociationTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    Status: QualificationsDisassociationTaskStatusType
    AssociatedPartner: QualificationsAssociationPartnerTypeDef
    StartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListBusinessPlanAssociationsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: NotRequired[str]
    AssociationResourceIdentifier: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBusinessPlanAttachmentImportTasksRequestPaginateTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBusinessPlanAttachmentsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PlanItemId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListBusinessPlanHistoryRequestPaginateTypeDef = TypedDict(
    "ListBusinessPlanHistoryRequestPaginateTypeDef",
    {
        "Catalog": str,
        "PlanIdentifier": str,
        "Scope": NotRequired[BusinessPlanHistoryScopeType],
        "PlanItemId": NotRequired[str],
        "Type": NotRequired[BusinessPlanItemTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListBusinessPlanItemsRequestPaginateTypeDef = TypedDict(
    "ListBusinessPlanItemsRequestPaginateTypeDef",
    {
        "Catalog": str,
        "PlanIdentifier": NotRequired[str],
        "Type": NotRequired[BusinessPlanItemTypeType],
        "Status": NotRequired[BusinessPlanItemStatusType],
        "Location": NotRequired[BusinessPlanLocationType],
        "ParentItemId": NotRequired[str],
        "ContributionByItemId": NotRequired[str],
        "ContributionToItemId": NotRequired[str],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListBusinessPlanSubmissionTasksRequestPaginateTypeDef(TypedDict):
    Catalog: str
    PlanIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBusinessPlansRequestPaginateTypeDef(TypedDict):
    Catalog: str
    Status: NotRequired[BusinessPlanStatusType]
    Name: NotRequired[str]
    Location: NotRequired[BusinessPlanLocationType]
    EndedAfter: NotRequired[TimestampTypeDef]
    EndedBefore: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectionInvitationsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    ConnectionType: NotRequired[ConnectionTypeType]
    OtherParticipantIdentifiers: NotRequired[Sequence[str]]
    ParticipantType: NotRequired[ParticipantTypeType]
    Status: NotRequired[InvitationStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectionsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    ConnectionType: NotRequired[str]
    OtherParticipantIdentifiers: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPartnersRequestPaginateTypeDef(TypedDict):
    Catalog: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPartnersResponseTypeDef(TypedDict):
    PartnerSummaryList: list[PartnerSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PartnerProfileTypeDef(TypedDict):
    DisplayName: str
    Description: str
    WebsiteUrl: str
    LogoUrl: str
    PrimarySolutionType: PrimarySolutionTypeType
    IndustrySegments: list[IndustrySegmentType]
    TranslationSourceLocale: str
    LocalizedContents: NotRequired[list[LocalizedContentTypeDef]]
    Headquarters: NotRequired[HeadquartersTypeDef]
    ProfileId: NotRequired[str]


class TaskDetailsOutputTypeDef(TypedDict):
    DisplayName: str
    Description: str
    WebsiteUrl: str
    LogoUrl: str
    PrimarySolutionType: PrimarySolutionTypeType
    IndustrySegments: list[IndustrySegmentType]
    TranslationSourceLocale: str
    LocalizedContents: NotRequired[list[LocalizedContentTypeDef]]
    Headquarters: NotRequired[HeadquartersTypeDef]


class TaskDetailsTypeDef(TypedDict):
    DisplayName: str
    Description: str
    WebsiteUrl: str
    LogoUrl: str
    PrimarySolutionType: PrimarySolutionTypeType
    IndustrySegments: Sequence[IndustrySegmentType]
    TranslationSourceLocale: str
    LocalizedContents: NotRequired[Sequence[LocalizedContentTypeDef]]
    Headquarters: NotRequired[HeadquartersTypeDef]


class ParticipantTypeDef(TypedDict):
    PartnerProfile: NotRequired[PartnerProfileSummaryTypeDef]
    SellerProfile: NotRequired[SellerProfileSummaryTypeDef]
    Account: NotRequired[AccountSummaryTypeDef]


class ListBusinessPlanAttachmentImportTasksResponseTypeDef(TypedDict):
    Tasks: list[BusinessPlanAttachmentImportTaskTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListBusinessPlanSubmissionTasksResponseTypeDef(TypedDict):
    Tasks: list[BusinessPlanSubmissionTaskTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListBusinessPlanHistoryResponseTypeDef(TypedDict):
    Entries: list[BusinessPlanHistoryEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class VerificationResponseDetailsTypeDef(TypedDict):
    BusinessVerificationResponse: NotRequired[BusinessVerificationResponseTypeDef]
    RegistrantVerificationResponse: NotRequired[RegistrantVerificationResponseTypeDef]


class StartVerificationRequestTypeDef(TypedDict):
    ClientToken: NotRequired[str]
    VerificationDetails: NotRequired[VerificationDetailsTypeDef]


class CreatePartnerResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    LegalName: str
    CreatedAt: datetime
    Profile: PartnerProfileTypeDef
    AwsTrainingCertificationEmailDomains: list[PartnerDomainTypeDef]
    AllianceLeadContact: AllianceLeadContactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPartnerResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    LegalName: str
    CreatedAt: datetime
    Profile: PartnerProfileTypeDef
    AwsTrainingCertificationEmailDomains: list[PartnerDomainTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CancelProfileUpdateTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    TaskDetails: TaskDetailsOutputTypeDef
    StartedAt: datetime
    Status: ProfileTaskStatusType
    EndedAt: datetime
    ErrorDetailList: list[ErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetProfileUpdateTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    TaskDetails: TaskDetailsOutputTypeDef
    StartedAt: datetime
    Status: ProfileTaskStatusType
    EndedAt: datetime
    ErrorDetailList: list[ErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartProfileUpdateTaskResponseTypeDef(TypedDict):
    Catalog: str
    Arn: str
    Id: str
    TaskId: str
    TaskDetails: TaskDetailsOutputTypeDef
    StartedAt: datetime
    Status: ProfileTaskStatusType
    EndedAt: datetime
    ErrorDetailList: list[ErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


TaskDetailsUnionTypeDef = Union[TaskDetailsTypeDef, TaskDetailsOutputTypeDef]


class ConnectionTypeDetailTypeDef(TypedDict):
    CreatedAt: datetime
    InviterEmail: str
    InviterName: str
    Status: ConnectionTypeStatusType
    OtherParticipant: ParticipantTypeDef
    CanceledAt: NotRequired[datetime]
    CanceledBy: NotRequired[str]


class ConnectionTypeSummaryTypeDef(TypedDict):
    Status: ConnectionTypeStatusType
    OtherParticipant: ParticipantTypeDef


class GetVerificationResponseTypeDef(TypedDict):
    VerificationType: VerificationTypeType
    VerificationStatus: VerificationStatusType
    VerificationStatusReason: str
    VerificationResponseDetails: VerificationResponseDetailsTypeDef
    StartedAt: datetime
    CompletedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartVerificationResponseTypeDef(TypedDict):
    VerificationType: VerificationTypeType
    VerificationStatus: VerificationStatusType
    VerificationStatusReason: str
    VerificationResponseDetails: VerificationResponseDetailsTypeDef
    StartedAt: datetime
    CompletedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartProfileUpdateTaskRequestTypeDef(TypedDict):
    Catalog: str
    Identifier: str
    TaskDetails: TaskDetailsUnionTypeDef
    ClientToken: NotRequired[str]


class CancelConnectionResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    OtherParticipantAccountId: str
    UpdatedAt: datetime
    ConnectionTypes: dict[ConnectionTypeType, ConnectionTypeDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectionTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    OtherParticipantAccountId: str
    UpdatedAt: datetime
    ConnectionTypes: dict[ConnectionTypeType, ConnectionTypeDetailTypeDef]


class GetConnectionResponseTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    OtherParticipantAccountId: str
    UpdatedAt: datetime
    ConnectionTypes: dict[ConnectionTypeType, ConnectionTypeDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectionSummaryTypeDef(TypedDict):
    Catalog: str
    Id: str
    Arn: str
    OtherParticipantAccountId: str
    UpdatedAt: datetime
    ConnectionTypes: dict[ConnectionTypeType, ConnectionTypeSummaryTypeDef]


class AcceptConnectionInvitationResponseTypeDef(TypedDict):
    Connection: ConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListConnectionsResponseTypeDef(TypedDict):
    ConnectionSummaries: list[ConnectionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
