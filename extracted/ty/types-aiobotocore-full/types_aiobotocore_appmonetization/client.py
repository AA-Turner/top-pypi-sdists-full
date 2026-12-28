"""
Type annotations for appmonetization service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_appmonetization.client import AppMonetizationClient

    session = get_session()
    async with session.create_client("appmonetization") as client:
        client: AppMonetizationClient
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
    GetMetricUsagePaginator,
    GetSubscriptionHistoryPaginator,
    ListAppsPaginator,
    ListMetricsPaginator,
    ListOneTimePricesPaginator,
    ListPlansPaginator,
    ListSubscriptionsPaginator,
    ListThirdPartyCostsPaginator,
)
from .type_defs import (
    ArchiveMetricRequestTypeDef,
    ArchiveMetricResponseTypeDef,
    ArchivePlanRequestTypeDef,
    ArchivePlanResponseTypeDef,
    CancelSubscriptionRequestTypeDef,
    CancelSubscriptionResponseTypeDef,
    CreateAppPaymentRegistrationRequestTypeDef,
    CreateAppPaymentRegistrationResponseTypeDef,
    CreateAppRequestTypeDef,
    CreateAppResponseTypeDef,
    CreateBillingPortalSessionRequestTypeDef,
    CreateBillingPortalSessionResponseTypeDef,
    CreateMetricRequestTypeDef,
    CreateMetricResponseTypeDef,
    CreateOneTimeCheckoutSessionRequestTypeDef,
    CreateOneTimeCheckoutSessionResponseTypeDef,
    CreateOneTimePriceRequestTypeDef,
    CreateOneTimePriceResponseTypeDef,
    CreatePlanRequestTypeDef,
    CreatePlanResponseTypeDef,
    CreateSubscriptionCheckoutSessionRequestTypeDef,
    CreateSubscriptionCheckoutSessionResponseTypeDef,
    DeleteAppRequestTypeDef,
    DeleteAppResponseTypeDef,
    DeleteOneTimePriceRequestTypeDef,
    DeleteThirdPartyCostRequestTypeDef,
    GetAppInfraCostSummaryRequestTypeDef,
    GetAppInfraCostSummaryResponseTypeDef,
    GetAppPaymentRegistrationRequestTypeDef,
    GetAppPaymentRegistrationResponseTypeDef,
    GetAppRequestTypeDef,
    GetAppResponseTypeDef,
    GetAppRevenueSummaryRequestTypeDef,
    GetAppRevenueSummaryResponseTypeDef,
    GetAppSubscriptionSummaryRequestTypeDef,
    GetAppSubscriptionSummaryResponseTypeDef,
    GetAppUsageSummaryRequestTypeDef,
    GetAppUsageSummaryResponseTypeDef,
    GetEntitlementDecisionRequestTypeDef,
    GetEntitlementDecisionResponseTypeDef,
    GetMetricRequestTypeDef,
    GetMetricResponseTypeDef,
    GetMetricUsageRequestTypeDef,
    GetMetricUsageResponseTypeDef,
    GetOneTimePriceRequestTypeDef,
    GetOneTimePriceResponseTypeDef,
    GetPlanRecommendationRequestTypeDef,
    GetPlanRecommendationResponseTypeDef,
    GetPlanRequestTypeDef,
    GetPlanResponseTypeDef,
    GetSubscriptionHistoryRequestTypeDef,
    GetSubscriptionHistoryResponseTypeDef,
    GetSubscriptionRequestTypeDef,
    GetSubscriptionResponseTypeDef,
    GetThirdPartyCostRequestTypeDef,
    GetThirdPartyCostResponseTypeDef,
    ListAppsRequestTypeDef,
    ListAppsResponseTypeDef,
    ListMetricsRequestTypeDef,
    ListMetricsResponseTypeDef,
    ListOneTimePricesRequestTypeDef,
    ListOneTimePricesResponseTypeDef,
    ListPlansRequestTypeDef,
    ListPlansResponseTypeDef,
    ListSubscriptionsRequestTypeDef,
    ListSubscriptionsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    ListThirdPartyCostsRequestTypeDef,
    ListThirdPartyCostsResponseTypeDef,
    PublishDraftRequestTypeDef,
    PublishDraftResponseTypeDef,
    PutAwsServiceEventRequestTypeDef,
    PutAwsServiceEventResponseTypeDef,
    PutCustomChargesRequestTypeDef,
    PutCustomChargesResponseTypeDef,
    PutEventRequestTypeDef,
    PutEventResponseTypeDef,
    PutThirdPartyCostRequestTypeDef,
    PutThirdPartyCostResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateAppPaymentRegistrationRequestTypeDef,
    UpdateAppPaymentRegistrationResponseTypeDef,
    UpdateAppRequestTypeDef,
    UpdateAppResponseTypeDef,
    UpdateMetricRequestTypeDef,
    UpdateMetricResponseTypeDef,
    UpdateOneTimePriceRequestTypeDef,
    UpdateOneTimePriceResponseTypeDef,
    UpdatePlanRequestTypeDef,
    UpdatePlanResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("AppMonetizationClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    IdempotencyConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    InvalidConfigurationException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    RevisionConflictException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ServiceUnavailableException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class AppMonetizationClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization.html#AppMonetization.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        AppMonetizationClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization.html#AppMonetization.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#generate_presigned_url)
        """

    async def archive_metric(
        self, **kwargs: Unpack[ArchiveMetricRequestTypeDef]
    ) -> ArchiveMetricResponseTypeDef:
        """
        Archives a metric, removing its definition from the app's draft configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/archive_metric.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#archive_metric)
        """

    async def archive_plan(
        self, **kwargs: Unpack[ArchivePlanRequestTypeDef]
    ) -> ArchivePlanResponseTypeDef:
        """
        Archives a plan, removing it from the app's draft configuration so that it can
        no longer be subscribed to.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/archive_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#archive_plan)
        """

    async def cancel_subscription(
        self, **kwargs: Unpack[CancelSubscriptionRequestTypeDef]
    ) -> CancelSubscriptionResponseTypeDef:
        """
        Cancels a user's subscription at the end of the current billing period.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/cancel_subscription.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#cancel_subscription)
        """

    async def create_app(
        self, **kwargs: Unpack[CreateAppRequestTypeDef]
    ) -> CreateAppResponseTypeDef:
        """
        Creates an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_app.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_app)
        """

    async def create_app_payment_registration(
        self, **kwargs: Unpack[CreateAppPaymentRegistrationRequestTypeDef]
    ) -> CreateAppPaymentRegistrationResponseTypeDef:
        """
        Creates a hosted URL that an app owner uses to register payment and tax details.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_app_payment_registration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_app_payment_registration)
        """

    async def create_billing_portal_session(
        self, **kwargs: Unpack[CreateBillingPortalSessionRequestTypeDef]
    ) -> CreateBillingPortalSessionResponseTypeDef:
        """
        Opens the AWS App Monetization hosted customer billing portal for a user.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_billing_portal_session.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_billing_portal_session)
        """

    async def create_metric(
        self, **kwargs: Unpack[CreateMetricRequestTypeDef]
    ) -> CreateMetricResponseTypeDef:
        """
        Creates a usage metric definition for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_metric.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_metric)
        """

    async def create_one_time_checkout_session(
        self, **kwargs: Unpack[CreateOneTimeCheckoutSessionRequestTypeDef]
    ) -> CreateOneTimeCheckoutSessionResponseTypeDef:
        """
        Creates a checkout session for a one-time purchase of usage packs or add-ons
        against the user's current subscription, or against the app when the user has
        no subscription.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_one_time_checkout_session.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_one_time_checkout_session)
        """

    async def create_one_time_price(
        self, **kwargs: Unpack[CreateOneTimePriceRequestTypeDef]
    ) -> CreateOneTimePriceResponseTypeDef:
        """
        Creates a one-time price for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_one_time_price.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_one_time_price)
        """

    async def create_plan(
        self, **kwargs: Unpack[CreatePlanRequestTypeDef]
    ) -> CreatePlanResponseTypeDef:
        """
        Creates a pricing plan for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_plan)
        """

    async def create_subscription_checkout_session(
        self, **kwargs: Unpack[CreateSubscriptionCheckoutSessionRequestTypeDef]
    ) -> CreateSubscriptionCheckoutSessionResponseTypeDef:
        """
        Subscribes a user to a plan or changes the user's current plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/create_subscription_checkout_session.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#create_subscription_checkout_session)
        """

    async def delete_app(
        self, **kwargs: Unpack[DeleteAppRequestTypeDef]
    ) -> DeleteAppResponseTypeDef:
        """
        Deletes an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/delete_app.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#delete_app)
        """

    async def delete_one_time_price(
        self, **kwargs: Unpack[DeleteOneTimePriceRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a one-time price from an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/delete_one_time_price.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#delete_one_time_price)
        """

    async def delete_third_party_cost(
        self, **kwargs: Unpack[DeleteThirdPartyCostRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes a third-party cost.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/delete_third_party_cost.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#delete_third_party_cost)
        """

    async def get_app(self, **kwargs: Unpack[GetAppRequestTypeDef]) -> GetAppResponseTypeDef:
        """
        Returns the details of an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app)
        """

    async def get_app_infra_cost_summary(
        self, **kwargs: Unpack[GetAppInfraCostSummaryRequestTypeDef]
    ) -> GetAppInfraCostSummaryResponseTypeDef:
        """
        Returns infrastructure cost for an app, grouped by service (the default), user,
        or time.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app_infra_cost_summary.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app_infra_cost_summary)
        """

    async def get_app_payment_registration(
        self, **kwargs: Unpack[GetAppPaymentRegistrationRequestTypeDef]
    ) -> GetAppPaymentRegistrationResponseTypeDef:
        """
        Returns the current payment registration status and seller profile for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app_payment_registration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app_payment_registration)
        """

    async def get_app_revenue_summary(
        self, **kwargs: Unpack[GetAppRevenueSummaryRequestTypeDef]
    ) -> GetAppRevenueSummaryResponseTypeDef:
        """
        Returns billed revenue for an app for a billing period, grouped by plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app_revenue_summary.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app_revenue_summary)
        """

    async def get_app_subscription_summary(
        self, **kwargs: Unpack[GetAppSubscriptionSummaryRequestTypeDef]
    ) -> GetAppSubscriptionSummaryResponseTypeDef:
        """
        Returns subscription counts for an app, grouped by status (the default) or by
        plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app_subscription_summary.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app_subscription_summary)
        """

    async def get_app_usage_summary(
        self, **kwargs: Unpack[GetAppUsageSummaryRequestTypeDef]
    ) -> GetAppUsageSummaryResponseTypeDef:
        """
        Returns usage for an app, grouped by metric (the default), user, or time.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_app_usage_summary.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_app_usage_summary)
        """

    async def get_entitlement_decision(
        self, **kwargs: Unpack[GetEntitlementDecisionRequestTypeDef]
    ) -> GetEntitlementDecisionResponseTypeDef:
        """
        Returns an entitlement decision for a user action, indicating whether the
        action is allowed and why.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_entitlement_decision.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_entitlement_decision)
        """

    async def get_metric(
        self, **kwargs: Unpack[GetMetricRequestTypeDef]
    ) -> GetMetricResponseTypeDef:
        """
        Returns the details of a metric.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_metric.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_metric)
        """

    async def get_metric_usage(
        self, **kwargs: Unpack[GetMetricUsageRequestTypeDef]
    ) -> GetMetricUsageResponseTypeDef:
        """
        Returns a user's raw per-metric usage over a caller-supplied window.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_metric_usage.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_metric_usage)
        """

    async def get_one_time_price(
        self, **kwargs: Unpack[GetOneTimePriceRequestTypeDef]
    ) -> GetOneTimePriceResponseTypeDef:
        """
        Returns the details of a one-time price.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_one_time_price.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_one_time_price)
        """

    async def get_plan(self, **kwargs: Unpack[GetPlanRequestTypeDef]) -> GetPlanResponseTypeDef:
        """
        Returns the details of a plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_plan)
        """

    async def get_plan_recommendation(
        self, **kwargs: Unpack[GetPlanRecommendationRequestTypeDef]
    ) -> GetPlanRecommendationResponseTypeDef:
        """
        Returns a recommended pricing model and plan set for an app, calculated from
        the billable actions, costs, customer types, alternatives and preferences in
        the request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_plan_recommendation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_plan_recommendation)
        """

    async def get_subscription(
        self, **kwargs: Unpack[GetSubscriptionRequestTypeDef]
    ) -> GetSubscriptionResponseTypeDef:
        """
        Returns a user's current subscription and any pending change.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_subscription.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_subscription)
        """

    async def get_subscription_history(
        self, **kwargs: Unpack[GetSubscriptionHistoryRequestTypeDef]
    ) -> GetSubscriptionHistoryResponseTypeDef:
        """
        Returns the historical subscription records for a user.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_subscription_history.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_subscription_history)
        """

    async def get_third_party_cost(
        self, **kwargs: Unpack[GetThirdPartyCostRequestTypeDef]
    ) -> GetThirdPartyCostResponseTypeDef:
        """
        Returns a single third-party cost by its identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_third_party_cost.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_third_party_cost)
        """

    async def list_apps(self, **kwargs: Unpack[ListAppsRequestTypeDef]) -> ListAppsResponseTypeDef:
        """
        Returns the apps owned by the caller.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_apps.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_apps)
        """

    async def list_metrics(
        self, **kwargs: Unpack[ListMetricsRequestTypeDef]
    ) -> ListMetricsResponseTypeDef:
        """
        Returns the metrics for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_metrics.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_metrics)
        """

    async def list_one_time_prices(
        self, **kwargs: Unpack[ListOneTimePricesRequestTypeDef]
    ) -> ListOneTimePricesResponseTypeDef:
        """
        Lists the one-time prices for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_one_time_prices.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_one_time_prices)
        """

    async def list_plans(
        self, **kwargs: Unpack[ListPlansRequestTypeDef]
    ) -> ListPlansResponseTypeDef:
        """
        Returns the plans for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_plans.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_plans)
        """

    async def list_subscriptions(
        self, **kwargs: Unpack[ListSubscriptionsRequestTypeDef]
    ) -> ListSubscriptionsResponseTypeDef:
        """
        Returns the subscriptions for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_subscriptions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_subscriptions)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags on an app, pricing plan, billing metric or one-time price.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_tags_for_resource)
        """

    async def list_third_party_costs(
        self, **kwargs: Unpack[ListThirdPartyCostsRequestTypeDef]
    ) -> ListThirdPartyCostsResponseTypeDef:
        """
        Returns the third-party costs for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/list_third_party_costs.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#list_third_party_costs)
        """

    async def publish_draft(
        self, **kwargs: Unpack[PublishDraftRequestTypeDef]
    ) -> PublishDraftResponseTypeDef:
        """
        Publishes the app's current draft configuration to live in a single atomic
        operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/publish_draft.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#publish_draft)
        """

    async def put_aws_service_event(
        self, **kwargs: Unpack[PutAwsServiceEventRequestTypeDef]
    ) -> PutAwsServiceEventResponseTypeDef:
        """
        Records an AWS service usage event for cost attribution.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/put_aws_service_event.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#put_aws_service_event)
        """

    async def put_custom_charges(
        self, **kwargs: Unpack[PutCustomChargesRequestTypeDef]
    ) -> PutCustomChargesResponseTypeDef:
        """
        Adds charges that you compute to the end user's next subscription invoice.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/put_custom_charges.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#put_custom_charges)
        """

    async def put_event(self, **kwargs: Unpack[PutEventRequestTypeDef]) -> PutEventResponseTypeDef:
        """
        Records a usage event for a user of an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/put_event.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#put_event)
        """

    async def put_third_party_cost(
        self, **kwargs: Unpack[PutThirdPartyCostRequestTypeDef]
    ) -> PutThirdPartyCostResponseTypeDef:
        """
        Adds or updates a seller-declared third-party (non-AWS) monthly cost for an app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/put_third_party_cost.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#put_third_party_cost)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or overwrites tags on an app, pricing plan, billing metric or one-time
        price.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from an app, pricing plan, billing metric or one-time price.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#untag_resource)
        """

    async def update_app(
        self, **kwargs: Unpack[UpdateAppRequestTypeDef]
    ) -> UpdateAppResponseTypeDef:
        """
        Updates an existing app.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/update_app.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#update_app)
        """

    async def update_app_payment_registration(
        self, **kwargs: Unpack[UpdateAppPaymentRegistrationRequestTypeDef]
    ) -> UpdateAppPaymentRegistrationResponseTypeDef:
        """
        Updates the payment and tax details on an app's payment registration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/update_app_payment_registration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#update_app_payment_registration)
        """

    async def update_metric(
        self, **kwargs: Unpack[UpdateMetricRequestTypeDef]
    ) -> UpdateMetricResponseTypeDef:
        """
        Updates an existing metric.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/update_metric.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#update_metric)
        """

    async def update_one_time_price(
        self, **kwargs: Unpack[UpdateOneTimePriceRequestTypeDef]
    ) -> UpdateOneTimePriceResponseTypeDef:
        """
        Updates the definition of a one-time price.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/update_one_time_price.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#update_one_time_price)
        """

    async def update_plan(
        self, **kwargs: Unpack[UpdatePlanRequestTypeDef]
    ) -> UpdatePlanResponseTypeDef:
        """
        Updates an existing plan.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/update_plan.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#update_plan)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_metric_usage"]
    ) -> GetMetricUsagePaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_subscription_history"]
    ) -> GetSubscriptionHistoryPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_apps"]
    ) -> ListAppsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_metrics"]
    ) -> ListMetricsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_one_time_prices"]
    ) -> ListOneTimePricesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_plans"]
    ) -> ListPlansPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_subscriptions"]
    ) -> ListSubscriptionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_third_party_costs"]
    ) -> ListThirdPartyCostsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization.html#AppMonetization.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization.html#AppMonetization.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/client/)
        """
