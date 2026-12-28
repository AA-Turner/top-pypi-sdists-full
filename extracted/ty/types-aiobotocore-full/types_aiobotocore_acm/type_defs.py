"""
Type annotations for acm service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_acm.type_defs import AccountScopeOutputTypeDef

    data: AccountScopeOutputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import (
    AccountScopeModeType,
    AcmCertificateArnMatchType,
    AcmCertificateExportType,
    AcmCertificateKeyPairOriginType,
    AcmCertificateStatusType,
    AcmCertificateTypeType,
    AcmeAccountStatusType,
    AcmeContactType,
    AcmeDomainValidationFailureReasonType,
    AcmeDomainValidationStatusType,
    AcmeEndpointStatusType,
    AcmFailureReasonType,
    AcmMetadataCertificateExportType,
    AcmMetadataRevocationReasonType,
    AcmMetadataValidationMethodType,
    AcmRenewalEligibilityType,
    AcmRenewalStatusType,
    AcmRevocationReasonType,
    AcmUpdateStatusType,
    AcmValidationMethodType,
    CertificateExportType,
    CertificateHealthSeverityType,
    CertificateKeyPairOriginType,
    CertificateStatusType,
    CertificateTransparencyLoggingPreferenceType,
    CertificateTypeType,
    CertificateUsageType,
    ComparisonOperatorType,
    DomainMatchType,
    DomainScopeOptionType,
    DomainStatusType,
    ExtendedKeyUsageNameType,
    FailureReasonType,
    FindingReasonType,
    FindingRuleIdType,
    FindingSeverityType,
    InventoryAggregateStatusType,
    InventoryAggregateType,
    InventoryAssociationStatusType,
    InventoryCertificateTypeType,
    InventoryKeyAlgorithmType,
    InventoryNotificationDeliveryStatusCodeType,
    InventoryNotificationFrequencyType,
    InventorySortOrderType,
    InventoryStatusType,
    InventoryTierStatusType,
    InventoryTierType,
    InventoryUsageStatusType,
    IssuanceTypeType,
    KeyAlgorithmType,
    KeyUsageNameType,
    LifecycleManagementStatusType,
    PrivateCaCertificateAuthorityRelationshipType,
    PrivateCaCertificateAuthorityStatusType,
    PrivateCaCertificateAuthorityTypeType,
    PrivateCaCertificateAuthorityUsageModeType,
    PrivateCaCrlTypeType,
    PrivateCaKeyStorageSecurityStandardType,
    PrivateCaMetadataCertificateAuthorityStatusType,
    PrivateCaRevocationReasonType,
    PrivateCaS3ObjectAclType,
    ProvisioningStatusReasonCodeType,
    ProvisioningStatusType,
    PublicKeyAlgorithmType,
    RegionalScopeModeType,
    RelatedResourceTypeType,
    RenewalEligibilityType,
    RenewalStatusType,
    RevocationReasonType,
    RootHierarchyTypeType,
    SearchCertificatesSortByType,
    SearchCertificatesSortOrderType,
    SortFieldType,
    SortOrderType,
    TimeTypeType,
    TotalCountRelationType,
    UpdateStatusType,
    UsageTargetResourceTypeType,
    ValidationMethodType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccountScopeOutputTypeDef",
    "AccountScopeTypeDef",
    "AccountScopeUnionTypeDef",
    "AcmCertificateArnPredicateTypeDef",
    "AcmCertificateMetadataFilterTypeDef",
    "AcmCertificateMetadataTypeDef",
    "AcmCertificateOptionsTypeDef",
    "AcmMetadataCertificateOptionsTypeDef",
    "AcmMetadataCertificateTypeDef",
    "AcmRenewalSummaryTypeDef",
    "AcmUpdateSummaryTypeDef",
    "AcmeAccountSummaryTypeDef",
    "AcmeAccountTypeDef",
    "AcmeDomainValidationSummaryTypeDef",
    "AcmeDomainValidationTypeDef",
    "AcmeEndpointSummaryTypeDef",
    "AcmeEndpointTypeDef",
    "AcmeExternalAccountBindingSummaryTypeDef",
    "AcmeExternalAccountBindingTypeDef",
    "AddTagsToCertificateRequestTypeDef",
    "AgentAutomationDetailTypeDef",
    "AgentDiscoveryDetailTypeDef",
    "AgentUsageDetailTypeDef",
    "BlobTypeDef",
    "CertificateAuthorityOutputTypeDef",
    "CertificateAuthorityTypeDef",
    "CertificateAuthorityUnionTypeDef",
    "CertificateDetailTypeDef",
    "CertificateFilterStatementPaginatorTypeDef",
    "CertificateFilterStatementTypeDef",
    "CertificateFilterTypeDef",
    "CertificateMetadataTypeDef",
    "CertificateOptionsTypeDef",
    "CertificateSearchResultTypeDef",
    "CertificateSummaryTypeDef",
    "CommonNameFilterTypeDef",
    "CreateAcmeDomainValidationRequestTypeDef",
    "CreateAcmeDomainValidationResponseTypeDef",
    "CreateAcmeEndpointRequestTypeDef",
    "CreateAcmeEndpointResponseTypeDef",
    "CreateAcmeExternalAccountBindingRequestTypeDef",
    "CreateAcmeExternalAccountBindingResponseTypeDef",
    "CustomAttributeTypeDef",
    "DeleteAcmeDomainValidationRequestTypeDef",
    "DeleteAcmeEndpointRequestTypeDef",
    "DeleteAcmeExternalAccountBindingRequestTypeDef",
    "DeleteCertificateRequestTypeDef",
    "DeleteMemberCertificateAuthorityInputTypeDef",
    "DeleteMemberCertificateInputTypeDef",
    "DescribeAcmeAccountRequestTypeDef",
    "DescribeAcmeAccountResponseTypeDef",
    "DescribeAcmeDomainValidationRequestTypeDef",
    "DescribeAcmeDomainValidationRequestWaitExtraTypeDef",
    "DescribeAcmeDomainValidationRequestWaitTypeDef",
    "DescribeAcmeDomainValidationResponseTypeDef",
    "DescribeAcmeEndpointRequestTypeDef",
    "DescribeAcmeEndpointRequestWaitExtraTypeDef",
    "DescribeAcmeEndpointRequestWaitTypeDef",
    "DescribeAcmeEndpointResponseTypeDef",
    "DescribeAcmeExternalAccountBindingRequestTypeDef",
    "DescribeAcmeExternalAccountBindingResponseTypeDef",
    "DescribeCertificateRequestTypeDef",
    "DescribeCertificateRequestWaitTypeDef",
    "DescribeCertificateResponseTypeDef",
    "DistinguishedNameTypeDef",
    "DnsNameFilterTypeDef",
    "DnsPrevalidationDetailsTypeDef",
    "DnsPrevalidationOptionsTypeDef",
    "DnsValidationChallengeTypeDef",
    "DomainPredicateTypeDef",
    "DomainScopeTypeDef",
    "DomainValidationMethodUpdateSummaryTypeDef",
    "DomainValidationOptionTypeDef",
    "DomainValidationSummaryTypeDef",
    "DomainValidationTypeDef",
    "EmailValidationChallengeTypeDef",
    "EmptyResponseMetadataTypeDef",
    "ExpirationTypeDef",
    "ExpiryEventsConfigurationTypeDef",
    "ExportCertificateRequestTypeDef",
    "ExportCertificateResponseTypeDef",
    "ExtendedKeyUsageTypeDef",
    "FailureDetailsTypeDef",
    "FiltersTypeDef",
    "FindingCountsTypeDef",
    "FindingScopeTypeDef",
    "GeneralNameTypeDef",
    "GetAccountConfigurationResponseTypeDef",
    "GetAcmeExternalAccountBindingCredentialsRequestTypeDef",
    "GetAcmeExternalAccountBindingCredentialsResponseTypeDef",
    "GetCertificateRequestTypeDef",
    "GetCertificateResponseTypeDef",
    "GetInventoryConfigurationOutputTypeDef",
    "GetInventoryInsightsInputTypeDef",
    "GetInventoryInsightsOutputTypeDef",
    "HttpRedirectTypeDef",
    "ImportCertificateRequestTypeDef",
    "ImportCertificateResponseTypeDef",
    "InventoryAggregateGroupTypeDef",
    "InventoryAggregateRequestTypeDef",
    "InventoryAggregateResultTypeDef",
    "InventoryCertificateIdentityTypeDef",
    "InventoryCertificateTypeDef",
    "InventoryCertificateTypeGroupTypeDef",
    "InventoryConfigurationTypeDef",
    "InventoryExpiryNotificationTypeDef",
    "InventoryFilterPredicateTypeDef",
    "InventoryFilterStatementPaginatorTypeDef",
    "InventoryFilterStatementTypeDef",
    "InventoryFindingTypeDef",
    "InventoryHighestFindingSeverityOptionsTypeDef",
    "InventoryNotificationDeliveryStatusTypeDef",
    "InventoryRelatedResourceMetadataTypeDef",
    "InventoryRelatedResourceTypeDef",
    "InventoryTierConfigurationTypeDef",
    "InventoryTierScheduledChangeTypeDef",
    "InventoryTimeRangeTypeDef",
    "InventoryUsageTypeDef",
    "InventoryX509DetailsTypeDef",
    "KeyUsageTypeDef",
    "LifecycleManagementConfigurationTypeDef",
    "LifecycleManagementTypeDef",
    "ListAcmeAccountsRequestPaginateTypeDef",
    "ListAcmeAccountsRequestTypeDef",
    "ListAcmeAccountsResponseTypeDef",
    "ListAcmeDomainValidationsRequestPaginateTypeDef",
    "ListAcmeDomainValidationsRequestTypeDef",
    "ListAcmeDomainValidationsResponseTypeDef",
    "ListAcmeEndpointsRequestPaginateTypeDef",
    "ListAcmeEndpointsRequestTypeDef",
    "ListAcmeEndpointsResponseTypeDef",
    "ListAcmeExternalAccountBindingsRequestPaginateTypeDef",
    "ListAcmeExternalAccountBindingsRequestTypeDef",
    "ListAcmeExternalAccountBindingsResponseTypeDef",
    "ListCertificateDomainValidationsRequestPaginateTypeDef",
    "ListCertificateDomainValidationsRequestTypeDef",
    "ListCertificateDomainValidationsResponseTypeDef",
    "ListCertificatesRequestPaginateTypeDef",
    "ListCertificatesRequestTypeDef",
    "ListCertificatesResponseTypeDef",
    "ListInventoryFindingsInputPaginateTypeDef",
    "ListInventoryFindingsInputTypeDef",
    "ListInventoryFindingsOutputTypeDef",
    "ListInventoryRelatedResourcesInputPaginateTypeDef",
    "ListInventoryRelatedResourcesInputTypeDef",
    "ListInventoryRelatedResourcesOutputTypeDef",
    "ListInventoryUsagesInputPaginateTypeDef",
    "ListInventoryUsagesInputTypeDef",
    "ListInventoryUsagesOutputTypeDef",
    "ListTagsForCertificateRequestTypeDef",
    "ListTagsForCertificateResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "OtherNameTypeDef",
    "PaginatorConfigTypeDef",
    "PrevalidationDetailsTypeDef",
    "PrevalidationOptionsTypeDef",
    "PrivateCaCertificateAuthorityArnPredicateTypeDef",
    "PrivateCaCrlConfigurationTypeDef",
    "PrivateCaCrlDistributionPointExtensionConfigurationTypeDef",
    "PrivateCaMetadataCertificateAuthorityTypeDef",
    "PrivateCaOcspConfigurationTypeDef",
    "PrivateCaRevocationConfigurationTypeDef",
    "ProvisioningStatusReasonTypeDef",
    "PublicCertificateAuthorityOutputTypeDef",
    "PublicCertificateAuthorityTypeDef",
    "PutAccountConfigurationRequestTypeDef",
    "PutInventoryConfigurationInputTypeDef",
    "PutInventoryConfigurationOutputTypeDef",
    "RegionalScopeOutputTypeDef",
    "RegionalScopeTypeDef",
    "RegionalScopeUnionTypeDef",
    "RemoveTagsFromCertificateRequestTypeDef",
    "RenewCertificateRequestTypeDef",
    "RenewMemberCertificateInputTypeDef",
    "RenewalSummaryTypeDef",
    "RequestCertificateRequestTypeDef",
    "RequestCertificateResponseTypeDef",
    "ResendValidationEmailRequestTypeDef",
    "ResourceIdentifierTypeDef",
    "ResourceRecordTypeDef",
    "ResponseMetadataTypeDef",
    "RestoreMemberCertificateAuthorityInputTypeDef",
    "RevokeAcmeAccountRequestTypeDef",
    "RevokeAcmeExternalAccountBindingRequestTypeDef",
    "RevokeCertificateRequestTypeDef",
    "RevokeCertificateResponseTypeDef",
    "RevokeMemberCertificateInputTypeDef",
    "RevokeMemberCertificateOutputTypeDef",
    "RevokeMemberIssuedCertificateInputTypeDef",
    "SearchCertificatesRequestPaginateTypeDef",
    "SearchCertificatesRequestTypeDef",
    "SearchCertificatesResponseTypeDef",
    "SearchInventoryInputPaginateTypeDef",
    "SearchInventoryInputTypeDef",
    "SearchInventoryOutputTypeDef",
    "SeriesFindingContextTypeDef",
    "SubjectAlternativeNameFilterTypeDef",
    "SubjectFilterTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TimestampRangeTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAcmeDomainValidationRequestTypeDef",
    "UpdateAcmeEndpointRequestTypeDef",
    "UpdateCertificateOptionsRequestTypeDef",
    "UpdateMemberCertificateAuthorityInputTypeDef",
    "UpdateMemberCertificateOptionsInputTypeDef",
    "UpdateSummaryTypeDef",
    "UsageTargetTypeDef",
    "ValidationChallengeTypeDef",
    "ValidationConfigurationTypeDef",
    "ValidityWindowTypeDef",
    "WaiterConfigTypeDef",
    "X509AttributeFilterTypeDef",
    "X509AttributesTypeDef",
)


class AccountScopeOutputTypeDef(TypedDict):
    Mode: AccountScopeModeType
    OrganizationalUnitIds: NotRequired[list[str]]
    AccountIds: NotRequired[list[str]]


class AccountScopeTypeDef(TypedDict):
    Mode: AccountScopeModeType
    OrganizationalUnitIds: NotRequired[Sequence[str]]
    AccountIds: NotRequired[Sequence[str]]


AcmCertificateArnPredicateTypeDef = TypedDict(
    "AcmCertificateArnPredicateTypeDef",
    {
        "Value": str,
        "Match": AcmCertificateArnMatchType,
    },
)
AcmCertificateMetadataFilterTypeDef = TypedDict(
    "AcmCertificateMetadataFilterTypeDef",
    {
        "Status": NotRequired[CertificateStatusType],
        "RenewalStatus": NotRequired[RenewalStatusType],
        "Type": NotRequired[CertificateTypeType],
        "InUse": NotRequired[bool],
        "Exported": NotRequired[bool],
        "ExportOption": NotRequired[CertificateExportType],
        "ManagedBy": NotRequired[Literal["CLOUDFRONT"]],
        "ValidationMethod": NotRequired[ValidationMethodType],
        "CertificateKeyPairOrigin": NotRequired[CertificateKeyPairOriginType],
        "AcmeEndpointArn": NotRequired[str],
        "AcmeAccountId": NotRequired[str],
        "RootHierarchyType": NotRequired[RootHierarchyTypeType],
    },
)
AcmCertificateMetadataTypeDef = TypedDict(
    "AcmCertificateMetadataTypeDef",
    {
        "CreatedAt": NotRequired[datetime],
        "Exported": NotRequired[bool],
        "ImportedAt": NotRequired[datetime],
        "InUse": NotRequired[bool],
        "IssuedAt": NotRequired[datetime],
        "RenewalEligibility": NotRequired[RenewalEligibilityType],
        "RevokedAt": NotRequired[datetime],
        "Status": NotRequired[CertificateStatusType],
        "RenewalStatus": NotRequired[RenewalStatusType],
        "Type": NotRequired[CertificateTypeType],
        "ExportOption": NotRequired[CertificateExportType],
        "ManagedBy": NotRequired[Literal["CLOUDFRONT"]],
        "ValidationMethod": NotRequired[ValidationMethodType],
        "CertificateKeyPairOrigin": NotRequired[CertificateKeyPairOriginType],
        "AcmeEndpointArn": NotRequired[str],
        "AcmeAccountId": NotRequired[str],
        "CertificateUsage": NotRequired[CertificateUsageType],
        "RootHierarchyType": NotRequired[RootHierarchyTypeType],
    },
)


class AcmCertificateOptionsTypeDef(TypedDict):
    Export: NotRequired[AcmCertificateExportType]
    ValidationMethod: NotRequired[AcmValidationMethodType]


class AcmMetadataCertificateOptionsTypeDef(TypedDict):
    Export: NotRequired[AcmMetadataCertificateExportType]
    ValidationMethod: NotRequired[AcmMetadataValidationMethodType]


class AcmRenewalSummaryTypeDef(TypedDict):
    RenewalStatus: AcmRenewalStatusType
    UpdatedAt: datetime
    RenewalStatusReason: NotRequired[AcmFailureReasonType]


AcmUpdateSummaryTypeDef = TypedDict(
    "AcmUpdateSummaryTypeDef",
    {
        "Status": NotRequired[AcmUpdateStatusType],
        "Type": NotRequired[Literal["DOMAIN_VALIDATION_METHOD"]],
        "RequestedAt": NotRequired[datetime],
        "UpdatedAt": NotRequired[datetime],
    },
)


class AcmeAccountSummaryTypeDef(TypedDict):
    AccountUrl: NotRequired[str]
    PublicKeyThumbprint: NotRequired[str]
    Status: NotRequired[AcmeAccountStatusType]
    CreatedAt: NotRequired[datetime]
    AcmeExternalAccountBindingArn: NotRequired[str]
    Contacts: NotRequired[list[str]]


class AcmeAccountTypeDef(TypedDict):
    AccountUrl: NotRequired[str]
    PublicKeyThumbprint: NotRequired[str]
    Status: NotRequired[AcmeAccountStatusType]
    CreatedAt: NotRequired[datetime]
    AcmeExternalAccountBindingArn: NotRequired[str]
    Contacts: NotRequired[list[str]]


class FailureDetailsTypeDef(TypedDict):
    Reason: NotRequired[AcmeDomainValidationFailureReasonType]
    Message: NotRequired[str]


class TagTypeDef(TypedDict):
    Key: str
    Value: NotRequired[str]


class AcmeExternalAccountBindingSummaryTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: NotRequired[str]
    AcmeEndpointArn: NotRequired[str]
    RoleArn: NotRequired[str]
    ExpiresAt: NotRequired[datetime]
    RevokedAt: NotRequired[datetime]
    LastUsedAt: NotRequired[datetime]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class AcmeExternalAccountBindingTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: NotRequired[str]
    AcmeEndpointArn: NotRequired[str]
    RoleArn: NotRequired[str]
    ExpiresAt: NotRequired[datetime]
    RevokedAt: NotRequired[datetime]
    LastUsedAt: NotRequired[datetime]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class AgentAutomationDetailTypeDef(TypedDict):
    CertificateArn: str


class AgentDiscoveryDetailTypeDef(TypedDict):
    Port: int
    ServerName: NotRequired[str]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class PublicCertificateAuthorityOutputTypeDef(TypedDict):
    AllowedKeyAlgorithms: NotRequired[list[PublicKeyAlgorithmType]]


class PublicCertificateAuthorityTypeDef(TypedDict):
    AllowedKeyAlgorithms: NotRequired[Sequence[PublicKeyAlgorithmType]]


class CertificateOptionsTypeDef(TypedDict):
    CertificateTransparencyLoggingPreference: NotRequired[
        CertificateTransparencyLoggingPreferenceType
    ]
    Export: NotRequired[CertificateExportType]
    ValidationMethod: NotRequired[ValidationMethodType]


class ExtendedKeyUsageTypeDef(TypedDict):
    Name: NotRequired[ExtendedKeyUsageNameType]
    OID: NotRequired[str]


class KeyUsageTypeDef(TypedDict):
    Name: NotRequired[KeyUsageNameType]


CertificateSummaryTypeDef = TypedDict(
    "CertificateSummaryTypeDef",
    {
        "CertificateArn": NotRequired[str],
        "DomainName": NotRequired[str],
        "SubjectAlternativeNameSummaries": NotRequired[list[str]],
        "HasAdditionalSubjectAlternativeNames": NotRequired[bool],
        "Status": NotRequired[CertificateStatusType],
        "Type": NotRequired[CertificateTypeType],
        "KeyAlgorithm": NotRequired[KeyAlgorithmType],
        "KeyUsages": NotRequired[list[KeyUsageNameType]],
        "ExtendedKeyUsages": NotRequired[list[ExtendedKeyUsageNameType]],
        "ExportOption": NotRequired[CertificateExportType],
        "InUse": NotRequired[bool],
        "Exported": NotRequired[bool],
        "RenewalEligibility": NotRequired[RenewalEligibilityType],
        "NotBefore": NotRequired[datetime],
        "NotAfter": NotRequired[datetime],
        "CreatedAt": NotRequired[datetime],
        "IssuedAt": NotRequired[datetime],
        "ImportedAt": NotRequired[datetime],
        "RevokedAt": NotRequired[datetime],
        "ManagedBy": NotRequired[Literal["CLOUDFRONT"]],
        "CertificateKeyPairOrigin": NotRequired[CertificateKeyPairOriginType],
        "CertificateUsage": NotRequired[CertificateUsageType],
        "RootHierarchyType": NotRequired[RootHierarchyTypeType],
    },
)


class CommonNameFilterTypeDef(TypedDict):
    Value: str
    ComparisonOperator: ComparisonOperatorType


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


ExpirationTypeDef = TypedDict(
    "ExpirationTypeDef",
    {
        "Value": int,
        "Type": TimeTypeType,
    },
)


class CustomAttributeTypeDef(TypedDict):
    ObjectIdentifier: NotRequired[str]
    Value: NotRequired[str]


class DeleteAcmeDomainValidationRequestTypeDef(TypedDict):
    AcmeDomainValidationArn: str


class DeleteAcmeEndpointRequestTypeDef(TypedDict):
    AcmeEndpointArn: str


class DeleteAcmeExternalAccountBindingRequestTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: str


class DeleteCertificateRequestTypeDef(TypedDict):
    CertificateArn: str


class DeleteMemberCertificateAuthorityInputTypeDef(TypedDict):
    CertificateAuthorityArn: str
    PermanentDeletionTimeInDays: NotRequired[int]


class DeleteMemberCertificateInputTypeDef(TypedDict):
    CertificateArn: str


class DescribeAcmeAccountRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    AccountUrl: str


class DescribeAcmeDomainValidationRequestTypeDef(TypedDict):
    AcmeDomainValidationArn: str


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class DescribeAcmeEndpointRequestTypeDef(TypedDict):
    AcmeEndpointArn: str


class DescribeAcmeExternalAccountBindingRequestTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: str


class DescribeCertificateRequestTypeDef(TypedDict):
    CertificateArn: str


class DnsNameFilterTypeDef(TypedDict):
    Value: str
    ComparisonOperator: ComparisonOperatorType


class DomainScopeTypeDef(TypedDict):
    ExactDomain: NotRequired[DomainScopeOptionType]
    Subdomains: NotRequired[DomainScopeOptionType]
    Wildcards: NotRequired[DomainScopeOptionType]


ResourceRecordTypeDef = TypedDict(
    "ResourceRecordTypeDef",
    {
        "Name": str,
        "Type": Literal["CNAME"],
        "Value": str,
    },
)
DomainPredicateTypeDef = TypedDict(
    "DomainPredicateTypeDef",
    {
        "Value": str,
        "Match": DomainMatchType,
    },
)


class DomainValidationMethodUpdateSummaryTypeDef(TypedDict):
    From: NotRequired[ValidationMethodType]
    To: NotRequired[ValidationMethodType]


class DomainValidationOptionTypeDef(TypedDict):
    DomainName: str
    ValidationDomain: str


class HttpRedirectTypeDef(TypedDict):
    RedirectFrom: NotRequired[str]
    RedirectTo: NotRequired[str]


class EmailValidationChallengeTypeDef(TypedDict):
    ValidationEmails: NotRequired[list[str]]
    ValidationDomain: NotRequired[str]


class ExpiryEventsConfigurationTypeDef(TypedDict):
    DaysBeforeExpiry: NotRequired[int]


class FiltersTypeDef(TypedDict):
    extendedKeyUsage: NotRequired[Sequence[ExtendedKeyUsageNameType]]
    keyUsage: NotRequired[Sequence[KeyUsageNameType]]
    keyTypes: NotRequired[Sequence[KeyAlgorithmType]]
    exportOption: NotRequired[CertificateExportType]
    managedBy: NotRequired[Literal["CLOUDFRONT"]]


class FindingCountsTypeDef(TypedDict):
    Critical: int
    High: int
    Medium: int
    Low: int
    Informational: int


class SeriesFindingContextTypeDef(TypedDict):
    CertificateArn: str
    AccountId: str
    Region: str


class OtherNameTypeDef(TypedDict):
    ObjectIdentifier: NotRequired[str]
    Value: NotRequired[str]


class GetAcmeExternalAccountBindingCredentialsRequestTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: str


class GetCertificateRequestTypeDef(TypedDict):
    CertificateArn: str


class InventoryAggregateGroupTypeDef(TypedDict):
    Count: int
    Value: NotRequired[str]
    MinDays: NotRequired[int]
    MaxDays: NotRequired[int]


class InventoryHighestFindingSeverityOptionsTypeDef(TypedDict):
    GroupBy: NotRequired[Literal["CERTIFICATE_TYPE"]]


class InventoryCertificateIdentityTypeDef(TypedDict):
    Identifiers: list[str]
    Subject: NotRequired[str]
    HasAdditionalIdentifiers: NotRequired[bool]


class InventoryX509DetailsTypeDef(TypedDict):
    Issuer: str
    SerialNumber: str
    NotBefore: datetime
    NotAfter: datetime
    SubjectAlternativeNames: list[str]
    KeyAlgorithm: InventoryKeyAlgorithmType
    IssuanceType: IssuanceTypeType
    SignatureAlgorithm: NotRequired[str]
    KeySizeBits: NotRequired[int]


class ValidityWindowTypeDef(TypedDict):
    NotBefore: datetime
    NotAfter: datetime


class InventoryExpiryNotificationTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    Channel: NotRequired[Literal["SNS"]]
    TopicArn: NotRequired[str]
    LeadTimeDays: NotRequired[int]
    Frequency: NotRequired[InventoryNotificationFrequencyType]


class InventoryNotificationDeliveryStatusTypeDef(TypedDict):
    Status: InventoryNotificationDeliveryStatusCodeType
    UpdatedAt: NotRequired[datetime]
    Message: NotRequired[str]


class ProvisioningStatusReasonTypeDef(TypedDict):
    Code: ProvisioningStatusReasonCodeType
    Message: NotRequired[str]


class RegionalScopeOutputTypeDef(TypedDict):
    Mode: RegionalScopeModeType
    Regions: NotRequired[list[str]]


class PrivateCaCertificateAuthorityArnPredicateTypeDef(TypedDict):
    Value: str
    Relationship: PrivateCaCertificateAuthorityRelationshipType


PrivateCaMetadataCertificateAuthorityTypeDef = TypedDict(
    "PrivateCaMetadataCertificateAuthorityTypeDef",
    {
        "UpdatedAt": datetime,
        "Status": NotRequired[PrivateCaMetadataCertificateAuthorityStatusType],
        "Type": NotRequired[PrivateCaCertificateAuthorityTypeType],
        "UsageMode": NotRequired[PrivateCaCertificateAuthorityUsageModeType],
        "KeyStorageSecurityStandard": NotRequired[PrivateCaKeyStorageSecurityStandardType],
        "Serial": NotRequired[str],
        "NotBefore": NotRequired[datetime],
        "NotAfter": NotRequired[datetime],
        "CreatedAt": NotRequired[datetime],
        "LastStateChangeAt": NotRequired[datetime],
        "RestorableUntil": NotRequired[datetime],
    },
)


class InventoryTierScheduledChangeTypeDef(TypedDict):
    EffectiveAt: datetime
    Tier: NotRequired[InventoryTierType]


TimestampTypeDef = Union[datetime, str]


class LifecycleManagementTypeDef(TypedDict):
    Status: LifecycleManagementStatusType


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAcmeAccountsRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAcmeDomainValidationsRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAcmeEndpointsRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAcmeExternalAccountBindingsRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListCertificateDomainValidationsRequestTypeDef(TypedDict):
    CertificateArn: str
    NextToken: NotRequired[str]
    MaxItems: NotRequired[int]


class ListInventoryFindingsInputTypeDef(TypedDict):
    CertificateIdentifier: str
    Severity: NotRequired[FindingSeverityType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInventoryRelatedResourcesInputTypeDef(TypedDict):
    CertificateIdentifier: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInventoryUsagesInputTypeDef(TypedDict):
    CertificateIdentifier: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTagsForCertificateRequestTypeDef(TypedDict):
    CertificateArn: str


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class PrivateCaCrlDistributionPointExtensionConfigurationTypeDef(TypedDict):
    OmitExtension: bool


class PrivateCaOcspConfigurationTypeDef(TypedDict):
    Enabled: bool
    OcspCustomCname: NotRequired[str]


class RegionalScopeTypeDef(TypedDict):
    Mode: RegionalScopeModeType
    Regions: NotRequired[Sequence[str]]


class RenewCertificateRequestTypeDef(TypedDict):
    CertificateArn: str


class RenewMemberCertificateInputTypeDef(TypedDict):
    CertificateArn: str


class ResendValidationEmailRequestTypeDef(TypedDict):
    CertificateArn: str
    Domain: str
    ValidationDomain: str


class ResourceIdentifierTypeDef(TypedDict):
    ResourceType: UsageTargetResourceTypeType
    Value: str


class RestoreMemberCertificateAuthorityInputTypeDef(TypedDict):
    CertificateAuthorityArn: str


class RevokeAcmeAccountRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    AccountUrl: str


class RevokeAcmeExternalAccountBindingRequestTypeDef(TypedDict):
    AcmeExternalAccountBindingArn: str


class RevokeCertificateRequestTypeDef(TypedDict):
    CertificateArn: str
    RevocationReason: RevocationReasonType


class RevokeMemberCertificateInputTypeDef(TypedDict):
    CertificateArn: str
    RevocationReason: AcmRevocationReasonType


class RevokeMemberIssuedCertificateInputTypeDef(TypedDict):
    CertificateAuthorityArn: str
    CertificateSerial: str
    RevocationReason: PrivateCaRevocationReasonType


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


AccountScopeUnionTypeDef = Union[AccountScopeTypeDef, AccountScopeOutputTypeDef]


class CertificateMetadataTypeDef(TypedDict):
    AcmCertificateMetadata: NotRequired[AcmCertificateMetadataTypeDef]


class UpdateMemberCertificateOptionsInputTypeDef(TypedDict):
    CertificateArn: str
    Options: AcmCertificateOptionsTypeDef


AcmMetadataCertificateTypeDef = TypedDict(
    "AcmMetadataCertificateTypeDef",
    {
        "UpdatedAt": datetime,
        "DomainName": NotRequired[str],
        "Serial": NotRequired[str],
        "NotAfter": NotRequired[datetime],
        "Status": NotRequired[AcmCertificateStatusType],
        "Type": NotRequired[AcmCertificateTypeType],
        "InUseByCount": NotRequired[int],
        "RenewalEligibility": NotRequired[AcmRenewalEligibilityType],
        "RenewalSummary": NotRequired[AcmRenewalSummaryTypeDef],
        "Options": NotRequired[AcmMetadataCertificateOptionsTypeDef],
        "UpdateSummary": NotRequired[AcmUpdateSummaryTypeDef],
        "CertificateKeyPairOrigin": NotRequired[AcmCertificateKeyPairOriginType],
        "ManagedBy": NotRequired[Literal["CLOUDFRONT"]],
        "CreatedAt": NotRequired[datetime],
        "IssuedAt": NotRequired[datetime],
        "ImportedAt": NotRequired[datetime],
        "RevokedAt": NotRequired[datetime],
        "RevocationReason": NotRequired[AcmMetadataRevocationReasonType],
        "CertificateAuthorityArn": NotRequired[str],
        "AcmeEndpointArn": NotRequired[str],
        "AcmeAccountId": NotRequired[str],
    },
)


class AddTagsToCertificateRequestTypeDef(TypedDict):
    CertificateArn: str
    Tags: Sequence[TagTypeDef]


class RemoveTagsFromCertificateRequestTypeDef(TypedDict):
    CertificateArn: str
    Tags: Sequence[TagTypeDef]


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Sequence[TagTypeDef]


class AgentUsageDetailTypeDef(TypedDict):
    Discovery: NotRequired[AgentDiscoveryDetailTypeDef]
    Automation: NotRequired[AgentAutomationDetailTypeDef]


class ExportCertificateRequestTypeDef(TypedDict):
    CertificateArn: str
    Passphrase: BlobTypeDef


class ImportCertificateRequestTypeDef(TypedDict):
    Certificate: BlobTypeDef
    PrivateKey: BlobTypeDef
    CertificateArn: NotRequired[str]
    CertificateChain: NotRequired[BlobTypeDef]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CertificateAuthorityOutputTypeDef(TypedDict):
    PublicCertificateAuthority: NotRequired[PublicCertificateAuthorityOutputTypeDef]


class CertificateAuthorityTypeDef(TypedDict):
    PublicCertificateAuthority: NotRequired[PublicCertificateAuthorityTypeDef]


class UpdateCertificateOptionsRequestTypeDef(TypedDict):
    CertificateArn: str
    Options: CertificateOptionsTypeDef


class SubjectFilterTypeDef(TypedDict):
    CommonName: NotRequired[CommonNameFilterTypeDef]


class CreateAcmeDomainValidationResponseTypeDef(TypedDict):
    AcmeDomainValidationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAcmeEndpointResponseTypeDef(TypedDict):
    AcmeEndpointArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAcmeExternalAccountBindingResponseTypeDef(TypedDict):
    ExternalAccountBinding: AcmeExternalAccountBindingTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeAcmeAccountResponseTypeDef(TypedDict):
    AcmeAccount: AcmeAccountTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeAcmeExternalAccountBindingResponseTypeDef(TypedDict):
    ExternalAccountBinding: AcmeExternalAccountBindingTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class ExportCertificateResponseTypeDef(TypedDict):
    Certificate: str
    CertificateChain: str
    PrivateKey: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAcmeExternalAccountBindingCredentialsResponseTypeDef(TypedDict):
    KeyId: str
    MacKey: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetCertificateResponseTypeDef(TypedDict):
    Certificate: str
    CertificateChain: str
    ResponseMetadata: ResponseMetadataTypeDef


class ImportCertificateResponseTypeDef(TypedDict):
    CertificateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListAcmeAccountsResponseTypeDef(TypedDict):
    AcmeAccounts: list[AcmeAccountSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAcmeExternalAccountBindingsResponseTypeDef(TypedDict):
    ExternalAccountBindings: list[AcmeExternalAccountBindingSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCertificatesResponseTypeDef(TypedDict):
    CertificateSummaryList: list[CertificateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForCertificateResponseTypeDef(TypedDict):
    Tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    Tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class RequestCertificateResponseTypeDef(TypedDict):
    CertificateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class RevokeCertificateResponseTypeDef(TypedDict):
    CertificateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class RevokeMemberCertificateOutputTypeDef(TypedDict):
    CertificateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAcmeExternalAccountBindingRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    RoleArn: str
    IdempotencyToken: NotRequired[str]
    Expiration: NotRequired[ExpirationTypeDef]
    Tags: NotRequired[Sequence[TagTypeDef]]


class DistinguishedNameTypeDef(TypedDict):
    CommonName: NotRequired[str]
    DomainComponents: NotRequired[list[str]]
    Country: NotRequired[str]
    CustomAttributes: NotRequired[list[CustomAttributeTypeDef]]
    DistinguishedNameQualifier: NotRequired[str]
    GenerationQualifier: NotRequired[str]
    GivenName: NotRequired[str]
    Initials: NotRequired[str]
    Locality: NotRequired[str]
    Organization: NotRequired[str]
    OrganizationalUnit: NotRequired[str]
    Pseudonym: NotRequired[str]
    SerialNumber: NotRequired[str]
    State: NotRequired[str]
    Surname: NotRequired[str]
    Title: NotRequired[str]


class DescribeAcmeDomainValidationRequestWaitExtraTypeDef(TypedDict):
    AcmeDomainValidationArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeAcmeDomainValidationRequestWaitTypeDef(TypedDict):
    AcmeDomainValidationArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeAcmeEndpointRequestWaitExtraTypeDef(TypedDict):
    AcmeEndpointArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeAcmeEndpointRequestWaitTypeDef(TypedDict):
    AcmeEndpointArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeCertificateRequestWaitTypeDef(TypedDict):
    CertificateArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class SubjectAlternativeNameFilterTypeDef(TypedDict):
    DnsName: NotRequired[DnsNameFilterTypeDef]


class DnsPrevalidationOptionsTypeDef(TypedDict):
    DomainScope: NotRequired[DomainScopeTypeDef]
    HostedZoneId: NotRequired[str]


class DnsPrevalidationDetailsTypeDef(TypedDict):
    DomainScope: NotRequired[DomainScopeTypeDef]
    HostedZoneId: NotRequired[str]
    ResourceRecord: NotRequired[ResourceRecordTypeDef]


class DnsValidationChallengeTypeDef(TypedDict):
    ResourceRecord: NotRequired[ResourceRecordTypeDef]


UpdateSummaryTypeDef = TypedDict(
    "UpdateSummaryTypeDef",
    {
        "Status": NotRequired[UpdateStatusType],
        "Type": NotRequired[Literal["DOMAIN_VALIDATION_METHOD"]],
        "DomainValidationMethodUpdateSummary": NotRequired[
            DomainValidationMethodUpdateSummaryTypeDef
        ],
        "RequestedAt": NotRequired[datetime],
        "UpdatedAt": NotRequired[datetime],
    },
)


class RequestCertificateRequestTypeDef(TypedDict):
    DomainName: str
    ValidationMethod: NotRequired[ValidationMethodType]
    SubjectAlternativeNames: NotRequired[Sequence[str]]
    IdempotencyToken: NotRequired[str]
    DomainValidationOptions: NotRequired[Sequence[DomainValidationOptionTypeDef]]
    Options: NotRequired[CertificateOptionsTypeDef]
    CertificateAuthorityArn: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    KeyAlgorithm: NotRequired[KeyAlgorithmType]
    ManagedBy: NotRequired[Literal["CLOUDFRONT"]]
    CertificateUsage: NotRequired[CertificateUsageType]
    RootHierarchyType: NotRequired[RootHierarchyTypeType]


class DomainValidationTypeDef(TypedDict):
    DomainName: str
    ValidationEmails: NotRequired[list[str]]
    ValidationDomain: NotRequired[str]
    ValidationStatus: NotRequired[DomainStatusType]
    ResourceRecord: NotRequired[ResourceRecordTypeDef]
    HttpRedirect: NotRequired[HttpRedirectTypeDef]
    ValidationMethod: NotRequired[ValidationMethodType]


class GetAccountConfigurationResponseTypeDef(TypedDict):
    ExpiryEvents: ExpiryEventsConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutAccountConfigurationRequestTypeDef(TypedDict):
    IdempotencyToken: str
    ExpiryEvents: NotRequired[ExpiryEventsConfigurationTypeDef]


class ListCertificatesRequestTypeDef(TypedDict):
    CertificateStatuses: NotRequired[Sequence[CertificateStatusType]]
    CertificateKeyPairOrigins: NotRequired[Sequence[CertificateKeyPairOriginType]]
    RootHierarchyTypes: NotRequired[Sequence[RootHierarchyTypeType]]
    Includes: NotRequired[FiltersTypeDef]
    NextToken: NotRequired[str]
    MaxItems: NotRequired[int]
    SortBy: NotRequired[Literal["CREATED_AT"]]
    SortOrder: NotRequired[SortOrderType]


class FindingScopeTypeDef(TypedDict):
    Series: NotRequired[SeriesFindingContextTypeDef]


class InventoryCertificateTypeGroupTypeDef(TypedDict):
    CertificateType: InventoryCertificateTypeType
    CertificateCount: int
    Groups: list[InventoryAggregateGroupTypeDef]


class InventoryAggregateRequestTypeDef(TypedDict):
    ExpiryWindow: NotRequired[Mapping[str, Any]]
    IssuanceType: NotRequired[Mapping[str, Any]]
    Region: NotRequired[Mapping[str, Any]]
    InUse: NotRequired[Mapping[str, Any]]
    KeyAlgorithm: NotRequired[Mapping[str, Any]]
    HighestFindingSeverity: NotRequired[InventoryHighestFindingSeverityOptionsTypeDef]


class InventoryCertificateTypeDef(TypedDict):
    Identifier: str
    MaterialType: Literal["X509_CERTIFICATE"]
    Validity: ValidityWindowTypeDef
    Identity: InventoryCertificateIdentityTypeDef
    UsageCount: int
    FindingCounts: NotRequired[FindingCountsTypeDef]
    X509Details: NotRequired[InventoryX509DetailsTypeDef]
    HighestFindingSeverity: NotRequired[CertificateHealthSeverityType]
    RelatedResourceCount: NotRequired[int]


class LifecycleManagementConfigurationTypeDef(TypedDict):
    Status: LifecycleManagementStatusType
    ProvisioningStatus: ProvisioningStatusType
    ProvisioningStatusReason: NotRequired[ProvisioningStatusReasonTypeDef]


class InventoryTierConfigurationTypeDef(TypedDict):
    Tier: InventoryTierType
    Status: InventoryTierStatusType
    ScheduledChange: NotRequired[InventoryTierScheduledChangeTypeDef]


class InventoryTimeRangeTypeDef(TypedDict):
    After: NotRequired[TimestampTypeDef]
    Before: NotRequired[TimestampTypeDef]


class TimestampRangeTypeDef(TypedDict):
    Start: NotRequired[TimestampTypeDef]
    End: NotRequired[TimestampTypeDef]


class ListAcmeAccountsRequestPaginateTypeDef(TypedDict):
    AcmeEndpointArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAcmeDomainValidationsRequestPaginateTypeDef(TypedDict):
    AcmeEndpointArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAcmeEndpointsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAcmeExternalAccountBindingsRequestPaginateTypeDef(TypedDict):
    AcmeEndpointArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCertificateDomainValidationsRequestPaginateTypeDef(TypedDict):
    CertificateArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCertificatesRequestPaginateTypeDef(TypedDict):
    CertificateStatuses: NotRequired[Sequence[CertificateStatusType]]
    CertificateKeyPairOrigins: NotRequired[Sequence[CertificateKeyPairOriginType]]
    RootHierarchyTypes: NotRequired[Sequence[RootHierarchyTypeType]]
    Includes: NotRequired[FiltersTypeDef]
    SortBy: NotRequired[Literal["CREATED_AT"]]
    SortOrder: NotRequired[SortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInventoryFindingsInputPaginateTypeDef(TypedDict):
    CertificateIdentifier: str
    Severity: NotRequired[FindingSeverityType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInventoryRelatedResourcesInputPaginateTypeDef(TypedDict):
    CertificateIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInventoryUsagesInputPaginateTypeDef(TypedDict):
    CertificateIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class PrivateCaCrlConfigurationTypeDef(TypedDict):
    Enabled: bool
    ExpirationInDays: NotRequired[int]
    CustomCname: NotRequired[str]
    S3ObjectAcl: NotRequired[PrivateCaS3ObjectAclType]
    CrlDistributionPointExtensionConfiguration: NotRequired[
        PrivateCaCrlDistributionPointExtensionConfigurationTypeDef
    ]
    CrlType: NotRequired[PrivateCaCrlTypeType]
    CustomPath: NotRequired[str]


RegionalScopeUnionTypeDef = Union[RegionalScopeTypeDef, RegionalScopeOutputTypeDef]


class UsageTargetTypeDef(TypedDict):
    Arn: NotRequired[str]
    ResourceIdentifier: NotRequired[ResourceIdentifierTypeDef]


class InventoryRelatedResourceMetadataTypeDef(TypedDict):
    AcmCertificate: NotRequired[AcmMetadataCertificateTypeDef]
    PcaCertificateAuthority: NotRequired[PrivateCaMetadataCertificateAuthorityTypeDef]


class AcmeEndpointSummaryTypeDef(TypedDict):
    AcmeEndpointArn: NotRequired[str]
    EndpointUrl: NotRequired[str]
    Status: NotRequired[AcmeEndpointStatusType]
    FailureReason: NotRequired[str]
    AuthorizationBehavior: NotRequired[Literal["PRE_APPROVED"]]
    Contact: NotRequired[AcmeContactType]
    CertificateAuthority: NotRequired[CertificateAuthorityOutputTypeDef]
    CertificateTags: NotRequired[list[TagTypeDef]]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class AcmeEndpointTypeDef(TypedDict):
    AcmeEndpointArn: NotRequired[str]
    EndpointUrl: NotRequired[str]
    Status: NotRequired[AcmeEndpointStatusType]
    FailureReason: NotRequired[str]
    AuthorizationBehavior: NotRequired[Literal["PRE_APPROVED"]]
    Contact: NotRequired[AcmeContactType]
    CertificateAuthority: NotRequired[CertificateAuthorityOutputTypeDef]
    CertificateTags: NotRequired[list[TagTypeDef]]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


CertificateAuthorityUnionTypeDef = Union[
    CertificateAuthorityTypeDef, CertificateAuthorityOutputTypeDef
]


class GeneralNameTypeDef(TypedDict):
    DirectoryName: NotRequired[DistinguishedNameTypeDef]
    DnsName: NotRequired[str]
    IpAddress: NotRequired[str]
    OtherName: NotRequired[OtherNameTypeDef]
    RegisteredId: NotRequired[str]
    Rfc822Name: NotRequired[str]
    UniformResourceIdentifier: NotRequired[str]


class PrevalidationOptionsTypeDef(TypedDict):
    DnsPrevalidation: NotRequired[DnsPrevalidationOptionsTypeDef]


class PrevalidationDetailsTypeDef(TypedDict):
    DnsPrevalidation: NotRequired[DnsPrevalidationDetailsTypeDef]


class ValidationChallengeTypeDef(TypedDict):
    EmailValidationChallenge: NotRequired[EmailValidationChallengeTypeDef]
    DnsValidationChallenge: NotRequired[DnsValidationChallengeTypeDef]


class RenewalSummaryTypeDef(TypedDict):
    RenewalStatus: RenewalStatusType
    DomainValidationOptions: list[DomainValidationTypeDef]
    UpdatedAt: datetime
    RenewalStatusReason: NotRequired[FailureReasonType]


class InventoryFindingTypeDef(TypedDict):
    FindingId: str
    CertificateIdentifier: str
    RuleId: FindingRuleIdType
    Severity: FindingSeverityType
    Scope: FindingScopeTypeDef
    EvaluatedAt: datetime
    Reason: NotRequired[FindingReasonType]
    Expected: NotRequired[str]
    Actual: NotRequired[str]
    Remediation: NotRequired[str]


class InventoryAggregateResultTypeDef(TypedDict):
    Aggregate: InventoryAggregateType
    Status: InventoryAggregateStatusType
    UpdatedAt: NotRequired[datetime]
    Groups: NotRequired[list[InventoryAggregateGroupTypeDef]]
    OtherCount: NotRequired[int]
    CertificateTypeGroups: NotRequired[list[InventoryCertificateTypeGroupTypeDef]]


class GetInventoryInsightsInputTypeDef(TypedDict):
    RequestedAggregates: Sequence[InventoryAggregateRequestTypeDef]


class SearchInventoryOutputTypeDef(TypedDict):
    Certificates: list[InventoryCertificateTypeDef]
    TotalCount: int
    TotalCountRelation: TotalCountRelationType
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InventoryConfigurationTypeDef(TypedDict):
    RegionalScope: RegionalScopeOutputTypeDef
    AccountScope: AccountScopeOutputTypeDef
    DataRetentionDays: int
    Status: InventoryStatusType
    ProvisioningStatus: ProvisioningStatusType
    HomeRegion: str
    LifecycleManagement: LifecycleManagementConfigurationTypeDef
    ExpiryNotification: InventoryExpiryNotificationTypeDef
    ProvisioningStatusReason: NotRequired[ProvisioningStatusReasonTypeDef]
    LastDeliveryStatus: NotRequired[InventoryNotificationDeliveryStatusTypeDef]
    InventoryTierConfiguration: NotRequired[InventoryTierConfigurationTypeDef]


class InventoryFilterPredicateTypeDef(TypedDict):
    Identifier: NotRequired[str]
    MaterialType: NotRequired[Literal["X509_CERTIFICATE"]]
    AccountId: NotRequired[str]
    Region: NotRequired[str]
    IssuanceType: NotRequired[IssuanceTypeType]
    KeyAlgorithm: NotRequired[InventoryKeyAlgorithmType]
    UsageStatus: NotRequired[InventoryUsageStatusType]
    Issuer: NotRequired[str]
    Domain: NotRequired[DomainPredicateTypeDef]
    NotAfter: NotRequired[InventoryTimeRangeTypeDef]
    RelatedResourceType: NotRequired[RelatedResourceTypeType]
    HighestFindingSeverity: NotRequired[CertificateHealthSeverityType]
    AcmCertificateArn: NotRequired[AcmCertificateArnPredicateTypeDef]
    PcaCertificateArn: NotRequired[str]
    PcaCertificateAuthorityArn: NotRequired[PrivateCaCertificateAuthorityArnPredicateTypeDef]
    IssuerWords: NotRequired[str]
    SignatureAlgorithm: NotRequired[str]


class X509AttributeFilterTypeDef(TypedDict):
    Subject: NotRequired[SubjectFilterTypeDef]
    SubjectAlternativeName: NotRequired[SubjectAlternativeNameFilterTypeDef]
    ExtendedKeyUsage: NotRequired[ExtendedKeyUsageNameType]
    KeyUsage: NotRequired[KeyUsageNameType]
    KeyAlgorithm: NotRequired[KeyAlgorithmType]
    SerialNumber: NotRequired[str]
    NotAfter: NotRequired[TimestampRangeTypeDef]
    NotBefore: NotRequired[TimestampRangeTypeDef]


class PrivateCaRevocationConfigurationTypeDef(TypedDict):
    CrlConfiguration: NotRequired[PrivateCaCrlConfigurationTypeDef]
    OcspConfiguration: NotRequired[PrivateCaOcspConfigurationTypeDef]


class PutInventoryConfigurationInputTypeDef(TypedDict):
    RegionalScope: RegionalScopeUnionTypeDef
    AccountScope: AccountScopeUnionTypeDef
    Status: InventoryStatusType
    DataRetentionDays: NotRequired[int]
    LifecycleManagement: NotRequired[LifecycleManagementTypeDef]
    ExpiryNotification: NotRequired[InventoryExpiryNotificationTypeDef]
    InventoryTier: NotRequired[InventoryTierType]


class InventoryUsageTypeDef(TypedDict):
    CertificateIdentifier: str
    Target: UsageTargetTypeDef
    LastObservedAt: datetime
    AccountId: NotRequired[str]
    Region: NotRequired[str]
    AgentReported: NotRequired[AgentUsageDetailTypeDef]


class InventoryRelatedResourceTypeDef(TypedDict):
    ResourceType: RelatedResourceTypeType
    ResourceArn: str
    IssuanceType: NotRequired[IssuanceTypeType]
    AssociationStatus: NotRequired[InventoryAssociationStatusType]
    Metadata: NotRequired[InventoryRelatedResourceMetadataTypeDef]


class ListAcmeEndpointsResponseTypeDef(TypedDict):
    AcmeEndpoints: list[AcmeEndpointSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAcmeEndpointResponseTypeDef(TypedDict):
    AcmeEndpoint: AcmeEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAcmeEndpointRequestTypeDef(TypedDict):
    AuthorizationBehavior: Literal["PRE_APPROVED"]
    CertificateAuthority: CertificateAuthorityUnionTypeDef
    IdempotencyToken: NotRequired[str]
    Contact: NotRequired[AcmeContactType]
    Tags: NotRequired[Sequence[TagTypeDef]]
    CertificateTags: NotRequired[Sequence[TagTypeDef]]


class UpdateAcmeEndpointRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    AuthorizationBehavior: NotRequired[Literal["PRE_APPROVED"]]
    Contact: NotRequired[AcmeContactType]
    CertificateAuthority: NotRequired[CertificateAuthorityUnionTypeDef]


class X509AttributesTypeDef(TypedDict):
    Issuer: NotRequired[DistinguishedNameTypeDef]
    Subject: NotRequired[DistinguishedNameTypeDef]
    SubjectAlternativeNames: NotRequired[list[GeneralNameTypeDef]]
    ExtendedKeyUsages: NotRequired[list[ExtendedKeyUsageNameType]]
    KeyAlgorithm: NotRequired[KeyAlgorithmType]
    KeyUsages: NotRequired[list[KeyUsageNameType]]
    SerialNumber: NotRequired[str]
    NotAfter: NotRequired[datetime]
    NotBefore: NotRequired[datetime]


class CreateAcmeDomainValidationRequestTypeDef(TypedDict):
    AcmeEndpointArn: str
    DomainName: str
    PrevalidationOptions: PrevalidationOptionsTypeDef
    IdempotencyToken: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class UpdateAcmeDomainValidationRequestTypeDef(TypedDict):
    AcmeDomainValidationArn: str
    PrevalidationOptions: NotRequired[PrevalidationOptionsTypeDef]


class AcmeDomainValidationSummaryTypeDef(TypedDict):
    AcmeDomainValidationArn: NotRequired[str]
    AcmeEndpointArn: NotRequired[str]
    DomainName: NotRequired[str]
    PrevalidationType: NotRequired[Literal["DNS_PREVALIDATION"]]
    PrevalidationDetails: NotRequired[PrevalidationDetailsTypeDef]
    Status: NotRequired[AcmeDomainValidationStatusType]
    FailureDetails: NotRequired[FailureDetailsTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class AcmeDomainValidationTypeDef(TypedDict):
    AcmeDomainValidationArn: NotRequired[str]
    AcmeEndpointArn: NotRequired[str]
    DomainName: NotRequired[str]
    PrevalidationType: NotRequired[Literal["DNS_PREVALIDATION"]]
    PrevalidationDetails: NotRequired[PrevalidationDetailsTypeDef]
    Status: NotRequired[AcmeDomainValidationStatusType]
    FailureDetails: NotRequired[FailureDetailsTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ValidationConfigurationTypeDef(TypedDict):
    ValidationMethod: NotRequired[ValidationMethodType]
    ValidationChallenge: NotRequired[ValidationChallengeTypeDef]
    ValidationStatus: NotRequired[DomainStatusType]


CertificateDetailTypeDef = TypedDict(
    "CertificateDetailTypeDef",
    {
        "CertificateArn": NotRequired[str],
        "DomainName": NotRequired[str],
        "SubjectAlternativeNames": NotRequired[list[str]],
        "ManagedBy": NotRequired[Literal["CLOUDFRONT"]],
        "DomainValidationOptions": NotRequired[list[DomainValidationTypeDef]],
        "Serial": NotRequired[str],
        "Subject": NotRequired[str],
        "Issuer": NotRequired[str],
        "CreatedAt": NotRequired[datetime],
        "IssuedAt": NotRequired[datetime],
        "ImportedAt": NotRequired[datetime],
        "Status": NotRequired[CertificateStatusType],
        "RevokedAt": NotRequired[datetime],
        "RevocationReason": NotRequired[RevocationReasonType],
        "NotBefore": NotRequired[datetime],
        "NotAfter": NotRequired[datetime],
        "KeyAlgorithm": NotRequired[KeyAlgorithmType],
        "SignatureAlgorithm": NotRequired[str],
        "InUseBy": NotRequired[list[str]],
        "FailureReason": NotRequired[FailureReasonType],
        "Type": NotRequired[CertificateTypeType],
        "RenewalSummary": NotRequired[RenewalSummaryTypeDef],
        "KeyUsages": NotRequired[list[KeyUsageTypeDef]],
        "ExtendedKeyUsages": NotRequired[list[ExtendedKeyUsageTypeDef]],
        "CertificateAuthorityArn": NotRequired[str],
        "RenewalEligibility": NotRequired[RenewalEligibilityType],
        "Options": NotRequired[CertificateOptionsTypeDef],
        "UpdateSummary": NotRequired[UpdateSummaryTypeDef],
        "CertificateKeyPairOrigin": NotRequired[CertificateKeyPairOriginType],
        "AcmeEndpointArn": NotRequired[str],
        "AcmeAccountId": NotRequired[str],
        "CertificateUsage": NotRequired[CertificateUsageType],
        "RootHierarchyType": NotRequired[RootHierarchyTypeType],
    },
)


class ListInventoryFindingsOutputTypeDef(TypedDict):
    Findings: list[InventoryFindingTypeDef]
    HighestFindingSeverity: CertificateHealthSeverityType
    TotalCount: int
    TotalCountRelation: TotalCountRelationType
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetInventoryInsightsOutputTypeDef(TypedDict):
    CertificateCount: int
    UpdatedAt: datetime
    Aggregates: list[InventoryAggregateResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetInventoryConfigurationOutputTypeDef(TypedDict):
    Configuration: InventoryConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutInventoryConfigurationOutputTypeDef(TypedDict):
    Configuration: InventoryConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class InventoryFilterStatementPaginatorTypeDef(TypedDict):
    And: NotRequired[Sequence[Mapping[str, Any]]]
    Or: NotRequired[Sequence[Mapping[str, Any]]]
    Not: NotRequired[Mapping[str, Any]]
    Filter: NotRequired[InventoryFilterPredicateTypeDef]


class InventoryFilterStatementTypeDef(TypedDict):
    And: NotRequired[Sequence[Mapping[str, Any]]]
    Or: NotRequired[Sequence[Mapping[str, Any]]]
    Not: NotRequired[Mapping[str, Any]]
    Filter: NotRequired[InventoryFilterPredicateTypeDef]


class CertificateFilterTypeDef(TypedDict):
    CertificateArn: NotRequired[str]
    X509AttributeFilter: NotRequired[X509AttributeFilterTypeDef]
    AcmCertificateMetadataFilter: NotRequired[AcmCertificateMetadataFilterTypeDef]


class UpdateMemberCertificateAuthorityInputTypeDef(TypedDict):
    CertificateAuthorityArn: str
    Status: NotRequired[PrivateCaCertificateAuthorityStatusType]
    RevocationConfiguration: NotRequired[PrivateCaRevocationConfigurationTypeDef]


class ListInventoryUsagesOutputTypeDef(TypedDict):
    Usages: list[InventoryUsageTypeDef]
    TotalCount: int
    TotalCountRelation: TotalCountRelationType
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListInventoryRelatedResourcesOutputTypeDef(TypedDict):
    RelatedResources: list[InventoryRelatedResourceTypeDef]
    TotalCount: int
    TotalCountRelation: TotalCountRelationType
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CertificateSearchResultTypeDef(TypedDict):
    CertificateArn: NotRequired[str]
    X509Attributes: NotRequired[X509AttributesTypeDef]
    CertificateMetadata: NotRequired[CertificateMetadataTypeDef]


class ListAcmeDomainValidationsResponseTypeDef(TypedDict):
    AcmeDomainValidations: list[AcmeDomainValidationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAcmeDomainValidationResponseTypeDef(TypedDict):
    AcmeDomainValidation: AcmeDomainValidationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DomainValidationSummaryTypeDef(TypedDict):
    DomainName: str
    ActiveValidationConfiguration: NotRequired[ValidationConfigurationTypeDef]
    RequestedValidationConfiguration: NotRequired[ValidationConfigurationTypeDef]


class DescribeCertificateResponseTypeDef(TypedDict):
    Certificate: CertificateDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchInventoryInputPaginateTypeDef(TypedDict):
    Filter: NotRequired[InventoryFilterStatementPaginatorTypeDef]
    SortBy: NotRequired[SortFieldType]
    SortOrder: NotRequired[InventorySortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchInventoryInputTypeDef(TypedDict):
    Filter: NotRequired[InventoryFilterStatementTypeDef]
    SortBy: NotRequired[SortFieldType]
    SortOrder: NotRequired[InventorySortOrderType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class CertificateFilterStatementPaginatorTypeDef(TypedDict):
    And: NotRequired[Sequence[Mapping[str, Any]]]
    Or: NotRequired[Sequence[Mapping[str, Any]]]
    Not: NotRequired[Mapping[str, Any]]
    Filter: NotRequired[CertificateFilterTypeDef]


class CertificateFilterStatementTypeDef(TypedDict):
    And: NotRequired[Sequence[Mapping[str, Any]]]
    Or: NotRequired[Sequence[Mapping[str, Any]]]
    Not: NotRequired[Mapping[str, Any]]
    Filter: NotRequired[CertificateFilterTypeDef]


class SearchCertificatesResponseTypeDef(TypedDict):
    Results: list[CertificateSearchResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCertificateDomainValidationsResponseTypeDef(TypedDict):
    DomainValidationSummaryList: list[DomainValidationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchCertificatesRequestPaginateTypeDef(TypedDict):
    FilterStatement: NotRequired[CertificateFilterStatementPaginatorTypeDef]
    SortBy: NotRequired[SearchCertificatesSortByType]
    SortOrder: NotRequired[SearchCertificatesSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchCertificatesRequestTypeDef(TypedDict):
    FilterStatement: NotRequired[CertificateFilterStatementTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    SortBy: NotRequired[SearchCertificatesSortByType]
    SortOrder: NotRequired[SearchCertificatesSortOrderType]
