"""
Type annotations for pca-connector-ad service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_pca_connector_ad/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_pca_connector_ad.type_defs import AccessRightsTypeDef

    data: AccessRightsTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Union

from .literals import (
    AccessRightType,
    ApplicationPolicyTypeType,
    ClientCompatibilityV2Type,
    ClientCompatibilityV3Type,
    ClientCompatibilityV4Type,
    ConnectorStatusReasonType,
    ConnectorStatusType,
    DirectoryRegistrationStatusReasonType,
    DirectoryRegistrationStatusType,
    HashAlgorithmType,
    IpAddressTypeType,
    KeySpecType,
    PrivateKeyAlgorithmType,
    ServicePrincipalNameStatusReasonType,
    ServicePrincipalNameStatusType,
    TemplateStatusType,
    ValidityPeriodTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccessControlEntrySummaryTypeDef",
    "AccessControlEntryTypeDef",
    "AccessRightsTypeDef",
    "ApplicationPoliciesOutputTypeDef",
    "ApplicationPoliciesTypeDef",
    "ApplicationPolicyTypeDef",
    "CertificateValidityTypeDef",
    "ConnectorSummaryTypeDef",
    "ConnectorTypeDef",
    "CreateConnectorRequestTypeDef",
    "CreateConnectorResponseTypeDef",
    "CreateDirectoryRegistrationRequestTypeDef",
    "CreateDirectoryRegistrationResponseTypeDef",
    "CreateServicePrincipalNameRequestTypeDef",
    "CreateTemplateGroupAccessControlEntryRequestTypeDef",
    "CreateTemplateRequestTypeDef",
    "CreateTemplateResponseTypeDef",
    "DeleteConnectorRequestTypeDef",
    "DeleteDirectoryRegistrationRequestTypeDef",
    "DeleteServicePrincipalNameRequestTypeDef",
    "DeleteTemplateGroupAccessControlEntryRequestTypeDef",
    "DeleteTemplateRequestTypeDef",
    "DirectoryRegistrationSummaryTypeDef",
    "DirectoryRegistrationTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnrollmentFlagsV2TypeDef",
    "EnrollmentFlagsV3TypeDef",
    "EnrollmentFlagsV4TypeDef",
    "ExtensionsV2OutputTypeDef",
    "ExtensionsV2TypeDef",
    "ExtensionsV3OutputTypeDef",
    "ExtensionsV3TypeDef",
    "ExtensionsV4OutputTypeDef",
    "ExtensionsV4TypeDef",
    "GeneralFlagsV2TypeDef",
    "GeneralFlagsV3TypeDef",
    "GeneralFlagsV4TypeDef",
    "GetConnectorRequestTypeDef",
    "GetConnectorResponseTypeDef",
    "GetDirectoryRegistrationRequestTypeDef",
    "GetDirectoryRegistrationResponseTypeDef",
    "GetServicePrincipalNameRequestTypeDef",
    "GetServicePrincipalNameResponseTypeDef",
    "GetTemplateGroupAccessControlEntryRequestTypeDef",
    "GetTemplateGroupAccessControlEntryResponseTypeDef",
    "GetTemplateRequestTypeDef",
    "GetTemplateResponseTypeDef",
    "KeyUsageFlagsTypeDef",
    "KeyUsagePropertyFlagsTypeDef",
    "KeyUsagePropertyTypeDef",
    "KeyUsageTypeDef",
    "ListConnectorsRequestPaginateTypeDef",
    "ListConnectorsRequestTypeDef",
    "ListConnectorsResponseTypeDef",
    "ListDirectoryRegistrationsRequestPaginateTypeDef",
    "ListDirectoryRegistrationsRequestTypeDef",
    "ListDirectoryRegistrationsResponseTypeDef",
    "ListServicePrincipalNamesRequestPaginateTypeDef",
    "ListServicePrincipalNamesRequestTypeDef",
    "ListServicePrincipalNamesResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTemplateGroupAccessControlEntriesRequestPaginateTypeDef",
    "ListTemplateGroupAccessControlEntriesRequestTypeDef",
    "ListTemplateGroupAccessControlEntriesResponseTypeDef",
    "ListTemplatesRequestPaginateTypeDef",
    "ListTemplatesRequestTypeDef",
    "ListTemplatesResponseTypeDef",
    "PaginatorConfigTypeDef",
    "PrivateKeyAttributesV2OutputTypeDef",
    "PrivateKeyAttributesV2TypeDef",
    "PrivateKeyAttributesV3OutputTypeDef",
    "PrivateKeyAttributesV3TypeDef",
    "PrivateKeyAttributesV4OutputTypeDef",
    "PrivateKeyAttributesV4TypeDef",
    "PrivateKeyFlagsV2TypeDef",
    "PrivateKeyFlagsV3TypeDef",
    "PrivateKeyFlagsV4TypeDef",
    "ResponseMetadataTypeDef",
    "ServicePrincipalNameSummaryTypeDef",
    "ServicePrincipalNameTypeDef",
    "SubjectNameFlagsV2TypeDef",
    "SubjectNameFlagsV3TypeDef",
    "SubjectNameFlagsV4TypeDef",
    "TagResourceRequestTypeDef",
    "TemplateDefinitionOutputTypeDef",
    "TemplateDefinitionTypeDef",
    "TemplateDefinitionUnionTypeDef",
    "TemplateRevisionTypeDef",
    "TemplateSummaryTypeDef",
    "TemplateTypeDef",
    "TemplateV2OutputTypeDef",
    "TemplateV2TypeDef",
    "TemplateV3OutputTypeDef",
    "TemplateV3TypeDef",
    "TemplateV4OutputTypeDef",
    "TemplateV4TypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateTemplateGroupAccessControlEntryRequestTypeDef",
    "UpdateTemplateRequestTypeDef",
    "ValidityPeriodTypeDef",
    "VpcInformationOutputTypeDef",
    "VpcInformationTypeDef",
    "VpcInformationUnionTypeDef",
)


class AccessRightsTypeDef(TypedDict):
    Enroll: NotRequired[AccessRightType]
    AutoEnroll: NotRequired[AccessRightType]


class ApplicationPolicyTypeDef(TypedDict):
    PolicyType: NotRequired[ApplicationPolicyTypeType]
    PolicyObjectIdentifier: NotRequired[str]


class ValidityPeriodTypeDef(TypedDict):
    PeriodType: ValidityPeriodTypeType
    Period: int


class VpcInformationOutputTypeDef(TypedDict):
    SecurityGroupIds: list[str]
    IpAddressType: NotRequired[IpAddressTypeType]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CreateDirectoryRegistrationRequestTypeDef(TypedDict):
    DirectoryId: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateServicePrincipalNameRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    ConnectorArn: str
    ClientToken: NotRequired[str]


class DeleteConnectorRequestTypeDef(TypedDict):
    ConnectorArn: str


class DeleteDirectoryRegistrationRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str


class DeleteServicePrincipalNameRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    ConnectorArn: str


class DeleteTemplateGroupAccessControlEntryRequestTypeDef(TypedDict):
    TemplateArn: str
    GroupSecurityIdentifier: str


class DeleteTemplateRequestTypeDef(TypedDict):
    TemplateArn: str


class DirectoryRegistrationSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    DirectoryId: NotRequired[str]
    Status: NotRequired[DirectoryRegistrationStatusType]
    StatusReason: NotRequired[DirectoryRegistrationStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class DirectoryRegistrationTypeDef(TypedDict):
    Arn: NotRequired[str]
    DirectoryId: NotRequired[str]
    Status: NotRequired[DirectoryRegistrationStatusType]
    StatusReason: NotRequired[DirectoryRegistrationStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class EnrollmentFlagsV2TypeDef(TypedDict):
    IncludeSymmetricAlgorithms: NotRequired[bool]
    UserInteractionRequired: NotRequired[bool]
    RemoveInvalidCertificateFromPersonalStore: NotRequired[bool]
    NoSecurityExtension: NotRequired[bool]
    EnableKeyReuseOnNtTokenKeysetStorageFull: NotRequired[bool]


class EnrollmentFlagsV3TypeDef(TypedDict):
    IncludeSymmetricAlgorithms: NotRequired[bool]
    UserInteractionRequired: NotRequired[bool]
    RemoveInvalidCertificateFromPersonalStore: NotRequired[bool]
    NoSecurityExtension: NotRequired[bool]
    EnableKeyReuseOnNtTokenKeysetStorageFull: NotRequired[bool]


class EnrollmentFlagsV4TypeDef(TypedDict):
    IncludeSymmetricAlgorithms: NotRequired[bool]
    UserInteractionRequired: NotRequired[bool]
    RemoveInvalidCertificateFromPersonalStore: NotRequired[bool]
    NoSecurityExtension: NotRequired[bool]
    EnableKeyReuseOnNtTokenKeysetStorageFull: NotRequired[bool]


class GeneralFlagsV2TypeDef(TypedDict):
    AutoEnrollment: NotRequired[bool]
    MachineType: NotRequired[bool]


class GeneralFlagsV3TypeDef(TypedDict):
    AutoEnrollment: NotRequired[bool]
    MachineType: NotRequired[bool]


class GeneralFlagsV4TypeDef(TypedDict):
    AutoEnrollment: NotRequired[bool]
    MachineType: NotRequired[bool]


class GetConnectorRequestTypeDef(TypedDict):
    ConnectorArn: str


class GetDirectoryRegistrationRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str


class GetServicePrincipalNameRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    ConnectorArn: str


class ServicePrincipalNameTypeDef(TypedDict):
    DirectoryRegistrationArn: NotRequired[str]
    ConnectorArn: NotRequired[str]
    Status: NotRequired[ServicePrincipalNameStatusType]
    StatusReason: NotRequired[ServicePrincipalNameStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class GetTemplateGroupAccessControlEntryRequestTypeDef(TypedDict):
    TemplateArn: str
    GroupSecurityIdentifier: str


class GetTemplateRequestTypeDef(TypedDict):
    TemplateArn: str


class KeyUsageFlagsTypeDef(TypedDict):
    DigitalSignature: NotRequired[bool]
    NonRepudiation: NotRequired[bool]
    KeyEncipherment: NotRequired[bool]
    DataEncipherment: NotRequired[bool]
    KeyAgreement: NotRequired[bool]


class KeyUsagePropertyFlagsTypeDef(TypedDict):
    Decrypt: NotRequired[bool]
    KeyAgreement: NotRequired[bool]
    Sign: NotRequired[bool]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListConnectorsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDirectoryRegistrationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListServicePrincipalNamesRequestTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ServicePrincipalNameSummaryTypeDef(TypedDict):
    DirectoryRegistrationArn: NotRequired[str]
    ConnectorArn: NotRequired[str]
    Status: NotRequired[ServicePrincipalNameStatusType]
    StatusReason: NotRequired[ServicePrincipalNameStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class ListTemplateGroupAccessControlEntriesRequestTypeDef(TypedDict):
    TemplateArn: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTemplatesRequestTypeDef(TypedDict):
    ConnectorArn: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class PrivateKeyAttributesV2OutputTypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    CryptoProviders: NotRequired[list[str]]


class PrivateKeyAttributesV2TypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    CryptoProviders: NotRequired[Sequence[str]]


class PrivateKeyFlagsV2TypeDef(TypedDict):
    ClientVersion: ClientCompatibilityV2Type
    ExportableKey: NotRequired[bool]
    StrongKeyProtectionRequired: NotRequired[bool]


class PrivateKeyFlagsV3TypeDef(TypedDict):
    ClientVersion: ClientCompatibilityV3Type
    ExportableKey: NotRequired[bool]
    StrongKeyProtectionRequired: NotRequired[bool]
    RequireAlternateSignatureAlgorithm: NotRequired[bool]


class PrivateKeyFlagsV4TypeDef(TypedDict):
    ClientVersion: ClientCompatibilityV4Type
    ExportableKey: NotRequired[bool]
    StrongKeyProtectionRequired: NotRequired[bool]
    RequireAlternateSignatureAlgorithm: NotRequired[bool]
    RequireSameKeyRenewal: NotRequired[bool]
    UseLegacyProvider: NotRequired[bool]


class SubjectNameFlagsV2TypeDef(TypedDict):
    SanRequireDomainDns: NotRequired[bool]
    SanRequireSpn: NotRequired[bool]
    SanRequireDirectoryGuid: NotRequired[bool]
    SanRequireUpn: NotRequired[bool]
    SanRequireEmail: NotRequired[bool]
    SanRequireDns: NotRequired[bool]
    RequireDnsAsCn: NotRequired[bool]
    RequireEmail: NotRequired[bool]
    RequireCommonName: NotRequired[bool]
    RequireDirectoryPath: NotRequired[bool]


class SubjectNameFlagsV3TypeDef(TypedDict):
    SanRequireDomainDns: NotRequired[bool]
    SanRequireSpn: NotRequired[bool]
    SanRequireDirectoryGuid: NotRequired[bool]
    SanRequireUpn: NotRequired[bool]
    SanRequireEmail: NotRequired[bool]
    SanRequireDns: NotRequired[bool]
    RequireDnsAsCn: NotRequired[bool]
    RequireEmail: NotRequired[bool]
    RequireCommonName: NotRequired[bool]
    RequireDirectoryPath: NotRequired[bool]


class SubjectNameFlagsV4TypeDef(TypedDict):
    SanRequireDomainDns: NotRequired[bool]
    SanRequireSpn: NotRequired[bool]
    SanRequireDirectoryGuid: NotRequired[bool]
    SanRequireUpn: NotRequired[bool]
    SanRequireEmail: NotRequired[bool]
    SanRequireDns: NotRequired[bool]
    RequireDnsAsCn: NotRequired[bool]
    RequireEmail: NotRequired[bool]
    RequireCommonName: NotRequired[bool]
    RequireDirectoryPath: NotRequired[bool]


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Mapping[str, str]


class TemplateRevisionTypeDef(TypedDict):
    MajorRevision: int
    MinorRevision: int


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class VpcInformationTypeDef(TypedDict):
    SecurityGroupIds: Sequence[str]
    IpAddressType: NotRequired[IpAddressTypeType]


class AccessControlEntrySummaryTypeDef(TypedDict):
    GroupDisplayName: NotRequired[str]
    GroupSecurityIdentifier: NotRequired[str]
    AccessRights: NotRequired[AccessRightsTypeDef]
    TemplateArn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class AccessControlEntryTypeDef(TypedDict):
    GroupDisplayName: NotRequired[str]
    GroupSecurityIdentifier: NotRequired[str]
    AccessRights: NotRequired[AccessRightsTypeDef]
    TemplateArn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class CreateTemplateGroupAccessControlEntryRequestTypeDef(TypedDict):
    TemplateArn: str
    GroupSecurityIdentifier: str
    GroupDisplayName: str
    AccessRights: AccessRightsTypeDef
    ClientToken: NotRequired[str]


class UpdateTemplateGroupAccessControlEntryRequestTypeDef(TypedDict):
    TemplateArn: str
    GroupSecurityIdentifier: str
    GroupDisplayName: NotRequired[str]
    AccessRights: NotRequired[AccessRightsTypeDef]


class ApplicationPoliciesOutputTypeDef(TypedDict):
    Policies: list[ApplicationPolicyTypeDef]
    Critical: NotRequired[bool]


class ApplicationPoliciesTypeDef(TypedDict):
    Policies: Sequence[ApplicationPolicyTypeDef]
    Critical: NotRequired[bool]


class CertificateValidityTypeDef(TypedDict):
    ValidityPeriod: ValidityPeriodTypeDef
    RenewalPeriod: ValidityPeriodTypeDef


class ConnectorSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    CertificateAuthorityArn: NotRequired[str]
    CertificateEnrollmentPolicyServerEndpoint: NotRequired[str]
    DirectoryId: NotRequired[str]
    VpcInformation: NotRequired[VpcInformationOutputTypeDef]
    Status: NotRequired[ConnectorStatusType]
    StatusReason: NotRequired[ConnectorStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ConnectorTypeDef(TypedDict):
    Arn: NotRequired[str]
    CertificateAuthorityArn: NotRequired[str]
    CertificateEnrollmentPolicyServerEndpoint: NotRequired[str]
    DirectoryId: NotRequired[str]
    VpcInformation: NotRequired[VpcInformationOutputTypeDef]
    Status: NotRequired[ConnectorStatusType]
    StatusReason: NotRequired[ConnectorStatusReasonType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class CreateConnectorResponseTypeDef(TypedDict):
    ConnectorArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDirectoryRegistrationResponseTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTemplateResponseTypeDef(TypedDict):
    TemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDirectoryRegistrationsResponseTypeDef(TypedDict):
    DirectoryRegistrations: list[DirectoryRegistrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetDirectoryRegistrationResponseTypeDef(TypedDict):
    DirectoryRegistration: DirectoryRegistrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetServicePrincipalNameResponseTypeDef(TypedDict):
    ServicePrincipalName: ServicePrincipalNameTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class KeyUsageTypeDef(TypedDict):
    UsageFlags: KeyUsageFlagsTypeDef
    Critical: NotRequired[bool]


class KeyUsagePropertyTypeDef(TypedDict):
    PropertyType: NotRequired[Literal["ALL"]]
    PropertyFlags: NotRequired[KeyUsagePropertyFlagsTypeDef]


class ListConnectorsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDirectoryRegistrationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServicePrincipalNamesRequestPaginateTypeDef(TypedDict):
    DirectoryRegistrationArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTemplateGroupAccessControlEntriesRequestPaginateTypeDef(TypedDict):
    TemplateArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTemplatesRequestPaginateTypeDef(TypedDict):
    ConnectorArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServicePrincipalNamesResponseTypeDef(TypedDict):
    ServicePrincipalNames: list[ServicePrincipalNameSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


VpcInformationUnionTypeDef = Union[VpcInformationTypeDef, VpcInformationOutputTypeDef]


class ListTemplateGroupAccessControlEntriesResponseTypeDef(TypedDict):
    AccessControlEntries: list[AccessControlEntrySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetTemplateGroupAccessControlEntryResponseTypeDef(TypedDict):
    AccessControlEntry: AccessControlEntryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListConnectorsResponseTypeDef(TypedDict):
    Connectors: list[ConnectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetConnectorResponseTypeDef(TypedDict):
    Connector: ConnectorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ExtensionsV2OutputTypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesOutputTypeDef]


class ExtensionsV2TypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesTypeDef]


class ExtensionsV3OutputTypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesOutputTypeDef]


class ExtensionsV3TypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesTypeDef]


class ExtensionsV4OutputTypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesOutputTypeDef]


class ExtensionsV4TypeDef(TypedDict):
    KeyUsage: KeyUsageTypeDef
    ApplicationPolicies: NotRequired[ApplicationPoliciesTypeDef]


class PrivateKeyAttributesV3OutputTypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    KeyUsageProperty: KeyUsagePropertyTypeDef
    Algorithm: PrivateKeyAlgorithmType
    CryptoProviders: NotRequired[list[str]]


class PrivateKeyAttributesV3TypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    KeyUsageProperty: KeyUsagePropertyTypeDef
    Algorithm: PrivateKeyAlgorithmType
    CryptoProviders: NotRequired[Sequence[str]]


class PrivateKeyAttributesV4OutputTypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    CryptoProviders: NotRequired[list[str]]
    KeyUsageProperty: NotRequired[KeyUsagePropertyTypeDef]
    Algorithm: NotRequired[PrivateKeyAlgorithmType]


class PrivateKeyAttributesV4TypeDef(TypedDict):
    MinimalKeyLength: int
    KeySpec: KeySpecType
    CryptoProviders: NotRequired[Sequence[str]]
    KeyUsageProperty: NotRequired[KeyUsagePropertyTypeDef]
    Algorithm: NotRequired[PrivateKeyAlgorithmType]


class CreateConnectorRequestTypeDef(TypedDict):
    DirectoryId: str
    CertificateAuthorityArn: str
    VpcInformation: VpcInformationUnionTypeDef
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class TemplateV2OutputTypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV2OutputTypeDef
    PrivateKeyFlags: PrivateKeyFlagsV2TypeDef
    EnrollmentFlags: EnrollmentFlagsV2TypeDef
    SubjectNameFlags: SubjectNameFlagsV2TypeDef
    GeneralFlags: GeneralFlagsV2TypeDef
    Extensions: ExtensionsV2OutputTypeDef
    SupersededTemplates: NotRequired[list[str]]


class TemplateV2TypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV2TypeDef
    PrivateKeyFlags: PrivateKeyFlagsV2TypeDef
    EnrollmentFlags: EnrollmentFlagsV2TypeDef
    SubjectNameFlags: SubjectNameFlagsV2TypeDef
    GeneralFlags: GeneralFlagsV2TypeDef
    Extensions: ExtensionsV2TypeDef
    SupersededTemplates: NotRequired[Sequence[str]]


class TemplateV3OutputTypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV3OutputTypeDef
    PrivateKeyFlags: PrivateKeyFlagsV3TypeDef
    EnrollmentFlags: EnrollmentFlagsV3TypeDef
    SubjectNameFlags: SubjectNameFlagsV3TypeDef
    GeneralFlags: GeneralFlagsV3TypeDef
    HashAlgorithm: HashAlgorithmType
    Extensions: ExtensionsV3OutputTypeDef
    SupersededTemplates: NotRequired[list[str]]


class TemplateV3TypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV3TypeDef
    PrivateKeyFlags: PrivateKeyFlagsV3TypeDef
    EnrollmentFlags: EnrollmentFlagsV3TypeDef
    SubjectNameFlags: SubjectNameFlagsV3TypeDef
    GeneralFlags: GeneralFlagsV3TypeDef
    HashAlgorithm: HashAlgorithmType
    Extensions: ExtensionsV3TypeDef
    SupersededTemplates: NotRequired[Sequence[str]]


class TemplateV4OutputTypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV4OutputTypeDef
    PrivateKeyFlags: PrivateKeyFlagsV4TypeDef
    EnrollmentFlags: EnrollmentFlagsV4TypeDef
    SubjectNameFlags: SubjectNameFlagsV4TypeDef
    GeneralFlags: GeneralFlagsV4TypeDef
    Extensions: ExtensionsV4OutputTypeDef
    SupersededTemplates: NotRequired[list[str]]
    HashAlgorithm: NotRequired[HashAlgorithmType]


class TemplateV4TypeDef(TypedDict):
    CertificateValidity: CertificateValidityTypeDef
    PrivateKeyAttributes: PrivateKeyAttributesV4TypeDef
    PrivateKeyFlags: PrivateKeyFlagsV4TypeDef
    EnrollmentFlags: EnrollmentFlagsV4TypeDef
    SubjectNameFlags: SubjectNameFlagsV4TypeDef
    GeneralFlags: GeneralFlagsV4TypeDef
    Extensions: ExtensionsV4TypeDef
    SupersededTemplates: NotRequired[Sequence[str]]
    HashAlgorithm: NotRequired[HashAlgorithmType]


class TemplateDefinitionOutputTypeDef(TypedDict):
    TemplateV2: NotRequired[TemplateV2OutputTypeDef]
    TemplateV3: NotRequired[TemplateV3OutputTypeDef]
    TemplateV4: NotRequired[TemplateV4OutputTypeDef]


class TemplateDefinitionTypeDef(TypedDict):
    TemplateV2: NotRequired[TemplateV2TypeDef]
    TemplateV3: NotRequired[TemplateV3TypeDef]
    TemplateV4: NotRequired[TemplateV4TypeDef]


class TemplateSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    ConnectorArn: NotRequired[str]
    Definition: NotRequired[TemplateDefinitionOutputTypeDef]
    Name: NotRequired[str]
    ObjectIdentifier: NotRequired[str]
    PolicySchema: NotRequired[int]
    Status: NotRequired[TemplateStatusType]
    Revision: NotRequired[TemplateRevisionTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class TemplateTypeDef(TypedDict):
    Arn: NotRequired[str]
    ConnectorArn: NotRequired[str]
    Definition: NotRequired[TemplateDefinitionOutputTypeDef]
    Name: NotRequired[str]
    ObjectIdentifier: NotRequired[str]
    PolicySchema: NotRequired[int]
    Status: NotRequired[TemplateStatusType]
    Revision: NotRequired[TemplateRevisionTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


TemplateDefinitionUnionTypeDef = Union[TemplateDefinitionTypeDef, TemplateDefinitionOutputTypeDef]


class ListTemplatesResponseTypeDef(TypedDict):
    Templates: list[TemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetTemplateResponseTypeDef(TypedDict):
    Template: TemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTemplateRequestTypeDef(TypedDict):
    ConnectorArn: str
    Name: str
    Definition: TemplateDefinitionUnionTypeDef
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateTemplateRequestTypeDef(TypedDict):
    TemplateArn: str
    Definition: NotRequired[TemplateDefinitionUnionTypeDef]
    ReenrollAllCertificateHolders: NotRequired[bool]
