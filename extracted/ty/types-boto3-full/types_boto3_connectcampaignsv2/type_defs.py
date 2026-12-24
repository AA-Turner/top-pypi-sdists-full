"""
Type annotations for connectcampaignsv2 service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_connectcampaignsv2/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_connectcampaignsv2.type_defs import AbandonmentRatePacingConfigTypeDef

    data: AbandonmentRatePacingConfigTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    CampaignDeletionPolicyType,
    CampaignStateType,
    ChannelSubtypeType,
    CommunicationTimeConfigTypeType,
    ConnectionStartPointType,
    DayOfWeekType,
    EventTypeType,
    ExternalCampaignTypeType,
    FailureCodeType,
    GetCampaignStateBatchFailureCodeType,
    InstanceLimitsHandlingType,
    InstanceOnboardingJobFailureCodeType,
    InstanceOnboardingJobStatusCodeType,
    LocalTimeZoneDetectionScopeType,
    LocalTimeZoneDetectionTypeType,
    ProfileOutboundRequestFailureCodeType,
    ReferenceTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AbandonmentRatePacingConfigTypeDef",
    "AnswerMachineDetectionConfigTypeDef",
    "CampaignFiltersTypeDef",
    "CampaignSummaryTypeDef",
    "CampaignTypeDef",
    "ChannelContextTypeDef",
    "ChannelSubtypeConfigOutputTypeDef",
    "ChannelSubtypeConfigTypeDef",
    "ChannelSubtypeConfigUnionTypeDef",
    "ChannelSubtypeParametersTypeDef",
    "CommunicationLimitTypeDef",
    "CommunicationLimitsConfigOutputTypeDef",
    "CommunicationLimitsConfigTypeDef",
    "CommunicationLimitsConfigUnionTypeDef",
    "CommunicationLimitsOutputTypeDef",
    "CommunicationLimitsTypeDef",
    "CommunicationTimeConfigOutputTypeDef",
    "CommunicationTimeConfigTypeDef",
    "CommunicationTimeConfigUnionTypeDef",
    "CreateCampaignRequestTypeDef",
    "CreateCampaignResponseTypeDef",
    "CustomerProfilesIntegrationConfigTypeDef",
    "CustomerProfilesIntegrationIdentifierTypeDef",
    "CustomerProfilesIntegrationSummaryTypeDef",
    "DeleteCampaignChannelSubtypeConfigRequestTypeDef",
    "DeleteCampaignCommunicationLimitsRequestTypeDef",
    "DeleteCampaignCommunicationTimeRequestTypeDef",
    "DeleteCampaignEntryLimitsRequestTypeDef",
    "DeleteCampaignRequestTypeDef",
    "DeleteConnectInstanceConfigRequestTypeDef",
    "DeleteConnectInstanceIntegrationRequestTypeDef",
    "DeleteInstanceOnboardingJobRequestTypeDef",
    "DescribeCampaignRequestTypeDef",
    "DescribeCampaignResponseTypeDef",
    "EmailChannelSubtypeConfigOutputTypeDef",
    "EmailChannelSubtypeConfigTypeDef",
    "EmailChannelSubtypeParametersTypeDef",
    "EmailOutboundConfigTypeDef",
    "EmailOutboundModeOutputTypeDef",
    "EmailOutboundModeTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EncryptionConfigTypeDef",
    "EntryLimitsConfigTypeDef",
    "EventTriggerContextTypeDef",
    "EventTriggerTypeDef",
    "FailedCampaignStateResponseTypeDef",
    "FailedProfileOutboundRequestTypeDef",
    "FailedRequestTypeDef",
    "GetCampaignStateBatchRequestTypeDef",
    "GetCampaignStateBatchResponseTypeDef",
    "GetCampaignStateRequestTypeDef",
    "GetCampaignStateResponseTypeDef",
    "GetConnectInstanceConfigRequestTypeDef",
    "GetConnectInstanceConfigResponseTypeDef",
    "GetInstanceCommunicationLimitsRequestTypeDef",
    "GetInstanceCommunicationLimitsResponseTypeDef",
    "GetInstanceOnboardingJobStatusRequestTypeDef",
    "GetInstanceOnboardingJobStatusResponseTypeDef",
    "InstanceCommunicationLimitsConfigOutputTypeDef",
    "InstanceCommunicationLimitsConfigTypeDef",
    "InstanceCommunicationLimitsConfigUnionTypeDef",
    "InstanceConfigTypeDef",
    "InstanceIdFilterTypeDef",
    "InstanceOnboardingJobStatusTypeDef",
    "IntegrationConfigTypeDef",
    "IntegrationIdentifierTypeDef",
    "IntegrationSummaryTypeDef",
    "LambdaIntegrationConfigTypeDef",
    "LambdaIntegrationIdentifierTypeDef",
    "LambdaIntegrationSummaryTypeDef",
    "ListCampaignsRequestPaginateTypeDef",
    "ListCampaignsRequestTypeDef",
    "ListCampaignsResponseTypeDef",
    "ListConnectInstanceIntegrationsRequestPaginateTypeDef",
    "ListConnectInstanceIntegrationsRequestTypeDef",
    "ListConnectInstanceIntegrationsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "LocalTimeZoneConfigOutputTypeDef",
    "LocalTimeZoneConfigTypeDef",
    "OpenHoursOutputTypeDef",
    "OpenHoursTypeDef",
    "OutboundRequestTypeDef",
    "PacingStrategyTypeDef",
    "PaginatorConfigTypeDef",
    "PauseCampaignRequestTypeDef",
    "PredictiveConfigOutputTypeDef",
    "PredictiveConfigTypeDef",
    "PreviewConfigOutputTypeDef",
    "PreviewConfigTypeDef",
    "ProfileOutboundRequestTypeDef",
    "ProgressiveConfigTypeDef",
    "PutConnectInstanceIntegrationRequestTypeDef",
    "PutInstanceCommunicationLimitsRequestTypeDef",
    "PutOutboundRequestBatchRequestTypeDef",
    "PutOutboundRequestBatchResponseTypeDef",
    "PutProfileOutboundRequestBatchRequestTypeDef",
    "PutProfileOutboundRequestBatchResponseTypeDef",
    "QConnectIntegrationConfigTypeDef",
    "QConnectIntegrationIdentifierTypeDef",
    "QConnectIntegrationSummaryTypeDef",
    "ResponseMetadataTypeDef",
    "RestrictedPeriodTypeDef",
    "RestrictedPeriodsOutputTypeDef",
    "RestrictedPeriodsTypeDef",
    "ResumeCampaignRequestTypeDef",
    "ScheduleOutputTypeDef",
    "ScheduleTypeDef",
    "ScheduleUnionTypeDef",
    "SegmentAttributeValueTypeDef",
    "SmsChannelSubtypeConfigOutputTypeDef",
    "SmsChannelSubtypeConfigTypeDef",
    "SmsChannelSubtypeParametersTypeDef",
    "SmsOutboundConfigTypeDef",
    "SmsOutboundModeOutputTypeDef",
    "SmsOutboundModeTypeDef",
    "SourceTypeDef",
    "StartCampaignRequestTypeDef",
    "StartInstanceOnboardingJobRequestTypeDef",
    "StartInstanceOnboardingJobResponseTypeDef",
    "StopCampaignRequestTypeDef",
    "SuccessfulCampaignStateResponseTypeDef",
    "SuccessfulProfileOutboundRequestTypeDef",
    "SuccessfulRequestTypeDef",
    "TagResourceRequestTypeDef",
    "TaskChannelSubtypeConfigOutputTypeDef",
    "TaskChannelSubtypeConfigTypeDef",
    "TaskChannelSubtypeParametersTypeDef",
    "TaskOutboundConfigTypeDef",
    "TaskOutboundModeOutputTypeDef",
    "TaskOutboundModeTypeDef",
    "TaskReferenceTypeDef",
    "TelephonyChannelSubtypeConfigOutputTypeDef",
    "TelephonyChannelSubtypeConfigTypeDef",
    "TelephonyChannelSubtypeParametersTypeDef",
    "TelephonyOutboundConfigTypeDef",
    "TelephonyOutboundModeOutputTypeDef",
    "TelephonyOutboundModeTypeDef",
    "TimeRangeTypeDef",
    "TimeWindowOutputTypeDef",
    "TimeWindowTypeDef",
    "TimeoutConfigTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCampaignChannelSubtypeConfigRequestTypeDef",
    "UpdateCampaignCommunicationLimitsRequestTypeDef",
    "UpdateCampaignCommunicationTimeRequestTypeDef",
    "UpdateCampaignEntryLimitsRequestTypeDef",
    "UpdateCampaignFlowAssociationRequestTypeDef",
    "UpdateCampaignNameRequestTypeDef",
    "UpdateCampaignScheduleRequestTypeDef",
    "UpdateCampaignSourceRequestTypeDef",
    "WebNotificationContextTypeDef",
    "WhatsAppChannelSubtypeConfigOutputTypeDef",
    "WhatsAppChannelSubtypeConfigTypeDef",
    "WhatsAppChannelSubtypeParametersTypeDef",
    "WhatsAppOutboundConfigTypeDef",
    "WhatsAppOutboundModeOutputTypeDef",
    "WhatsAppOutboundModeTypeDef",
)


class AbandonmentRatePacingConfigTypeDef(TypedDict):
    targetRate: float
    connectionStartPoint: ConnectionStartPointType
    connectionThresholdSeconds: int
    evaluationWindow: str


class AnswerMachineDetectionConfigTypeDef(TypedDict):
    enableAnswerMachineDetection: bool
    awaitAnswerMachinePrompt: NotRequired[bool]


InstanceIdFilterTypeDef = TypedDict(
    "InstanceIdFilterTypeDef",
    {
        "value": str,
        "operator": Literal["Eq"],
    },
)


class EntryLimitsConfigTypeDef(TypedDict):
    maxEntryCount: int
    minEntryInterval: str


class ScheduleOutputTypeDef(TypedDict):
    startTime: datetime
    endTime: datetime
    refreshFrequency: NotRequired[str]


class WebNotificationContextTypeDef(TypedDict):
    sessionId: NotRequired[str]
    browserId: NotRequired[str]


class EmailChannelSubtypeParametersTypeDef(TypedDict):
    destinationEmailAddress: str
    templateParameters: Mapping[str, str]
    connectSourceEmailAddress: NotRequired[str]
    templateArn: NotRequired[str]


class SmsChannelSubtypeParametersTypeDef(TypedDict):
    destinationPhoneNumber: str
    templateParameters: Mapping[str, str]
    connectSourcePhoneNumberArn: NotRequired[str]
    templateArn: NotRequired[str]


class WhatsAppChannelSubtypeParametersTypeDef(TypedDict):
    destinationPhoneNumber: str
    templateParameters: Mapping[str, str]
    connectSourcePhoneNumberArn: NotRequired[str]
    templateArn: NotRequired[str]


class CommunicationLimitTypeDef(TypedDict):
    maxCountPerRecipient: int
    frequency: int
    unit: Literal["DAY"]


class LocalTimeZoneConfigOutputTypeDef(TypedDict):
    defaultTimeZone: NotRequired[str]
    localTimeZoneDetection: NotRequired[list[LocalTimeZoneDetectionTypeType]]
    localTimeZoneDetectionScope: NotRequired[LocalTimeZoneDetectionScopeType]


class LocalTimeZoneConfigTypeDef(TypedDict):
    defaultTimeZone: NotRequired[str]
    localTimeZoneDetection: NotRequired[Sequence[LocalTimeZoneDetectionTypeType]]
    localTimeZoneDetectionScope: NotRequired[LocalTimeZoneDetectionScopeType]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CustomerProfilesIntegrationConfigTypeDef(TypedDict):
    domainArn: str
    objectTypeNames: Mapping[EventTypeType, str]


class CustomerProfilesIntegrationIdentifierTypeDef(TypedDict):
    domainArn: str


class CustomerProfilesIntegrationSummaryTypeDef(TypedDict):
    domainArn: str
    objectTypeNames: dict[EventTypeType, str]


DeleteCampaignChannelSubtypeConfigRequestTypeDef = TypedDict(
    "DeleteCampaignChannelSubtypeConfigRequestTypeDef",
    {
        "id": str,
        "channelSubtype": ChannelSubtypeType,
    },
)
DeleteCampaignCommunicationLimitsRequestTypeDef = TypedDict(
    "DeleteCampaignCommunicationLimitsRequestTypeDef",
    {
        "id": str,
        "config": Literal["ALL_CHANNEL_SUBTYPES"],
    },
)
DeleteCampaignCommunicationTimeRequestTypeDef = TypedDict(
    "DeleteCampaignCommunicationTimeRequestTypeDef",
    {
        "id": str,
        "config": CommunicationTimeConfigTypeType,
    },
)
DeleteCampaignEntryLimitsRequestTypeDef = TypedDict(
    "DeleteCampaignEntryLimitsRequestTypeDef",
    {
        "id": str,
    },
)
DeleteCampaignRequestTypeDef = TypedDict(
    "DeleteCampaignRequestTypeDef",
    {
        "id": str,
    },
)


class DeleteConnectInstanceConfigRequestTypeDef(TypedDict):
    connectInstanceId: str
    campaignDeletionPolicy: NotRequired[CampaignDeletionPolicyType]


class DeleteInstanceOnboardingJobRequestTypeDef(TypedDict):
    connectInstanceId: str


DescribeCampaignRequestTypeDef = TypedDict(
    "DescribeCampaignRequestTypeDef",
    {
        "id": str,
    },
)


class EmailOutboundConfigTypeDef(TypedDict):
    connectSourceEmailAddress: str
    wisdomTemplateArn: str
    sourceEmailAddressDisplayName: NotRequired[str]


class EmailOutboundModeOutputTypeDef(TypedDict):
    agentless: NotRequired[dict[str, Any]]


class EmailOutboundModeTypeDef(TypedDict):
    agentless: NotRequired[Mapping[str, Any]]


class EncryptionConfigTypeDef(TypedDict):
    enabled: bool
    encryptionType: NotRequired[Literal["KMS"]]
    keyArn: NotRequired[str]


class EventTriggerTypeDef(TypedDict):
    customerProfilesDomainArn: NotRequired[str]


class FailedCampaignStateResponseTypeDef(TypedDict):
    campaignId: NotRequired[str]
    failureCode: NotRequired[GetCampaignStateBatchFailureCodeType]


FailedProfileOutboundRequestTypeDef = TypedDict(
    "FailedProfileOutboundRequestTypeDef",
    {
        "clientToken": NotRequired[str],
        "id": NotRequired[str],
        "failureCode": NotRequired[ProfileOutboundRequestFailureCodeType],
    },
)
FailedRequestTypeDef = TypedDict(
    "FailedRequestTypeDef",
    {
        "clientToken": NotRequired[str],
        "id": NotRequired[str],
        "failureCode": NotRequired[FailureCodeType],
    },
)


class GetCampaignStateBatchRequestTypeDef(TypedDict):
    campaignIds: Sequence[str]


class SuccessfulCampaignStateResponseTypeDef(TypedDict):
    campaignId: NotRequired[str]
    state: NotRequired[CampaignStateType]


GetCampaignStateRequestTypeDef = TypedDict(
    "GetCampaignStateRequestTypeDef",
    {
        "id": str,
    },
)


class GetConnectInstanceConfigRequestTypeDef(TypedDict):
    connectInstanceId: str


class GetInstanceCommunicationLimitsRequestTypeDef(TypedDict):
    connectInstanceId: str


class GetInstanceOnboardingJobStatusRequestTypeDef(TypedDict):
    connectInstanceId: str


class InstanceOnboardingJobStatusTypeDef(TypedDict):
    connectInstanceId: str
    status: InstanceOnboardingJobStatusCodeType
    failureCode: NotRequired[InstanceOnboardingJobFailureCodeType]


class LambdaIntegrationConfigTypeDef(TypedDict):
    functionArn: str


class QConnectIntegrationConfigTypeDef(TypedDict):
    knowledgeBaseArn: str


class LambdaIntegrationIdentifierTypeDef(TypedDict):
    functionArn: str


class QConnectIntegrationIdentifierTypeDef(TypedDict):
    knowledgeBaseArn: str


class LambdaIntegrationSummaryTypeDef(TypedDict):
    functionArn: str


class QConnectIntegrationSummaryTypeDef(TypedDict):
    knowledgeBaseArn: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListConnectInstanceIntegrationsRequestTypeDef(TypedDict):
    connectInstanceId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    arn: str


class TimeRangeTypeDef(TypedDict):
    startTime: str
    endTime: str


TimestampTypeDef = Union[datetime, str]
PauseCampaignRequestTypeDef = TypedDict(
    "PauseCampaignRequestTypeDef",
    {
        "id": str,
    },
)


class TimeoutConfigTypeDef(TypedDict):
    durationInSeconds: int


class ProgressiveConfigTypeDef(TypedDict):
    bandwidthAllocation: float


SuccessfulRequestTypeDef = TypedDict(
    "SuccessfulRequestTypeDef",
    {
        "clientToken": NotRequired[str],
        "id": NotRequired[str],
    },
)
SuccessfulProfileOutboundRequestTypeDef = TypedDict(
    "SuccessfulProfileOutboundRequestTypeDef",
    {
        "clientToken": NotRequired[str],
        "id": NotRequired[str],
    },
)


class RestrictedPeriodTypeDef(TypedDict):
    startDate: str
    endDate: str
    name: NotRequired[str]


ResumeCampaignRequestTypeDef = TypedDict(
    "ResumeCampaignRequestTypeDef",
    {
        "id": str,
    },
)


class SegmentAttributeValueTypeDef(TypedDict):
    valueString: NotRequired[str]
    valueInteger: NotRequired[int]
    valueMap: NotRequired[Mapping[str, Mapping[str, Any]]]


class SmsOutboundConfigTypeDef(TypedDict):
    connectSourcePhoneNumberArn: str
    wisdomTemplateArn: str


class SmsOutboundModeOutputTypeDef(TypedDict):
    agentless: NotRequired[dict[str, Any]]


class SmsOutboundModeTypeDef(TypedDict):
    agentless: NotRequired[Mapping[str, Any]]


StartCampaignRequestTypeDef = TypedDict(
    "StartCampaignRequestTypeDef",
    {
        "id": str,
    },
)
StopCampaignRequestTypeDef = TypedDict(
    "StopCampaignRequestTypeDef",
    {
        "id": str,
    },
)


class TagResourceRequestTypeDef(TypedDict):
    arn: str
    tags: Mapping[str, str]


class TaskOutboundConfigTypeDef(TypedDict):
    contactFlowId: NotRequired[str]
    taskTemplateId: NotRequired[str]


class TaskOutboundModeOutputTypeDef(TypedDict):
    agentless: NotRequired[dict[str, Any]]


class TaskOutboundModeTypeDef(TypedDict):
    agentless: NotRequired[Mapping[str, Any]]


TaskReferenceTypeDef = TypedDict(
    "TaskReferenceTypeDef",
    {
        "value": str,
        "type": ReferenceTypeType,
    },
)


class UntagResourceRequestTypeDef(TypedDict):
    arn: str
    tagKeys: Sequence[str]


UpdateCampaignFlowAssociationRequestTypeDef = TypedDict(
    "UpdateCampaignFlowAssociationRequestTypeDef",
    {
        "id": str,
        "connectCampaignFlowArn": str,
    },
)
UpdateCampaignNameRequestTypeDef = TypedDict(
    "UpdateCampaignNameRequestTypeDef",
    {
        "id": str,
        "name": str,
    },
)


class WhatsAppOutboundConfigTypeDef(TypedDict):
    connectSourcePhoneNumberArn: str
    wisdomTemplateArn: str


class WhatsAppOutboundModeOutputTypeDef(TypedDict):
    agentless: NotRequired[dict[str, Any]]


class WhatsAppOutboundModeTypeDef(TypedDict):
    agentless: NotRequired[Mapping[str, Any]]


class PacingStrategyTypeDef(TypedDict):
    abandonmentRate: NotRequired[AbandonmentRatePacingConfigTypeDef]


class TelephonyChannelSubtypeParametersTypeDef(TypedDict):
    destinationPhoneNumber: str
    attributes: Mapping[str, str]
    connectSourcePhoneNumber: NotRequired[str]
    answerMachineDetectionConfig: NotRequired[AnswerMachineDetectionConfigTypeDef]
    ringTimeout: NotRequired[int]


class TelephonyOutboundConfigTypeDef(TypedDict):
    connectContactFlowId: str
    connectSourcePhoneNumber: NotRequired[str]
    answerMachineDetectionConfig: NotRequired[AnswerMachineDetectionConfigTypeDef]
    ringTimeout: NotRequired[int]


class CampaignFiltersTypeDef(TypedDict):
    instanceIdFilter: NotRequired[InstanceIdFilterTypeDef]


UpdateCampaignEntryLimitsRequestTypeDef = TypedDict(
    "UpdateCampaignEntryLimitsRequestTypeDef",
    {
        "id": str,
        "entryLimitsConfig": EntryLimitsConfigTypeDef,
    },
)
CampaignSummaryTypeDef = TypedDict(
    "CampaignSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "connectInstanceId": str,
        "channelSubtypes": list[ChannelSubtypeType],
        "type": NotRequired[ExternalCampaignTypeType],
        "schedule": NotRequired[ScheduleOutputTypeDef],
        "entryLimitsConfig": NotRequired[EntryLimitsConfigTypeDef],
        "connectCampaignFlowArn": NotRequired[str],
        "lastModifiedTime": NotRequired[datetime],
    },
)


class ChannelContextTypeDef(TypedDict):
    webNotificationContext: NotRequired[WebNotificationContextTypeDef]


class CommunicationLimitsOutputTypeDef(TypedDict):
    communicationLimitsList: NotRequired[list[CommunicationLimitTypeDef]]


class CommunicationLimitsTypeDef(TypedDict):
    communicationLimitsList: NotRequired[Sequence[CommunicationLimitTypeDef]]


CreateCampaignResponseTypeDef = TypedDict(
    "CreateCampaignResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetCampaignStateResponseTypeDef(TypedDict):
    state: CampaignStateType
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class EmailChannelSubtypeConfigOutputTypeDef(TypedDict):
    outboundMode: EmailOutboundModeOutputTypeDef
    defaultOutboundConfig: EmailOutboundConfigTypeDef
    capacity: NotRequired[float]


class EmailChannelSubtypeConfigTypeDef(TypedDict):
    outboundMode: EmailOutboundModeTypeDef
    defaultOutboundConfig: EmailOutboundConfigTypeDef
    capacity: NotRequired[float]


class InstanceConfigTypeDef(TypedDict):
    connectInstanceId: str
    serviceLinkedRoleArn: str
    encryptionConfig: EncryptionConfigTypeDef


class StartInstanceOnboardingJobRequestTypeDef(TypedDict):
    connectInstanceId: str
    encryptionConfig: EncryptionConfigTypeDef


class SourceTypeDef(TypedDict):
    customerProfilesSegmentArn: NotRequired[str]
    eventTrigger: NotRequired[EventTriggerTypeDef]


class GetCampaignStateBatchResponseTypeDef(TypedDict):
    successfulRequests: list[SuccessfulCampaignStateResponseTypeDef]
    failedRequests: list[FailedCampaignStateResponseTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetInstanceOnboardingJobStatusResponseTypeDef(TypedDict):
    connectInstanceOnboardingJobStatus: InstanceOnboardingJobStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartInstanceOnboardingJobResponseTypeDef(TypedDict):
    connectInstanceOnboardingJobStatus: InstanceOnboardingJobStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


IntegrationConfigTypeDef = TypedDict(
    "IntegrationConfigTypeDef",
    {
        "customerProfiles": NotRequired[CustomerProfilesIntegrationConfigTypeDef],
        "qConnect": NotRequired[QConnectIntegrationConfigTypeDef],
        "lambda": NotRequired[LambdaIntegrationConfigTypeDef],
    },
)
IntegrationIdentifierTypeDef = TypedDict(
    "IntegrationIdentifierTypeDef",
    {
        "customerProfiles": NotRequired[CustomerProfilesIntegrationIdentifierTypeDef],
        "qConnect": NotRequired[QConnectIntegrationIdentifierTypeDef],
        "lambda": NotRequired[LambdaIntegrationIdentifierTypeDef],
    },
)
IntegrationSummaryTypeDef = TypedDict(
    "IntegrationSummaryTypeDef",
    {
        "customerProfiles": NotRequired[CustomerProfilesIntegrationSummaryTypeDef],
        "qConnect": NotRequired[QConnectIntegrationSummaryTypeDef],
        "lambda": NotRequired[LambdaIntegrationSummaryTypeDef],
    },
)


class ListConnectInstanceIntegrationsRequestPaginateTypeDef(TypedDict):
    connectInstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class OpenHoursOutputTypeDef(TypedDict):
    dailyHours: NotRequired[dict[DayOfWeekType, list[TimeRangeTypeDef]]]


class OpenHoursTypeDef(TypedDict):
    dailyHours: NotRequired[Mapping[DayOfWeekType, Sequence[TimeRangeTypeDef]]]


class ScheduleTypeDef(TypedDict):
    startTime: TimestampTypeDef
    endTime: TimestampTypeDef
    refreshFrequency: NotRequired[str]


class PreviewConfigOutputTypeDef(TypedDict):
    bandwidthAllocation: float
    timeoutConfig: TimeoutConfigTypeDef
    agentActions: NotRequired[list[Literal["DISCARD"]]]


class PreviewConfigTypeDef(TypedDict):
    bandwidthAllocation: float
    timeoutConfig: TimeoutConfigTypeDef
    agentActions: NotRequired[Sequence[Literal["DISCARD"]]]


class PutOutboundRequestBatchResponseTypeDef(TypedDict):
    successfulRequests: list[SuccessfulRequestTypeDef]
    failedRequests: list[FailedRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PutProfileOutboundRequestBatchResponseTypeDef(TypedDict):
    successfulRequests: list[SuccessfulProfileOutboundRequestTypeDef]
    failedRequests: list[FailedProfileOutboundRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class RestrictedPeriodsOutputTypeDef(TypedDict):
    restrictedPeriodList: NotRequired[list[RestrictedPeriodTypeDef]]


class RestrictedPeriodsTypeDef(TypedDict):
    restrictedPeriodList: NotRequired[Sequence[RestrictedPeriodTypeDef]]


class SmsChannelSubtypeConfigOutputTypeDef(TypedDict):
    outboundMode: SmsOutboundModeOutputTypeDef
    defaultOutboundConfig: SmsOutboundConfigTypeDef
    capacity: NotRequired[float]


class SmsChannelSubtypeConfigTypeDef(TypedDict):
    outboundMode: SmsOutboundModeTypeDef
    defaultOutboundConfig: SmsOutboundConfigTypeDef
    capacity: NotRequired[float]


class TaskChannelSubtypeConfigOutputTypeDef(TypedDict):
    outboundMode: TaskOutboundModeOutputTypeDef
    defaultOutboundConfig: TaskOutboundConfigTypeDef
    capacity: NotRequired[float]
    connectQueueId: NotRequired[str]


class TaskChannelSubtypeConfigTypeDef(TypedDict):
    outboundMode: TaskOutboundModeTypeDef
    defaultOutboundConfig: TaskOutboundConfigTypeDef
    capacity: NotRequired[float]
    connectQueueId: NotRequired[str]


class TaskChannelSubtypeParametersTypeDef(TypedDict):
    taskName: str
    taskDescription: NotRequired[str]
    contactFlowId: NotRequired[str]
    quickConnectId: NotRequired[str]
    taskTemplateId: NotRequired[str]
    attributes: NotRequired[Mapping[str, str]]
    references: NotRequired[Mapping[str, TaskReferenceTypeDef]]
    scheduledTime: NotRequired[TimestampTypeDef]
    previousContactId: NotRequired[str]
    relatedContactId: NotRequired[str]
    segmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueTypeDef]]


class WhatsAppChannelSubtypeConfigOutputTypeDef(TypedDict):
    outboundMode: WhatsAppOutboundModeOutputTypeDef
    defaultOutboundConfig: WhatsAppOutboundConfigTypeDef
    capacity: NotRequired[float]


class WhatsAppChannelSubtypeConfigTypeDef(TypedDict):
    outboundMode: WhatsAppOutboundModeTypeDef
    defaultOutboundConfig: WhatsAppOutboundConfigTypeDef
    capacity: NotRequired[float]


class PredictiveConfigOutputTypeDef(TypedDict):
    bandwidthAllocation: float
    pacingStrategies: NotRequired[list[PacingStrategyTypeDef]]


class PredictiveConfigTypeDef(TypedDict):
    bandwidthAllocation: float
    pacingStrategies: NotRequired[Sequence[PacingStrategyTypeDef]]


class ListCampaignsRequestPaginateTypeDef(TypedDict):
    filters: NotRequired[CampaignFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCampaignsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filters: NotRequired[CampaignFiltersTypeDef]


class ListCampaignsResponseTypeDef(TypedDict):
    campaignSummaryList: list[CampaignSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EventTriggerContextTypeDef(TypedDict):
    sourceEvent: NotRequired[str]
    channelContext: NotRequired[ChannelContextTypeDef]


class CommunicationLimitsConfigOutputTypeDef(TypedDict):
    allChannelSubtypes: NotRequired[CommunicationLimitsOutputTypeDef]
    instanceLimitsHandling: NotRequired[InstanceLimitsHandlingType]


class InstanceCommunicationLimitsConfigOutputTypeDef(TypedDict):
    allChannelSubtypes: NotRequired[CommunicationLimitsOutputTypeDef]


class CommunicationLimitsConfigTypeDef(TypedDict):
    allChannelSubtypes: NotRequired[CommunicationLimitsTypeDef]
    instanceLimitsHandling: NotRequired[InstanceLimitsHandlingType]


class InstanceCommunicationLimitsConfigTypeDef(TypedDict):
    allChannelSubtypes: NotRequired[CommunicationLimitsTypeDef]


class GetConnectInstanceConfigResponseTypeDef(TypedDict):
    connectInstanceConfig: InstanceConfigTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


UpdateCampaignSourceRequestTypeDef = TypedDict(
    "UpdateCampaignSourceRequestTypeDef",
    {
        "id": str,
        "source": SourceTypeDef,
    },
)


class PutConnectInstanceIntegrationRequestTypeDef(TypedDict):
    connectInstanceId: str
    integrationConfig: IntegrationConfigTypeDef


class DeleteConnectInstanceIntegrationRequestTypeDef(TypedDict):
    connectInstanceId: str
    integrationIdentifier: IntegrationIdentifierTypeDef


class ListConnectInstanceIntegrationsResponseTypeDef(TypedDict):
    integrationSummaryList: list[IntegrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ScheduleUnionTypeDef = Union[ScheduleTypeDef, ScheduleOutputTypeDef]


class TimeWindowOutputTypeDef(TypedDict):
    openHours: OpenHoursOutputTypeDef
    restrictedPeriods: NotRequired[RestrictedPeriodsOutputTypeDef]


class TimeWindowTypeDef(TypedDict):
    openHours: OpenHoursTypeDef
    restrictedPeriods: NotRequired[RestrictedPeriodsTypeDef]


class ChannelSubtypeParametersTypeDef(TypedDict):
    telephony: NotRequired[TelephonyChannelSubtypeParametersTypeDef]
    sms: NotRequired[SmsChannelSubtypeParametersTypeDef]
    email: NotRequired[EmailChannelSubtypeParametersTypeDef]
    whatsApp: NotRequired[WhatsAppChannelSubtypeParametersTypeDef]
    task: NotRequired[TaskChannelSubtypeParametersTypeDef]


class TelephonyOutboundModeOutputTypeDef(TypedDict):
    progressive: NotRequired[ProgressiveConfigTypeDef]
    predictive: NotRequired[PredictiveConfigOutputTypeDef]
    agentless: NotRequired[dict[str, Any]]
    preview: NotRequired[PreviewConfigOutputTypeDef]


class TelephonyOutboundModeTypeDef(TypedDict):
    progressive: NotRequired[ProgressiveConfigTypeDef]
    predictive: NotRequired[PredictiveConfigTypeDef]
    agentless: NotRequired[Mapping[str, Any]]
    preview: NotRequired[PreviewConfigTypeDef]


class ProfileOutboundRequestTypeDef(TypedDict):
    clientToken: str
    profileId: str
    expirationTime: NotRequired[TimestampTypeDef]
    eventTriggerContext: NotRequired[EventTriggerContextTypeDef]


class GetInstanceCommunicationLimitsResponseTypeDef(TypedDict):
    communicationLimitsConfig: InstanceCommunicationLimitsConfigOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CommunicationLimitsConfigUnionTypeDef = Union[
    CommunicationLimitsConfigTypeDef, CommunicationLimitsConfigOutputTypeDef
]
InstanceCommunicationLimitsConfigUnionTypeDef = Union[
    InstanceCommunicationLimitsConfigTypeDef, InstanceCommunicationLimitsConfigOutputTypeDef
]
UpdateCampaignScheduleRequestTypeDef = TypedDict(
    "UpdateCampaignScheduleRequestTypeDef",
    {
        "id": str,
        "schedule": ScheduleUnionTypeDef,
    },
)


class CommunicationTimeConfigOutputTypeDef(TypedDict):
    localTimeZoneConfig: LocalTimeZoneConfigOutputTypeDef
    telephony: NotRequired[TimeWindowOutputTypeDef]
    sms: NotRequired[TimeWindowOutputTypeDef]
    email: NotRequired[TimeWindowOutputTypeDef]
    whatsApp: NotRequired[TimeWindowOutputTypeDef]


class CommunicationTimeConfigTypeDef(TypedDict):
    localTimeZoneConfig: LocalTimeZoneConfigTypeDef
    telephony: NotRequired[TimeWindowTypeDef]
    sms: NotRequired[TimeWindowTypeDef]
    email: NotRequired[TimeWindowTypeDef]
    whatsApp: NotRequired[TimeWindowTypeDef]


class OutboundRequestTypeDef(TypedDict):
    clientToken: str
    expirationTime: TimestampTypeDef
    channelSubtypeParameters: ChannelSubtypeParametersTypeDef


class TelephonyChannelSubtypeConfigOutputTypeDef(TypedDict):
    outboundMode: TelephonyOutboundModeOutputTypeDef
    defaultOutboundConfig: TelephonyOutboundConfigTypeDef
    capacity: NotRequired[float]
    connectQueueId: NotRequired[str]


class TelephonyChannelSubtypeConfigTypeDef(TypedDict):
    outboundMode: TelephonyOutboundModeTypeDef
    defaultOutboundConfig: TelephonyOutboundConfigTypeDef
    capacity: NotRequired[float]
    connectQueueId: NotRequired[str]


PutProfileOutboundRequestBatchRequestTypeDef = TypedDict(
    "PutProfileOutboundRequestBatchRequestTypeDef",
    {
        "id": str,
        "profileOutboundRequests": Sequence[ProfileOutboundRequestTypeDef],
    },
)
UpdateCampaignCommunicationLimitsRequestTypeDef = TypedDict(
    "UpdateCampaignCommunicationLimitsRequestTypeDef",
    {
        "id": str,
        "communicationLimitsOverride": CommunicationLimitsConfigUnionTypeDef,
    },
)


class PutInstanceCommunicationLimitsRequestTypeDef(TypedDict):
    connectInstanceId: str
    communicationLimitsConfig: InstanceCommunicationLimitsConfigUnionTypeDef


CommunicationTimeConfigUnionTypeDef = Union[
    CommunicationTimeConfigTypeDef, CommunicationTimeConfigOutputTypeDef
]
PutOutboundRequestBatchRequestTypeDef = TypedDict(
    "PutOutboundRequestBatchRequestTypeDef",
    {
        "id": str,
        "outboundRequests": Sequence[OutboundRequestTypeDef],
    },
)


class ChannelSubtypeConfigOutputTypeDef(TypedDict):
    telephony: NotRequired[TelephonyChannelSubtypeConfigOutputTypeDef]
    sms: NotRequired[SmsChannelSubtypeConfigOutputTypeDef]
    email: NotRequired[EmailChannelSubtypeConfigOutputTypeDef]
    whatsApp: NotRequired[WhatsAppChannelSubtypeConfigOutputTypeDef]
    task: NotRequired[TaskChannelSubtypeConfigOutputTypeDef]


class ChannelSubtypeConfigTypeDef(TypedDict):
    telephony: NotRequired[TelephonyChannelSubtypeConfigTypeDef]
    sms: NotRequired[SmsChannelSubtypeConfigTypeDef]
    email: NotRequired[EmailChannelSubtypeConfigTypeDef]
    whatsApp: NotRequired[WhatsAppChannelSubtypeConfigTypeDef]
    task: NotRequired[TaskChannelSubtypeConfigTypeDef]


UpdateCampaignCommunicationTimeRequestTypeDef = TypedDict(
    "UpdateCampaignCommunicationTimeRequestTypeDef",
    {
        "id": str,
        "communicationTimeConfig": CommunicationTimeConfigUnionTypeDef,
    },
)
CampaignTypeDef = TypedDict(
    "CampaignTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "connectInstanceId": str,
        "channelSubtypeConfig": NotRequired[ChannelSubtypeConfigOutputTypeDef],
        "type": NotRequired[ExternalCampaignTypeType],
        "source": NotRequired[SourceTypeDef],
        "connectCampaignFlowArn": NotRequired[str],
        "schedule": NotRequired[ScheduleOutputTypeDef],
        "entryLimitsConfig": NotRequired[EntryLimitsConfigTypeDef],
        "communicationTimeConfig": NotRequired[CommunicationTimeConfigOutputTypeDef],
        "communicationLimitsOverride": NotRequired[CommunicationLimitsConfigOutputTypeDef],
        "lastModifiedTime": NotRequired[datetime],
        "tags": NotRequired[dict[str, str]],
    },
)
ChannelSubtypeConfigUnionTypeDef = Union[
    ChannelSubtypeConfigTypeDef, ChannelSubtypeConfigOutputTypeDef
]


class DescribeCampaignResponseTypeDef(TypedDict):
    campaign: CampaignTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CreateCampaignRequestTypeDef = TypedDict(
    "CreateCampaignRequestTypeDef",
    {
        "name": str,
        "connectInstanceId": str,
        "channelSubtypeConfig": NotRequired[ChannelSubtypeConfigUnionTypeDef],
        "type": NotRequired[ExternalCampaignTypeType],
        "source": NotRequired[SourceTypeDef],
        "connectCampaignFlowArn": NotRequired[str],
        "schedule": NotRequired[ScheduleUnionTypeDef],
        "entryLimitsConfig": NotRequired[EntryLimitsConfigTypeDef],
        "communicationTimeConfig": NotRequired[CommunicationTimeConfigUnionTypeDef],
        "communicationLimitsOverride": NotRequired[CommunicationLimitsConfigUnionTypeDef],
        "tags": NotRequired[Mapping[str, str]],
    },
)
UpdateCampaignChannelSubtypeConfigRequestTypeDef = TypedDict(
    "UpdateCampaignChannelSubtypeConfigRequestTypeDef",
    {
        "id": str,
        "channelSubtypeConfig": ChannelSubtypeConfigUnionTypeDef,
    },
)
