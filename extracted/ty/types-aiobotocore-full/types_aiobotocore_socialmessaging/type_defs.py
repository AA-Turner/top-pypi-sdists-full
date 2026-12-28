"""
Type annotations for socialmessaging service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_socialmessaging/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_socialmessaging.type_defs import WhatsAppSignupCallbackTypeDef

    data: WhatsAppSignupCallbackTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import MetaFlowCategoryType, RegistrationStatusType, WhatsAppDayOfWeekType

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AssociateWhatsAppBusinessAccountInputTypeDef",
    "AssociateWhatsAppBusinessAccountOutputTypeDef",
    "BlobTypeDef",
    "CreateWhatsAppDatasetInputTypeDef",
    "CreateWhatsAppDatasetOutputTypeDef",
    "CreateWhatsAppFlowInputTypeDef",
    "CreateWhatsAppFlowOutputTypeDef",
    "CreateWhatsAppMessageTemplateFromLibraryInputTypeDef",
    "CreateWhatsAppMessageTemplateFromLibraryOutputTypeDef",
    "CreateWhatsAppMessageTemplateInputTypeDef",
    "CreateWhatsAppMessageTemplateMediaInputTypeDef",
    "CreateWhatsAppMessageTemplateMediaOutputTypeDef",
    "CreateWhatsAppMessageTemplateOutputTypeDef",
    "DeleteWhatsAppFlowInputTypeDef",
    "DeleteWhatsAppMessageMediaInputTypeDef",
    "DeleteWhatsAppMessageMediaOutputTypeDef",
    "DeleteWhatsAppMessageTemplateInputTypeDef",
    "DeleteWhatsAppUsernameInputTypeDef",
    "DeprecateWhatsAppFlowInputTypeDef",
    "DisassociateWhatsAppBusinessAccountInputTypeDef",
    "GetLinkedWhatsAppBusinessAccountInputTypeDef",
    "GetLinkedWhatsAppBusinessAccountOutputTypeDef",
    "GetLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef",
    "GetLinkedWhatsAppBusinessAccountPhoneNumberOutputTypeDef",
    "GetWhatsAppBusinessPublicKeyInputTypeDef",
    "GetWhatsAppBusinessPublicKeyOutputTypeDef",
    "GetWhatsAppCallPermissionInputTypeDef",
    "GetWhatsAppCallPermissionOutputTypeDef",
    "GetWhatsAppFlowInputTypeDef",
    "GetWhatsAppFlowOutputTypeDef",
    "GetWhatsAppFlowPreviewInputTypeDef",
    "GetWhatsAppFlowPreviewOutputTypeDef",
    "GetWhatsAppMessageMediaInputTypeDef",
    "GetWhatsAppMessageMediaOutputTypeDef",
    "GetWhatsAppMessageTemplateInputTypeDef",
    "GetWhatsAppMessageTemplateOutputTypeDef",
    "LibraryTemplateBodyInputsTypeDef",
    "LibraryTemplateButtonInputTypeDef",
    "LibraryTemplateButtonListTypeDef",
    "LinkedWhatsAppBusinessAccountIdMetaDataTypeDef",
    "LinkedWhatsAppBusinessAccountSummaryTypeDef",
    "LinkedWhatsAppBusinessAccountTypeDef",
    "ListLinkedWhatsAppBusinessAccountsInputPaginateTypeDef",
    "ListLinkedWhatsAppBusinessAccountsInputTypeDef",
    "ListLinkedWhatsAppBusinessAccountsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListWhatsAppFlowAssetsInputPaginateTypeDef",
    "ListWhatsAppFlowAssetsInputTypeDef",
    "ListWhatsAppFlowAssetsOutputTypeDef",
    "ListWhatsAppFlowsInputPaginateTypeDef",
    "ListWhatsAppFlowsInputTypeDef",
    "ListWhatsAppFlowsOutputTypeDef",
    "ListWhatsAppMessageTemplatesInputPaginateTypeDef",
    "ListWhatsAppMessageTemplatesInputTypeDef",
    "ListWhatsAppMessageTemplatesOutputTypeDef",
    "ListWhatsAppTemplateLibraryInputPaginateTypeDef",
    "ListWhatsAppTemplateLibraryInputTypeDef",
    "ListWhatsAppTemplateLibraryOutputTypeDef",
    "ListWhatsAppUsernameSuggestionsInputTypeDef",
    "ListWhatsAppUsernameSuggestionsOutputTypeDef",
    "MetaFlowApplicationInfoTypeDef",
    "MetaFlowAssetTypeDef",
    "MetaFlowHealthEntityTypeDef",
    "MetaFlowHealthStatusTypeDef",
    "MetaFlowPreviewInfoTypeDef",
    "MetaFlowSummaryTypeDef",
    "MetaFlowWhatsAppBusinessAccountInfoTypeDef",
    "MetaLibraryTemplateDefinitionTypeDef",
    "MetaLibraryTemplateTypeDef",
    "PaginatorConfigTypeDef",
    "PostWhatsAppMessageMediaInputTypeDef",
    "PostWhatsAppMessageMediaOutputTypeDef",
    "PublishWhatsAppFlowInputTypeDef",
    "PutWhatsAppBusinessAccountEventDestinationsInputTypeDef",
    "PutWhatsAppBusinessPublicKeyInputTypeDef",
    "ResponseMetadataTypeDef",
    "S3FileTypeDef",
    "S3PresignedUrlTypeDef",
    "SendWhatsAppCallEventInputTypeDef",
    "SendWhatsAppCallEventOutputTypeDef",
    "SendWhatsAppConversionEventInputTypeDef",
    "SendWhatsAppConversionEventOutputTypeDef",
    "SendWhatsAppMessageInputTypeDef",
    "SendWhatsAppMessageOutputTypeDef",
    "TagResourceInputTypeDef",
    "TagResourceOutputTypeDef",
    "TagTypeDef",
    "TemplateSummaryTypeDef",
    "UntagResourceInputTypeDef",
    "UntagResourceOutputTypeDef",
    "UpdateLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef",
    "UpdateLinkedWhatsAppBusinessAccountPhoneNumberOutputTypeDef",
    "UpdateWhatsAppFlowAssetsInputTypeDef",
    "UpdateWhatsAppFlowAssetsOutputTypeDef",
    "UpdateWhatsAppFlowInputTypeDef",
    "UpdateWhatsAppMessageTemplateInputTypeDef",
    "UpdateWhatsAppUsernameInputTypeDef",
    "UpdateWhatsAppUsernameOutputTypeDef",
    "WabaPhoneNumberSetupFinalizationTypeDef",
    "WabaSetupFinalizationTypeDef",
    "WhatsAppBusinessAccountEventDestinationTypeDef",
    "WhatsAppCallHoursOutputTypeDef",
    "WhatsAppCallHoursTypeDef",
    "WhatsAppCallPermissionActionTypeDef",
    "WhatsAppCallPermissionLimitTypeDef",
    "WhatsAppCallPermissionTypeDef",
    "WhatsAppCallSettingsOutputTypeDef",
    "WhatsAppCallSettingsTypeDef",
    "WhatsAppCallSettingsUnionTypeDef",
    "WhatsAppHolidayScheduleEntryTypeDef",
    "WhatsAppPhoneNumberDetailTypeDef",
    "WhatsAppPhoneNumberSummaryTypeDef",
    "WhatsAppSetupFinalizationTypeDef",
    "WhatsAppSignupCallbackResultTypeDef",
    "WhatsAppSignupCallbackTypeDef",
    "WhatsAppTimeOfDayTypeDef",
    "WhatsAppWeeklyOperatingHoursEntryTypeDef",
)


class WhatsAppSignupCallbackTypeDef(TypedDict):
    accessToken: str
    callbackUrl: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]
CreateWhatsAppDatasetInputTypeDef = TypedDict(
    "CreateWhatsAppDatasetInputTypeDef",
    {
        "id": str,
    },
)


class S3FileTypeDef(TypedDict):
    bucketName: str
    key: str


DeleteWhatsAppFlowInputTypeDef = TypedDict(
    "DeleteWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowId": str,
    },
)


class DeleteWhatsAppMessageMediaInputTypeDef(TypedDict):
    mediaId: str
    originationPhoneNumberId: str


DeleteWhatsAppMessageTemplateInputTypeDef = TypedDict(
    "DeleteWhatsAppMessageTemplateInputTypeDef",
    {
        "id": str,
        "templateName": str,
        "metaTemplateId": NotRequired[str],
        "deleteAllLanguages": NotRequired[bool],
    },
)


class DeleteWhatsAppUsernameInputTypeDef(TypedDict):
    originationPhoneNumberId: str


DeprecateWhatsAppFlowInputTypeDef = TypedDict(
    "DeprecateWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowId": str,
    },
)
DisassociateWhatsAppBusinessAccountInputTypeDef = TypedDict(
    "DisassociateWhatsAppBusinessAccountInputTypeDef",
    {
        "id": str,
    },
)
GetLinkedWhatsAppBusinessAccountInputTypeDef = TypedDict(
    "GetLinkedWhatsAppBusinessAccountInputTypeDef",
    {
        "id": str,
    },
)
GetLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef = TypedDict(
    "GetLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef",
    {
        "id": str,
    },
)


class WhatsAppPhoneNumberDetailTypeDef(TypedDict):
    arn: str
    phoneNumber: str
    phoneNumberId: str
    metaPhoneNumberId: str
    displayPhoneNumberName: str
    displayPhoneNumber: str
    qualityRating: str
    dataLocalizationRegion: NotRequired[str]
    username: NotRequired[str]
    usernameStatus: NotRequired[str]


class GetWhatsAppBusinessPublicKeyInputTypeDef(TypedDict):
    originationPhoneNumberId: str


class GetWhatsAppCallPermissionInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    destinationPhoneNumber: NotRequired[str]
    endUserBsuid: NotRequired[str]


class WhatsAppCallPermissionTypeDef(TypedDict):
    status: str
    expirationTime: NotRequired[datetime]


GetWhatsAppFlowInputTypeDef = TypedDict(
    "GetWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowId": str,
    },
)
MetaFlowApplicationInfoTypeDef = TypedDict(
    "MetaFlowApplicationInfoTypeDef",
    {
        "name": str,
        "id": str,
        "link": NotRequired[str],
    },
)


class MetaFlowPreviewInfoTypeDef(TypedDict):
    previewUrl: str
    expiresAt: str


MetaFlowWhatsAppBusinessAccountInfoTypeDef = TypedDict(
    "MetaFlowWhatsAppBusinessAccountInfoTypeDef",
    {
        "id": str,
        "name": str,
        "currency": NotRequired[str],
        "timezoneId": NotRequired[str],
        "messageTemplateNamespace": NotRequired[str],
    },
)
GetWhatsAppFlowPreviewInputTypeDef = TypedDict(
    "GetWhatsAppFlowPreviewInputTypeDef",
    {
        "id": str,
        "flowId": str,
        "invalidate": NotRequired[bool],
    },
)


class S3PresignedUrlTypeDef(TypedDict):
    url: str
    headers: Mapping[str, str]


GetWhatsAppMessageTemplateInputTypeDef = TypedDict(
    "GetWhatsAppMessageTemplateInputTypeDef",
    {
        "id": str,
        "metaTemplateId": NotRequired[str],
        "templateName": NotRequired[str],
        "templateLanguageCode": NotRequired[str],
    },
)


class LibraryTemplateBodyInputsTypeDef(TypedDict):
    addContactNumber: NotRequired[bool]
    addLearnMoreLink: NotRequired[bool]
    addSecurityRecommendation: NotRequired[bool]
    addTrackPackageLink: NotRequired[bool]
    codeExpirationMinutes: NotRequired[int]


LibraryTemplateButtonInputTypeDef = TypedDict(
    "LibraryTemplateButtonInputTypeDef",
    {
        "type": NotRequired[str],
        "phoneNumber": NotRequired[str],
        "url": NotRequired[Mapping[str, str]],
        "otpType": NotRequired[str],
        "zeroTapTermsAccepted": NotRequired[bool],
        "supportedApps": NotRequired[Sequence[Mapping[str, str]]],
    },
)
LibraryTemplateButtonListTypeDef = TypedDict(
    "LibraryTemplateButtonListTypeDef",
    {
        "type": NotRequired[str],
        "text": NotRequired[str],
        "phoneNumber": NotRequired[str],
        "url": NotRequired[str],
        "otpType": NotRequired[str],
        "zeroTapTermsAccepted": NotRequired[bool],
        "supportedApps": NotRequired[list[dict[str, str]]],
    },
)


class WhatsAppBusinessAccountEventDestinationTypeDef(TypedDict):
    eventDestinationArn: str
    roleArn: NotRequired[str]


class WhatsAppPhoneNumberSummaryTypeDef(TypedDict):
    arn: str
    phoneNumber: str
    phoneNumberId: str
    metaPhoneNumberId: str
    displayPhoneNumberName: str
    displayPhoneNumber: str
    qualityRating: str
    dataLocalizationRegion: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListLinkedWhatsAppBusinessAccountsInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class TagTypeDef(TypedDict):
    key: str
    value: NotRequired[str]


ListWhatsAppFlowAssetsInputTypeDef = TypedDict(
    "ListWhatsAppFlowAssetsInputTypeDef",
    {
        "id": str,
        "flowId": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)


class MetaFlowAssetTypeDef(TypedDict):
    name: str
    assetType: str
    downloadUrl: str


ListWhatsAppFlowsInputTypeDef = TypedDict(
    "ListWhatsAppFlowsInputTypeDef",
    {
        "id": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)


class MetaFlowSummaryTypeDef(TypedDict):
    flowId: str
    flowName: str
    flowStatus: str
    flowCategories: list[MetaFlowCategoryType]
    validationErrors: list[str]


ListWhatsAppMessageTemplatesInputTypeDef = TypedDict(
    "ListWhatsAppMessageTemplatesInputTypeDef",
    {
        "id": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)


class TemplateSummaryTypeDef(TypedDict):
    templateName: NotRequired[str]
    metaTemplateId: NotRequired[str]
    templateStatus: NotRequired[str]
    templateQualityScore: NotRequired[str]
    templateLanguage: NotRequired[str]
    templateCategory: NotRequired[str]
    templateSource: NotRequired[str]
    correctCategory: NotRequired[str]


ListWhatsAppTemplateLibraryInputTypeDef = TypedDict(
    "ListWhatsAppTemplateLibraryInputTypeDef",
    {
        "id": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
        "filters": NotRequired[Mapping[str, str]],
    },
)


class ListWhatsAppUsernameSuggestionsInputTypeDef(TypedDict):
    originationPhoneNumberId: str


MetaFlowHealthEntityTypeDef = TypedDict(
    "MetaFlowHealthEntityTypeDef",
    {
        "entityType": str,
        "id": str,
        "canSendMessage": str,
    },
)
PublishWhatsAppFlowInputTypeDef = TypedDict(
    "PublishWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowId": str,
    },
)


class PutWhatsAppBusinessPublicKeyInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    businessPublicKey: NotRequired[str]
    kmsKeyArn: NotRequired[str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


UpdateWhatsAppFlowInputTypeDef = TypedDict(
    "UpdateWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowId": str,
        "flowName": NotRequired[str],
        "categories": NotRequired[Sequence[MetaFlowCategoryType]],
        "endpointUri": NotRequired[str],
        "metaAppId": NotRequired[str],
    },
)


class UpdateWhatsAppUsernameInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    username: str
    transferAction: NotRequired[str]


class WhatsAppCallPermissionLimitTypeDef(TypedDict):
    timePeriod: str
    maxAllowed: int
    currentUsage: int
    limitExpirationTime: NotRequired[datetime]


class WhatsAppTimeOfDayTypeDef(TypedDict):
    hours: int
    minutes: int


class CreateWhatsAppDatasetOutputTypeDef(TypedDict):
    datasetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWhatsAppFlowOutputTypeDef(TypedDict):
    flowId: str
    validationErrors: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWhatsAppMessageTemplateFromLibraryOutputTypeDef(TypedDict):
    metaTemplateId: str
    templateStatus: str
    category: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWhatsAppMessageTemplateMediaOutputTypeDef(TypedDict):
    metaHeaderHandle: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWhatsAppMessageTemplateOutputTypeDef(TypedDict):
    metaTemplateId: str
    templateStatus: str
    category: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteWhatsAppMessageMediaOutputTypeDef(TypedDict):
    success: bool
    ResponseMetadata: ResponseMetadataTypeDef


class GetWhatsAppBusinessPublicKeyOutputTypeDef(TypedDict):
    businessPublicKey: str
    businessPublicKeySignatureStatus: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetWhatsAppMessageMediaOutputTypeDef(TypedDict):
    mimeType: str
    fileSize: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetWhatsAppMessageTemplateOutputTypeDef(TypedDict):
    template: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListWhatsAppUsernameSuggestionsOutputTypeDef(TypedDict):
    metaUsernameSuggestions: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class PostWhatsAppMessageMediaOutputTypeDef(TypedDict):
    mediaId: str
    ResponseMetadata: ResponseMetadataTypeDef


class SendWhatsAppCallEventOutputTypeDef(TypedDict):
    callId: str
    ResponseMetadata: ResponseMetadataTypeDef


class SendWhatsAppConversionEventOutputTypeDef(TypedDict):
    requestId: str
    ResponseMetadata: ResponseMetadataTypeDef


class SendWhatsAppMessageOutputTypeDef(TypedDict):
    messageId: str
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceOutputTypeDef(TypedDict):
    statusCode: int
    ResponseMetadata: ResponseMetadataTypeDef


class UntagResourceOutputTypeDef(TypedDict):
    statusCode: int
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLinkedWhatsAppBusinessAccountPhoneNumberOutputTypeDef(TypedDict):
    phoneNumberId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateWhatsAppFlowAssetsOutputTypeDef(TypedDict):
    validationErrors: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateWhatsAppUsernameOutputTypeDef(TypedDict):
    status: str
    ResponseMetadata: ResponseMetadataTypeDef


CreateWhatsAppFlowInputTypeDef = TypedDict(
    "CreateWhatsAppFlowInputTypeDef",
    {
        "id": str,
        "flowName": str,
        "categories": Sequence[MetaFlowCategoryType],
        "flowJson": NotRequired[BlobTypeDef],
        "publish": NotRequired[bool],
        "cloneFlowId": NotRequired[str],
        "endpointUri": NotRequired[str],
    },
)
CreateWhatsAppMessageTemplateInputTypeDef = TypedDict(
    "CreateWhatsAppMessageTemplateInputTypeDef",
    {
        "templateDefinition": BlobTypeDef,
        "id": str,
    },
)


class SendWhatsAppCallEventInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    metaApiVersion: str
    callEvent: BlobTypeDef


SendWhatsAppConversionEventInputTypeDef = TypedDict(
    "SendWhatsAppConversionEventInputTypeDef",
    {
        "id": str,
        "datasetId": str,
        "eventData": BlobTypeDef,
    },
)


class SendWhatsAppMessageInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    message: BlobTypeDef
    metaApiVersion: str


UpdateWhatsAppFlowAssetsInputTypeDef = TypedDict(
    "UpdateWhatsAppFlowAssetsInputTypeDef",
    {
        "id": str,
        "flowId": str,
        "flowJson": BlobTypeDef,
    },
)
UpdateWhatsAppMessageTemplateInputTypeDef = TypedDict(
    "UpdateWhatsAppMessageTemplateInputTypeDef",
    {
        "id": str,
        "metaTemplateId": NotRequired[str],
        "templateName": NotRequired[str],
        "templateLanguageCode": NotRequired[str],
        "parameterFormat": NotRequired[str],
        "templateCategory": NotRequired[str],
        "templateComponents": NotRequired[BlobTypeDef],
        "ctaUrlLinkTrackingOptedOut": NotRequired[bool],
    },
)
CreateWhatsAppMessageTemplateMediaInputTypeDef = TypedDict(
    "CreateWhatsAppMessageTemplateMediaInputTypeDef",
    {
        "id": str,
        "sourceS3File": NotRequired[S3FileTypeDef],
    },
)


class LinkedWhatsAppBusinessAccountIdMetaDataTypeDef(TypedDict):
    accountName: NotRequired[str]
    registrationStatus: NotRequired[RegistrationStatusType]
    unregisteredWhatsAppPhoneNumbers: NotRequired[list[WhatsAppPhoneNumberDetailTypeDef]]
    wabaId: NotRequired[str]


class GetWhatsAppFlowPreviewOutputTypeDef(TypedDict):
    flowId: str
    preview: MetaFlowPreviewInfoTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetWhatsAppMessageMediaInputTypeDef(TypedDict):
    mediaId: str
    originationPhoneNumberId: str
    metadataOnly: NotRequired[bool]
    destinationS3PresignedUrl: NotRequired[S3PresignedUrlTypeDef]
    destinationS3File: NotRequired[S3FileTypeDef]


class PostWhatsAppMessageMediaInputTypeDef(TypedDict):
    originationPhoneNumberId: str
    sourceS3PresignedUrl: NotRequired[S3PresignedUrlTypeDef]
    sourceS3File: NotRequired[S3FileTypeDef]


class MetaLibraryTemplateTypeDef(TypedDict):
    templateName: str
    libraryTemplateName: str
    templateCategory: str
    templateLanguage: str
    libraryTemplateButtonInputs: NotRequired[Sequence[LibraryTemplateButtonInputTypeDef]]
    libraryTemplateBodyInputs: NotRequired[LibraryTemplateBodyInputsTypeDef]


class MetaLibraryTemplateDefinitionTypeDef(TypedDict):
    templateName: NotRequired[str]
    templateLanguage: NotRequired[str]
    templateCategory: NotRequired[str]
    templateTopic: NotRequired[str]
    templateUseCase: NotRequired[str]
    templateIndustry: NotRequired[list[str]]
    templateHeader: NotRequired[str]
    templateBody: NotRequired[str]
    templateButtons: NotRequired[list[LibraryTemplateButtonListTypeDef]]
    templateId: NotRequired[str]
    templateBodyExampleParams: NotRequired[list[str]]


LinkedWhatsAppBusinessAccountSummaryTypeDef = TypedDict(
    "LinkedWhatsAppBusinessAccountSummaryTypeDef",
    {
        "arn": str,
        "id": str,
        "wabaId": str,
        "registrationStatus": RegistrationStatusType,
        "linkDate": datetime,
        "wabaName": str,
        "eventDestinations": list[WhatsAppBusinessAccountEventDestinationTypeDef],
        "marketingMessagesOnboardingStatus": NotRequired[str],
        "directSendEnforcementStatus": NotRequired[str],
        "directSendEnforcementStatusExpiresAt": NotRequired[datetime],
        "datasetId": NotRequired[str],
    },
)
PutWhatsAppBusinessAccountEventDestinationsInputTypeDef = TypedDict(
    "PutWhatsAppBusinessAccountEventDestinationsInputTypeDef",
    {
        "id": str,
        "eventDestinations": Sequence[WhatsAppBusinessAccountEventDestinationTypeDef],
    },
)
LinkedWhatsAppBusinessAccountTypeDef = TypedDict(
    "LinkedWhatsAppBusinessAccountTypeDef",
    {
        "arn": str,
        "id": str,
        "wabaId": str,
        "registrationStatus": RegistrationStatusType,
        "linkDate": datetime,
        "wabaName": str,
        "eventDestinations": list[WhatsAppBusinessAccountEventDestinationTypeDef],
        "phoneNumbers": list[WhatsAppPhoneNumberSummaryTypeDef],
        "marketingMessagesOnboardingStatus": NotRequired[str],
        "directSendEnforcementStatus": NotRequired[str],
        "directSendEnforcementStatusExpiresAt": NotRequired[datetime],
        "datasetId": NotRequired[str],
    },
)


class ListLinkedWhatsAppBusinessAccountsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListWhatsAppFlowAssetsInputPaginateTypeDef = TypedDict(
    "ListWhatsAppFlowAssetsInputPaginateTypeDef",
    {
        "id": str,
        "flowId": str,
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListWhatsAppFlowsInputPaginateTypeDef = TypedDict(
    "ListWhatsAppFlowsInputPaginateTypeDef",
    {
        "id": str,
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListWhatsAppMessageTemplatesInputPaginateTypeDef = TypedDict(
    "ListWhatsAppMessageTemplatesInputPaginateTypeDef",
    {
        "id": str,
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListWhatsAppTemplateLibraryInputPaginateTypeDef = TypedDict(
    "ListWhatsAppTemplateLibraryInputPaginateTypeDef",
    {
        "id": str,
        "filters": NotRequired[Mapping[str, str]],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListTagsForResourceOutputTypeDef(TypedDict):
    statusCode: int
    tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Sequence[TagTypeDef]


WabaPhoneNumberSetupFinalizationTypeDef = TypedDict(
    "WabaPhoneNumberSetupFinalizationTypeDef",
    {
        "id": str,
        "twoFactorPin": str,
        "dataLocalizationRegion": NotRequired[str],
        "tags": NotRequired[Sequence[TagTypeDef]],
    },
)
WabaSetupFinalizationTypeDef = TypedDict(
    "WabaSetupFinalizationTypeDef",
    {
        "id": NotRequired[str],
        "eventDestinations": NotRequired[Sequence[WhatsAppBusinessAccountEventDestinationTypeDef]],
        "tags": NotRequired[Sequence[TagTypeDef]],
    },
)


class ListWhatsAppFlowAssetsOutputTypeDef(TypedDict):
    flowAssets: list[MetaFlowAssetTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListWhatsAppFlowsOutputTypeDef(TypedDict):
    flows: list[MetaFlowSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListWhatsAppMessageTemplatesOutputTypeDef(TypedDict):
    templates: list[TemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class MetaFlowHealthStatusTypeDef(TypedDict):
    canSendMessage: str
    entities: NotRequired[list[MetaFlowHealthEntityTypeDef]]


class WhatsAppCallPermissionActionTypeDef(TypedDict):
    actionName: str
    canPerformAction: bool
    limits: list[WhatsAppCallPermissionLimitTypeDef]


class WhatsAppHolidayScheduleEntryTypeDef(TypedDict):
    date: str
    startTime: WhatsAppTimeOfDayTypeDef
    endTime: WhatsAppTimeOfDayTypeDef


class WhatsAppWeeklyOperatingHoursEntryTypeDef(TypedDict):
    dayOfWeek: WhatsAppDayOfWeekType
    openTime: WhatsAppTimeOfDayTypeDef
    closeTime: WhatsAppTimeOfDayTypeDef


class WhatsAppSignupCallbackResultTypeDef(TypedDict):
    associateInProgressToken: NotRequired[str]
    linkedAccountsWithIncompleteSetup: NotRequired[
        dict[str, LinkedWhatsAppBusinessAccountIdMetaDataTypeDef]
    ]


CreateWhatsAppMessageTemplateFromLibraryInputTypeDef = TypedDict(
    "CreateWhatsAppMessageTemplateFromLibraryInputTypeDef",
    {
        "metaLibraryTemplate": MetaLibraryTemplateTypeDef,
        "id": str,
    },
)


class ListWhatsAppTemplateLibraryOutputTypeDef(TypedDict):
    metaLibraryTemplates: list[MetaLibraryTemplateDefinitionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListLinkedWhatsAppBusinessAccountsOutputTypeDef(TypedDict):
    linkedAccounts: list[LinkedWhatsAppBusinessAccountSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetLinkedWhatsAppBusinessAccountOutputTypeDef(TypedDict):
    account: LinkedWhatsAppBusinessAccountTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class WhatsAppSetupFinalizationTypeDef(TypedDict):
    associateInProgressToken: str
    phoneNumbers: Sequence[WabaPhoneNumberSetupFinalizationTypeDef]
    phoneNumberParent: NotRequired[str]
    waba: NotRequired[WabaSetupFinalizationTypeDef]


class GetWhatsAppFlowOutputTypeDef(TypedDict):
    flowId: str
    flowName: str
    flowStatus: str
    categories: list[MetaFlowCategoryType]
    validationErrors: list[str]
    jsonVersion: str
    dataApiVersion: str
    endpointUri: str
    preview: MetaFlowPreviewInfoTypeDef
    whatsAppBusinessAccount: MetaFlowWhatsAppBusinessAccountInfoTypeDef
    application: MetaFlowApplicationInfoTypeDef
    healthStatus: MetaFlowHealthStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetWhatsAppCallPermissionOutputTypeDef(TypedDict):
    permission: WhatsAppCallPermissionTypeDef
    actions: list[WhatsAppCallPermissionActionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class WhatsAppCallHoursOutputTypeDef(TypedDict):
    enabled: bool
    timezone: str
    weeklyOperatingHours: list[WhatsAppWeeklyOperatingHoursEntryTypeDef]
    holidaySchedule: NotRequired[list[WhatsAppHolidayScheduleEntryTypeDef]]


class WhatsAppCallHoursTypeDef(TypedDict):
    enabled: bool
    timezone: str
    weeklyOperatingHours: Sequence[WhatsAppWeeklyOperatingHoursEntryTypeDef]
    holidaySchedule: NotRequired[Sequence[WhatsAppHolidayScheduleEntryTypeDef]]


class AssociateWhatsAppBusinessAccountOutputTypeDef(TypedDict):
    signupCallbackResult: WhatsAppSignupCallbackResultTypeDef
    statusCode: int
    linkedWhatsAppBusinessAccountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateWhatsAppBusinessAccountInputTypeDef(TypedDict):
    signupCallback: NotRequired[WhatsAppSignupCallbackTypeDef]
    setupFinalization: NotRequired[WhatsAppSetupFinalizationTypeDef]


class WhatsAppCallSettingsOutputTypeDef(TypedDict):
    callEnabled: bool
    callHours: NotRequired[WhatsAppCallHoursOutputTypeDef]
    callIconVisibility: NotRequired[str]
    callbackPermissionStatus: NotRequired[str]


class WhatsAppCallSettingsTypeDef(TypedDict):
    callEnabled: bool
    callHours: NotRequired[WhatsAppCallHoursTypeDef]
    callIconVisibility: NotRequired[str]
    callbackPermissionStatus: NotRequired[str]


class GetLinkedWhatsAppBusinessAccountPhoneNumberOutputTypeDef(TypedDict):
    phoneNumber: WhatsAppPhoneNumberDetailTypeDef
    linkedWhatsAppBusinessAccountId: str
    callSettings: WhatsAppCallSettingsOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


WhatsAppCallSettingsUnionTypeDef = Union[
    WhatsAppCallSettingsTypeDef, WhatsAppCallSettingsOutputTypeDef
]
UpdateLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef = TypedDict(
    "UpdateLinkedWhatsAppBusinessAccountPhoneNumberInputTypeDef",
    {
        "id": str,
        "callSettings": WhatsAppCallSettingsUnionTypeDef,
    },
)
