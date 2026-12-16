"""
Type annotations for coda service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_coda.type_defs import ResponseMetadataTypeDef

    data: ResponseMetadataTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Union

from .literals import (
    CapabilityTypeType,
    DelegationDirectionType,
    DelegationStatusType,
    FilterComparisonType,
    GrantStatusType,
    GrantTypeType,
    OwnerTypeType,
    ParameterTypeType,
    RenewalStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptDelegationInputTypeDef",
    "AcceptDelegationOutputTypeDef",
    "AcceptDelegationRenewalInputTypeDef",
    "AcceptDelegationRenewalOutputTypeDef",
    "AccessGroupDetailTypeDef",
    "AccessGroupSummaryTypeDef",
    "AssociateCapabilityGrantInputTypeDef",
    "CancelDelegationInputTypeDef",
    "CancelDelegationOutputTypeDef",
    "CapabilityDetailTypeDef",
    "CapabilityGrantDetailTypeDef",
    "CapabilityGrantSummaryTypeDef",
    "CapabilityParameterDefinitionTypeDef",
    "CapabilitySummaryTypeDef",
    "CapabilityTypeFilterTypeDef",
    "CreateAccessGroupInputTypeDef",
    "CreateAccessGroupOutputTypeDef",
    "CreateCapabilityInputTypeDef",
    "CreateCapabilityOutputTypeDef",
    "CreateDelegationInputTypeDef",
    "CreateDelegationOutputTypeDef",
    "CreateDelegationRenewalInputTypeDef",
    "CreateDelegationRenewalOutputTypeDef",
    "CreatePackageInputTypeDef",
    "CreatePackageOutputTypeDef",
    "DelegationCapabilityParameterTypeDef",
    "DelegationCapabilityTypeDef",
    "DelegationDetailTypeDef",
    "DelegationStatusFilterTypeDef",
    "DelegationSummaryTypeDef",
    "DelegationTargetOutputTypeDef",
    "DelegationTargetTypeDef",
    "DelegationTargetUnionTypeDef",
    "DelegationTransitionTypeDef",
    "DeleteAccessGroupInputTypeDef",
    "DeleteCapabilityInputTypeDef",
    "DeletePackageInputTypeDef",
    "DisassociateCapabilityGrantInputTypeDef",
    "GetAccessGroupInputTypeDef",
    "GetAccessGroupOutputTypeDef",
    "GetAccessGroupPolicyInputTypeDef",
    "GetAccessGroupPolicyOutputTypeDef",
    "GetCapabilityGrantInputTypeDef",
    "GetCapabilityGrantOutputTypeDef",
    "GetCapabilityInputTypeDef",
    "GetCapabilityOutputTypeDef",
    "GetDelegationInputTypeDef",
    "GetDelegationOutputTypeDef",
    "GetLinkedAccountInputTypeDef",
    "GetLinkedAccountOutputTypeDef",
    "GetPackageInputTypeDef",
    "GetPackageOutputTypeDef",
    "GetSettingsOutputTypeDef",
    "GrantStatusFilterTypeDef",
    "GrantTypeFilterTypeDef",
    "LinkedAccountDetailTypeDef",
    "LinkedAccountSummaryTypeDef",
    "ListAccessGroupsInputPaginateTypeDef",
    "ListAccessGroupsInputTypeDef",
    "ListAccessGroupsOutputTypeDef",
    "ListCapabilitiesInputPaginateTypeDef",
    "ListCapabilitiesInputTypeDef",
    "ListCapabilitiesOutputTypeDef",
    "ListCapabilityGrantsInputPaginateTypeDef",
    "ListCapabilityGrantsInputTypeDef",
    "ListCapabilityGrantsOutputTypeDef",
    "ListDelegationsInputPaginateTypeDef",
    "ListDelegationsInputTypeDef",
    "ListDelegationsOutputTypeDef",
    "ListLinkedAccountsInputPaginateTypeDef",
    "ListLinkedAccountsInputTypeDef",
    "ListLinkedAccountsOutputTypeDef",
    "ListPackagesInputPaginateTypeDef",
    "ListPackagesInputTypeDef",
    "ListPackagesOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "OrganizationTargetTypeDef",
    "OrganizationalUnitsTargetOutputTypeDef",
    "OrganizationalUnitsTargetTypeDef",
    "PackageDetailTypeDef",
    "PackageSummaryTypeDef",
    "PaginatorConfigTypeDef",
    "ParameterValueTypeDef",
    "PutAccessGroupPolicyInputTypeDef",
    "RejectDelegationInputTypeDef",
    "RejectDelegationOutputTypeDef",
    "RejectDelegationRenewalInputTypeDef",
    "RejectDelegationRenewalOutputTypeDef",
    "RenewalStatusFilterTypeDef",
    "ResponseMetadataTypeDef",
    "RevokeDelegationInputTypeDef",
    "RevokeDelegationOutputTypeDef",
    "SessionContextMappingTypeDef",
    "SettingsDetailTypeDef",
    "StringFilterTypeDef",
    "TagResourceInputTypeDef",
    "TimestampTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateAccessGroupInputTypeDef",
    "UpdateAccessGroupOutputTypeDef",
    "UpdateLinkedAccountInputTypeDef",
    "UpdateLinkedAccountOutputTypeDef",
    "UpdateSettingsInputTypeDef",
    "UpdateSettingsOutputTypeDef",
)


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AcceptDelegationRenewalInputTypeDef(TypedDict):
    DelegationArn: str
    ClientToken: NotRequired[str]


class AccessGroupDetailTypeDef(TypedDict):
    AccessGroupArn: str
    Name: str
    CreatedAt: datetime
    UpdatedAt: datetime
    Description: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class AccessGroupSummaryTypeDef(TypedDict):
    AccessGroupArn: str
    Name: str
    CreatedAt: datetime
    UpdatedAt: datetime


class AssociateCapabilityGrantInputTypeDef(TypedDict):
    AccessGroupArn: str
    CapabilityGrantArn: str
    ClientToken: NotRequired[str]


class CancelDelegationInputTypeDef(TypedDict):
    DelegationArn: str
    ClientToken: NotRequired[str]


CapabilityParameterDefinitionTypeDef = TypedDict(
    "CapabilityParameterDefinitionTypeDef",
    {
        "Name": str,
        "Type": ParameterTypeType,
        "Description": str,
        "IsRequired": bool,
        "Source": Literal["SERVICE_PROVIDER"],
    },
)


class ParameterValueTypeDef(TypedDict):
    Name: str
    Value: str


CapabilityGrantSummaryTypeDef = TypedDict(
    "CapabilityGrantSummaryTypeDef",
    {
        "CapabilityGrantArn": str,
        "DelegationArn": str,
        "CapabilityArn": str,
        "LinkedAccountArn": str,
        "Type": GrantTypeType,
        "Status": GrantStatusType,
        "ExpiresAt": datetime,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
    },
)
CapabilitySummaryTypeDef = TypedDict(
    "CapabilitySummaryTypeDef",
    {
        "CapabilityArn": str,
        "OwnerType": OwnerTypeType,
        "Name": str,
        "Type": CapabilityTypeType,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "Description": NotRequired[str],
        "DefaultRoleName": NotRequired[str],
    },
)


class CapabilityTypeFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[CapabilityTypeType]


class CreateAccessGroupInputTypeDef(TypedDict):
    Name: str
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


TimestampTypeDef = Union[datetime, str]


class CreatePackageInputTypeDef(TypedDict):
    Name: str
    CapabilityArns: Sequence[str]
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class PackageDetailTypeDef(TypedDict):
    PackageArn: str
    OwnerType: OwnerTypeType
    Name: str
    CapabilityArns: list[str]
    CreatedAt: datetime
    UpdatedAt: datetime
    Description: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class DelegationStatusFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[DelegationStatusType]


class DelegationSummaryTypeDef(TypedDict):
    DelegationArn: str
    PackageArn: str
    TargetAccountId: str
    Status: DelegationStatusType
    ExpiresAt: datetime
    CreatedAt: datetime
    UpdatedAt: datetime
    StatusReason: NotRequired[str]
    Description: NotRequired[str]
    AcceptedAt: NotRequired[datetime]
    RevokedAt: NotRequired[datetime]
    RenewalStatus: NotRequired[RenewalStatusType]
    TargetName: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class OrganizationTargetTypeDef(TypedDict):
    ManagementAccountId: str


class OrganizationalUnitsTargetOutputTypeDef(TypedDict):
    ManagementAccountId: str
    OrganizationalUnitIds: list[str]


class OrganizationalUnitsTargetTypeDef(TypedDict):
    ManagementAccountId: str
    OrganizationalUnitIds: Sequence[str]


class DeleteAccessGroupInputTypeDef(TypedDict):
    AccessGroupArn: str
    ClientToken: NotRequired[str]


class DeleteCapabilityInputTypeDef(TypedDict):
    CapabilityArn: str
    ClientToken: NotRequired[str]


class DeletePackageInputTypeDef(TypedDict):
    PackageArn: str
    ClientToken: NotRequired[str]


class DisassociateCapabilityGrantInputTypeDef(TypedDict):
    AccessGroupArn: str
    CapabilityGrantArn: str
    ClientToken: NotRequired[str]


class GetAccessGroupInputTypeDef(TypedDict):
    AccessGroupArn: str


class GetAccessGroupPolicyInputTypeDef(TypedDict):
    AccessGroupArn: str


class GetCapabilityGrantInputTypeDef(TypedDict):
    CapabilityGrantArn: str


class GetCapabilityInputTypeDef(TypedDict):
    CapabilityArn: str


class GetDelegationInputTypeDef(TypedDict):
    DelegationArn: str


class GetLinkedAccountInputTypeDef(TypedDict):
    LinkedAccountArn: str


class LinkedAccountDetailTypeDef(TypedDict):
    LinkedAccountArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    DisplayName: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class GetPackageInputTypeDef(TypedDict):
    PackageArn: str


class GrantStatusFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[GrantStatusType]


class GrantTypeFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[GrantTypeType]


class LinkedAccountSummaryTypeDef(TypedDict):
    LinkedAccountArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    DisplayName: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class StringFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[str]


class RenewalStatusFilterTypeDef(TypedDict):
    Comparison: FilterComparisonType
    Value: NotRequired[RenewalStatusType]


class PackageSummaryTypeDef(TypedDict):
    PackageArn: str
    OwnerType: OwnerTypeType
    Name: str
    CapabilityArns: list[str]
    CreatedAt: datetime
    UpdatedAt: datetime
    Description: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    ResourceArn: str


class PutAccessGroupPolicyInputTypeDef(TypedDict):
    AccessGroupArn: str
    PolicyDocument: str
    ClientToken: NotRequired[str]


class RejectDelegationInputTypeDef(TypedDict):
    DelegationArn: str
    ClientToken: NotRequired[str]
    StatusReason: NotRequired[str]


class RejectDelegationRenewalInputTypeDef(TypedDict):
    DelegationArn: str
    ClientToken: NotRequired[str]
    StatusReason: NotRequired[str]


class RevokeDelegationInputTypeDef(TypedDict):
    DelegationArn: str
    ClientToken: NotRequired[str]
    StatusReason: NotRequired[str]


class SessionContextMappingTypeDef(TypedDict):
    OperatorEntity: str
    Operator: str
    OperatorDepartment: NotRequired[str]
    OperatorTeam: NotRequired[str]


class TagResourceInputTypeDef(TypedDict):
    ResourceArn: str
    Tags: Mapping[str, str]
    ClientToken: NotRequired[str]


class UntagResourceInputTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]
    ClientToken: NotRequired[str]


class UpdateAccessGroupInputTypeDef(TypedDict):
    AccessGroupArn: str
    ClientToken: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateLinkedAccountInputTypeDef(TypedDict):
    LinkedAccountArn: str
    ClientToken: NotRequired[str]
    DisplayName: NotRequired[str]


class GetAccessGroupPolicyOutputTypeDef(TypedDict):
    PolicyDocument: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceOutputTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAccessGroupOutputTypeDef(TypedDict):
    AccessGroup: AccessGroupDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAccessGroupOutputTypeDef(TypedDict):
    AccessGroup: AccessGroupDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAccessGroupOutputTypeDef(TypedDict):
    AccessGroup: AccessGroupDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAccessGroupsOutputTypeDef(TypedDict):
    AccessGroups: list[AccessGroupSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


CapabilityDetailTypeDef = TypedDict(
    "CapabilityDetailTypeDef",
    {
        "CapabilityArn": str,
        "OwnerType": OwnerTypeType,
        "Name": str,
        "Type": CapabilityTypeType,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "Description": NotRequired[str],
        "DefaultRoleName": NotRequired[str],
        "ManagedPolicyArns": NotRequired[list[str]],
        "PolicyDocument": NotRequired[str],
        "ParameterDefinitions": NotRequired[list[CapabilityParameterDefinitionTypeDef]],
        "Tags": NotRequired[dict[str, str]],
    },
)
CreateCapabilityInputTypeDef = TypedDict(
    "CreateCapabilityInputTypeDef",
    {
        "Name": str,
        "Type": CapabilityTypeType,
        "ClientToken": NotRequired[str],
        "Description": NotRequired[str],
        "DefaultRoleName": NotRequired[str],
        "ManagedPolicyArns": NotRequired[Sequence[str]],
        "PolicyDocument": NotRequired[str],
        "ParameterDefinitions": NotRequired[Sequence[CapabilityParameterDefinitionTypeDef]],
        "Tags": NotRequired[Mapping[str, str]],
    },
)
CapabilityGrantDetailTypeDef = TypedDict(
    "CapabilityGrantDetailTypeDef",
    {
        "CapabilityGrantArn": str,
        "DelegationArn": str,
        "CapabilityArn": str,
        "LinkedAccountArn": str,
        "Type": GrantTypeType,
        "Status": GrantStatusType,
        "ExpiresAt": datetime,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "RoleArn": NotRequired[str],
        "Parameters": NotRequired[list[ParameterValueTypeDef]],
        "Tags": NotRequired[dict[str, str]],
    },
)


class DelegationCapabilityParameterTypeDef(TypedDict):
    CapabilityArn: str
    Parameters: NotRequired[Sequence[ParameterValueTypeDef]]
    RoleName: NotRequired[str]


class DelegationCapabilityTypeDef(TypedDict):
    CapabilityArn: str
    CapabilityName: NotRequired[str]
    Description: NotRequired[str]
    GrantType: NotRequired[GrantTypeType]
    RoleName: NotRequired[str]
    Parameters: NotRequired[list[ParameterValueTypeDef]]
    ManagedPolicyArns: NotRequired[list[str]]
    PolicyDocument: NotRequired[str]


class ListCapabilityGrantsOutputTypeDef(TypedDict):
    CapabilityGrants: list[CapabilityGrantSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCapabilitiesOutputTypeDef(TypedDict):
    Capabilities: list[CapabilitySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateDelegationRenewalInputTypeDef(TypedDict):
    DelegationArn: str
    ProposedExpiresAt: TimestampTypeDef
    ClientToken: NotRequired[str]
    Message: NotRequired[str]


class CreatePackageOutputTypeDef(TypedDict):
    Package: PackageDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPackageOutputTypeDef(TypedDict):
    Package: PackageDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListDelegationsOutputTypeDef(TypedDict):
    Delegations: list[DelegationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DelegationTargetOutputTypeDef(TypedDict):
    Account: NotRequired[str]
    Organization: NotRequired[OrganizationTargetTypeDef]
    OrganizationalUnits: NotRequired[OrganizationalUnitsTargetOutputTypeDef]


class DelegationTargetTypeDef(TypedDict):
    Account: NotRequired[str]
    Organization: NotRequired[OrganizationTargetTypeDef]
    OrganizationalUnits: NotRequired[OrganizationalUnitsTargetTypeDef]


class GetLinkedAccountOutputTypeDef(TypedDict):
    LinkedAccount: LinkedAccountDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLinkedAccountOutputTypeDef(TypedDict):
    LinkedAccount: LinkedAccountDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListLinkedAccountsOutputTypeDef(TypedDict):
    LinkedAccounts: list[LinkedAccountSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAccessGroupsInputPaginateTypeDef(TypedDict):
    Name: NotRequired[Sequence[StringFilterTypeDef]]
    CapabilityGrantArn: NotRequired[Sequence[StringFilterTypeDef]]
    LinkedAccountArn: NotRequired[Sequence[StringFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccessGroupsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Name: NotRequired[Sequence[StringFilterTypeDef]]
    CapabilityGrantArn: NotRequired[Sequence[StringFilterTypeDef]]
    LinkedAccountArn: NotRequired[Sequence[StringFilterTypeDef]]


ListCapabilitiesInputPaginateTypeDef = TypedDict(
    "ListCapabilitiesInputPaginateTypeDef",
    {
        "OwnerType": OwnerTypeType,
        "Name": NotRequired[Sequence[StringFilterTypeDef]],
        "Type": NotRequired[Sequence[CapabilityTypeFilterTypeDef]],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListCapabilitiesInputTypeDef = TypedDict(
    "ListCapabilitiesInputTypeDef",
    {
        "OwnerType": OwnerTypeType,
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
        "Name": NotRequired[Sequence[StringFilterTypeDef]],
        "Type": NotRequired[Sequence[CapabilityTypeFilterTypeDef]],
    },
)
ListCapabilityGrantsInputPaginateTypeDef = TypedDict(
    "ListCapabilityGrantsInputPaginateTypeDef",
    {
        "AccessGroupArn": NotRequired[Sequence[StringFilterTypeDef]],
        "CapabilityArn": NotRequired[Sequence[StringFilterTypeDef]],
        "DelegationArn": NotRequired[Sequence[StringFilterTypeDef]],
        "LinkedAccountArn": NotRequired[Sequence[StringFilterTypeDef]],
        "Status": NotRequired[Sequence[GrantStatusFilterTypeDef]],
        "Type": NotRequired[Sequence[GrantTypeFilterTypeDef]],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListCapabilityGrantsInputTypeDef = TypedDict(
    "ListCapabilityGrantsInputTypeDef",
    {
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
        "AccessGroupArn": NotRequired[Sequence[StringFilterTypeDef]],
        "CapabilityArn": NotRequired[Sequence[StringFilterTypeDef]],
        "DelegationArn": NotRequired[Sequence[StringFilterTypeDef]],
        "LinkedAccountArn": NotRequired[Sequence[StringFilterTypeDef]],
        "Status": NotRequired[Sequence[GrantStatusFilterTypeDef]],
        "Type": NotRequired[Sequence[GrantTypeFilterTypeDef]],
    },
)


class ListLinkedAccountsInputPaginateTypeDef(TypedDict):
    DisplayName: NotRequired[Sequence[StringFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListLinkedAccountsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    DisplayName: NotRequired[Sequence[StringFilterTypeDef]]


class ListPackagesInputPaginateTypeDef(TypedDict):
    Name: NotRequired[Sequence[StringFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPackagesInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Name: NotRequired[Sequence[StringFilterTypeDef]]


class ListDelegationsInputPaginateTypeDef(TypedDict):
    Direction: NotRequired[DelegationDirectionType]
    Status: NotRequired[Sequence[DelegationStatusFilterTypeDef]]
    RenewalStatus: NotRequired[Sequence[RenewalStatusFilterTypeDef]]
    TargetAccountId: NotRequired[Sequence[StringFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDelegationsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Direction: NotRequired[DelegationDirectionType]
    Status: NotRequired[Sequence[DelegationStatusFilterTypeDef]]
    RenewalStatus: NotRequired[Sequence[RenewalStatusFilterTypeDef]]
    TargetAccountId: NotRequired[Sequence[StringFilterTypeDef]]


class ListPackagesOutputTypeDef(TypedDict):
    Packages: list[PackageSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SettingsDetailTypeDef(TypedDict):
    SessionContextMapping: SessionContextMappingTypeDef
    CreatedAt: datetime
    UpdatedAt: datetime


class UpdateSettingsInputTypeDef(TypedDict):
    SessionContextMapping: SessionContextMappingTypeDef
    ClientToken: NotRequired[str]


class CreateCapabilityOutputTypeDef(TypedDict):
    Capability: CapabilityDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCapabilityOutputTypeDef(TypedDict):
    Capability: CapabilityDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCapabilityGrantOutputTypeDef(TypedDict):
    CapabilityGrant: CapabilityGrantDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AcceptDelegationInputTypeDef(TypedDict):
    DelegationArn: str
    Acknowledgments: Sequence[Literal["POLICY_AND_SCOPE_REVIEWED"]]
    ClientToken: NotRequired[str]
    CapabilityParameters: NotRequired[Sequence[DelegationCapabilityParameterTypeDef]]


class DelegationDetailTypeDef(TypedDict):
    DelegationArn: str
    PackageArn: str
    TargetAccountId: str
    Status: DelegationStatusType
    ExpiresAt: datetime
    CreatedAt: datetime
    UpdatedAt: datetime
    Target: DelegationTargetOutputTypeDef
    StatusReason: NotRequired[str]
    Description: NotRequired[str]
    AcceptedAt: NotRequired[datetime]
    RevokedAt: NotRequired[datetime]
    RenewalStatus: NotRequired[RenewalStatusType]
    ProposedExpiresAt: NotRequired[datetime]
    DefaultAccessGroupArn: NotRequired[str]
    TargetName: NotRequired[str]
    Message: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    RoleTags: NotRequired[dict[str, str]]
    AcceptanceAcknowledgments: NotRequired[list[Literal["POLICY_AND_SCOPE_REVIEWED"]]]


class DelegationTransitionTypeDef(TypedDict):
    DelegationArn: str
    PackageArn: str
    TargetAccountId: str
    Status: DelegationStatusType
    ExpiresAt: datetime
    CreatedAt: datetime
    UpdatedAt: datetime
    Target: DelegationTargetOutputTypeDef
    StatusReason: NotRequired[str]
    Description: NotRequired[str]
    AcceptedAt: NotRequired[datetime]
    RevokedAt: NotRequired[datetime]
    RenewalStatus: NotRequired[RenewalStatusType]
    AcceptanceAcknowledgments: NotRequired[list[Literal["POLICY_AND_SCOPE_REVIEWED"]]]


DelegationTargetUnionTypeDef = Union[DelegationTargetTypeDef, DelegationTargetOutputTypeDef]


class GetSettingsOutputTypeDef(TypedDict):
    Settings: SettingsDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateSettingsOutputTypeDef(TypedDict):
    Settings: SettingsDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CancelDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDelegationRenewalOutputTypeDef(TypedDict):
    Delegation: DelegationDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationDetailTypeDef
    Capabilities: list[DelegationCapabilityTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AcceptDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationTransitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AcceptDelegationRenewalOutputTypeDef(TypedDict):
    Delegation: DelegationTransitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RejectDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationTransitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RejectDelegationRenewalOutputTypeDef(TypedDict):
    Delegation: DelegationTransitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RevokeDelegationOutputTypeDef(TypedDict):
    Delegation: DelegationTransitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDelegationInputTypeDef(TypedDict):
    PackageArn: str
    DefaultAccessGroupArn: str
    Target: DelegationTargetUnionTypeDef
    ExpiresAt: TimestampTypeDef
    ClientToken: NotRequired[str]
    TargetName: NotRequired[str]
    Message: NotRequired[str]
    Description: NotRequired[str]
    CapabilityParameters: NotRequired[Sequence[DelegationCapabilityParameterTypeDef]]
    RoleTags: NotRequired[Mapping[str, str]]
    Tags: NotRequired[Mapping[str, str]]
