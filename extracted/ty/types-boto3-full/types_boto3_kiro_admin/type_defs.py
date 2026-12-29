"""
Type annotations for kiro-admin service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_kiro_admin.type_defs import AssignmentSummaryTypeDef

    data: AssignmentSummaryTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import datetime

from .literals import (
    AssignmentCategoryType,
    AssignmentTypeType,
    BatchDescribeErrorCodeType,
    CreditPurchaseStatusType,
    DeletionModeType,
    DeletionScopeType,
    PaymentModelType,
    PrincipalTypeType,
    ProfileStatusType,
    RecommendationsWithReferencesPreferenceType,
    SubscriptionStartTypeType,
    SubscriptionTypeType,
    UsageLimitScopeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AssignmentSummaryTypeDef",
    "BatchDescribeGroupsErrorTypeDef",
    "BatchDescribeGroupsRequestTypeDef",
    "BatchDescribeGroupsResponseTypeDef",
    "BatchDescribeUsersErrorTypeDef",
    "BatchDescribeUsersRequestTypeDef",
    "BatchDescribeUsersResponseTypeDef",
    "CreateAssignmentRequestTypeDef",
    "CreateProfileRequestTypeDef",
    "CreateProfileResponseTypeDef",
    "CreditPoolTypeDef",
    "CreditPurchaseTypeDef",
    "DeleteAssignmentRequestTypeDef",
    "DeleteProfileRequestTypeDef",
    "ExternalIdentityDetailsTypeDef",
    "ExternalIdentitySourceTypeDef",
    "GetPaymentModelEligibilityResponseTypeDef",
    "GroupTypeDef",
    "IdentityDetailsTypeDef",
    "IdentitySourceTypeDef",
    "ListAssignmentsRequestPaginateTypeDef",
    "ListAssignmentsRequestTypeDef",
    "ListAssignmentsResponseTypeDef",
    "ListCreditPurchasesRequestPaginateTypeDef",
    "ListCreditPurchasesRequestTypeDef",
    "ListCreditPurchasesResponseTypeDef",
    "ListGroupsRequestPaginateTypeDef",
    "ListGroupsRequestTypeDef",
    "ListGroupsResponseTypeDef",
    "ListProfilesRequestPaginateTypeDef",
    "ListProfilesRequestTypeDef",
    "ListProfilesRequestWaitTypeDef",
    "ListProfilesResponseTypeDef",
    "ListUsageLimitsRequestPaginateTypeDef",
    "ListUsageLimitsRequestTypeDef",
    "ListUsageLimitsResponseTypeDef",
    "ListUsersRequestPaginateTypeDef",
    "ListUsersRequestTypeDef",
    "ListUsersResponseTypeDef",
    "NameTypeDef",
    "OIDCClaimKeysTypeDef",
    "PaginatorConfigTypeDef",
    "ProfileTypeDef",
    "ReferenceTrackerConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "SSOIdentityDetailsTypeDef",
    "SSOIdentitySourceTypeDef",
    "SetUsageLimitRequestTypeDef",
    "SetUsageLimitResponseTypeDef",
    "TagTypeDef",
    "UpdateAssignmentRequestTypeDef",
    "UpdateProfileRequestTypeDef",
    "UpdateProfileResponseTypeDef",
    "UsageLimitSummaryTypeDef",
    "UserTypeDef",
    "WaiterConfigTypeDef",
)


class AssignmentSummaryTypeDef(TypedDict):
    principalId: str
    principalType: PrincipalTypeType
    subscriptionType: SubscriptionTypeType
    createdAt: NotRequired[datetime]
    expiresAt: NotRequired[datetime]
    scheduledSubscriptionType: NotRequired[SubscriptionTypeType]
    scheduledChangeAt: NotRequired[datetime]


class BatchDescribeGroupsErrorTypeDef(TypedDict):
    groupId: str
    code: BatchDescribeErrorCodeType
    message: str


class BatchDescribeGroupsRequestTypeDef(TypedDict):
    profileArn: str
    groupIds: Sequence[str]


class GroupTypeDef(TypedDict):
    groupId: str
    name: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class BatchDescribeUsersErrorTypeDef(TypedDict):
    userId: str
    code: BatchDescribeErrorCodeType
    message: str


class BatchDescribeUsersRequestTypeDef(TypedDict):
    profileArn: str
    userIds: Sequence[str]


class CreateAssignmentRequestTypeDef(TypedDict):
    principalId: NotRequired[str]
    principalType: NotRequired[PrincipalTypeType]
    subscriptionType: NotRequired[SubscriptionTypeType]
    assignmentType: NotRequired[AssignmentTypeType]


class ReferenceTrackerConfigurationTypeDef(TypedDict):
    recommendationsWithReferences: RecommendationsWithReferencesPreferenceType


class TagTypeDef(TypedDict):
    key: str
    value: str


class CreditPoolTypeDef(TypedDict):
    arn: str


class CreditPurchaseTypeDef(TypedDict):
    entitlementId: str
    quantity: int
    status: CreditPurchaseStatusType
    source: NotRequired[Literal["MANUAL"]]
    createdAt: NotRequired[datetime]
    expiresAt: NotRequired[datetime]


class DeleteAssignmentRequestTypeDef(TypedDict):
    principalId: NotRequired[str]
    principalType: NotRequired[PrincipalTypeType]
    deletionMode: NotRequired[DeletionModeType]
    subscriptionType: NotRequired[SubscriptionTypeType]
    deletionScope: NotRequired[DeletionScopeType]


class DeleteProfileRequestTypeDef(TypedDict):
    profileArn: str


class ExternalIdentityDetailsTypeDef(TypedDict):
    issuerUrl: NotRequired[str]
    clientId: NotRequired[str]
    scimEndpoint: NotRequired[str]
    subscriptionStartType: NotRequired[SubscriptionStartTypeType]
    jitSubscriptionRoleArn: NotRequired[str]


class OIDCClaimKeysTypeDef(TypedDict):
    tokenIdClaimKey: str
    userIdClaimKey: str
    appClaimKey: str


class SSOIdentityDetailsTypeDef(TypedDict):
    instanceArn: str
    ssoRegion: NotRequired[str]


class SSOIdentitySourceTypeDef(TypedDict):
    instanceArn: str
    ssoRegion: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAssignmentsRequestTypeDef(TypedDict):
    assignmentCategory: AssignmentCategoryType
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCreditPurchasesRequestTypeDef(TypedDict):
    status: NotRequired[CreditPurchaseStatusType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListGroupsRequestTypeDef(TypedDict):
    profileArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListProfilesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class ListUsageLimitsRequestTypeDef(TypedDict):
    scope: NotRequired[UsageLimitScopeType]
    scopeId: NotRequired[str]
    resourceType: NotRequired[Literal["CREDIT"]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class UsageLimitSummaryTypeDef(TypedDict):
    scope: UsageLimitScopeType
    scopeId: str
    resourceType: Literal["CREDIT"]
    effectiveFrom: datetime
    usageLimit: NotRequired[float]


class ListUsersRequestTypeDef(TypedDict):
    profileArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class NameTypeDef(TypedDict):
    familyName: NotRequired[str]
    givenName: NotRequired[str]


class SetUsageLimitRequestTypeDef(TypedDict):
    scope: UsageLimitScopeType
    scopeId: str
    resourceType: Literal["CREDIT"]
    usageLimit: NotRequired[float]
    clientToken: NotRequired[str]


class UpdateAssignmentRequestTypeDef(TypedDict):
    principalId: str
    principalType: PrincipalTypeType
    subscriptionType: NotRequired[SubscriptionTypeType]


class BatchDescribeGroupsResponseTypeDef(TypedDict):
    groups: list[GroupTypeDef]
    errors: list[BatchDescribeGroupsErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProfileResponseTypeDef(TypedDict):
    profileArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetPaymentModelEligibilityResponseTypeDef(TypedDict):
    paymentModel: PaymentModelType
    isMemberAccount: bool
    isSorSupported: bool
    isIndividualSubscriptionAllowed: bool
    ResponseMetadata: ResponseMetadataTypeDef


class ListAssignmentsResponseTypeDef(TypedDict):
    assignments: list[AssignmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListGroupsResponseTypeDef(TypedDict):
    groups: list[GroupTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class SetUsageLimitResponseTypeDef(TypedDict):
    scope: UsageLimitScopeType
    scopeId: str
    resourceType: Literal["CREDIT"]
    usageLimit: float
    effectiveFrom: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProfileResponseTypeDef(TypedDict):
    profileArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProfileRequestTypeDef(TypedDict):
    profileArn: str
    profileName: NotRequired[str]
    description: NotRequired[str]
    referenceTrackerConfiguration: NotRequired[ReferenceTrackerConfigurationTypeDef]
    kmsKeyArn: NotRequired[str]


class ListCreditPurchasesResponseTypeDef(TypedDict):
    creditPurchases: list[CreditPurchaseTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ExternalIdentitySourceTypeDef(TypedDict):
    issuerUrl: str
    clientId: str
    subscriptionStartType: NotRequired[SubscriptionStartTypeType]
    jitSubscriptionRoleArn: NotRequired[str]
    oidcClaimKeys: NotRequired[OIDCClaimKeysTypeDef]


class IdentityDetailsTypeDef(TypedDict):
    ssoIdentityDetails: NotRequired[SSOIdentityDetailsTypeDef]
    externalIdentityDetails: NotRequired[ExternalIdentityDetailsTypeDef]


class ListAssignmentsRequestPaginateTypeDef(TypedDict):
    assignmentCategory: AssignmentCategoryType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCreditPurchasesRequestPaginateTypeDef(TypedDict):
    status: NotRequired[CreditPurchaseStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGroupsRequestPaginateTypeDef(TypedDict):
    profileArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProfilesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsageLimitsRequestPaginateTypeDef(TypedDict):
    scope: NotRequired[UsageLimitScopeType]
    scopeId: NotRequired[str]
    resourceType: NotRequired[Literal["CREDIT"]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsersRequestPaginateTypeDef(TypedDict):
    profileArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProfilesRequestWaitTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListUsageLimitsResponseTypeDef(TypedDict):
    usageLimits: list[UsageLimitSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UserTypeDef(TypedDict):
    userId: str
    name: NotRequired[str]
    fullName: NotRequired[NameTypeDef]


class IdentitySourceTypeDef(TypedDict):
    ssoIdentitySource: NotRequired[SSOIdentitySourceTypeDef]
    externalIdentitySource: NotRequired[ExternalIdentitySourceTypeDef]


class ProfileTypeDef(TypedDict):
    arn: str
    profileName: str
    identityDetails: NotRequired[IdentityDetailsTypeDef]
    description: NotRequired[str]
    status: NotRequired[ProfileStatusType]
    creditPools: NotRequired[list[CreditPoolTypeDef]]


class BatchDescribeUsersResponseTypeDef(TypedDict):
    users: list[UserTypeDef]
    errors: list[BatchDescribeUsersErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListUsersResponseTypeDef(TypedDict):
    users: list[UserTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateProfileRequestTypeDef(TypedDict):
    identitySource: IdentitySourceTypeDef
    profileName: str
    referenceTrackerConfiguration: ReferenceTrackerConfigurationTypeDef
    description: NotRequired[str]
    clientToken: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    tags: NotRequired[Sequence[TagTypeDef]]


class ListProfilesResponseTypeDef(TypedDict):
    profiles: list[ProfileTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
