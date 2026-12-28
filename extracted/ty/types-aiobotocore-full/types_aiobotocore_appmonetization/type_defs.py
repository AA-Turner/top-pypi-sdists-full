"""
Type annotations for appmonetization service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_appmonetization.type_defs import OutsideOptionTypeDef

    data: OutsideOptionTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import (
    AdditionalAppEligibilityType,
    AggregationFunctionType,
    AppPaymentRegistrationStatusType,
    AppStatusType,
    BillingCycleType,
    BusinessTypeType,
    ComparableMechanismType,
    ComparablesOptInType,
    CostCoverStatusType,
    CostSourceType,
    CostTypeType,
    CustomerSegmentType,
    EntitlementDecisionType,
    EntitlementReasonCategoryType,
    EntitlementReasonCodeType,
    FilterOperatorType,
    FreeTierStatusSourceType,
    FreeTierStatusType,
    InfraCostSummaryDimensionType,
    MaxTierStatusType,
    OveragePolicyType,
    PaymentRegistrationStatusType,
    PlanInclusionType,
    PlanRecommendationAppTypeType,
    PlanRecommendationCostStatusType,
    PlanStageType,
    PricingModelCaveatType,
    PricingModelType,
    PricingPreferenceOutcomeType,
    RecommendationConfidenceType,
    RecommendationVerdictType,
    RequestScopeType,
    SubscriptionSummaryDimensionType,
    TaxRegistrationTypeType,
    TierSemanticsType,
    UsageSourceType,
    UsageSpreadType,
    UsageSummaryDimensionType,
    ValueKindType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AlternativeInputsTypeDef",
    "AlternativesOutcomeTypeDef",
    "AppPaymentRegistrationTypeDef",
    "AppQuotaConfigOutputTypeDef",
    "AppQuotaConfigTypeDef",
    "AppQuotaOutputTypeDef",
    "AppQuotaTypeDef",
    "AppTieredQuotaOutputTypeDef",
    "AppTieredQuotaTypeDef",
    "AppTypeDef",
    "ArchiveMetricRequestTypeDef",
    "ArchiveMetricResponseTypeDef",
    "ArchivePlanRequestTypeDef",
    "ArchivePlanResponseTypeDef",
    "BillableActionTypeDef",
    "BlobTypeDef",
    "BreakEvenPointTypeDef",
    "BreakEvenRangeTypeDef",
    "CancelSubscriptionRequestTypeDef",
    "CancelSubscriptionResponseTypeDef",
    "CheckoutDropOffTypeDef",
    "CheckoutItemTypeDef",
    "CheckoutOutcomeTypeDef",
    "CheckoutRedirectTypeDef",
    "ComparableTypeDef",
    "CostCoverTypeDef",
    "CostGroupTypeDef",
    "CostInputsTypeDef",
    "CostOutcomeTypeDef",
    "CostTrackingConfigurationTypeDef",
    "CreateAppPaymentRegistrationRequestTypeDef",
    "CreateAppPaymentRegistrationResponseTypeDef",
    "CreateAppRequestTypeDef",
    "CreateAppResponseTypeDef",
    "CreateBillingPortalSessionRequestTypeDef",
    "CreateBillingPortalSessionResponseTypeDef",
    "CreateMetricRequestTypeDef",
    "CreateMetricResponseTypeDef",
    "CreateOneTimeCheckoutSessionRequestTypeDef",
    "CreateOneTimeCheckoutSessionResponseTypeDef",
    "CreateOneTimePriceRequestTypeDef",
    "CreateOneTimePriceResponseTypeDef",
    "CreatePlanRequestTypeDef",
    "CreatePlanResponseTypeDef",
    "CreateSubscriptionCheckoutSessionRequestTypeDef",
    "CreateSubscriptionCheckoutSessionResponseTypeDef",
    "CustomChargeTypeDef",
    "CustomerTypeTypeDef",
    "DeleteAppRequestTypeDef",
    "DeleteAppResponseTypeDef",
    "DeleteOneTimePriceRequestTypeDef",
    "DeleteThirdPartyCostRequestTypeDef",
    "DeveloperAddressTypeDef",
    "DroppedComparableTypeDef",
    "EntitlementMetricStatusTypeDef",
    "EntitlementReasonTypeDef",
    "EvaluatedPlanPriceTypeDef",
    "FeatureScoresTypeDef",
    "FreeTierOutcomeTypeDef",
    "GetAppInfraCostSummaryRequestTypeDef",
    "GetAppInfraCostSummaryResponseTypeDef",
    "GetAppPaymentRegistrationRequestTypeDef",
    "GetAppPaymentRegistrationResponseTypeDef",
    "GetAppRequestTypeDef",
    "GetAppResponseTypeDef",
    "GetAppRevenueSummaryRequestTypeDef",
    "GetAppRevenueSummaryResponseTypeDef",
    "GetAppSubscriptionSummaryRequestTypeDef",
    "GetAppSubscriptionSummaryResponseTypeDef",
    "GetAppUsageSummaryRequestTypeDef",
    "GetAppUsageSummaryResponseTypeDef",
    "GetEntitlementDecisionRequestTypeDef",
    "GetEntitlementDecisionResponseTypeDef",
    "GetMetricRequestTypeDef",
    "GetMetricResponseTypeDef",
    "GetMetricUsageRequestPaginateTypeDef",
    "GetMetricUsageRequestTypeDef",
    "GetMetricUsageResponseTypeDef",
    "GetOneTimePriceRequestTypeDef",
    "GetOneTimePriceResponseTypeDef",
    "GetPlanRecommendationRequestTypeDef",
    "GetPlanRecommendationResponseTypeDef",
    "GetPlanRequestTypeDef",
    "GetPlanResponseTypeDef",
    "GetSubscriptionHistoryRequestPaginateTypeDef",
    "GetSubscriptionHistoryRequestTypeDef",
    "GetSubscriptionHistoryResponseTypeDef",
    "GetSubscriptionRequestTypeDef",
    "GetSubscriptionResponseTypeDef",
    "GetThirdPartyCostRequestTypeDef",
    "GetThirdPartyCostResponseTypeDef",
    "ListAppsRequestPaginateTypeDef",
    "ListAppsRequestTypeDef",
    "ListAppsResponseTypeDef",
    "ListMetricsRequestPaginateTypeDef",
    "ListMetricsRequestTypeDef",
    "ListMetricsResponseTypeDef",
    "ListOneTimePricesRequestPaginateTypeDef",
    "ListOneTimePricesRequestTypeDef",
    "ListOneTimePricesResponseTypeDef",
    "ListPlansRequestPaginateTypeDef",
    "ListPlansRequestTypeDef",
    "ListPlansResponseTypeDef",
    "ListSubscriptionsRequestPaginateTypeDef",
    "ListSubscriptionsRequestTypeDef",
    "ListSubscriptionsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListThirdPartyCostsRequestPaginateTypeDef",
    "ListThirdPartyCostsRequestTypeDef",
    "ListThirdPartyCostsResponseTypeDef",
    "MarketInputsTypeDef",
    "MaxTierOutcomeTypeDef",
    "MeasuredConversionTypeDef",
    "MetricDefinitionOutputTypeDef",
    "MetricDefinitionTypeDef",
    "MetricDefinitionUnionTypeDef",
    "MetricFilterOutputTypeDef",
    "MetricFilterTypeDef",
    "MetricTypeDef",
    "MetricUsageTypeDef",
    "ModelComparisonTypeDef",
    "OneTimePriceDefinitionTypeDef",
    "OneTimePriceTypeDef",
    "OutsideOptionTypeDef",
    "PaginatorConfigTypeDef",
    "PaymentFailurePolicyTypeDef",
    "PendingChangeTypeDef",
    "PlanDefinitionOutputTypeDef",
    "PlanDefinitionTypeDef",
    "PlanDefinitionUnionTypeDef",
    "PlanOptionsOutcomeTypeDef",
    "PlanOptionsTypeDef",
    "PlanPriceTypeDef",
    "PlanSelectionRedirectTypeDef",
    "PlanTypeDef",
    "PriceRangeTypeDef",
    "PriceTypeDef",
    "PricingAnalysisTypeDef",
    "PublishDraftRequestTypeDef",
    "PublishDraftResponseTypeDef",
    "PublishedPriceTypeDef",
    "PutAwsServiceEventRequestTypeDef",
    "PutAwsServiceEventResponseTypeDef",
    "PutCustomChargesRequestTypeDef",
    "PutCustomChargesResponseTypeDef",
    "PutEventRequestTypeDef",
    "PutEventResponseTypeDef",
    "PutThirdPartyCostRequestTypeDef",
    "PutThirdPartyCostResponseTypeDef",
    "RecommendedCreditPackTypeDef",
    "RecommendedPlanTypeDef",
    "RecommendedQuotaTypeDef",
    "RequestContextTypeDef",
    "ResponseMetadataTypeDef",
    "RevenueGroupTypeDef",
    "SubscriptionChangeTypeDef",
    "SubscriptionGroupTypeDef",
    "SubscriptionSummaryTypeDef",
    "SubscriptionTypeDef",
    "TagResourceRequestTypeDef",
    "TaxRegistrationTypeDef",
    "ThirdPartyCostItemTypeDef",
    "TierBandTypeDef",
    "TieredOverageOutputTypeDef",
    "TieredOverageTypeDef",
    "TieredPriceOutputTypeDef",
    "TieredPriceTypeDef",
    "TimestampTypeDef",
    "UnitPriceTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAppPaymentRegistrationRequestTypeDef",
    "UpdateAppPaymentRegistrationResponseTypeDef",
    "UpdateAppRequestTypeDef",
    "UpdateAppResponseTypeDef",
    "UpdateMetricRequestTypeDef",
    "UpdateMetricResponseTypeDef",
    "UpdateOneTimePriceRequestTypeDef",
    "UpdateOneTimePriceResponseTypeDef",
    "UpdatePlanRequestTypeDef",
    "UpdatePlanResponseTypeDef",
    "UsageGroupTypeDef",
)


class OutsideOptionTypeDef(TypedDict):
    name: str
    monthlyCost: float
    quality: NotRequired[float]
    features: NotRequired[Mapping[str, float]]


class DeveloperAddressTypeDef(TypedDict):
    street1: str
    city: str
    state: str
    postalCode: str
    country: str
    street2: NotRequired[str]


class TaxRegistrationTypeDef(TypedDict):
    countryCode: str
    collectionType: str
    state: NotRequired[str]
    registrationType: NotRequired[TaxRegistrationTypeType]
    registrationId: NotRequired[str]
    locality: NotRequired[str]


class PriceTypeDef(TypedDict):
    currencyCode: str
    amount: str


class AppTypeDef(TypedDict):
    appId: str
    name: str
    status: AppStatusType
    description: NotRequired[str]
    createdAt: NotRequired[datetime]
    arn: NotRequired[str]


class ArchiveMetricRequestTypeDef(TypedDict):
    appId: str
    metricId: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class ArchivePlanRequestTypeDef(TypedDict):
    appId: str
    planId: str


class BillableActionTypeDef(TypedDict):
    typicalMonthlyUsage: float
    name: NotRequired[str]
    unit: NotRequired[str]
    unitCost: NotRequired[float]
    minutesSaved: NotRequired[float]
    moneySaved: NotRequired[float]
    valuePerUse: NotRequired[float]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]
TimestampTypeDef = Union[datetime, str]


class SubscriptionTypeDef(TypedDict):
    appId: str
    userId: str
    effectiveAt: datetime
    billingAnchorDate: datetime
    planId: NotRequired[str]
    billingCycle: NotRequired[BillingCycleType]


class CheckoutDropOffTypeDef(TypedDict):
    freePlan: NotRequired[float]
    flat: NotRequired[float]
    perUse: NotRequired[float]
    tiered: NotRequired[float]


class CheckoutItemTypeDef(TypedDict):
    oneTimePriceId: str
    quantity: NotRequired[int]


class CheckoutRedirectTypeDef(TypedDict):
    checkoutUrl: str
    expiresAt: datetime


class PlanSelectionRedirectTypeDef(TypedDict):
    pricingUrl: str
    sessionToken: NotRequired[str]
    expiresAt: NotRequired[datetime]


class SubscriptionChangeTypeDef(TypedDict):
    effectiveAt: datetime


class CostGroupTypeDef(TypedDict):
    key: str
    cost: str


class CostInputsTypeDef(TypedDict):
    source: NotRequired[CostSourceType]
    unknown: NotRequired[Sequence[str]]
    fixedMonthlyCost: NotRequired[float]
    margins: NotRequired[Sequence[float]]


class CostTrackingConfigurationTypeDef(TypedDict):
    roleArn: str


class CreateBillingPortalSessionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    returnUrl: str
    refreshUrl: str
    scope: RequestScopeType
    sessionDurationSeconds: NotRequired[int]
    clientToken: NotRequired[str]


class CreateSubscriptionCheckoutSessionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    returnUrl: str
    refreshUrl: str
    scope: RequestScopeType
    planId: NotRequired[str]
    sessionDurationSeconds: NotRequired[int]
    clientToken: NotRequired[str]


class CustomChargeTypeDef(TypedDict):
    chargeId: str
    description: str
    amount: str
    currency: str
    metricId: NotRequired[str]
    taxCode: NotRequired[str]


class CustomerTypeTypeDef(TypedDict):
    name: str
    share: float
    usageMultiplier: float
    valuePerUseMultiplier: float
    usageSpread: NotRequired[UsageSpreadType]
    featureWeights: NotRequired[Mapping[str, float]]


class DeleteAppRequestTypeDef(TypedDict):
    appId: str
    identifier: NotRequired[str]
    scope: NotRequired[RequestScopeType]


class DeleteOneTimePriceRequestTypeDef(TypedDict):
    appId: str
    oneTimePriceId: str
    clientToken: NotRequired[str]


class DeleteThirdPartyCostRequestTypeDef(TypedDict):
    appId: str
    costId: str


class EntitlementMetricStatusTypeDef(TypedDict):
    metricId: str
    usedQuantity: int
    includedQuantity: int
    remainingQuantity: int


class EntitlementReasonTypeDef(TypedDict):
    category: EntitlementReasonCategoryType
    code: EntitlementReasonCodeType


class FeatureScoresTypeDef(TypedDict):
    appScores: Mapping[str, float]
    weights: NotRequired[Mapping[str, float]]


class GetAppPaymentRegistrationRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType


class GetAppRequestTypeDef(TypedDict):
    appId: str
    identifier: NotRequired[str]
    scope: NotRequired[RequestScopeType]


class GetAppRevenueSummaryRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    period: NotRequired[str]
    groupBy: NotRequired[Literal["PLAN"]]
    filterBy: NotRequired[Mapping[Literal["PLAN"], Sequence[str]]]


class RevenueGroupTypeDef(TypedDict):
    key: str
    subscriptionRevenue: str
    usageRevenue: str
    totalRevenue: str
    users: NotRequired[int]


class GetAppSubscriptionSummaryRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    groupBy: NotRequired[SubscriptionSummaryDimensionType]
    filterBy: NotRequired[Mapping[SubscriptionSummaryDimensionType, Sequence[str]]]


class SubscriptionGroupTypeDef(TypedDict):
    key: str
    count: int


class UsageGroupTypeDef(TypedDict):
    key: str
    usage: int
    metricName: NotRequired[str]


class GetEntitlementDecisionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    eventType: str
    scope: RequestScopeType
    quantity: str
    properties: NotRequired[Mapping[str, str]]


class GetMetricRequestTypeDef(TypedDict):
    appId: str
    metricId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class MetricUsageTypeDef(TypedDict):
    metricId: str
    quantity: str


class GetOneTimePriceRequestTypeDef(TypedDict):
    appId: str
    oneTimePriceId: str
    scope: RequestScopeType


class RequestContextTypeDef(TypedDict):
    nonAwsCostsNote: NotRequired[str]
    valueBasis: NotRequired[str]
    expectedUsersBasis: NotRequired[str]
    usageSources: NotRequired[Mapping[str, UsageSourceType]]
    customerTypeDescriptions: NotRequired[Mapping[str, str]]


class GetPlanRequestTypeDef(TypedDict):
    appId: str
    planId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]


class GetSubscriptionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    scope: RequestScopeType


class PendingChangeTypeDef(TypedDict):
    effectiveAt: datetime
    planId: NotRequired[str]
    planName: NotRequired[str]


class GetThirdPartyCostRequestTypeDef(TypedDict):
    appId: str
    costId: str


class ThirdPartyCostItemTypeDef(TypedDict):
    appId: str
    costId: str
    label: str
    amount: str
    frequency: Literal["MONTHLY"]
    currency: Literal["USD"]
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    effectiveFrom: NotRequired[str]
    effectiveTo: NotRequired[str]


class ListAppsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListMetricsRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListOneTimePricesRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListPlansRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListSubscriptionsRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class SubscriptionSummaryTypeDef(TypedDict):
    appId: str
    userId: str
    effectiveAt: datetime
    billingAnchorDate: datetime
    planId: NotRequired[str]
    billingCycle: NotRequired[BillingCycleType]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListThirdPartyCostsRequestTypeDef(TypedDict):
    appId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class MeasuredConversionTypeDef(TypedDict):
    payingUsers: int
    users: int


MetricFilterOutputTypeDef = TypedDict(
    "MetricFilterOutputTypeDef",
    {
        "field": str,
        "operator": FilterOperatorType,
        "values": list[str],
    },
)
MetricFilterTypeDef = TypedDict(
    "MetricFilterTypeDef",
    {
        "field": str,
        "operator": FilterOperatorType,
        "values": Sequence[str],
    },
)


class PaymentFailurePolicyTypeDef(TypedDict):
    retryAttempts: NotRequired[int]
    retryWindowDays: NotRequired[int]
    downgradeToPlanId: NotRequired[str]


class PublishedPriceTypeDef(TypedDict):
    currencyCode: str
    amount: str


class PublishDraftRequestTypeDef(TypedDict):
    appId: str


class PutThirdPartyCostRequestTypeDef(TypedDict):
    appId: str
    label: str
    amount: str
    costId: NotRequired[str]
    frequency: NotRequired[Literal["MONTHLY"]]
    currency: NotRequired[Literal["USD"]]
    description: NotRequired[str]
    effectiveFrom: NotRequired[str]
    effectiveTo: NotRequired[str]
    clientToken: NotRequired[str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class AppPaymentRegistrationTypeDef(TypedDict):
    appId: str
    status: AppPaymentRegistrationStatusType
    paymentRegistrationId: NotRequired[str]
    paymentRegistrationStatus: NotRequired[PaymentRegistrationStatusType]
    additionalAppEligibility: NotRequired[AdditionalAppEligibilityType]
    legalName: NotRequired[str]
    developerAddress: NotRequired[DeveloperAddressTypeDef]
    taxRegistrationNumber: NotRequired[str]
    businessType: NotRequired[BusinessTypeType]
    email: NotRequired[str]
    supportEmail: NotRequired[str]
    displayName: NotRequired[str]
    supportPhone: NotRequired[str]
    taxRegistrations: NotRequired[list[TaxRegistrationTypeDef]]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class BreakEvenPointTypeDef(TypedDict):
    costPerPayer: PriceTypeDef
    payers: float


class ComparableTypeDef(TypedDict):
    url: str
    mechanism: ComparableMechanismType
    price: PriceTypeDef
    name: NotRequired[str]
    cap: NotRequired[float]
    includedUnits: NotRequired[float]
    overageRate: NotRequired[float]
    quality: NotRequired[float]
    features: NotRequired[Mapping[str, float]]


class CostCoverTypeDef(TypedDict):
    margin: float
    price: PriceTypeDef


class DroppedComparableTypeDef(TypedDict):
    name: str
    price: PriceTypeDef
    reason: str


class FreeTierOutcomeTypeDef(TypedDict):
    status: FreeTierStatusType
    statusSource: NotRequired[FreeTierStatusSourceType]
    trialDays: NotRequired[int]
    freeUsers: NotRequired[float]
    conversion: NotRequired[float]
    monthlyCost: NotRequired[PriceTypeDef]


class MaxTierOutcomeTypeDef(TypedDict):
    status: MaxTierStatusType
    price: NotRequired[PriceTypeDef]


class ModelComparisonTypeDef(TypedDict):
    pricingModel: PricingModelType
    monthlyProfit: str
    monthlyRevenue: PriceTypeDef
    paidShare: float
    margin: NotRequired[float]


class OneTimePriceDefinitionTypeDef(TypedDict):
    name: str
    price: PriceTypeDef
    metricId: str
    capacity: int


class PlanPriceTypeDef(TypedDict):
    planCode: str
    price: PriceTypeDef
    actionName: NotRequired[str]


class PriceRangeTypeDef(TypedDict):
    low: PriceTypeDef
    high: PriceTypeDef


class RecommendedCreditPackTypeDef(TypedDict):
    name: str
    actionName: str
    quantity: int
    price: PriceTypeDef


class RecommendedQuotaTypeDef(TypedDict):
    actionName: str
    includedQuantity: int
    overagePolicy: OveragePolicyType
    overagePrice: NotRequired[PriceTypeDef]


class TierBandTypeDef(TypedDict):
    firstUnit: int
    unitPrice: PriceTypeDef
    lastUnit: NotRequired[int]


class UnitPriceTypeDef(TypedDict):
    actionName: str
    price: PriceTypeDef


class ArchiveMetricResponseTypeDef(TypedDict):
    appId: str
    metricId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ArchivePlanResponseTypeDef(TypedDict):
    appId: str
    planId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAppPaymentRegistrationResponseTypeDef(TypedDict):
    registrationUrl: str
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAppResponseTypeDef(TypedDict):
    app: AppTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateBillingPortalSessionResponseTypeDef(TypedDict):
    billingPortalUrl: str
    sessionToken: str
    expiresAt: datetime
    manageToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOneTimeCheckoutSessionResponseTypeDef(TypedDict):
    checkoutUrl: str
    expiresAt: datetime
    checkoutSessionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteAppResponseTypeDef(TypedDict):
    appId: str
    status: AppStatusType
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAppResponseTypeDef(TypedDict):
    app: AppTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAppsResponseTypeDef(TypedDict):
    apps: list[AppTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PublishDraftResponseTypeDef(TypedDict):
    app: AppTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutAwsServiceEventResponseTypeDef(TypedDict):
    eventId: str
    status: Literal["ACCEPTED"]
    ResponseMetadata: ResponseMetadataTypeDef


class PutCustomChargesResponseTypeDef(TypedDict):
    billingPeriodStartAt: datetime
    billingPeriodEndAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PutEventResponseTypeDef(TypedDict):
    eventId: str
    status: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAppResponseTypeDef(TypedDict):
    app: AppTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAppPaymentRegistrationRequestTypeDef(TypedDict):
    appId: str
    returnUrl: str
    refreshUrl: str
    scope: RequestScopeType
    legalName: NotRequired[str]
    developerAddress: NotRequired[DeveloperAddressTypeDef]
    taxRegistrationNumber: NotRequired[str]
    businessType: NotRequired[BusinessTypeType]
    email: NotRequired[str]
    supportEmail: NotRequired[str]
    displayName: NotRequired[str]
    supportPhone: NotRequired[str]
    invoiceLogo: NotRequired[BlobTypeDef]
    taxRegistrations: NotRequired[Sequence[TaxRegistrationTypeDef]]
    clientToken: NotRequired[str]


class UpdateAppPaymentRegistrationRequestTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    paymentRegistrationId: NotRequired[str]
    legalName: NotRequired[str]
    developerAddress: NotRequired[DeveloperAddressTypeDef]
    taxRegistrationNumber: NotRequired[str]
    email: NotRequired[str]
    supportEmail: NotRequired[str]
    displayName: NotRequired[str]
    supportPhone: NotRequired[str]
    invoiceLogo: NotRequired[BlobTypeDef]
    taxRegistrations: NotRequired[Sequence[TaxRegistrationTypeDef]]


class CancelSubscriptionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    effectiveAt: TimestampTypeDef
    scope: RequestScopeType


class GetAppInfraCostSummaryRequestTypeDef(TypedDict):
    appId: str
    startedAt: TimestampTypeDef
    endedAt: TimestampTypeDef
    costType: CostTypeType
    scope: RequestScopeType
    groupBy: NotRequired[InfraCostSummaryDimensionType]
    filterBy: NotRequired[Mapping[InfraCostSummaryDimensionType, Sequence[str]]]


class GetAppUsageSummaryRequestTypeDef(TypedDict):
    appId: str
    startedAt: TimestampTypeDef
    endedAt: TimestampTypeDef
    scope: RequestScopeType
    groupBy: NotRequired[UsageSummaryDimensionType]
    filterBy: NotRequired[Mapping[UsageSummaryDimensionType, Sequence[str]]]


class GetMetricUsageRequestTypeDef(TypedDict):
    appId: str
    userId: str
    startedAt: TimestampTypeDef
    endedAt: TimestampTypeDef
    scope: RequestScopeType
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class GetSubscriptionHistoryRequestTypeDef(TypedDict):
    appId: str
    userId: str
    scope: RequestScopeType
    effectiveAfter: NotRequired[TimestampTypeDef]
    effectiveBefore: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PutAwsServiceEventRequestTypeDef(TypedDict):
    appId: str
    userId: str
    service: str
    operation: str
    timestamp: TimestampTypeDef
    scope: RequestScopeType
    clientToken: NotRequired[str]
    quantity: NotRequired[str]
    awsRegion: NotRequired[str]
    properties: NotRequired[Mapping[str, str]]


class PutEventRequestTypeDef(TypedDict):
    appId: str
    userId: str
    eventType: str
    quantity: str
    timestamp: TimestampTypeDef
    scope: RequestScopeType
    clientToken: NotRequired[str]
    properties: NotRequired[Mapping[str, str]]


class CancelSubscriptionResponseTypeDef(TypedDict):
    subscription: SubscriptionTypeDef
    cancellationEffectiveAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetSubscriptionHistoryResponseTypeDef(TypedDict):
    items: list[SubscriptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateOneTimeCheckoutSessionRequestTypeDef(TypedDict):
    appId: str
    userId: str
    items: Sequence[CheckoutItemTypeDef]
    returnUrl: str
    scope: RequestScopeType
    clientToken: NotRequired[str]


class CheckoutOutcomeTypeDef(TypedDict):
    paymentRequired: NotRequired[CheckoutRedirectTypeDef]
    paymentNotRequired: NotRequired[SubscriptionChangeTypeDef]
    planSelectionRequired: NotRequired[PlanSelectionRedirectTypeDef]


class GetAppInfraCostSummaryResponseTypeDef(TypedDict):
    appId: str
    costType: CostTypeType
    currency: Literal["USD"]
    groupBy: InfraCostSummaryDimensionType
    total: str
    groups: list[CostGroupTypeDef]
    startedAt: datetime
    endedAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAppRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    costTracking: NotRequired[CostTrackingConfigurationTypeDef]


class UpdateAppRequestTypeDef(TypedDict):
    appId: str
    name: NotRequired[str]
    description: NotRequired[str]
    identifier: NotRequired[str]
    scope: NotRequired[RequestScopeType]
    costTracking: NotRequired[CostTrackingConfigurationTypeDef]


class PutCustomChargesRequestTypeDef(TypedDict):
    appId: str
    userId: str
    charges: Sequence[CustomChargeTypeDef]
    scope: RequestScopeType


class GetEntitlementDecisionResponseTypeDef(TypedDict):
    decision: EntitlementDecisionType
    reason: EntitlementReasonTypeDef
    planId: str
    metrics: list[EntitlementMetricStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetAppRevenueSummaryResponseTypeDef(TypedDict):
    appId: str
    period: str
    currency: Literal["USD"]
    groupBy: Literal["PLAN"]
    totalRevenue: str
    subscriptionRevenue: str
    usageRevenue: str
    groups: list[RevenueGroupTypeDef]
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetAppSubscriptionSummaryResponseTypeDef(TypedDict):
    appId: str
    groupBy: SubscriptionSummaryDimensionType
    totalSubscribers: int
    groups: list[SubscriptionGroupTypeDef]
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetAppUsageSummaryResponseTypeDef(TypedDict):
    appId: str
    groupBy: UsageSummaryDimensionType
    totalEvents: int
    groups: list[UsageGroupTypeDef]
    startedAt: datetime
    endedAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetMetricUsageRequestPaginateTypeDef(TypedDict):
    appId: str
    userId: str
    startedAt: TimestampTypeDef
    endedAt: TimestampTypeDef
    scope: RequestScopeType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetSubscriptionHistoryRequestPaginateTypeDef(TypedDict):
    appId: str
    userId: str
    scope: RequestScopeType
    effectiveAfter: NotRequired[TimestampTypeDef]
    effectiveBefore: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAppsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMetricsRequestPaginateTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOneTimePricesRequestPaginateTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPlansRequestPaginateTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    stage: NotRequired[PlanStageType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSubscriptionsRequestPaginateTypeDef(TypedDict):
    appId: str
    scope: RequestScopeType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListThirdPartyCostsRequestPaginateTypeDef(TypedDict):
    appId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetMetricUsageResponseTypeDef(TypedDict):
    usage: list[MetricUsageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetSubscriptionResponseTypeDef(TypedDict):
    subscription: SubscriptionTypeDef
    pendingChange: PendingChangeTypeDef
    currentPeriodEndsAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetThirdPartyCostResponseTypeDef(TypedDict):
    item: ThirdPartyCostItemTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListThirdPartyCostsResponseTypeDef(TypedDict):
    items: list[ThirdPartyCostItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PutThirdPartyCostResponseTypeDef(TypedDict):
    item: ThirdPartyCostItemTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListSubscriptionsResponseTypeDef(TypedDict):
    items: list[SubscriptionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class MarketInputsTypeDef(TypedDict):
    expectedUsers: NotRequired[int]
    measuredConversion: NotRequired[MeasuredConversionTypeDef]
    customerTypes: NotRequired[Sequence[CustomerTypeTypeDef]]
    checkoutDropOff: NotRequired[CheckoutDropOffTypeDef]


class MetricDefinitionOutputTypeDef(TypedDict):
    filters: list[MetricFilterOutputTypeDef]
    function: AggregationFunctionType
    groupBy: list[str]
    period: Literal["MONTHLY"]
    functionField: NotRequired[str]


class MetricDefinitionTypeDef(TypedDict):
    filters: Sequence[MetricFilterTypeDef]
    function: AggregationFunctionType
    groupBy: Sequence[str]
    period: Literal["MONTHLY"]
    functionField: NotRequired[str]


class GetAppPaymentRegistrationResponseTypeDef(TypedDict):
    appPaymentRegistration: AppPaymentRegistrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAppPaymentRegistrationResponseTypeDef(TypedDict):
    appPaymentRegistration: AppPaymentRegistrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BreakEvenRangeTypeDef(TypedDict):
    expected: BreakEvenPointTypeDef
    low: BreakEvenPointTypeDef
    high: BreakEvenPointTypeDef


class AlternativeInputsTypeDef(TypedDict):
    comparablesOptIn: NotRequired[ComparablesOptInType]
    comparables: NotRequired[Sequence[ComparableTypeDef]]
    outsideOptions: NotRequired[Sequence[OutsideOptionTypeDef]]


class AlternativesOutcomeTypeDef(TypedDict):
    comparablesUsed: list[str]
    comparablesDropped: list[DroppedComparableTypeDef]


class PricingAnalysisTypeDef(TypedDict):
    modelComparison: list[ModelComparisonTypeDef]
    pricingModelCaveats: list[PricingModelCaveatType]
    frictionAlternative: NotRequired[PricingModelType]


class CreateOneTimePriceRequestTypeDef(TypedDict):
    appId: str
    definition: OneTimePriceDefinitionTypeDef
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class OneTimePriceTypeDef(TypedDict):
    appId: str
    oneTimePriceId: str
    definition: OneTimePriceDefinitionTypeDef
    arn: NotRequired[str]
    stage: NotRequired[PlanStageType]


class UpdateOneTimePriceRequestTypeDef(TypedDict):
    appId: str
    oneTimePriceId: str
    definition: OneTimePriceDefinitionTypeDef
    clientToken: NotRequired[str]


class PlanOptionsTypeDef(TypedDict):
    pricingModelPreference: NotRequired[PricingModelType]
    freeTierInclusion: NotRequired[PlanInclusionType]
    maxTierInclusion: NotRequired[PlanInclusionType]
    annualPlanInclusion: NotRequired[PlanInclusionType]
    creditPackInclusion: NotRequired[PlanInclusionType]
    planPrices: NotRequired[Sequence[PlanPriceTypeDef]]
    publishedPrice: NotRequired[PublishedPriceTypeDef]


class RecommendedPlanTypeDef(TypedDict):
    planCode: str
    name: str
    billingCycle: BillingCycleType
    price: PriceTypeDef
    includedQuotas: list[RecommendedQuotaTypeDef]
    upgradePlanCodes: list[str]
    downgradePlanCodes: list[str]


class TieredOverageOutputTypeDef(TypedDict):
    semantics: TierSemanticsType
    tiers: list[TierBandTypeDef]


class TieredOverageTypeDef(TypedDict):
    semantics: TierSemanticsType
    tiers: Sequence[TierBandTypeDef]


class TieredPriceOutputTypeDef(TypedDict):
    semantics: TierSemanticsType
    tiers: list[TierBandTypeDef]


class TieredPriceTypeDef(TypedDict):
    semantics: TierSemanticsType
    tiers: Sequence[TierBandTypeDef]


class CreateSubscriptionCheckoutSessionResponseTypeDef(TypedDict):
    outcome: CheckoutOutcomeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class MetricTypeDef(TypedDict):
    appId: str
    metricId: str
    name: str
    description: str
    eventType: str
    unitName: str
    definition: MetricDefinitionOutputTypeDef
    arn: NotRequired[str]
    stage: NotRequired[PlanStageType]


MetricDefinitionUnionTypeDef = Union[MetricDefinitionTypeDef, MetricDefinitionOutputTypeDef]


class CostOutcomeTypeDef(TypedDict):
    status: PlanRecommendationCostStatusType
    coverStatus: CostCoverStatusType
    coverPrices: list[CostCoverTypeDef]
    breakEven: NotRequired[BreakEvenRangeTypeDef]
    impliedMargin: NotRequired[float]


class CreateOneTimePriceResponseTypeDef(TypedDict):
    oneTimePrice: OneTimePriceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetOneTimePriceResponseTypeDef(TypedDict):
    oneTimePrice: OneTimePriceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListOneTimePricesResponseTypeDef(TypedDict):
    oneTimePrices: list[OneTimePriceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateOneTimePriceResponseTypeDef(TypedDict):
    oneTimePrice: OneTimePriceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPlanRecommendationRequestTypeDef(TypedDict):
    segment: CustomerSegmentType
    appType: PlanRecommendationAppTypeType
    actions: Sequence[BillableActionTypeDef]
    appName: NotRequired[str]
    valueKind: NotRequired[ValueKindType]
    hourlyRate: NotRequired[float]
    valueShare: NotRequired[float]
    features: NotRequired[FeatureScoresTypeDef]
    costs: NotRequired[CostInputsTypeDef]
    alternatives: NotRequired[AlternativeInputsTypeDef]
    market: NotRequired[MarketInputsTypeDef]
    planOptions: NotRequired[PlanOptionsTypeDef]
    context: NotRequired[RequestContextTypeDef]


class EvaluatedPlanPriceTypeDef(TypedDict):
    planCode: str
    price: PriceTypeDef
    monthlyProfit: str
    paidShare: float
    verdict: RecommendationVerdictType
    plans: NotRequired[list[RecommendedPlanTypeDef]]
    creditPacks: NotRequired[list[RecommendedCreditPackTypeDef]]


class AppQuotaOutputTypeDef(TypedDict):
    includedQuantity: int
    overagePolicy: NotRequired[OveragePolicyType]
    overagePrice: NotRequired[PriceTypeDef]
    tieredOverage: NotRequired[TieredOverageOutputTypeDef]
    maxQuantity: NotRequired[int]


class AppQuotaTypeDef(TypedDict):
    includedQuantity: int
    overagePolicy: NotRequired[OveragePolicyType]
    overagePrice: NotRequired[PriceTypeDef]
    tieredOverage: NotRequired[TieredOverageTypeDef]
    maxQuantity: NotRequired[int]


class AppTieredQuotaOutputTypeDef(TypedDict):
    includedQuantity: int
    tieredPrice: TieredPriceOutputTypeDef
    maxQuantity: NotRequired[int]


class AppTieredQuotaTypeDef(TypedDict):
    includedQuantity: int
    tieredPrice: TieredPriceTypeDef
    maxQuantity: NotRequired[int]


class CreateMetricResponseTypeDef(TypedDict):
    metric: MetricTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetMetricResponseTypeDef(TypedDict):
    metric: MetricTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListMetricsResponseTypeDef(TypedDict):
    metrics: list[MetricTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateMetricResponseTypeDef(TypedDict):
    metric: MetricTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateMetricRequestTypeDef(TypedDict):
    appId: str
    name: str
    description: str
    eventType: str
    unitName: str
    definition: MetricDefinitionUnionTypeDef
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateMetricRequestTypeDef(TypedDict):
    appId: str
    metricId: str
    name: NotRequired[str]
    description: NotRequired[str]
    eventType: NotRequired[str]
    unitName: NotRequired[str]
    definition: NotRequired[MetricDefinitionUnionTypeDef]


class PlanOptionsOutcomeTypeDef(TypedDict):
    preferenceOutcome: PricingPreferenceOutcomeType
    evaluatedPlanPrices: list[EvaluatedPlanPriceTypeDef]
    freeTier: NotRequired[FreeTierOutcomeTypeDef]
    maxTier: NotRequired[MaxTierOutcomeTypeDef]


class AppQuotaConfigOutputTypeDef(TypedDict):
    flat: NotRequired[AppQuotaOutputTypeDef]
    tiered: NotRequired[AppTieredQuotaOutputTypeDef]


class AppQuotaConfigTypeDef(TypedDict):
    flat: NotRequired[AppQuotaTypeDef]
    tiered: NotRequired[AppTieredQuotaTypeDef]


class GetPlanRecommendationResponseTypeDef(TypedDict):
    pricingModel: PricingModelType
    recommendedPrice: PriceTypeDef
    recommendedPriceRange: PriceRangeTypeDef
    unitPrices: list[UnitPriceTypeDef]
    plans: list[RecommendedPlanTypeDef]
    creditPacks: list[RecommendedCreditPackTypeDef]
    verdict: RecommendationVerdictType
    confidence: RecommendationConfidenceType
    confidenceReason: str
    basis: str
    costs: CostOutcomeTypeDef
    alternatives: AlternativesOutcomeTypeDef
    planOptions: PlanOptionsOutcomeTypeDef
    analysis: PricingAnalysisTypeDef
    recommendationVersion: str
    summary: str
    details: str
    ResponseMetadata: ResponseMetadataTypeDef


class PlanDefinitionOutputTypeDef(TypedDict):
    name: str
    billingCycle: BillingCycleType
    subscriptionPrice: PriceTypeDef
    description: NotRequired[str]
    includedQuotas: NotRequired[dict[str, AppQuotaConfigOutputTypeDef]]
    taxCode: NotRequired[str]
    paymentFailurePolicy: NotRequired[PaymentFailurePolicyTypeDef]


class PlanDefinitionTypeDef(TypedDict):
    name: str
    billingCycle: BillingCycleType
    subscriptionPrice: PriceTypeDef
    description: NotRequired[str]
    includedQuotas: NotRequired[Mapping[str, AppQuotaConfigTypeDef]]
    taxCode: NotRequired[str]
    paymentFailurePolicy: NotRequired[PaymentFailurePolicyTypeDef]


class PlanTypeDef(TypedDict):
    appId: str
    planId: str
    definition: PlanDefinitionOutputTypeDef
    stage: NotRequired[PlanStageType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    arn: NotRequired[str]


PlanDefinitionUnionTypeDef = Union[PlanDefinitionTypeDef, PlanDefinitionOutputTypeDef]


class CreatePlanResponseTypeDef(TypedDict):
    plan: PlanTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPlanResponseTypeDef(TypedDict):
    plan: PlanTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListPlansResponseTypeDef(TypedDict):
    plans: list[PlanTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdatePlanResponseTypeDef(TypedDict):
    plan: PlanTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePlanRequestTypeDef(TypedDict):
    appId: str
    definition: PlanDefinitionUnionTypeDef
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdatePlanRequestTypeDef(TypedDict):
    appId: str
    planId: str
    definition: PlanDefinitionUnionTypeDef
