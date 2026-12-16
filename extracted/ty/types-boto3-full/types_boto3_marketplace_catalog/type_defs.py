"""
Type annotations for marketplace-catalog service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_marketplace_catalog/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_marketplace_catalog.type_defs import AMISecurityFiltersTypeDef

    data: AMISecurityFiltersTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from typing import Any

from .literals import (
    AmiProductSortByType,
    AmiProductVisibilityStringType,
    AssessmentResultType,
    ChangeStatusType,
    ContainerProductSortByType,
    ContainerProductVisibilityStringType,
    ContentRecommendationStatusType,
    ControlAssessmentResultType,
    DataProductSortByType,
    DataProductVisibilityStringType,
    ExpressPrivateOfferConfigurationSortByType,
    ExpressPrivateOfferConfigurationStateStringType,
    FailureCodeType,
    IntentType,
    ListingFindingStatusType,
    ListingQualityTierType,
    MachineLearningProductSortByType,
    MachineLearningProductVisibilityStringType,
    OfferCreatedBySourceStringType,
    OfferSetSortByType,
    OfferSetStateStringType,
    OfferSortByType,
    OfferStateStringType,
    OfferTargetAgreementIntentStringType,
    OfferTargetingStringType,
    OwnershipTypeType,
    PrincipalOfferSortByType,
    PrincipalOfferStateStringType,
    RecommendationSeverityType,
    RecommendedFeatureIdType,
    RecommendedFeatureStatusType,
    ResaleAuthorizationResellerRoleStringType,
    ResaleAuthorizationSortByType,
    ResaleAuthorizationStatusStringType,
    SaaSProductSortByType,
    SaaSProductVisibilityStringType,
    SortOrderType,
    SubsidiaryAuthorizationSortByType,
    SubsidiaryAuthorizationStatusStringType,
    VerificationSourceType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AMISecurityFiltersTypeDef",
    "AMISecuritySummaryTypeDef",
    "AdditionalResourceTypeDef",
    "AdditionalResourcesAlternativeTypeDef",
    "AmiProductEntityIdFilterTypeDef",
    "AmiProductFiltersTypeDef",
    "AmiProductLastModifiedDateFilterDateRangeTypeDef",
    "AmiProductLastModifiedDateFilterTypeDef",
    "AmiProductSortTypeDef",
    "AmiProductSummaryTypeDef",
    "AmiProductTitleFilterTypeDef",
    "AmiProductVisibilityFilterTypeDef",
    "AssessmentSummaryTypeDef",
    "AssessmentTargetFilterTypeDef",
    "AssessmentTargetSummaryTypeDef",
    "BatchDescribeEntitiesRequestTypeDef",
    "BatchDescribeEntitiesResponseTypeDef",
    "BatchDescribeErrorDetailTypeDef",
    "CancelChangeSetRequestTypeDef",
    "CancelChangeSetResponseTypeDef",
    "CaseStudiesAlternativeTypeDef",
    "ChangeSetSummaryListItemTypeDef",
    "ChangeSummaryTypeDef",
    "ChangeTypeDef",
    "ContainerProductEntityIdFilterTypeDef",
    "ContainerProductFiltersTypeDef",
    "ContainerProductLastModifiedDateFilterDateRangeTypeDef",
    "ContainerProductLastModifiedDateFilterTypeDef",
    "ContainerProductSortTypeDef",
    "ContainerProductSummaryTypeDef",
    "ContainerProductTitleFilterTypeDef",
    "ContainerProductVisibilityFilterTypeDef",
    "ContainerSecurityFiltersTypeDef",
    "ContainerSecuritySummaryTypeDef",
    "ContentAlternativesTypeDef",
    "ContentRecommendationTypeDef",
    "ControlAssessmentTypeDef",
    "ControlErrorTypeDef",
    "ControlInputTypeDef",
    "ControlSummaryTypeDef",
    "DataProductEntityIdFilterTypeDef",
    "DataProductFiltersTypeDef",
    "DataProductLastModifiedDateFilterDateRangeTypeDef",
    "DataProductLastModifiedDateFilterTypeDef",
    "DataProductSortTypeDef",
    "DataProductSummaryTypeDef",
    "DataProductTitleFilterTypeDef",
    "DataProductVisibilityFilterTypeDef",
    "DeleteResourcePolicyRequestTypeDef",
    "DescribeAssessmentRequestPaginateTypeDef",
    "DescribeAssessmentRequestTypeDef",
    "DescribeAssessmentResponseTypeDef",
    "DescribeChangeSetRequestTypeDef",
    "DescribeChangeSetResponseTypeDef",
    "DescribeEntityRequestTypeDef",
    "DescribeEntityResponseTypeDef",
    "EntityDetailTypeDef",
    "EntityRequestTypeDef",
    "EntitySummaryTypeDef",
    "EntityTypeDef",
    "EntityTypeFiltersTypeDef",
    "EntityTypeSortTypeDef",
    "ErrorDetailTypeDef",
    "ErrorScopeTypeDef",
    "ExpressPrivateOfferConfigurationEntityIdFilterTypeDef",
    "ExpressPrivateOfferConfigurationFiltersTypeDef",
    "ExpressPrivateOfferConfigurationProductIdFilterTypeDef",
    "ExpressPrivateOfferConfigurationSortTypeDef",
    "ExpressPrivateOfferConfigurationStateFilterTypeDef",
    "ExpressPrivateOfferConfigurationSummaryTypeDef",
    "FeatureRecommendationTypeDef",
    "FeatureRecommendationsTypeDef",
    "FilterTypeDef",
    "FollowUpQuestionTypeDef",
    "FrameworkFiltersTypeDef",
    "FrameworkSummaryTypeDef",
    "GetResourcePolicyRequestTypeDef",
    "GetResourcePolicyResponseTypeDef",
    "ListAssessmentsRequestPaginateTypeDef",
    "ListAssessmentsRequestTypeDef",
    "ListAssessmentsResponseTypeDef",
    "ListChangeSetsRequestPaginateTypeDef",
    "ListChangeSetsRequestTypeDef",
    "ListChangeSetsResponseTypeDef",
    "ListEntitiesRequestPaginateTypeDef",
    "ListEntitiesRequestTypeDef",
    "ListEntitiesResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListingCaseStudyTypeDef",
    "ListingFindingTypeDef",
    "ListingQualitySummaryTypeDef",
    "ListingRecommendationsSummaryTypeDef",
    "ListingRecommendationsTypeDef",
    "ListingUseCaseTypeDef",
    "MachineLearningProductEntityIdFilterTypeDef",
    "MachineLearningProductFiltersTypeDef",
    "MachineLearningProductLastModifiedDateFilterDateRangeTypeDef",
    "MachineLearningProductLastModifiedDateFilterTypeDef",
    "MachineLearningProductSortTypeDef",
    "MachineLearningProductSummaryTypeDef",
    "MachineLearningProductTitleFilterTypeDef",
    "MachineLearningProductVisibilityFilterTypeDef",
    "OfferAvailabilityEndDateFilterDateRangeTypeDef",
    "OfferAvailabilityEndDateFilterTypeDef",
    "OfferBuyerAccountsFilterTypeDef",
    "OfferCreatedBySourceFilterTypeDef",
    "OfferEntityIdFilterTypeDef",
    "OfferFiltersTypeDef",
    "OfferLastModifiedDateFilterDateRangeTypeDef",
    "OfferLastModifiedDateFilterTypeDef",
    "OfferNameFilterTypeDef",
    "OfferProductIdFilterTypeDef",
    "OfferReleaseDateFilterDateRangeTypeDef",
    "OfferReleaseDateFilterTypeDef",
    "OfferResaleAuthorizationIdFilterTypeDef",
    "OfferSetAssociatedOfferIdsFilterTypeDef",
    "OfferSetEntityIdFilterTypeDef",
    "OfferSetFiltersTypeDef",
    "OfferSetIdFilterTypeDef",
    "OfferSetLastModifiedDateFilterDateRangeTypeDef",
    "OfferSetLastModifiedDateFilterTypeDef",
    "OfferSetNameFilterTypeDef",
    "OfferSetReleaseDateFilterDateRangeTypeDef",
    "OfferSetReleaseDateFilterTypeDef",
    "OfferSetSolutionIdFilterTypeDef",
    "OfferSetSortTypeDef",
    "OfferSetStateFilterTypeDef",
    "OfferSetSummaryTypeDef",
    "OfferSortTypeDef",
    "OfferStateFilterTypeDef",
    "OfferSubsidiaryAuthorizationIdFilterTypeDef",
    "OfferSummaryTypeDef",
    "OfferTargetAgreementIdFilterTypeDef",
    "OfferTargetAgreementIntentFilterTypeDef",
    "OfferTargetingFilterTypeDef",
    "PaginatorConfigTypeDef",
    "PrincipalOfferAcceptanceStrategyFilterTypeDef",
    "PrincipalOfferAvailabilityEndDateFilterDateRangeTypeDef",
    "PrincipalOfferAvailabilityEndDateFilterTypeDef",
    "PrincipalOfferBuyerAccountsFilterTypeDef",
    "PrincipalOfferEntityIdFilterTypeDef",
    "PrincipalOfferFiltersTypeDef",
    "PrincipalOfferLastModifiedDateFilterDateRangeTypeDef",
    "PrincipalOfferLastModifiedDateFilterTypeDef",
    "PrincipalOfferNameFilterTypeDef",
    "PrincipalOfferReleaseDateFilterDateRangeTypeDef",
    "PrincipalOfferReleaseDateFilterTypeDef",
    "PrincipalOfferSortTypeDef",
    "PrincipalOfferStateFilterTypeDef",
    "PrincipalOfferSummaryTypeDef",
    "PrincipalOfferTargetAgreementIdFilterTypeDef",
    "PrincipalOfferTargetAgreementIntentFilterTypeDef",
    "ProductContentRecommendationsTypeDef",
    "PutResourcePolicyRequestTypeDef",
    "RecommendationCitationTypeDef",
    "ResaleAuthorizationAvailabilityEndDateFilterDateRangeTypeDef",
    "ResaleAuthorizationAvailabilityEndDateFilterTypeDef",
    "ResaleAuthorizationCreatedDateFilterDateRangeTypeDef",
    "ResaleAuthorizationCreatedDateFilterTypeDef",
    "ResaleAuthorizationEntityIdFilterTypeDef",
    "ResaleAuthorizationFiltersTypeDef",
    "ResaleAuthorizationIssuerAccountIdFilterTypeDef",
    "ResaleAuthorizationLastModifiedDateFilterDateRangeTypeDef",
    "ResaleAuthorizationLastModifiedDateFilterTypeDef",
    "ResaleAuthorizationManufacturerAccountIdFilterTypeDef",
    "ResaleAuthorizationManufacturerLegalNameFilterTypeDef",
    "ResaleAuthorizationNameFilterTypeDef",
    "ResaleAuthorizationOfferExtendedStatusFilterTypeDef",
    "ResaleAuthorizationProductIdFilterTypeDef",
    "ResaleAuthorizationProductNameFilterTypeDef",
    "ResaleAuthorizationResellerAccountIDFilterTypeDef",
    "ResaleAuthorizationResellerLegalNameFilterTypeDef",
    "ResaleAuthorizationResellerRoleFilterTypeDef",
    "ResaleAuthorizationSortTypeDef",
    "ResaleAuthorizationSourceAuthorizationFilterTypeDef",
    "ResaleAuthorizationStatusFilterTypeDef",
    "ResaleAuthorizationSummaryTypeDef",
    "ResponseMetadataTypeDef",
    "SaaSProductEntityIdFilterTypeDef",
    "SaaSProductFiltersTypeDef",
    "SaaSProductLastModifiedDateFilterDateRangeTypeDef",
    "SaaSProductLastModifiedDateFilterTypeDef",
    "SaaSProductSortTypeDef",
    "SaaSProductSummaryTypeDef",
    "SaaSProductTitleFilterTypeDef",
    "SaaSProductVisibilityFilterTypeDef",
    "SolutionContentRecommendationsTypeDef",
    "SortTypeDef",
    "StartAssessmentRequestTypeDef",
    "StartAssessmentResponseTypeDef",
    "StartChangeSetRequestTypeDef",
    "StartChangeSetResponseTypeDef",
    "SubsidiaryAuthorizationCreatedDateFilterDateRangeTypeDef",
    "SubsidiaryAuthorizationCreatedDateFilterTypeDef",
    "SubsidiaryAuthorizationEntityIdFilterTypeDef",
    "SubsidiaryAuthorizationFiltersTypeDef",
    "SubsidiaryAuthorizationLastModifiedDateFilterDateRangeTypeDef",
    "SubsidiaryAuthorizationLastModifiedDateFilterTypeDef",
    "SubsidiaryAuthorizationNameFilterTypeDef",
    "SubsidiaryAuthorizationResourceIdFilterTypeDef",
    "SubsidiaryAuthorizationResourceNameFilterTypeDef",
    "SubsidiaryAuthorizationSortTypeDef",
    "SubsidiaryAuthorizationStatusFilterTypeDef",
    "SubsidiaryAuthorizationSubsidiaryAccountIdFilterTypeDef",
    "SubsidiaryAuthorizationSummaryTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TextAlternativeTypeDef",
    "TextListAlternativeTypeDef",
    "UntagResourceRequestTypeDef",
    "UseCasesAlternativeTypeDef",
)


class AMISecurityFiltersTypeDef(TypedDict):
    DeliveryOptionId: NotRequired[str]


class AMISecuritySummaryTypeDef(TypedDict):
    DeliveryOptionId: NotRequired[str]


AdditionalResourceTypeDef = TypedDict(
    "AdditionalResourceTypeDef",
    {
        "Type": str,
        "Text": str,
        "Url": str,
    },
)


class AmiProductEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class AmiProductTitleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class AmiProductVisibilityFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[AmiProductVisibilityStringType]]


class AmiProductLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class AmiProductSortTypeDef(TypedDict):
    SortBy: NotRequired[AmiProductSortByType]
    SortOrder: NotRequired[SortOrderType]


class AmiProductSummaryTypeDef(TypedDict):
    ProductTitle: NotRequired[str]
    Visibility: NotRequired[AmiProductVisibilityStringType]


class AssessmentTargetSummaryTypeDef(TypedDict):
    EntityId: NotRequired[str]
    ChangeSetId: NotRequired[str]


class AssessmentTargetFilterTypeDef(TypedDict):
    EntityId: NotRequired[str]
    ChangeSetId: NotRequired[str]
    EntityIds: NotRequired[Sequence[str]]


class EntityRequestTypeDef(TypedDict):
    Catalog: str
    EntityId: str


class BatchDescribeErrorDetailTypeDef(TypedDict):
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class EntityDetailTypeDef(TypedDict):
    EntityType: NotRequired[str]
    EntityArn: NotRequired[str]
    EntityIdentifier: NotRequired[str]
    LastModifiedDate: NotRequired[str]
    DetailsDocument: NotRequired[dict[str, Any]]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CancelChangeSetRequestTypeDef(TypedDict):
    Catalog: str
    ChangeSetId: str


class ListingCaseStudyTypeDef(TypedDict):
    Id: str
    Title: str
    Rationale: str


class ChangeSetSummaryListItemTypeDef(TypedDict):
    ChangeSetId: NotRequired[str]
    ChangeSetArn: NotRequired[str]
    ChangeSetName: NotRequired[str]
    StartTime: NotRequired[str]
    EndTime: NotRequired[str]
    Status: NotRequired[ChangeStatusType]
    EntityIdList: NotRequired[list[str]]
    FailureCode: NotRequired[FailureCodeType]


EntityTypeDef = TypedDict(
    "EntityTypeDef",
    {
        "Type": str,
        "Identifier": NotRequired[str],
    },
)


class ErrorDetailTypeDef(TypedDict):
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class TagTypeDef(TypedDict):
    Key: str
    Value: str


class ContainerProductEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ContainerProductTitleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ContainerProductVisibilityFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[ContainerProductVisibilityStringType]]


class ContainerProductLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class ContainerProductSortTypeDef(TypedDict):
    SortBy: NotRequired[ContainerProductSortByType]
    SortOrder: NotRequired[SortOrderType]


class ContainerProductSummaryTypeDef(TypedDict):
    ProductTitle: NotRequired[str]
    Visibility: NotRequired[ContainerProductVisibilityStringType]


class ContainerSecurityFiltersTypeDef(TypedDict):
    DeliveryOptionId: NotRequired[str]


class ContainerSecuritySummaryTypeDef(TypedDict):
    DeliveryOptionId: NotRequired[str]


class TextAlternativeTypeDef(TypedDict):
    Value: str
    Rationale: str


class TextListAlternativeTypeDef(TypedDict):
    Value: list[str]
    Rationale: str


class FollowUpQuestionTypeDef(TypedDict):
    Question: str
    Justification: str


class ListingFindingTypeDef(TypedDict):
    Action: str
    Description: str
    Severity: RecommendationSeverityType
    Status: ListingFindingStatusType


class ErrorScopeTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class ControlInputTypeDef(TypedDict):
    ControlId: str
    Input: NotRequired[Mapping[str, Any]]


class DataProductEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class DataProductTitleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class DataProductVisibilityFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[DataProductVisibilityStringType]]


class DataProductLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class DataProductSortTypeDef(TypedDict):
    SortBy: NotRequired[DataProductSortByType]
    SortOrder: NotRequired[SortOrderType]


class DataProductSummaryTypeDef(TypedDict):
    ProductTitle: NotRequired[str]
    Visibility: NotRequired[DataProductVisibilityStringType]


class DeleteResourcePolicyRequestTypeDef(TypedDict):
    ResourceArn: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeAssessmentRequestTypeDef(TypedDict):
    Catalog: str
    AssessmentIdentifier: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeChangeSetRequestTypeDef(TypedDict):
    Catalog: str
    ChangeSetId: str


class DescribeEntityRequestTypeDef(TypedDict):
    Catalog: str
    EntityId: str


class ExpressPrivateOfferConfigurationSummaryTypeDef(TypedDict):
    ProductId: NotRequired[str]
    State: NotRequired[ExpressPrivateOfferConfigurationStateStringType]


class MachineLearningProductSummaryTypeDef(TypedDict):
    ProductTitle: NotRequired[str]
    Visibility: NotRequired[MachineLearningProductVisibilityStringType]


class OfferSetSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    State: NotRequired[OfferSetStateStringType]
    ReleaseDate: NotRequired[str]
    AssociatedOfferIds: NotRequired[list[str]]
    SolutionId: NotRequired[str]


class OfferSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    ProductId: NotRequired[str]
    ResaleAuthorizationId: NotRequired[str]
    SubsidiaryAuthorizationId: NotRequired[str]
    ReleaseDate: NotRequired[str]
    AvailabilityEndDate: NotRequired[str]
    BuyerAccounts: NotRequired[list[str]]
    State: NotRequired[OfferStateStringType]
    Targeting: NotRequired[list[OfferTargetingStringType]]
    OfferSetId: NotRequired[str]
    TargetAgreementId: NotRequired[str]
    TargetAgreementIntent: NotRequired[OfferTargetAgreementIntentStringType]
    CreatedBySource: NotRequired[OfferCreatedBySourceStringType]


class PrincipalOfferSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    ReleaseDate: NotRequired[str]
    AvailabilityEndDate: NotRequired[str]
    BuyerAccounts: NotRequired[list[str]]
    State: NotRequired[PrincipalOfferStateStringType]
    TargetAgreementId: NotRequired[str]
    TargetAgreementIntent: NotRequired[Literal["Amend"]]
    AcceptanceStrategy: NotRequired[Literal["AutoAcceptance"]]


class ResaleAuthorizationSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    ProductId: NotRequired[str]
    ProductName: NotRequired[str]
    ManufacturerAccountId: NotRequired[str]
    ManufacturerLegalName: NotRequired[str]
    ResellerAccountID: NotRequired[str]
    ResellerLegalName: NotRequired[str]
    Status: NotRequired[ResaleAuthorizationStatusStringType]
    OfferExtendedStatus: NotRequired[str]
    CreatedDate: NotRequired[str]
    AvailabilityEndDate: NotRequired[str]
    ResellerRole: NotRequired[ResaleAuthorizationResellerRoleStringType]
    SourceAuthorization: NotRequired[str]
    IssuerAccountId: NotRequired[str]


class SaaSProductSummaryTypeDef(TypedDict):
    ProductTitle: NotRequired[str]
    Visibility: NotRequired[SaaSProductVisibilityStringType]


class SubsidiaryAuthorizationSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    Status: NotRequired[str]
    ResourceId: NotRequired[str]
    ResourceName: NotRequired[str]
    SubsidiaryAccountId: NotRequired[str]
    CreatedDate: NotRequired[str]


class ExpressPrivateOfferConfigurationSortTypeDef(TypedDict):
    SortBy: NotRequired[ExpressPrivateOfferConfigurationSortByType]
    SortOrder: NotRequired[SortOrderType]


class MachineLearningProductSortTypeDef(TypedDict):
    SortBy: NotRequired[MachineLearningProductSortByType]
    SortOrder: NotRequired[SortOrderType]


class OfferSetSortTypeDef(TypedDict):
    SortBy: NotRequired[OfferSetSortByType]
    SortOrder: NotRequired[SortOrderType]


class OfferSortTypeDef(TypedDict):
    SortBy: NotRequired[OfferSortByType]
    SortOrder: NotRequired[SortOrderType]


class PrincipalOfferSortTypeDef(TypedDict):
    SortBy: NotRequired[PrincipalOfferSortByType]
    SortOrder: NotRequired[SortOrderType]


class ResaleAuthorizationSortTypeDef(TypedDict):
    SortBy: NotRequired[ResaleAuthorizationSortByType]
    SortOrder: NotRequired[SortOrderType]


class SaaSProductSortTypeDef(TypedDict):
    SortBy: NotRequired[SaaSProductSortByType]
    SortOrder: NotRequired[SortOrderType]


class SubsidiaryAuthorizationSortTypeDef(TypedDict):
    SortBy: NotRequired[SubsidiaryAuthorizationSortByType]
    SortOrder: NotRequired[SortOrderType]


class ExpressPrivateOfferConfigurationEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ExpressPrivateOfferConfigurationProductIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ExpressPrivateOfferConfigurationStateFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[ExpressPrivateOfferConfigurationStateStringType]]


class FeatureRecommendationTypeDef(TypedDict):
    FeatureId: RecommendedFeatureIdType
    Action: str
    Rationale: str
    Severity: RecommendationSeverityType
    Status: RecommendedFeatureStatusType


class FilterTypeDef(TypedDict):
    Name: NotRequired[str]
    ValueList: NotRequired[Sequence[str]]


class ListingQualitySummaryTypeDef(TypedDict):
    Tier: ListingQualityTierType
    EntityRevision: NotRequired[str]


class ListingRecommendationsSummaryTypeDef(TypedDict):
    Tier: ListingQualityTierType
    EntityRevision: NotRequired[str]


class GetResourcePolicyRequestTypeDef(TypedDict):
    ResourceArn: str


class SortTypeDef(TypedDict):
    SortBy: NotRequired[str]
    SortOrder: NotRequired[SortOrderType]


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class ListingUseCaseTypeDef(TypedDict):
    Id: str
    Rank: int
    Name: str
    Group: str
    Subgroup: str
    Rationale: str
    UseCaseDetails: NotRequired[str]


class MachineLearningProductEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class MachineLearningProductTitleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class MachineLearningProductVisibilityFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[MachineLearningProductVisibilityStringType]]


class MachineLearningProductLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class OfferAvailabilityEndDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class OfferBuyerAccountsFilterTypeDef(TypedDict):
    WildCardValue: NotRequired[str]


class OfferCreatedBySourceFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[OfferCreatedBySourceStringType]]


class OfferEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class OfferProductIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferResaleAuthorizationIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferSetIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferStateFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[OfferStateStringType]]


class OfferSubsidiaryAuthorizationIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferTargetAgreementIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferTargetAgreementIntentFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[OfferTargetAgreementIntentStringType]]


class OfferTargetingFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[OfferTargetingStringType]]


class OfferLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class OfferReleaseDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class OfferSetAssociatedOfferIdsFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferSetEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferSetNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferSetSolutionIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class OfferSetStateFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[OfferSetStateStringType]]


class OfferSetLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class OfferSetReleaseDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class PrincipalOfferAcceptanceStrategyFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[Literal["AutoAcceptance"]]]


class PrincipalOfferAvailabilityEndDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class PrincipalOfferBuyerAccountsFilterTypeDef(TypedDict):
    WildCardValue: NotRequired[str]


class PrincipalOfferEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class PrincipalOfferNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class PrincipalOfferStateFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[PrincipalOfferStateStringType]]


class PrincipalOfferTargetAgreementIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class PrincipalOfferTargetAgreementIntentFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[Literal["Amend"]]]


class PrincipalOfferLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class PrincipalOfferReleaseDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class RecommendationCitationTypeDef(TypedDict):
    Url: str


class PutResourcePolicyRequestTypeDef(TypedDict):
    ResourceArn: str
    Policy: str


class ResaleAuthorizationAvailabilityEndDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class ResaleAuthorizationCreatedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class ResaleAuthorizationEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationIssuerAccountIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationManufacturerAccountIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationManufacturerLegalNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationOfferExtendedStatusFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationProductIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationProductNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationResellerAccountIDFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationResellerLegalNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class ResaleAuthorizationResellerRoleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[ResaleAuthorizationResellerRoleStringType]]


class ResaleAuthorizationSourceAuthorizationFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationStatusFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[ResaleAuthorizationStatusStringType]]


class ResaleAuthorizationLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class SaaSProductEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class SaaSProductTitleFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class SaaSProductVisibilityFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[SaaSProductVisibilityStringType]]


class SaaSProductLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class SubsidiaryAuthorizationCreatedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class SubsidiaryAuthorizationEntityIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class SubsidiaryAuthorizationNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class SubsidiaryAuthorizationResourceIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class SubsidiaryAuthorizationResourceNameFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]
    WildCardValue: NotRequired[str]


class SubsidiaryAuthorizationStatusFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[SubsidiaryAuthorizationStatusStringType]]


class SubsidiaryAuthorizationSubsidiaryAccountIdFilterTypeDef(TypedDict):
    ValueList: NotRequired[Sequence[str]]


class SubsidiaryAuthorizationLastModifiedDateFilterDateRangeTypeDef(TypedDict):
    AfterValue: NotRequired[str]
    BeforeValue: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class AdditionalResourcesAlternativeTypeDef(TypedDict):
    Value: list[AdditionalResourceTypeDef]
    Rationale: str


class AmiProductLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[AmiProductLastModifiedDateFilterDateRangeTypeDef]


class BatchDescribeEntitiesRequestTypeDef(TypedDict):
    EntityRequestList: Sequence[EntityRequestTypeDef]


class BatchDescribeEntitiesResponseTypeDef(TypedDict):
    EntityDetails: dict[str, EntityDetailTypeDef]
    Errors: dict[str, BatchDescribeErrorDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CancelChangeSetResponseTypeDef(TypedDict):
    ChangeSetId: str
    ChangeSetArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeEntityResponseTypeDef(TypedDict):
    EntityType: str
    EntityIdentifier: str
    EntityArn: str
    LastModifiedDate: str
    Details: str
    DetailsDocument: dict[str, Any]
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourcePolicyResponseTypeDef(TypedDict):
    Policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartAssessmentResponseTypeDef(TypedDict):
    AssessmentId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartChangeSetResponseTypeDef(TypedDict):
    ChangeSetId: str
    ChangeSetArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CaseStudiesAlternativeTypeDef(TypedDict):
    Value: list[ListingCaseStudyTypeDef]
    Rationale: str


class ListChangeSetsResponseTypeDef(TypedDict):
    ChangeSetSummaryList: list[ChangeSetSummaryListItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ChangeSummaryTypeDef(TypedDict):
    ChangeType: NotRequired[str]
    Entity: NotRequired[EntityTypeDef]
    Details: NotRequired[str]
    DetailsDocument: NotRequired[dict[str, Any]]
    ErrorDetailList: NotRequired[list[ErrorDetailTypeDef]]
    ChangeName: NotRequired[str]


class ChangeTypeDef(TypedDict):
    ChangeType: str
    Entity: EntityTypeDef
    EntityTags: NotRequired[Sequence[TagTypeDef]]
    Details: NotRequired[str]
    DetailsDocument: NotRequired[Mapping[str, Any]]
    ChangeName: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    ResourceArn: str
    Tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Sequence[TagTypeDef]


class ContainerProductLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[ContainerProductLastModifiedDateFilterDateRangeTypeDef]


class FrameworkFiltersTypeDef(TypedDict):
    AMISecurityFilters: NotRequired[AMISecurityFiltersTypeDef]
    ContainerSecurityFilters: NotRequired[ContainerSecurityFiltersTypeDef]


class ControlErrorTypeDef(TypedDict):
    Code: NotRequired[str]
    Message: NotRequired[str]
    Scope: NotRequired[list[ErrorScopeTypeDef]]


class StartAssessmentRequestTypeDef(TypedDict):
    Catalog: str
    FrameworkId: str
    EntityId: str
    ClientToken: NotRequired[str]
    Controls: NotRequired[Sequence[ControlInputTypeDef]]
    Tags: NotRequired[Mapping[str, str]]


class DataProductLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[DataProductLastModifiedDateFilterDateRangeTypeDef]


class DescribeAssessmentRequestPaginateTypeDef(TypedDict):
    Catalog: str
    AssessmentIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class EntitySummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    EntityType: NotRequired[str]
    EntityId: NotRequired[str]
    EntityArn: NotRequired[str]
    LastModifiedDate: NotRequired[str]
    Visibility: NotRequired[str]
    AmiProductSummary: NotRequired[AmiProductSummaryTypeDef]
    ContainerProductSummary: NotRequired[ContainerProductSummaryTypeDef]
    DataProductSummary: NotRequired[DataProductSummaryTypeDef]
    SaaSProductSummary: NotRequired[SaaSProductSummaryTypeDef]
    OfferSummary: NotRequired[OfferSummaryTypeDef]
    PrincipalOfferSummary: NotRequired[PrincipalOfferSummaryTypeDef]
    ResaleAuthorizationSummary: NotRequired[ResaleAuthorizationSummaryTypeDef]
    MachineLearningProductSummary: NotRequired[MachineLearningProductSummaryTypeDef]
    OfferSetSummary: NotRequired[OfferSetSummaryTypeDef]
    ExpressPrivateOfferConfigurationSummary: NotRequired[
        ExpressPrivateOfferConfigurationSummaryTypeDef
    ]
    SubsidiaryAuthorizationSummary: NotRequired[SubsidiaryAuthorizationSummaryTypeDef]


class EntityTypeSortTypeDef(TypedDict):
    DataProductSort: NotRequired[DataProductSortTypeDef]
    SaaSProductSort: NotRequired[SaaSProductSortTypeDef]
    AmiProductSort: NotRequired[AmiProductSortTypeDef]
    OfferSort: NotRequired[OfferSortTypeDef]
    PrincipalOfferSort: NotRequired[PrincipalOfferSortTypeDef]
    ContainerProductSort: NotRequired[ContainerProductSortTypeDef]
    ResaleAuthorizationSort: NotRequired[ResaleAuthorizationSortTypeDef]
    MachineLearningProductSort: NotRequired[MachineLearningProductSortTypeDef]
    OfferSetSort: NotRequired[OfferSetSortTypeDef]
    ExpressPrivateOfferConfigurationSort: NotRequired[ExpressPrivateOfferConfigurationSortTypeDef]
    SubsidiaryAuthorizationSort: NotRequired[SubsidiaryAuthorizationSortTypeDef]


class ExpressPrivateOfferConfigurationFiltersTypeDef(TypedDict):
    EntityId: NotRequired[ExpressPrivateOfferConfigurationEntityIdFilterTypeDef]
    ProductId: NotRequired[ExpressPrivateOfferConfigurationProductIdFilterTypeDef]
    State: NotRequired[ExpressPrivateOfferConfigurationStateFilterTypeDef]


class FeatureRecommendationsTypeDef(TypedDict):
    Recommendations: list[FeatureRecommendationTypeDef]


class FrameworkSummaryTypeDef(TypedDict):
    AMISecuritySummary: NotRequired[AMISecuritySummaryTypeDef]
    ContainerSecuritySummary: NotRequired[ContainerSecuritySummaryTypeDef]
    ListingQualitySummary: NotRequired[ListingQualitySummaryTypeDef]
    ListingRecommendationsSummary: NotRequired[ListingRecommendationsSummaryTypeDef]


class ListChangeSetsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    FilterList: NotRequired[Sequence[FilterTypeDef]]
    Sort: NotRequired[SortTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListChangeSetsRequestTypeDef(TypedDict):
    Catalog: str
    FilterList: NotRequired[Sequence[FilterTypeDef]]
    Sort: NotRequired[SortTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class UseCasesAlternativeTypeDef(TypedDict):
    Value: list[ListingUseCaseTypeDef]
    Rationale: str


class MachineLearningProductLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[MachineLearningProductLastModifiedDateFilterDateRangeTypeDef]


class OfferAvailabilityEndDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[OfferAvailabilityEndDateFilterDateRangeTypeDef]


class OfferLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[OfferLastModifiedDateFilterDateRangeTypeDef]


class OfferReleaseDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[OfferReleaseDateFilterDateRangeTypeDef]


class OfferSetLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[OfferSetLastModifiedDateFilterDateRangeTypeDef]


class OfferSetReleaseDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[OfferSetReleaseDateFilterDateRangeTypeDef]


class PrincipalOfferAvailabilityEndDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[PrincipalOfferAvailabilityEndDateFilterDateRangeTypeDef]


class PrincipalOfferLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[PrincipalOfferLastModifiedDateFilterDateRangeTypeDef]


class PrincipalOfferReleaseDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[PrincipalOfferReleaseDateFilterDateRangeTypeDef]


class ResaleAuthorizationAvailabilityEndDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[ResaleAuthorizationAvailabilityEndDateFilterDateRangeTypeDef]
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationCreatedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[ResaleAuthorizationCreatedDateFilterDateRangeTypeDef]
    ValueList: NotRequired[Sequence[str]]


class ResaleAuthorizationLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[ResaleAuthorizationLastModifiedDateFilterDateRangeTypeDef]


class SaaSProductLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[SaaSProductLastModifiedDateFilterDateRangeTypeDef]


class SubsidiaryAuthorizationCreatedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[SubsidiaryAuthorizationCreatedDateFilterDateRangeTypeDef]


class SubsidiaryAuthorizationLastModifiedDateFilterTypeDef(TypedDict):
    DateRange: NotRequired[SubsidiaryAuthorizationLastModifiedDateFilterDateRangeTypeDef]


class AmiProductFiltersTypeDef(TypedDict):
    EntityId: NotRequired[AmiProductEntityIdFilterTypeDef]
    LastModifiedDate: NotRequired[AmiProductLastModifiedDateFilterTypeDef]
    ProductTitle: NotRequired[AmiProductTitleFilterTypeDef]
    Visibility: NotRequired[AmiProductVisibilityFilterTypeDef]


class DescribeChangeSetResponseTypeDef(TypedDict):
    ChangeSetId: str
    ChangeSetArn: str
    ChangeSetName: str
    Intent: IntentType
    StartTime: str
    EndTime: str
    Status: ChangeStatusType
    FailureCode: FailureCodeType
    FailureDescription: str
    ChangeSet: list[ChangeSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartChangeSetRequestTypeDef(TypedDict):
    Catalog: str
    ChangeSet: Sequence[ChangeTypeDef]
    ChangeSetName: NotRequired[str]
    ClientRequestToken: NotRequired[str]
    ChangeSetTags: NotRequired[Sequence[TagTypeDef]]
    Intent: NotRequired[IntentType]


class ContainerProductFiltersTypeDef(TypedDict):
    EntityId: NotRequired[ContainerProductEntityIdFilterTypeDef]
    LastModifiedDate: NotRequired[ContainerProductLastModifiedDateFilterTypeDef]
    ProductTitle: NotRequired[ContainerProductTitleFilterTypeDef]
    Visibility: NotRequired[ContainerProductVisibilityFilterTypeDef]


class ListAssessmentsRequestPaginateTypeDef(TypedDict):
    Catalog: str
    FrameworkId: NotRequired[str]
    AssessmentTargetFilter: NotRequired[AssessmentTargetFilterTypeDef]
    FrameworkFilters: NotRequired[FrameworkFiltersTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssessmentsRequestTypeDef(TypedDict):
    Catalog: str
    FrameworkId: NotRequired[str]
    AssessmentTargetFilter: NotRequired[AssessmentTargetFilterTypeDef]
    FrameworkFilters: NotRequired[FrameworkFiltersTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DataProductFiltersTypeDef(TypedDict):
    EntityId: NotRequired[DataProductEntityIdFilterTypeDef]
    ProductTitle: NotRequired[DataProductTitleFilterTypeDef]
    Visibility: NotRequired[DataProductVisibilityFilterTypeDef]
    LastModifiedDate: NotRequired[DataProductLastModifiedDateFilterTypeDef]


class ListEntitiesResponseTypeDef(TypedDict):
    EntitySummaryList: list[EntitySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssessmentSummaryTypeDef(TypedDict):
    AssessmentArn: NotRequired[str]
    AssessmentId: NotRequired[str]
    FrameworkId: NotRequired[str]
    AssessmentTargetSummary: NotRequired[AssessmentTargetSummaryTypeDef]
    FrameworkSummary: NotRequired[FrameworkSummaryTypeDef]
    AssessmentResult: NotRequired[AssessmentResultType]
    CreatedAt: NotRequired[str]
    ExpiresAt: NotRequired[str]


ContentAlternativesTypeDef = TypedDict(
    "ContentAlternativesTypeDef",
    {
        "Text": NotRequired[list[TextAlternativeTypeDef]],
        "TextList": NotRequired[list[TextListAlternativeTypeDef]],
        "AdditionalResources": NotRequired[list[AdditionalResourcesAlternativeTypeDef]],
        "UseCases": NotRequired[list[UseCasesAlternativeTypeDef]],
        "CaseStudies": NotRequired[list[CaseStudiesAlternativeTypeDef]],
    },
)


class MachineLearningProductFiltersTypeDef(TypedDict):
    EntityId: NotRequired[MachineLearningProductEntityIdFilterTypeDef]
    LastModifiedDate: NotRequired[MachineLearningProductLastModifiedDateFilterTypeDef]
    ProductTitle: NotRequired[MachineLearningProductTitleFilterTypeDef]
    Visibility: NotRequired[MachineLearningProductVisibilityFilterTypeDef]


class OfferFiltersTypeDef(TypedDict):
    EntityId: NotRequired[OfferEntityIdFilterTypeDef]
    Name: NotRequired[OfferNameFilterTypeDef]
    ProductId: NotRequired[OfferProductIdFilterTypeDef]
    ResaleAuthorizationId: NotRequired[OfferResaleAuthorizationIdFilterTypeDef]
    SubsidiaryAuthorizationId: NotRequired[OfferSubsidiaryAuthorizationIdFilterTypeDef]
    ReleaseDate: NotRequired[OfferReleaseDateFilterTypeDef]
    AvailabilityEndDate: NotRequired[OfferAvailabilityEndDateFilterTypeDef]
    BuyerAccounts: NotRequired[OfferBuyerAccountsFilterTypeDef]
    State: NotRequired[OfferStateFilterTypeDef]
    Targeting: NotRequired[OfferTargetingFilterTypeDef]
    LastModifiedDate: NotRequired[OfferLastModifiedDateFilterTypeDef]
    OfferSetId: NotRequired[OfferSetIdFilterTypeDef]
    TargetAgreementId: NotRequired[OfferTargetAgreementIdFilterTypeDef]
    TargetAgreementIntent: NotRequired[OfferTargetAgreementIntentFilterTypeDef]
    CreatedBySource: NotRequired[OfferCreatedBySourceFilterTypeDef]


class OfferSetFiltersTypeDef(TypedDict):
    EntityId: NotRequired[OfferSetEntityIdFilterTypeDef]
    Name: NotRequired[OfferSetNameFilterTypeDef]
    State: NotRequired[OfferSetStateFilterTypeDef]
    ReleaseDate: NotRequired[OfferSetReleaseDateFilterTypeDef]
    AssociatedOfferIds: NotRequired[OfferSetAssociatedOfferIdsFilterTypeDef]
    SolutionId: NotRequired[OfferSetSolutionIdFilterTypeDef]
    LastModifiedDate: NotRequired[OfferSetLastModifiedDateFilterTypeDef]


class PrincipalOfferFiltersTypeDef(TypedDict):
    EntityId: NotRequired[PrincipalOfferEntityIdFilterTypeDef]
    Name: NotRequired[PrincipalOfferNameFilterTypeDef]
    ReleaseDate: NotRequired[PrincipalOfferReleaseDateFilterTypeDef]
    AvailabilityEndDate: NotRequired[PrincipalOfferAvailabilityEndDateFilterTypeDef]
    BuyerAccounts: NotRequired[PrincipalOfferBuyerAccountsFilterTypeDef]
    State: NotRequired[PrincipalOfferStateFilterTypeDef]
    LastModifiedDate: NotRequired[PrincipalOfferLastModifiedDateFilterTypeDef]
    TargetAgreementId: NotRequired[PrincipalOfferTargetAgreementIdFilterTypeDef]
    TargetAgreementIntent: NotRequired[PrincipalOfferTargetAgreementIntentFilterTypeDef]
    AcceptanceStrategy: NotRequired[PrincipalOfferAcceptanceStrategyFilterTypeDef]


class ResaleAuthorizationFiltersTypeDef(TypedDict):
    EntityId: NotRequired[ResaleAuthorizationEntityIdFilterTypeDef]
    Name: NotRequired[ResaleAuthorizationNameFilterTypeDef]
    ProductId: NotRequired[ResaleAuthorizationProductIdFilterTypeDef]
    CreatedDate: NotRequired[ResaleAuthorizationCreatedDateFilterTypeDef]
    AvailabilityEndDate: NotRequired[ResaleAuthorizationAvailabilityEndDateFilterTypeDef]
    ManufacturerAccountId: NotRequired[ResaleAuthorizationManufacturerAccountIdFilterTypeDef]
    ProductName: NotRequired[ResaleAuthorizationProductNameFilterTypeDef]
    ManufacturerLegalName: NotRequired[ResaleAuthorizationManufacturerLegalNameFilterTypeDef]
    ResellerAccountID: NotRequired[ResaleAuthorizationResellerAccountIDFilterTypeDef]
    ResellerLegalName: NotRequired[ResaleAuthorizationResellerLegalNameFilterTypeDef]
    Status: NotRequired[ResaleAuthorizationStatusFilterTypeDef]
    OfferExtendedStatus: NotRequired[ResaleAuthorizationOfferExtendedStatusFilterTypeDef]
    LastModifiedDate: NotRequired[ResaleAuthorizationLastModifiedDateFilterTypeDef]
    ResellerRole: NotRequired[ResaleAuthorizationResellerRoleFilterTypeDef]
    SourceAuthorization: NotRequired[ResaleAuthorizationSourceAuthorizationFilterTypeDef]
    IssuerAccountId: NotRequired[ResaleAuthorizationIssuerAccountIdFilterTypeDef]


class SaaSProductFiltersTypeDef(TypedDict):
    EntityId: NotRequired[SaaSProductEntityIdFilterTypeDef]
    ProductTitle: NotRequired[SaaSProductTitleFilterTypeDef]
    Visibility: NotRequired[SaaSProductVisibilityFilterTypeDef]
    LastModifiedDate: NotRequired[SaaSProductLastModifiedDateFilterTypeDef]


class SubsidiaryAuthorizationFiltersTypeDef(TypedDict):
    EntityId: NotRequired[SubsidiaryAuthorizationEntityIdFilterTypeDef]
    Status: NotRequired[SubsidiaryAuthorizationStatusFilterTypeDef]
    ResourceId: NotRequired[SubsidiaryAuthorizationResourceIdFilterTypeDef]
    ResourceName: NotRequired[SubsidiaryAuthorizationResourceNameFilterTypeDef]
    Name: NotRequired[SubsidiaryAuthorizationNameFilterTypeDef]
    SubsidiaryAccountId: NotRequired[SubsidiaryAuthorizationSubsidiaryAccountIdFilterTypeDef]
    CreatedDate: NotRequired[SubsidiaryAuthorizationCreatedDateFilterTypeDef]
    LastModifiedDate: NotRequired[SubsidiaryAuthorizationLastModifiedDateFilterTypeDef]


class ListAssessmentsResponseTypeDef(TypedDict):
    AssessmentSummaryList: list[AssessmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ContentRecommendationTypeDef(TypedDict):
    Status: ContentRecommendationStatusType
    Alternatives: ContentAlternativesTypeDef
    FollowUpQuestions: list[FollowUpQuestionTypeDef]
    Findings: list[ListingFindingTypeDef]


class EntityTypeFiltersTypeDef(TypedDict):
    DataProductFilters: NotRequired[DataProductFiltersTypeDef]
    SaaSProductFilters: NotRequired[SaaSProductFiltersTypeDef]
    AmiProductFilters: NotRequired[AmiProductFiltersTypeDef]
    OfferFilters: NotRequired[OfferFiltersTypeDef]
    PrincipalOfferFilters: NotRequired[PrincipalOfferFiltersTypeDef]
    ContainerProductFilters: NotRequired[ContainerProductFiltersTypeDef]
    ResaleAuthorizationFilters: NotRequired[ResaleAuthorizationFiltersTypeDef]
    MachineLearningProductFilters: NotRequired[MachineLearningProductFiltersTypeDef]
    OfferSetFilters: NotRequired[OfferSetFiltersTypeDef]
    ExpressPrivateOfferConfigurationFilters: NotRequired[
        ExpressPrivateOfferConfigurationFiltersTypeDef
    ]
    SubsidiaryAuthorizationFilters: NotRequired[SubsidiaryAuthorizationFiltersTypeDef]


class ProductContentRecommendationsTypeDef(TypedDict):
    Citations: list[RecommendationCitationTypeDef]
    ProductTitle: NotRequired[ContentRecommendationTypeDef]
    ShortDescription: NotRequired[ContentRecommendationTypeDef]
    LongDescription: NotRequired[ContentRecommendationTypeDef]
    SupportDescription: NotRequired[ContentRecommendationTypeDef]
    Highlights: NotRequired[ContentRecommendationTypeDef]
    SearchKeywords: NotRequired[ContentRecommendationTypeDef]
    Categories: NotRequired[ContentRecommendationTypeDef]
    AdditionalResources: NotRequired[ContentRecommendationTypeDef]


class SolutionContentRecommendationsTypeDef(TypedDict):
    Citations: list[RecommendationCitationTypeDef]
    Title: NotRequired[ContentRecommendationTypeDef]
    ShortDescription: NotRequired[ContentRecommendationTypeDef]
    LongDescription: NotRequired[ContentRecommendationTypeDef]
    IntegrationDetails: NotRequired[ContentRecommendationTypeDef]
    AdditionalResources: NotRequired[ContentRecommendationTypeDef]
    UseCases: NotRequired[ContentRecommendationTypeDef]
    CaseStudies: NotRequired[ContentRecommendationTypeDef]


class ListEntitiesRequestPaginateTypeDef(TypedDict):
    Catalog: str
    EntityType: str
    FilterList: NotRequired[Sequence[FilterTypeDef]]
    Sort: NotRequired[SortTypeDef]
    OwnershipType: NotRequired[OwnershipTypeType]
    EntityTypeFilters: NotRequired[EntityTypeFiltersTypeDef]
    EntityTypeSort: NotRequired[EntityTypeSortTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEntitiesRequestTypeDef(TypedDict):
    Catalog: str
    EntityType: str
    FilterList: NotRequired[Sequence[FilterTypeDef]]
    Sort: NotRequired[SortTypeDef]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    OwnershipType: NotRequired[OwnershipTypeType]
    EntityTypeFilters: NotRequired[EntityTypeFiltersTypeDef]
    EntityTypeSort: NotRequired[EntityTypeSortTypeDef]


class ListingRecommendationsTypeDef(TypedDict):
    ProductContentRecommendations: NotRequired[ProductContentRecommendationsTypeDef]
    SolutionContentRecommendations: NotRequired[SolutionContentRecommendationsTypeDef]
    FeatureRecommendations: NotRequired[FeatureRecommendationsTypeDef]


class ControlSummaryTypeDef(TypedDict):
    ListingRecommendations: NotRequired[ListingRecommendationsTypeDef]


class ControlAssessmentTypeDef(TypedDict):
    ControlId: NotRequired[str]
    ControlAssessmentResult: NotRequired[ControlAssessmentResultType]
    VerificationSource: NotRequired[VerificationSourceType]
    Errors: NotRequired[list[ControlErrorTypeDef]]
    ControlSummary: NotRequired[ControlSummaryTypeDef]


class DescribeAssessmentResponseTypeDef(TypedDict):
    AssessmentArn: str
    AssessmentId: str
    FrameworkId: str
    AssessmentTargetSummary: AssessmentTargetSummaryTypeDef
    FrameworkSummary: FrameworkSummaryTypeDef
    AssessmentResult: AssessmentResultType
    CreatedAt: str
    ExpiresAt: str
    ControlAssessments: list[ControlAssessmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
